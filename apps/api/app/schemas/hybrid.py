import uuid
from typing import Any

from pydantic import BaseModel, Field

from app.domain.models.enums import OrchestratorMode
from app.schemas.ai import ExperimentRunResponse


class HybridRunRequest(BaseModel):
    project_id: uuid.UUID
    dataset_id: uuid.UUID
    mode: OrchestratorMode

    # Used by CLASSICAL, HYBRID and BENCHMARK.
    algorithm_name: str | None = None
    hyperparameters: dict[str, Any] = Field(default_factory=dict)

    # Used by QUANTUM, HYBRID and BENCHMARK.
    target_column: str | None = None
    feature_columns: list[str] | None = None
    max_samples: int = Field(default=30, ge=4, le=100)
    feature_map_reps: int = Field(default=2, ge=1, le=5)

    test_size: float = Field(default=0.2, gt=0.0, lt=1.0)
    random_seed: int = 42
    experiment_name: str | None = None


class HybridRunResponse(BaseModel):
    experiment_id: uuid.UUID
    mode: OrchestratorMode
    runs: list[ExperimentRunResponse]
    comparison_summary: dict[str, Any] | None
