"""Extension point of the harness.

A module is a self-contained plugin: manifest, parameters, domain logic, presenter and template.
The pipeline drives every module through the same steps (Template Method); a module only
implements them. Domain code must not read or write files.
"""
from abc import ABC, abstractmethod


class Module(ABC):
    """Contract that every calculation module implements."""

    @abstractmethod
    def parse(self, raw):
        """Turn raw JSON inputs into a validated, immutable parameter object."""

    def acquire(self, parameters, services):
        """Complete the parameters with external data. The only step allowed to reach outside."""
        return parameters

    @abstractmethod
    def compute(self, parameters, requirements):
        """Pure calculation. ``requirements`` maps required output names to their values."""

    @abstractmethod
    def outputs(self, parameters, results):
        """List of contract Output objects published to other modules and disciplines."""

    @abstractmethod
    def markers(self, parameters, results):
        """Mapping marker name -> text for the report template."""

    @abstractmethod
    def serialize(self, parameters, results):
        """JSON-serialisable calculation record."""

    def figures(self, parameters, results, directory):
        """Optionally write figures into ``directory`` and return their paths."""
        return []

    def proposals(self, parameters, results):
        """Optional changes to earlier design parameters (core.feedback.Proposal)."""
        return []

    def blockers(self, parameters, results):
        """Optional open matters that prevent issuing the documents."""
        return []

    def warnings(self, parameters, results):
        """Optional engineering warnings that must reach the user."""
        return []
