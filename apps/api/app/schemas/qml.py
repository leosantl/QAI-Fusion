import uuid
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.ai import ExperimentRunResponse


class CompareKernelsRequest(BaseModel):
    project_id: uuid.UUID
    dataset_id: uuid.UUID
    target_column: str
    feature_columns: list[str] | None = None
    max_samples: int = Field(default=30, ge=4, le=100)
    test_size: float = Field(default=0.3, gt=0.0, lt=1.0)
    random_seed: int = 42
    feature_map_reps: int = Field(default=2, ge=1, le=5)
    experiment_name: str | None = None


class CompareKernelsResponse(BaseModel):
    experiment_id: uuid.UUID
    runs: list[ExperimentRunResponse]
    extra_by_run: dict[str, dict[str, Any]]
