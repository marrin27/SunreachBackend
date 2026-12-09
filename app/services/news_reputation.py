"""Score-to-status resolution for news reputation.

This is the single place where a raw 0-120 reputation score, plus the
separate "disguised as opinion" signal, are combined into one of the
discrete `NEWS_REPUTATION_STATUS` categories shown to users. Callers must
never trust a `status` value read directly from storage — it is always
recomputed here, so a stale or hand-edited status can never diverge from
its underlying score.

⚠️ PLACEHOLDER MODEL — NOT THE FINAL DESIGN. ⚠️
The fixed thresholds and the fixed /-5 caution margin below are a
deliberately simple stand-in for a real uncertainty model. They exist so
the rest of the system (frontend, penalty logic, etc.) has something
concrete to build against before the actual scoring algorithm/ML model
exists. Once that algorithm is real, it should very likely produce its
OWN per-prediction confidence/uncertainty (e.g. a probability distribution
or a variance, not one constant margin applied identically to every
score everywhere) — a fixed symmetric margin around two hardcoded numbers
has no relationship to how confident a real model actually is about any
given prediction. Do not treat CAUTION_MARGIN as a validated product
decision; treat it as a number that lets the pipeline function today.


IMPORTANT for whoever builds visibility/ranking penalties later: any
penalty logic must read the raw `score`, never branch on `status`. `status`
is a UI-facing simplification (with a caution margin that intentionally
biases the label toward the more skeptical category near a threshold) —
using it for penalties would apply that same defensive bias to ranking
decisions, which is not its purpose, and would create sharp discontinuities
right at category boundaries (e.g. score 74 vs 76) that the raw score
doesn't have.
"""

from __future__ import annotations

import logging

from app.core.tuning import (
    REPUTATION_DISPUTED_MAX,
    REPUTATION_FALSE_MAX,
    REPUTATION_SCORE_MAX,
    REPUTATION_SCORE_MIN,
)

logger = logging.getLogger(__name__)

SCORE_MIN = REPUTATION_SCORE_MIN
SCORE_MAX = REPUTATION_SCORE_MAX

# Hard category boundaries.
# PLACEHOLDER values — see module docstring. Not derived from any real data
# or algorithm; product/data-science should revisit both the cutoffs and
# whether they should even be static constants once real scoring exists.
FALSE_MAX = REPUTATION_FALSE_MAX
DISPUTED_MAX = REPUTATION_DISPUTED_MAX

# Caution margin applied around each boundary. A machine-produced score is
# not perfectly reliable near a cutoff, so scores within this margin of a
# boundary resolve to the MORE cautious of the two adjacent categories
# instead of a hard cutoff. This is a hidden dead-zone: the user only ever
# sees one of the existing discrete statuses, never a new "uncertain" label.
# PLACEHOLDER — a single fixed margin applied identically at both
# boundaries is a crude approximation of "uncertainty." A real scoring
# system should likely replace this whole mechanism with per-prediction
# confidence coming from the algorithm itself, not a constant picked by
# hand. Keep this only until that exists.
# TODO(product): revisit whether uncertainty should ever be surfaced to the
# user directly once the scoring algorithm is mature and its own reliability
# is better understood. Deliberately not doing that now.
CAUTION_MARGIN = 5


class NewsReputationResolutionError(ValueError):
    """Raised when reputation inputs can't be resolved to a status."""


def _resolve_from_score(score: int) -> str:
    """Map a validated 0-120 score to false/disputed/verified with a caution
    margin near each threshold favoring the more skeptical category."""
    if score < FALSE_MAX + CAUTION_MARGIN:
        return "false"
    if score < DISPUTED_MAX - CAUTION_MARGIN:
        return "disputed"
    if score < DISPUTED_MAX + CAUTION_MARGIN:
        return "disputed"
    return "verified"


def resolve_news_reputation_status(
    score: int | float | None,
    *,
    is_disguised_as_opinion: bool = False,
    is_prospective: bool = False,
) -> str:
    """Resolve the discrete reputation status for one news item.

    - `is_disguised_as_opinion=True` always wins, regardless of score or
      whether scoring has completed yet: it's a distinct, independently
      determined signal, and showing it as soon as it's known is more
      useful to the user than waiting on a separate factual-accuracy score.
    - `is_prospective=True` means the algorithm has classified this story
      as describing something that has not happened yet (a forecast/claim
      about the future), as opposed to an already-settled fact. A
      prospective claim can never resolve to FALSE or VERIFIED, because
      no definitive evidence has yet emerged to confirm or debunk it: it
      resolves to DEVELOPING when the score-derived category would
      otherwise be VERIFIED (strong evidence but the predicted event has
      not yet occurred), and to DISPUTED otherwise (not enough evidence
      yet to even tentatively confirm it). These are the only two statuses
      appropriate for a claim whose truth is still unsettled.
    - `score=None` means the reliability check hasn't produced a result
      yet: PENDING.
    - Otherwise, the score is validated and mapped through the threshold
      function above.

    Raises `NewsReputationResolutionError` for a malformed score so the
    caller can degrade to UNAVAILABLE instead of serving an incorrect
    status or crashing the whole post response.
    """
    if is_disguised_as_opinion:
        return "disguised-as-opinion"

    if score is None:
        return "pending"

    if not isinstance(score, (int, float)) or isinstance(score, bool):
        raise NewsReputationResolutionError(f"Invalid reputation score type: {type(score)!r}")

    if not (SCORE_MIN <= score <= SCORE_MAX):
        raise NewsReputationResolutionError(f"Reputation score out of range: {score!r}")

    base_status = _resolve_from_score(int(score))

    if is_prospective:
        return "developing" if base_status == "verified" else "disputed"

    return base_status


def resolve_news_reputation_status_safe(
    score: int | float | None,
    *,
    is_disguised_as_opinion: bool = False,
    is_prospective: bool = False,
) -> str:
    """Same as `resolve_news_reputation_status`, but never raises.

    Logs and degrades to "unavailable" on any resolution failure — the
    honest signal for "something went wrong computing this," distinct from
    "pending" (still checking) or any specific factual-accuracy category.
    """
    try:
        return resolve_news_reputation_status(
            score,
            is_disguised_as_opinion=is_disguised_as_opinion,
            is_prospective=is_prospective,
        )
    except NewsReputationResolutionError:
        logger.exception("Failed to resolve news reputation status")
        return "unavailable"