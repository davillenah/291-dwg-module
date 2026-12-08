"""Design feedback: a later study may require changing a parameter of an earlier one.

The change is applied where the parameter is defined, recorded, and the whole pipeline runs again
until no module asks for anything else.
"""
from dataclasses import asdict, dataclass

from drawingharness.core.errors import FeedbackError
from drawingharness.core.storage import read_json, write_json

DECISIONS_FILE = "decisions.json"
MAX_ITERATIONS = 5


@dataclass(frozen=True)
class Proposal:
    """Set ``path`` (dotted) of the inputs of ``module`` to ``value``."""

    module: str
    path: str
    value: object
    reason: str


def current_value(inputs, path):
    node = inputs
    try:
        for key in path.split("."):
            node = node[key]
    except (KeyError, TypeError) as error:
        raise FeedbackError(f"unknown parameter: {path}") from error
    return node


def assign(inputs, path, value):
    *parents, leaf = path.split(".")
    node = inputs
    for key in parents:
        node = node[key]
    node[leaf] = value


class DesignLedger:
    """Applies proposals to the project inputs and keeps the history of decisions."""

    def __init__(self, project):
        self.project = project
        self._tried = set()

    def pending(self, proposals):
        """Proposals that would actually change something, checked for conflicts."""
        wanted = {}
        for requester, proposal in proposals:
            inputs = read_json(self.project.inputs_path(proposal.module))
            if current_value(inputs, proposal.path) == proposal.value:
                continue
            key = (proposal.module, proposal.path)
            if key in wanted and wanted[key][1].value != proposal.value:
                raise FeedbackError(f"{wanted[key][0]} and {requester} ask different values for {proposal.path}")
            wanted[key] = (requester, proposal)
        return list(wanted.values())

    def apply(self, changes, date):
        for requester, proposal in changes:
            signature = (proposal.module, proposal.path, repr(proposal.value))
            if signature in self._tried:
                raise FeedbackError(f"design loop does not converge on {proposal.module}:{proposal.path}")
            self._tried.add(signature)
            path = self.project.inputs_path(proposal.module)
            inputs = read_json(path)
            previous = current_value(inputs, proposal.path)
            assign(inputs, proposal.path, proposal.value)
            write_json(path, inputs)
            self._record(dict(asdict(proposal), date=date, requested_by=requester, previous=previous))

    def _record(self, entry):
        path = self.project.directory / DECISIONS_FILE
        history = read_json(path) if path.exists() else []
        write_json(path, history + [entry])
