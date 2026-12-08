"""A blank project: the structure of the inputs with every design value to be filled in."""
from pathlib import Path

from drawingharness.core.errors import ProjectError
from drawingharness.core.installation import DIMENSIONS
from drawingharness.core.project import DEFAULT_SYSTEM, PROJECT_FILE
from drawingharness.core.storage import read_json, write_json, write_text

# sections kept when another project is the model: wording, not design values
WORDING = ("output_text", "clause_options")
PENDING_FILE = "pending-data.md"


def blank(value):
    """The same structure without values. A list keeps one blank record, or nothing if it holds plain values."""
    if isinstance(value, dict):
        return {key: item if key in WORDING else blank(item) for key, item in value.items()}
    if isinstance(value, list):
        return [blank(value[0])] if value and isinstance(value[0], dict) else []
    return None


def from_schema(schema, wording=False):
    """Skeleton described by a structural schema: wording starts empty, design values start undefined."""
    kind = schema.get("type")
    if kind == "object":
        return {key: from_schema(item, wording or key in WORDING) for key, item in schema.get("properties", {}).items()}
    if kind == "array":
        return [from_schema(schema["items"], wording)] if "items" in schema else []
    return "" if wording and kind == "string" else None


def pending(value, path):
    """Paths of the values still to be filled in."""
    if isinstance(value, dict):
        return [p for key, item in value.items() for p in pending(item, f"{path}.{key}")]
    if isinstance(value, list):
        return [p for index, item in enumerate(value) for p in pending(item, f"{path}[{index}]")] or [path]
    return [path] if value in (None, "") else []


def _installation_lines():
    """What to declare in the project file so that no method of another installation is applied."""
    choices = [f"- [ ] `project.installation.{name}`: {', '.join(map(str, allowed))}"
               for name, allowed in DIMENSIONS.items()]
    return [f"Describe the installation in `{PROJECT_FILE}`, section `installation`.", "", *choices,
            "- [ ] `project.installation.country`", ""]


def create(directory, project_id, modules, inputs, discipline="drawing", translations=None,
           system_type=DEFAULT_SYSTEM):
    """Write the project. ``inputs`` maps module ids to their blank inputs."""
    directory = Path(directory)
    if directory.exists() and any(directory.iterdir()):
        raise ProjectError(f"{directory}: the directory is not empty")
    write_json(directory / PROJECT_FILE, dict(id=project_id, discipline=discipline, system_type=system_type,
                                              modules=list(modules), publish={}))
    missing = []
    for module_id in modules:
        write_json(directory / "inputs" / f"{module_id}.json", inputs[module_id])
        missing += pending(inputs[module_id], module_id)
    for (language, module_id), overlay in (translations or {}).items():
        write_json(directory / "inputs" / "i18n" / language / f"{module_id}.json", overlay)
    lines = ["# Data to fill in", "", "Review also the wording kept in `output_text`.", ""]
    lines += _installation_lines()
    write_text(directory / PENDING_FILE, "\n".join(lines + [f"- [ ] `{p}`" for p in missing]) + "\n")
    return len(missing)


def from_project(directory, source):
    """Blank copy of an existing project: modules and wording are kept; assets, cache and publishing are not."""
    source = Path(source)
    model = read_json(source / PROJECT_FILE)
    modules = model["modules"]
    inputs = {m: blank(read_json(source / "inputs" / f"{m}.json")) for m in modules}
    translations = {}
    for path in source.glob("inputs/i18n/*/*.json"):
        text = read_json(path).get("output_text")
        if path.stem in modules and text is not None:
            translations[(path.parent.name, path.stem)] = dict(output_text=text)
    return create(directory, Path(directory).name, modules, inputs, model["discipline"], translations,
                  model.get("system_type", DEFAULT_SYSTEM))


def from_schemas(directory, schemas, modules, system_type=DEFAULT_SYSTEM):
    """Blank project built only from the input schemas shipped with the harness."""
    inputs = {m: from_schema(read_json(Path(schemas) / f"{m}.schema.json")) for m in modules}
    return create(directory, Path(directory).name, modules, inputs, system_type=system_type)
