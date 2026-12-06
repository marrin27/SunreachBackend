"""jsfaker.py - minimal fake-data helpers (numbers, booleans, dates, picks).

Only the calls the generators use are implemented: inclusive ranges, explicit
errors on empty datasets, dates as epoch milliseconds. It is intentionally tiny
so the generators have no dependency on the `faker` package. All randomness
comes from the stdlib `random` module, so setting the SEED environment
variable (see jsutil.py) makes the random generators reproducible.

Dates are epoch milliseconds (ints).
"""
import math
import random
import types

from jsutil import date_parse, is_nan, js_floor

MAX_SAFE_INTEGER = 2 ** 53 - 1


class FakerError(Exception):
    pass


# ---- number -----------------------------------------------------------------
def _number_int(min=0, max=MAX_SAFE_INTEGER):
    """faker.number.int({ min, max }) - inclusive. Mirrors faker-js, including
    returning NaN (instead of throwing) when a bound is NaN."""
    lo = min if is_nan(min) else math.ceil(min)
    hi = max if is_nan(max) else math.floor(max)
    if lo == hi:
        return lo
    if not (is_nan(lo) or is_nan(hi)) and hi < lo:
        raise FakerError(f'Max {max} should be greater than min {min}.')
    return js_floor(random.random() * (hi - lo + 1) + lo)


def _number_float(min=0, max=1):
    """faker.number.float({ min, max }) - continuous in [min, max)."""
    return min + (max - min) * random.random()


# ---- datatype ---------------------------------------------------------------
def _boolean(probability=0.5):
    if probability <= 0:
        return False
    if probability >= 1:
        return True
    return random.random() < probability


# ---- date -------------------------------------------------------------------
def _to_ms(value):
    return date_parse(value) if isinstance(value, str) else value


def _date_between(from_, to):
    """faker.date.between({ from, to }) -> epoch ms (random ms in [from, to])."""
    lo, hi = _to_ms(from_), _to_ms(to)
    if is_nan(lo) or is_nan(hi):
        raise FakerError('Invalid date passed to date.between')
    if hi < lo:
        raise FakerError(f'`from` must be before `to`: {lo} > {hi}')
    return _number_int(min=lo, max=hi)


# ---- helpers ----------------------------------------------------------------
def _array_element(array):
    if len(array) == 0:
        raise FakerError('Cannot get value from empty dataset.')
    return array[_number_int(min=0, max=len(array) - 1)]


def _array_elements(array, count=None):
    """faker.helpers.arrayElements(array, count): `count` distinct elements in
    random order (count is clamped to the array length; 0 -> [])."""
    if len(array) == 0:
        return []
    if count is None:
        count = _number_int(min=1, max=len(array))
    if is_nan(count) or count <= 0:
        return []
    return random.sample(list(array), min(int(count), len(array)))


# ---- word / lorem / internet (vocabulary is a small built-in list) -----------
_NOUNS = """
anchor archive artist basket beacon bridge bureau cabinet canal candle canvas
castle center chapter circle climate cluster compass corner council cradle
crystal current desert diamond dispatch district dolphin engine estate fabric
factory feather ferry field forest fountain frontier garden gateway glacier
harbor harvest heritage horizon island journal junction kernel kitchen ladder
lantern league library lighthouse market meadow memory mirror monitor mountain
network orchard paddle palace pasture pattern pavilion pebble pioneer planet
pocket portal prairie quarry rabbit railway reactor reserve ribbon river
rocket saddle sailor season shelter signal station stream summit thunder
tunnel valley vessel village voyage wagon window winter harbour island
""".split()

_LATIN = """
lorem ipsum dolor sit amet consectetur adipisci velit sed quia non numquam eius
modi tempora incidunt ut labore et dolore magnam aliquam quaerat voluptatem
ut enim ad minima veniam quis nostrum exercitationem ullam corporis suscipit
laboriosam nisi ut aliquid ex ea commodi consequatur autem vel eum iure
reprehenderit qui in ea voluptate velit esse quam nihil molestiae
""".split()

_FIRST = ['Alex', 'Bianca', 'Carlos', 'Dana', 'Elena', 'Felix', 'Grace', 'Hector', 'Irene',
          'Jonas', 'Karen', 'Liam', 'Maya', 'Noah', 'Olivia', 'Pedro', 'Quinn', 'Rosa',
          'Samir', 'Tara', 'Uma', 'Victor', 'Wendy', 'Xavier', 'Yara', 'Zoe']
_LAST = ['Adams', 'Brooks', 'Chen', 'Diaz', 'Evans', 'Fisher', 'Garcia', 'Hughes', 'Ibarra',
         'Jensen', 'Khan', 'Lopez', 'Morgan', 'Nguyen', 'Ortiz', 'Patel', 'Quincy', 'Reyes',
         'Silva', 'Turner', 'Underwood', 'Vargas', 'Walker', 'Young', 'Zimmer']


def _noun(min_length=1, max_length=math.inf):
    pool = [w for w in _NOUNS if min_length <= len(w) <= max_length]
    if not pool:
        raise FakerError('No noun matches the requested length.')
    return random.choice(pool)


def _sentence(word_count=None):
    n = word_count if word_count is not None else _number_int(min=3, max=10)
    words = [random.choice(_LATIN) for _ in range(n)]
    return words[0].capitalize() + ' ' + ' '.join(words[1:]) + '.' if n > 1 else words[0].capitalize() + '.'


def _username():
    first, last = random.choice(_FIRST), random.choice(_LAST)
    pattern = _number_int(min=0, max=2)
    if pattern == 0:
        return f'{first}{_number_int(min=0, max=99)}'
    if pattern == 1:
        return f'{first}{random.choice([".", "_"])}{last}'
    return f'{first}{random.choice([".", "_"])}{last}{_number_int(min=0, max=99)}'


F = types.SimpleNamespace(
    number=types.SimpleNamespace(int=_number_int, float=_number_float),
    datatype=types.SimpleNamespace(boolean=_boolean),
    date=types.SimpleNamespace(between=_date_between),
    helpers=types.SimpleNamespace(array_element=_array_element, array_elements=_array_elements),
    word=types.SimpleNamespace(noun=_noun),
    lorem=types.SimpleNamespace(sentence=_sentence),
    internet=types.SimpleNamespace(username=_username),
)
