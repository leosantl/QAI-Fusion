import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.domain.models.enums import RunStatus


class TrainRequest(BaseModel):
    project_id: uuid.UUID
    dataset_id: uuid.UUID
    algorithm_name: str
    target_column: str | None = None
    hyperparameters: dict[str, Any] = Field(default_factory=dict)
    test_size: float = Field(default=0.2, gt=0.0, lt=1.0)
    random_seed: int = 42
    experiment_name: str | None = None


class ExperimentRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    experiment_id: uuid.UUID
    run_number: int
    status: RunStatus
    backend_type: str
    backend_name: str
    algorithm_name: str
    random_seed: int
    execution_time_ms: int | None
    error_message: str | None
    result_summary_json: dict[str, Any] | None
    created_at: datetime


class AlgorithmInfo(BaseModel):
    name: str
    display_name: str
    category: str
    task_type: str
    default_hyperparameters: dict[str, Any]


class PredictRequest(BaseModel):
    experiment_run_id: uuid.UUID
    records: list[dict[str, Any]]


class PredictResponse(BaseModel):
    predictions: list[Any]
