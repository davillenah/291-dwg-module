"""Exception hierarchy. Every failure the harness can explain derives from HarnessError."""


class HarnessError(Exception):
    """Base class of all expected failures."""


class ParameterError(HarnessError):
    """A design parameter is missing, has the wrong type or is out of range."""


class TemplateError(HarnessError):
    """The report template cannot be rendered."""


class ManifestError(HarnessError):
    """A module manifest is invalid."""


class DependencyError(HarnessError):
    """Module requirements cannot be satisfied."""


class ContractError(HarnessError):
    """An exchange envelope does not respect the communication contract."""


class KnowledgeError(HarnessError):
    """A knowledge base entry is invalid or duplicated."""


class CouncilError(HarnessError):
    """The solution council is asked for something its record does not allow."""


class DataSourceError(HarnessError):
    """External data cannot be obtained or is not what was expected."""


class FeedbackError(HarnessError):
    """Design feedback cannot be applied or does not converge."""


class SelectionError(HarnessError):
    """No design alternative satisfies the requirements."""


class ProjectError(HarnessError):
    """A project directory cannot be used or created."""


class QuestionnaireError(HarnessError):
    """A question of the council or an answer of the user is invalid."""
