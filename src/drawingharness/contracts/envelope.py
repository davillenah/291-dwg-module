"""Versioned exchange envelope.

This is the only thing two harnesses must agree on. See docs/communication-contract.md.
"""
import hashlib
import json
import re
from dataclasses import asdict, dataclass

from drawingharness.core.errors import ContractError

CONTRACT_VERSION = "1.0"
STATUSES = ("preliminary", "verified")
ORIGINS = ("input", "calculated", "declared")
NAME = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")


@dataclass(frozen=True)
class Output:
    """One published datum: always named, with unit, maturity and origin."""

    name: str
    value: object
    unit: str
    origin: str = "calculated"
    status: str = "preliminary"

    def __post_init__(self):
        if not isinstance(self.name, str) or not NAME.match(self.name):
            raise ContractError(f"invalid output name {self.name!r}: use dotted lower_snake_case")
        if self.value is None:
            raise ContractError(f"{self.name}: value is missing")
        if not isinstance(self.unit, str) or not self.unit:
            raise ContractError(f"{self.name}: unit is required (use '-' when dimensionless)")
        if self.origin not in ORIGINS:
            raise ContractError(f"{self.name}: origin must be one of {ORIGINS}")
        if self.status not in STATUSES:
            raise ContractError(f"{self.name}: status must be one of {STATUSES}")


@dataclass(frozen=True)
class Request:
    """Something this module needs from another discipline."""

    name: str
    from_discipline: str
    reason: str


def revision_of(outputs):
    """Content hash: equal outputs give the equal revision."""
    canonical = json.dumps([asdict(o) for o in outputs], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Envelope:
    discipline: str
    project: str
    module: str
    module_version: str
    outputs: tuple
    requests: tuple = ()
    contract_version: str = CONTRACT_VERSION

    @classmethod
    def create(cls, discipline, project, module, module_version, outputs, requests=()):
        ordered = tuple(sorted(outputs, key=lambda o: o.name))
        if len({o.name for o in ordered}) != len(ordered):
            raise ContractError(f"{module}: duplicated output names")
        return cls(discipline, project, module, module_version, ordered, tuple(requests))

    @property
    def revision(self):
        return revision_of(self.outputs)

    def values(self):
        return {o.name: o.value for o in self.outputs}

    def to_dict(self):
        return {"contract_version": self.contract_version, "discipline": self.discipline, "project": self.project,
                "module": {"id": self.module, "version": self.module_version}, "revision": self.revision,
                "outputs": [asdict(o) for o in self.outputs], "requests": [asdict(r) for r in self.requests]}


def load_envelope(data):
    """Parse and validate an envelope. Anything that does not comply is rejected."""
    try:
        if data["contract_version"].split(".")[0] != CONTRACT_VERSION.split(".")[0]:
            raise ContractError(f"unsupported contract version {data['contract_version']}")
        envelope = Envelope.create(data["discipline"], data["project"], data["module"]["id"], data["module"]["version"],
                                   [Output(**o) for o in data["outputs"]],
                                   [Request(**r) for r in data.get("requests", [])])
        if envelope.revision != data["revision"]:
            raise ContractError(f"{envelope.module}: revision does not match the outputs (edited by hand?)")
    except (KeyError, TypeError, AttributeError) as error:
        raise ContractError(f"malformed envelope: {error!r}") from error
    return envelope


def changed_outputs(previous, current):
    """Names whose value, unit or status differ, so that consumers know what to recompute."""
    if previous is None:
        return ()
    before = {o.name: o for o in previous.outputs}
    after = {o.name: o for o in current.outputs}
    return tuple(sorted(n for n in before.keys() | after.keys() if before.get(n) != after.get(n)))
