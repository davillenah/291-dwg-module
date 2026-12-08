"""Overlays a translation on the project inputs. A translation can change wording, never a value."""
from drawingharness.core.errors import ParameterError


def translate(base, overlay, path="inputs"):
    """Copy of ``base`` with the texts of ``overlay``.

    Objects are merged key by key and lists item by item, so a translation lists only what it changes
    inside objects. Only text can replace text, and lists must keep their length.
    """
    if isinstance(base, dict) and isinstance(overlay, dict):
        unknown = sorted(set(overlay) - set(base))
        if unknown:
            raise ParameterError(f"{path}: translation has unknown keys {unknown}")
        return {k: translate(v, overlay[k], f"{path}.{k}") if k in overlay else v for k, v in base.items()}
    if isinstance(base, list) and isinstance(overlay, list):
        if len(base) != len(overlay):
            raise ParameterError(f"{path}: translation has {len(overlay)} items, the inputs have {len(base)}")
        return [translate(a, b, f"{path}[{i}]") for i, (a, b) in enumerate(zip(base, overlay))]
    if isinstance(base, str) and isinstance(overlay, str):
        return overlay
    if type(base) is type(overlay) and base == overlay:
        return base
    raise ParameterError(f"{path}: a translation may only replace text")
