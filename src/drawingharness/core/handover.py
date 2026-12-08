"""One envelope with the design data another harness asks for. The request is a profile file, not code."""
from drawingharness.contracts.envelope import Envelope, load_envelope
from drawingharness.core.errors import ContractError
from drawingharness.core.parameters import ParameterReader
from drawingharness.core.storage import read_json, write_json

HANDOVER_MODULE = "design-handover"
HANDOVER_VERSION = "1.0.0"
FOLDER = "handoff"


def select(exchange, names):
    """The requested outputs of a complete exchange file, each validated against the contract."""
    if exchange.get("synthetic_data"):
        raise ContractError("the data of this project is invented: it is not handed to another harness")
    published = {o.name: o for item in exchange["modules"] for o in load_envelope(item).outputs}
    missing = [name for name in names if name not in published]
    if missing:
        raise ContractError(f"nobody publishes: {', '.join(missing)}")
    return [published[name] for name in names]


def write_handover(project, profile_path):
    """Writes ``.drawingharness/build/handoff/<profile>.json`` from the last run of the project."""
    reader = ParameterReader(read_json(profile_path), "profile")
    exchange = read_json(project.build_path / "exchange.json")
    outputs = select(exchange, reader.raw("outputs"))
    envelope = Envelope.create(project.discipline, project.id, HANDOVER_MODULE, HANDOVER_VERSION, outputs)
    return write_json(project.build_path / FOLDER / f"{reader.text('consumer')}.json", envelope.to_dict())
