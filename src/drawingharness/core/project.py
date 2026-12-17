"""A project holds the data of one job; the engine and the modules hold none."""
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from drawingharness.core import installation
from drawingharness.core.errors import ProjectError
from drawingharness.core.hidden import INTERNAL
from drawingharness.core.parameters import ParameterReader
from drawingharness.core.storage import read_json, write_json, write_text

PROJECT_FILE = "project.json"
PENDING_FILE = "pending-data.md"
QUESTIONNAIRE_FOLDER = "questionnaire"
DECISIONS_FILE = "decisions.json"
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

    @classmethod
    def document_file(cls, directory):
        """The project file of the project in ``directory``."""
        return Path(directory) / PROJECT_FILE

    @classmethod
    def read_document(cls, directory):
        """The project file as the plain mapping it holds, without validating it."""
        return read_json(cls.document_file(directory))

    @classmethod
    def inputs_file(cls, directory, module_id):
        """The input file of one module of the project in ``directory``."""
        return Path(directory) / "inputs" / f"{module_id}.json"

    @classmethod
    def translation_files(cls, directory):
        """Every file with translated wording of the project in ``directory``, in the order the file system lists them."""
        return Path(directory).glob("inputs/i18n/*/*.json")

    @classmethod
    def translation_file(cls, directory, language, module_id):
        """The translated wording of one module of the project in ``directory``."""
        return Path(directory) / "inputs" / "i18n" / language / f"{module_id}.json"

    @classmethod
    def pending_file(cls, directory):
        """The list of values still to fill in, written when the project is created."""
        return Path(directory) / PENDING_FILE

    @classmethod
    def questionnaire_directory(cls, directory):
        """The folder with the questions and answers of the project in ``directory``."""
        return Path(directory) / QUESTIONNAIRE_FOLDER

    @classmethod
    def write_document(cls, directory, data):
        """Write the project file of the project in ``directory``."""
        return write_json(cls.document_file(directory), data)

    @classmethod
    def write_inputs(cls, directory, module_id, data):
        """Write the input file of one module: the one place where the inputs of a project are written."""
        return write_json(cls.inputs_file(directory, module_id), data)

    @classmethod
    def write_translation(cls, directory, language, module_id, data):
        """Write the translated wording of one module."""
        return write_json(cls.translation_file(directory, language, module_id), data)

    @classmethod
    def write_pending(cls, directory, text):
        """Write the list of values still to fill in."""
        return write_text(cls.pending_file(directory), text)

    @classmethod
    def record_decision(cls, directory, entry):
        """Append one change of the design loop to the history of decisions of the project."""
        path = Path(directory) / DECISIONS_FILE
        history = read_json(path) if path.exists() else []
        write_json(path, history + [entry])

    @classmethod
    def write_questionnaire(cls, directory, name, data):
        """Write a JSON file of the questionnaire data of the project."""
        return write_json(cls.questionnaire_directory(directory) / name, data)

    @classmethod
    def write_questionnaire_text(cls, directory, name, text):
        """Write a text file of the questionnaire data of the project."""
        return write_text(cls.questionnaire_directory(directory) / name, text)

    def copy_inputs(self, destination):
        """Copy the inputs folder of this project to ``destination``, which must not exist yet."""
        shutil.copytree(self.directory / "inputs", destination)

    def inputs_path(self, module_id):
        return self.inputs_file(self.directory, module_id)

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


def add_import(directory, envelope_file):
    """List an envelope from another discipline under ``imports`` of this project's own project file.

    Whoever delivers the envelope asks the harness to record it; nobody else writes this file. Returns True when it was
    added and False when it was already listed.
    """
    directory = Path(directory).resolve()
    file = Project.document_file(directory)
    if not file.is_file():
        raise ProjectError(f"{file}: no project file")
    data = Project.read_document(directory)
    entry = Path(os.path.relpath(Path(envelope_file).resolve(), directory)).as_posix()
    if entry in data.setdefault("imports", []):
        return False
    data["imports"].append(entry)
    write_json(file, data)
    return True
