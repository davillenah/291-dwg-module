"""Layer catalogue: one record per role (``sld.diagram``, ``plan.electrical-cable``), read from data.

The layer names follow the NCS / AIA convention ``291-<discipline>-<major>-<minor>-<status>``; a name that
starts with ``0-`` is outside the standard. Every value stays ``pending review`` until a person approves it.
"""
from dataclasses import dataclass
from pathlib import Path

from drawingharness.core.errors import StyleError
from drawingharness.core.storage import read_json

DATA = Path(__file__).resolve().parent / "data"


@dataclass(frozen=True)
class Layer:
    """The drawing layer of a role."""
    role: str
    name: str
    color: int
    lineweight_mm: float
    linetype: str
    plotted: bool
    description: dict
    ncs_match: str


def _layer(role, row):
    return Layer(role, row["name"], row["color"], row["lineweight"], row["linetype"], row["plot"],
                 dict(row["description"]), row["ncs_match"])


class StyleCatalog:
    """Layers, text style and discipline grouping of the drawing standard."""

    def __init__(self, directory=DATA):
        directory = Path(directory)
        self.layers = {role: _layer(role, row) for role, row in read_json(directory / "layers.json")["layers"].items()}
        self.text_style = read_json(directory / "text_style.json")
        self._disciplines = read_json(directory / "disciplines.json")["disciplines"]

    def layer(self, role):
        """The layer of a role. An unknown role is an error: the catalogue is the only source of layers."""
        if role not in self.layers:
            raise StyleError(f"unknown layer role: {role}")
        return self.layers[role]

    def roles(self, prefix=""):
        """Roles, sorted, optionally those that start with ``prefix``."""
        return sorted(r for r in self.layers if r.startswith(prefix))

    def discipline_ids(self):
        """Ids of the disciplines of the catalogue, in file order."""
        return tuple(d["id"] for d in self._disciplines)

    def discipline_name(self, discipline_id, language):
        """The name of a discipline in a language."""
        found = next((d for d in self._disciplines if d["id"] == discipline_id), None)
        if found is None:
            raise StyleError(f"unknown discipline: {discipline_id}")
        return found["name"][language]

    def discipline_of(self, role):
        """Id of the discipline whose role prefix the role starts with."""
        self.layer(role)
        for discipline in self._disciplines:
            if any(role.startswith(prefix) for prefix in discipline["role_prefixes"]):
                return discipline["id"]
        raise StyleError(f"role {role} belongs to no discipline")

    def shared_names(self):
        """Names shared by several roles on purpose (for example the title block) as ``{name: roles}``."""
        shared = {}
        for layer in self.layers.values():
            shared.setdefault(layer.name, []).append(layer.role)
        return {name: roles for name, roles in shared.items() if len(roles) > 1}


def default_catalog():
    """The catalogue shipped with the harness."""
    return StyleCatalog()
