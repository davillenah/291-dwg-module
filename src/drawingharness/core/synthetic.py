"""Reports of a project with invented data say so, so that no figure passes as a validated result."""

NOTICE = {"es": "Datos de entrada inventados a modo de ejemplo: ningún resultado de este documento es aplicable.",
          "en": "Invented input data, for example only: no result of this document is applicable."}


def mark(project, report, language):
    """The report and the open matters that the invented data adds."""
    if not project.synthetic_data:
        return report, []
    return f"> **{NOTICE[language]}**\n\n{report}", [NOTICE[language]]
