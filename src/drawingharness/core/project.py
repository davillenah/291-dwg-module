"""A project holds the data of one job; the engine and the modules hold none."""
from dataclasses import dataclass
from pathlib import Path

from drawingharness.core import installation
from drawingharness.core.errors import ProjectError
from drawingharness.core.hidden import INTERNAL
from drawingharness.core.parameters import ParameterReader
from drawingharness.core.storage import read_json

PROJECT_FILE = "project.json"
DEFAULT_SYSTEM = "commercial"
SYSTEM_TYPES = ("residential", DEFAULT_SYSTEM, "industrial")  # occupancy of the installation


def _flag(reader, key):
    value = reader.raw(key, False)
    if not isinstance(value, bool):
        raise ProjectError(f"project.{key}: use true or false")
    return value


@dataclass(frozen=True)
class Project:
    id: str
    discipline: str
    modules: tuple
    imports: tuple
    plugin_directories: tuple
    publish: dict
    directory: Path
    system_type: str = DEFAULT_SYSTEM
    installation: object = None  # core.installation.Installation, when the project declares it
    synthetic_data: bool = False  # invented inputs: every report says so and stays open
    template_prefix: str = ""  # optional set of templates, e.g. "AR-": modules without that set use their default

    @classmethod
    def load(cls, directory):
        directory = Path(directory).resolve()
        reader = ParameterReader(read_json(directory / PROJECT_FILE), "project")
        system = reader.text("system_type", DEFAULT_SYSTEM)
        if system not in SYSTEM_TYPES:
            raise ProjectError(f"project.system_type: use one of {', '.join(SYSTEM_TYPES)}")
        return cls(reader.text("id"), reader.text("discipline"), tuple(reader.raw("modules")),
                   tuple(directory / p for p in reader.raw("imports", [])),
                   tuple(directory / p for p in reader.raw("plugin_directories", [])),
                   reader.raw("publish", {}), directory, system,
                   installation.parse(reader.raw("installation", None), system), _flag(reader, "synthetic_data"),
                   reader.text("template_prefix", ""))

    def inputs_path(self, module_id):
        return self.directory / "inputs" / f"{module_id}.json"

    def assets_path(self, module_id):
        """Static files (photos, drawings) that the module report references."""
        return self.directory / "assets" / module_id

    def translation_path(self, module_id, language):
        """Translated wording of the inputs of one module."""
        return self.directory / "inputs" / "i18n" / language / f"{module_id}.json"

    def translated_assets_path(self, module_id, language):
        return self.directory / "assets" / "i18n" / language / module_id

    @property
    def build_path(self):
        return self.directory / INTERNAL / "build"

    @property
    def cache_path(self):
        return self.directory / INTERNAL / "cache"
