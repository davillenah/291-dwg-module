"""Drawing of a page: the IRAM sheet with the scene inside, as SVG and as DXF.

The sheet comes from ``shared.titleblock``, the symbols from ``shared.symbols`` and the layers from ``shared.styles``.
The texts of the labels come from a ``slots`` function given by the module: it turns a placed item into ``{slot key: text}``.
"""
from html import escape

from drawingharness.shared.diagrams.scene import Line, Place, Text
from drawingharness.shared.dxf import DxfDocument
from drawingharness.shared.dxf.svg_blocks import add_symbol_block
from drawingharness.shared.symbols.dxf_blocks import add_master_block, master_path
from drawingharness.shared.symbols.dxf_source import read_dxf
from drawingharness.shared.titleblock import build_sheet, fill_fields

SYMBOL_ROLES = {"geometry": "sld.diagram", "text": "sld.text"}
SHEET_ROLES = {"geometry": "sld.sheet", "text": "sld.titleblock"}


def scene_svg(items, library, slots, ratio, line_mm):
    """SVG markup of the items of a page, in sheet coordinates."""
    out = []
    for item in items:
        if isinstance(item, Line):
            out.append(f'<line x1="{item.x1:g}" y1="{item.y1:g}" x2="{item.x2:g}" y2="{item.y2:g}" stroke="#000" stroke-width="{line_mm}"/>')
        elif isinstance(item, Text):
            size = item.height / ratio
            out.append(f'<text x="{item.x:g}" y="{item.y:g}" font-size="{size:.3f}" text-anchor="{item.anchor}" fill="#000" '
                       f'font-family="Arial, sans-serif">{escape(item.content)}</text>')
        else:
            out.append(f'<g transform="translate({item.x:g} {item.y:g})">{library.markup(item.symbol, slots(item))}</g>')
    return "\n".join(out)


def page_svg(spec, language, sheet_format, modifications, body, fields):
    """The sheet with ``body`` in its drawing area and the title block filled."""
    sheet = build_sheet(spec, sheet_format, language, modifications)["svg"]
    return fill_fields(sheet.replace('<g id="drawing"></g>', f'<g id="drawing">{body}</g>'), fields)


def _y(height, y):
    return height - y


def _slot_texts(doc, library, item, slots, height, ratio):
    """Label slots of a placed symbol, as texts in the model space (blocks are shared, labels are not)."""
    record = library.resolve(item.symbol)
    values = slots(item)
    label = library.type_label(item.symbol)
    if label and not values.get("tag"):  # one name per symbol: the kind only where no tag names the device (CHG-059)
        doc.text("sld.text", (item.x + label["x"], _y(height, item.y + label["y"])), label["size"] * ratio, label["content"], anchor=label["anchor"])
    for slot in record.label_slots:
        content = values.get(slot["key"])
        if content:
            doc.text("sld.text", (item.x + slot["x"], _y(height, item.y + slot["y"])), slot["size"] * ratio, content,
                     slot.get("rotation", 0.0), anchor=slot.get("anchor", "start"))


def page_dxf(catalog, spec, library, slots, language, sheet_format, modifications, items, fields, curve_segments, font):
    """The DXF of a page: sheet as a block, symbols as blocks and the scene in the model space (y up)."""
    doc = DxfDocument(catalog, font)
    sheet = fill_fields(build_sheet(spec, sheet_format, language, modifications)["svg"], fields)
    height = spec.format(sheet_format).height_mm
    add_symbol_block(doc, "SHEET", sheet.split("\n", 1)[1], SHEET_ROLES, curve_segments, spec.cap_height_ratio)
    doc.insert("sld.sheet", "SHEET", (0, height))
    placed = [i for i in items if isinstance(i, Place)]
    for symbol in sorted({i.symbol for i in placed}):
        _symbol_block(doc, library, symbol, curve_segments, spec.cap_height_ratio)
    for item in items:
        _entity(doc, library, item, slots, height, spec.cap_height_ratio)
    return doc.to_bytes()


def _symbol_block(doc, library, symbol, curve_segments, ratio):
    """The block of a symbol from its master DXF (ADR 0008); from its SVG only when the library has no master."""
    record = library.resolve(symbol)
    master = master_path(record)
    if master:
        add_master_block(doc, symbol.upper(), read_dxf(master), master.stem, SYMBOL_ROLES, curve_segments, library.type_label(symbol))
    else:
        add_symbol_block(doc, symbol.upper(), library.markup(symbol), SYMBOL_ROLES, curve_segments, ratio)


def _entity(doc, library, item, slots, height, ratio):
    if isinstance(item, Line):
        doc.line(item.role, (item.x1, _y(height, item.y1)), (item.x2, _y(height, item.y2)))
    elif isinstance(item, Text):
        doc.text(item.role, (item.x, _y(height, item.y)), item.height, item.content, anchor=item.anchor)
    else:
        doc.insert("sld.diagram", item.symbol.upper(), (item.x, _y(height, item.y)))
        _slot_texts(doc, library, item, slots, height, ratio)
