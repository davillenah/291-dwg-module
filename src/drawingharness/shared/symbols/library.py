"""Access to the symbol library: engines ask for a symbol by id and view and never build a file name.

Every sub-folder of ``library/`` holds a ``catalog.json`` and the SVG drawings it lists. The domain
(``electrical-lv``) and the view (``sld``) of a symbol come from the catalogue itself, not from code.
A symbol that does not exist is an error, never a stand-in.
"""
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

from drawingharness.core.errors import SymbolError
from drawingharness.core.storage import read_json
from drawingharness.shared.titleblock.fields import fill_fields

LIBRARY_ROOT = Path(__file__).resolve().parent / "library"
SVG_NAMESPACE = "http://www.w3.org/2000/svg"
NOT_DRAWING = ("title", "metadata", "defs", "namedview", "manifest")
ElementTree.register_namespace("", SVG_NAMESPACE)


@dataclass(frozen=True)
class SymbolRecord:
    """One symbol: qualified id, where it belongs, its names, geometry and drawing file."""
    id: str
    catalog_id: str
    domain: str
    view: str
    title: dict
    size_mm: tuple
    ports: tuple
    label_slots: tuple
    svg: Path


def _record(folder, header, row):
    domain = header.get("domain", f"electrical-{header['category'].lower()}")
    view = row.get("diagram_type", header["diagram_type"]).lower()
    size = row["size"]
    return SymbolRecord(f"{domain}.{row['id']}", row["id"], domain, view, dict(row["title"]),
                        (size["w"], size["h"]), tuple(row["ports"]), tuple(row["label_slots"]), folder / row["file"])


def _read_folder(folder):
    header = read_json(folder / "catalog.json")
    return [_record(folder, header, row) for row in header["symbols"]]


class SymbolLibrary:
    """The symbols found under a root folder, indexed by qualified id, catalogue id and file name."""

    def __init__(self, root=LIBRARY_ROOT):
        self.root = Path(root)
        folders = sorted(p for p in self.root.iterdir() if (p / "catalog.json").is_file())
        self.records = tuple(record for folder in folders for record in _read_folder(folder))
        self._aliases = {}
        for record in self.records:
            for key in (record.id, record.catalog_id, record.svg.stem, record.svg.name):
                self._aliases.setdefault(key, []).append(record)

    def resolve(self, symbol_id, view=None):
        """The record of a symbol; ``view`` narrows ids that exist in several views."""
        found = [r for r in self._aliases.get(symbol_id, ()) if view in (None, r.view)]
        if not found:
            raise SymbolError(f"symbol {symbol_id!r} is not in the library" + (f" (view {view})" if view else ""))
        if len(found) > 1:
            raise SymbolError(f"symbol {symbol_id!r} exists in views {sorted(r.view for r in found)}: give the view")
        return found[0]

    def ids(self, domain=None, view=None):
        """Qualified ids, sorted, optionally of one domain and/or view."""
        return sorted(r.id for r in self.records if domain in (None, r.domain) and view in (None, r.view))

    def ports(self, symbol_id, view=None):
        """Connection points (id, x, y, direction) in the coordinates of the symbol drawing."""
        return self.resolve(symbol_id, view).ports

    def svg_fragment(self, symbol_id, view=None):
        """The drawing as an ElementTree element: the group whose id is the catalogue id, else the root."""
        record = self.resolve(symbol_id, view)
        root = ElementTree.parse(record.svg).getroot()
        return next((e for e in root.iter() if e.get("id") == record.catalog_id), root)

    def type_label(self, symbol_id, view=None):
        """The fixed text naming the kind of device (``MCB``, ``RCCB``) in the column of the tag slot, as
        ``{content, x, y, size, anchor}``, or None when the symbol has no tag slot or no such text (CHG-059)."""
        record = self.resolve(symbol_id, view)
        found = _type_label_node(ElementTree.parse(record.svg).getroot(), record)
        if found is None:
            return None
        node = found[0]
        return dict(content=node.text.strip(), x=float(node.get("x")), y=float(node.get("y")), size=float(node.get("font-size")),
                    anchor=node.get("text-anchor", "start"))

    def markup(self, symbol_id, values=None, view=None):
        """The whole symbol as SVG markup: geometry, fixed texts and label slots, without ports and metadata.

        ``values`` fills the slots by key (``{"tag": "-Q1"}``); a slot nobody fills stays blank. The origin of
        the markup is the upper port of the symbol, in millimetres.
        """
        record = self.resolve(symbol_id, view)
        root = ElementTree.parse(record.svg).getroot()
        if (values or {}).get("tag"):  # one name per symbol: the tag replaces the fixed name of the kind (CHG-059)
            _drop_type_label(root, record)
        parts = [ElementTree.tostring(_clean(child), encoding="unicode") for child in root if _is_drawing(child)]
        text = "".join(part.replace(f' xmlns="{SVG_NAMESPACE}"', "") for part in parts)
        return fill_fields(text, values or {})


def _type_label_node(root, record):
    """``(text node, its parent)`` of the fixed text in the tag column: same x and anchor as the tag slot, not a slot."""
    tag = next((s for s in record.label_slots if s["key"] == "tag"), None)
    if tag is None:
        return None
    for parent in root.iter():
        for node in parent:
            if node.tag.split("}")[-1] != "text" or node.get("id") or node.get("transform") or not (node.text or "").strip():
                continue
            if abs(float(node.get("x", "nan")) - tag["x"]) < 0.05 and node.get("text-anchor", "start") == tag.get("anchor", "start"):
                return node, parent
    return None


def _drop_type_label(root, record):
    found = _type_label_node(root, record)
    if found:
        found[1].remove(found[0])


def _is_drawing(element):
    """What of the root of a symbol file is drawn: not the metadata and not the hidden ports."""
    return element.tag.split("}")[-1] not in NOT_DRAWING and element.get("id") != "ports"


def _clean(element):
    """Without the editor attributes of other namespaces, which are not standard SVG."""
    for node in element.iter():
        for key in [k for k in node.attrib if k.startswith("{")]:
            del node.attrib[key]
    return element


def default_library():
    """The library shipped with the harness."""
    return SymbolLibrary()
