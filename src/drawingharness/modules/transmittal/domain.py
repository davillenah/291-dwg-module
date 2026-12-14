"""Pure assembly of the transmittal: one row per file of every issued sheet."""


def file_rows(sheet_list, sheets):
    """Rows ``(code, title, file, format)`` for the SVG and DXF files of every sheet of the list, in list order."""
    files = {s["code"]: (s["svg"], s["dxf"]) for s in sheets}
    rows = []
    for sheet in sheet_list:
        for name in files.get(sheet["code"], ()):
            rows.append(dict(code=sheet["code"], title=sheet["title"], file=name, kind=name.rsplit(".", 1)[-1].upper(), revision=sheet["revision"]))
    return rows
