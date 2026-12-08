"""Report language of the current run: number convention and the connecting words used by presenters."""
from contextlib import contextmanager
from contextvars import ContextVar

from drawingharness.core.errors import ParameterError

DEFAULT = "es"
LANGUAGES = {
    "es": dict(decimal_comma=True, words=dict(and_="y", of="de")),
    "en": dict(decimal_comma=False, words=dict(and_="and", of="of")),
}
_current = ContextVar("language", default=DEFAULT)


def current():
    return _current.get()


@contextmanager
def use(language):
    if language not in LANGUAGES:
        raise ParameterError(f"unsupported language {language!r}; available: {sorted(LANGUAGES)}")
    token = _current.set(language)
    try:
        yield
    finally:
        _current.reset(token)


def decimal_comma():
    return LANGUAGES[current()]["decimal_comma"]


def word(key):
    return LANGUAGES[current()]["words"][key]
