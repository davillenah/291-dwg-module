"""The tables section of a DXF R12: linetypes, layers and the text style."""


def _table(name, rows):
    return [(0, "TABLE"), (2, name), (70, len(rows)), *[pair for row in rows for pair in row], (0, "ENDTAB")]


def linetype_row(name, description, pattern):
    pairs = [(0, "LTYPE"), (2, name), (70, 0), (3, description), (72, 65), (73, len(pattern)), (40, sum(abs(v) for v in pattern))]
    for value in pattern:
        pairs.append((49, value))
    return pairs


def layer_row(name, color, linetype):
    """One layer. R12 has no lineweight and no plot flag: only colour and linetype travel."""
    return [(0, "LAYER"), (2, name), (70, 0), (62, color), (6, linetype)]


def style_row(font, name="STANDARD"):
    return [(0, "STYLE"), (2, name), (70, 0), (40, 0.0), (41, 1.0), (50, 0.0), (71, 0), (42, 2.5), (3, font), (4, "")]


def tables_section(linetypes, layers, style):
    return [(0, "SECTION"), (2, "TABLES"), *_table("LTYPE", linetypes), *_table("LAYER", layers), *_table("STYLE", [style]), (0, "ENDSEC")]
