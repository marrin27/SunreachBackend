"""Translation utilities using the googletrans library."""

import asyncio
import inspect
from functools import partial

from googletrans import Translator  # googletrans==4.0.0-rc1

translator = Translator(service_urls=["translate.googleapis.com"])

async def _translate(text: str, dest: str) -> str:
    """Translate text to the given destination language code."""
    result = translator.translate(text, dest=dest)

    # If the result is awaitable, await it.
    if inspect.isawaitable(result):
        result = await result
    # If the translator returned an exception, propagate it.
    elif isinstance(result, Exception):  # very unlikely, safety net
        raise result
    elif not hasattr(result, "text"):
        # If the translator call is blocking, run it in a thread.
        result = await asyncio.to_thread(partial(translator.translate, text, dest=dest))

    return result.text

async def _translate_es_to_val_en(text_es: str) -> tuple[str, str]:
    """Translate Spanish text to Valencian and English in parallel."""
    return await asyncio.gather(
        _translate(text_es, "ca"),
        _translate(text_es, "en"),
    )
