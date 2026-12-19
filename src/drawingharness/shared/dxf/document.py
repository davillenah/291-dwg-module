"""A DXF R12 document in memory: layers come from the style catalogue by role, so a drawing can only use catalogued layers.

R12 cannot hold lineweights: the catalogue keeps them and a later format (CHG-010) will write them.
"""
from drawingharness.core.errors import DxfError
from drawingharness.core.storage import read_json
from drawingharness.shared.dxf import entities, tables
from drawingharness.shared.styles.catalog import DATA

DEFAULT_LAYER = "0"
DEFAULT_COLOR = 7
CODE_PAGE = "cp1252"
CODE_PAGE_NAME = "ANSI_1252"


PLAIN = {"\u2212": "-", "\u2082": "2", "\u2083": "3", "\u2084": "4", "\u2010": "-", "\u2011": "-"}  # no escape a CAD program may show raw (CHG-059)


def _printable(character):
    """The character itself when the Windows Latin code page (the one of the file) has it, its plain twin (a minus sign as a
    hyphen, a subscript digit as the digit), else a U+XXXX escape sequence."""
    if character in PLAIN:
        return PLAIN[character]
    try:
        character.encode(CODE_PAGE)
        return character
    except UnicodeEncodeError:
        return f"\\U+{ord(character):04X}"


def _text(value):
    return "".join(_printable(c) for c in str(value))


def _format(value):
    return f"{value:.6f}".rstrip("0").rstrip(".") if isinstance(value, float) else _text(value)


class DxfDocument:
    """Collects entities of the model space and of blocks; ``to_text`` writes the whole file."""

    def __init__(self, catalog, text_font):
        self.catalog = catalog
        self.font = text_font
        self.linetypes = read_json(DATA / "linetypes.json")["linetypes"]
        self._layers = {}
        self.model = []
        self.blocks = {}

    def _layer(self, role):
        layer = self.catalog.layer(role)
        if layer.linetype not in self.linetypes:
            raise DxfError(f"layer {layer.name}: unknown linetype {layer.linetype}")
        self._layers[layer.name] = layer
        return layer.name

    def _target(self, block):
        if block is None:
            return self.model
        if block not in self.blocks:
            raise DxfError(f"unknown block: {block}")
        return self.blocks[block]

    def define_block(self, name):
        """Start an empty block; draw into it with ``block=name``."""
        if name in self.blocks:
            raise DxfError(f"block already defined: {name}")
        self.blocks[name] = []

    def line(self, role, start, end, block=None):
        self._target(block).append(entities.line(self._layer(role), start, end))

    def circle(self, role, center, radius, block=None):
        self._target(block).append(entities.circle(self._layer(role), center, radius))

    def polyline(self, role, points, closed=False, block=None):
        self._target(block).append(entities.polyline(self._layer(role), points, closed))

    def solid(self, role, corners, block=None):
        """A filled 2D solid of three or four corners, in DXF order."""
        if not 3 <= len(corners) <= 4:
            raise DxfError(f"a solid has three or four corners, not {len(corners)}")
        if self.catalog.layer(role).color == DEFAULT_COLOR:  # colour 7 is white on a dark background and covers the plan (CHG-063)
            raise DxfError(f"role {role}: a fill on a layer of colour {DEFAULT_COLOR} covers the drawing on a dark background; give the layer a colour")
        self._target(block).append(entities.solid(self._layer(role), corners))

    def face(self, role, corners, block=None):
        """A 3D face of three or four corners."""
        if not 3 <= len(corners) <= 4:
            raise DxfError(f"a 3D face has three or four corners, not {len(corners)}")
        self._target(block).append(entities.face(self._layer(role), corners))

    def mesh(self, role, mesh, scale=1.0, block=None):
        """Every face of a mesh {"vertices", "faces"}, each vertex multiplied by `scale`."""
        points = [tuple(c * scale for c in v) for v in mesh["vertices"]]
        for f in mesh["faces"]:
            self.face(role, [points[i] for i in f], block)

    def text(self, role, at, height, content, rotation=0.0, block=None, anchor="start"):
        self._target(block).append(entities.text(self._layer(role), at, height, content, rotation, anchor=anchor))

    def insert(self, role, block, at, scale=1.0, rotation=0.0):
        if block not in self.blocks:
            raise DxfError(f"unknown block: {block}")
        self.model.append(entities.insert(self._layer(role), block, at, scale, rotation))

    def _tables(self):
        used = sorted({layer.linetype for layer in self._layers.values()} | {"CONTINUOUS"})
        linetypes = [tables.linetype_row(n, self.linetypes[n]["description"], self.linetypes[n]["pattern"]) for n in used]
        layers = [tables.layer_row(DEFAULT_LAYER, DEFAULT_COLOR, "CONTINUOUS")]
        layers += [tables.layer_row(l.name, l.color, l.linetype) for l in self._layers.values() if l.name != DEFAULT_LAYER]
        return tables.tables_section(linetypes, layers, tables.style_row(self.font))

    def _blocks(self):
        pairs = [(0, "SECTION"), (2, "BLOCKS")]
        for name, items in self.blocks.items():
            pairs += [(0, "BLOCK"), (8, DEFAULT_LAYER), (2, name), (70, 0), (10, 0.0), (20, 0.0), (30, 0.0), (3, name)]
            pairs += [pair for item in items for pair in item]
            pairs += [(0, "ENDBLK"), (8, DEFAULT_LAYER)]
        return pairs + [(0, "ENDSEC")]

    def to_text(self):
        """The file content, deterministic: entities keep the order they were added in."""
        body = [(0, "SECTION"), (2, "ENTITIES"), *[pair for item in self.model for pair in item], (0, "ENDSEC")]
        header = [(0, "SECTION"), (2, "HEADER"), (9, "$ACADVER"), (1, "AC1009"), (9, "$DWGCODEPAGE"), (3, CODE_PAGE_NAME), (9, "$INSUNITS"), (70, 4), (0, "ENDSEC")]
        pairs = header + self._tables() + self._blocks() + body + [(0, "EOF")]
        return "".join(f"{code}\n{_format(value)}\n" for code, value in pairs)

    def to_bytes(self):
        """The file as written to disk, in the code page the header declares."""
        return self.to_text().encode(CODE_PAGE)
