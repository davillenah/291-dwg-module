"""Typed, validated access to design parameters read from JSON."""
from drawingharness.core.errors import ParameterError

_MISSING = object()


class ParameterReader:
    """Reads values from a mapping and reports the full path of whatever is wrong."""

    def __init__(self, data, path="parameters"):
        if not isinstance(data, dict):
            raise ParameterError(f"{path}: expected an object, got {type(data).__name__}")
        self._data = data
        self._path = path

    @property
    def data(self):
        return self._data

    def _where(self, key):
        return f"{self._path}.{key}"

    def raw(self, key, default=_MISSING):
        if key in self._data:
            return self._data[key]
        if default is _MISSING:
            raise ParameterError(f"{self._where(key)}: required parameter is missing")
        return default

    def section(self, key):
        return ParameterReader(self.raw(key), self._where(key))

    def number(self, key, minimum=None, maximum=None, default=_MISSING):
        value = self.raw(key, default)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ParameterError(f"{self._where(key)}: expected a number, got {value!r}")
        if minimum is not None and value < minimum:
            raise ParameterError(f"{self._where(key)}: {value} is below the minimum {minimum}")
        if maximum is not None and value > maximum:
            raise ParameterError(f"{self._where(key)}: {value} is above the maximum {maximum}")
        return value

    def integer(self, key, minimum=None, maximum=None, default=_MISSING):
        value = self.number(key, minimum, maximum, default)
        if int(value) != value:
            raise ParameterError(f"{self._where(key)}: expected an integer, got {value}")
        return int(value)

    def text(self, key, default=_MISSING):
        value = self.raw(key, default)
        if not isinstance(value, str):
            raise ParameterError(f"{self._where(key)}: expected text, got {value!r}")
        return value

    def series(self, key, length=None):
        """List of numbers, optionally of a fixed length."""
        value = self.raw(key)
        if not isinstance(value, list) or not value:
            raise ParameterError(f"{self._where(key)}: expected a non-empty list")
        if length is not None and len(value) != length:
            raise ParameterError(f"{self._where(key)}: expected {length} values, got {len(value)}")
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in value):
            raise ParameterError(f"{self._where(key)}: every value must be a number")
        return tuple(value)

    def items(self, key):
        """List of objects, each wrapped in its own reader."""
        value = self.raw(key)
        if not isinstance(value, list) or not value:
            raise ParameterError(f"{self._where(key)}: expected a non-empty list")
        return [ParameterReader(item, f"{self._where(key)}[{index}]") for index, item in enumerate(value)]
