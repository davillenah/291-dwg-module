"""Writes every SVG of the library, and its catalogue record, again from the DXF block of the symbol."""
import json

from drawingharness.shared.symbols.dxf_source import read_dxf, symbol_from_dxf
from drawingharness.shared.symbols.library import LIBRARY_ROOT


def _folders(root):
    return sorted(p for p in root.iterdir() if (p / "catalog.json").is_file())


def plan(root=LIBRARY_ROOT):
    """For each symbol with a DXF: (folder, catalogue index, SVG path, new SVG text, new record)."""
    found = []
    for folder in _folders(root):
        catalogue = json.loads((folder / "catalog.json").read_text(encoding="utf-8"))
        for index, record in enumerate(catalogue["symbols"]):
            dxf = (folder / record["file"]).with_suffix(".dxf")
            if dxf.is_file():
                svg, updated = symbol_from_dxf(read_dxf(dxf), dxf.stem, record)
                found.append((folder, index, folder / record["file"], svg, updated))
    return found


def stale(root=LIBRARY_ROOT):
    """The SVG files, and catalogue records, that differ from what their DXF produces."""
    out = []
    for folder, index, svg_path, svg, updated in plan(root):
        catalogue = json.loads((folder / "catalog.json").read_text(encoding="utf-8"))
        current = svg_path.read_bytes().decode("utf-8") if svg_path.is_file() else ""
        if current != svg or catalogue["symbols"][index] != updated:
            out.append(svg_path)
    return out


def sync(root=LIBRARY_ROOT):
    """Writes the SVG files and catalogue records that differ; returns the SVG paths written."""
    written, catalogues = [], {}
    for folder, index, svg_path, svg, updated in plan(root):
        catalogue = catalogues.setdefault(folder, json.loads((folder / "catalog.json").read_text(encoding="utf-8")))
        current = svg_path.read_bytes().decode("utf-8") if svg_path.is_file() else ""
        if current != svg or catalogue["symbols"][index] != updated:
            svg_path.write_bytes(svg.encode("utf-8"))
            catalogue["symbols"][index] = updated
            written.append(svg_path)
    for folder, catalogue in catalogues.items():
        path = folder / "catalog.json"
        current = path.read_bytes().decode("utf-8")
        newline = "\r\n" if "\r\n" in current else "\n"
        text = (json.dumps(catalogue, ensure_ascii=False, indent=1) + "\n").replace("\n", newline)
        if current != text:
            path.write_bytes(text.encode("utf-8"))
    return written
