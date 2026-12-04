"""Import every ORM model so SQLAlchemy's mapper registry is fully populated
before relationships are configured or Alembic autogenerate inspects metadata."""

from app.domain.models.enums import (  # noqa: F401
    AlgorithmCategory,
    BackendType,
    OrchestratorMode,
    RunStatus,
    UserRole,
)
from app.domain.models.identity import Organization, User  # noqa: F401
from app.domain.models.project import Dataset, DatasetVersion, Project  # noqa: F401
from app.domain.models.experiment import (  # noqa: F401
    Artifact,
    Experiment,
    ExperimentRun,
    Metric,
)
from app.domain.models.quantum import CircuitExecution, QuantumCircuit  # noqa: F401
from app.domain.models.reporting import AuditLog, Report  # noqa: F401

__all__ = [
    "AlgorithmCategory",
    "BackendType",
    "OrchestratorMode",
    "RunStatus",
    "UserRole",
    "Organization",
    "User",
    "Dataset",
    "DatasetVersion",
    "Project",
    "Artifact",
    "Experiment",
    "ExperimentRun",
    "Metric",
    "CircuitExecution",
    "QuantumCircuit",
    "AuditLog",
    "Report",
]
