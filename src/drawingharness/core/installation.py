"""What kind of installation a project is, and which modules can work with it.

A module declares in its manifest the installations its method covers and the ones its report wording assumes.
Outside the method the module is not run: no other method is borrowed. Outside the wording the report is produced
but stays an open matter.
"""
from dataclasses import dataclass

from drawingharness.core.errors import ProjectError
from drawingharness.core.parameters import ParameterReader

DIMENSIONS = {
}
METHOD, WORDING = "method", "wording"

NAMES = {"es": dict(country='país'),
         "en": dict(country='country')}
MESSAGES = {
    "es": dict(method="No hay método para {cases}: el documento no se calculó.",
               needs="No se calculó porque necesita resultados de: {modules}.",
               generic="No hay redacción propia para «{value}»: se usa la genérica, que debe revisarse.",
               outdated="Queda un documento publicado antes, ahora desactualizado: {paths}.",
               wording="La redacción del documento supone otra instalación ({cases}): debe revisarse."),
    "en": dict(method="There is no method for {cases}: the document was not calculated.",
               needs="Not calculated because it needs results of: {modules}.",
               generic="There is no wording for «{value}»: the generic one is used and must be reviewed.",
               outdated="A document published earlier remains and is now outdated: {paths}.",
               wording="The wording of the document assumes another installation ({cases}): it must be reviewed.")}


@dataclass(frozen=True)
class Installation:
    values: dict  # dimension name -> declared value
    country: str

    def __getattr__(self, name):
        try:
            return self.__dict__["values"][name]
        except KeyError:
            raise AttributeError(name) from None

    def unmet(self, constraints):
        """Dimensions whose value is not among those a module accepts."""
        return [(name, getattr(self, name)) for name, accepted in constraints.items()
                if getattr(self, name) not in accepted]

    def describe(self):
        return ", ".join(f"{name} {getattr(self, name)}" for name in (*DIMENSIONS, "country"))


def parse(raw, system_type=None):
    """The installation of a project, or None when the project does not declare one."""
    if raw is None:
        return None
    reader = ParameterReader(raw, "project.installation")
    values = {}
    for name, allowed in DIMENSIONS.items():
        value = reader.integer(name, min(allowed)) if isinstance(allowed[0], int) else reader.text(name)
        if value not in allowed:
            raise ProjectError(f"project.installation.{name}: use one of {', '.join(map(str, allowed))}")
        values[name] = value
    return Installation(values, reader.text("country"))


def check_constraints(constraints):
    """Names and values a manifest uses must exist. Returns the first problem found, or None."""
    for kind, dimensions in constraints.items():
        if kind not in (METHOD, WORDING):
            return f"unknown installation constraint {kind!r}"
        for name, accepted in dimensions.items():
            if name != "country" and name not in DIMENSIONS:
                return f"unknown installation dimension {name!r}"
            unknown = [v for v in accepted if name != "country" and v not in DIMENSIONS[name]]
            if unknown:
                return f"unknown {name}: {unknown}"
    return None


def _cases(unmet, language):
    return "; ".join(f"{NAMES[language][name]} «{value}»" for name, value in unmet)


def skip_reason(manifest, installation, missing, language):
    """Why a module cannot run: no method for the installation, or a result nobody could calculate."""
    if installation:
        unmet = installation.unmet(manifest.installation.get(METHOD, {}))
        if unmet:
            return MESSAGES[language]["method"].format(cases=_cases(unmet, language))
    lacking = [name for name in manifest.requires if name in missing]
    sources = [f"{module} ({', '.join(n for n in lacking if missing[n] == module)})"
               for module in sorted({missing[name] for name in lacking})]
    return MESSAGES[language]["needs"].format(modules=", ".join(sources)) if sources else None


def wording_matter(manifest, installation, language):
    unmet = installation.unmet(manifest.installation.get(WORDING, {})) if installation else []
    return MESSAGES[language]["wording"].format(cases=_cases(unmet, language)) if unmet else None

