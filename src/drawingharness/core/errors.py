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


class SymbolError(HarnessError):
    """A symbol is unknown, ambiguous or its library is malformed."""


class StyleError(HarnessError):
    """A drawing style (layer, text style, discipline) is unknown or its catalogue is malformed."""


class SheetError(HarnessError):
    """A drawing sheet cannot be built: unknown format or invalid field."""


class DxfError(HarnessError):
    """A DXF document cannot be written: unknown layer, block or linetype."""


class DiagramError(HarnessError):
    """A diagram cannot be laid out: missing symbol mapping or content that does not fit the sheet."""
