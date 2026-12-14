"""Pure assembly of the list of drawings."""


def sheet_rows(sheets, title_block, first_number):
    """One row per sheet, ordered by drawing code and numbered from ``first_number``."""
    ordered = sorted(sheets, key=lambda s: s["code"])
    return [dict(number=first_number + i, code=s["code"], title=s["title"], format=s["format"], page=s["page"], pages=s["pages"],
                 revision=title_block["revision"], status=title_block["status"], issue_date=title_block["issue_date"])
            for i, s in enumerate(ordered)]
