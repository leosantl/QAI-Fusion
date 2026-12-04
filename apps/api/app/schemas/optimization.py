import uuid

from pydantic import BaseModel, Field

from app.schemas.ai import ExperimentRunResponse


class MaxCutRequest(BaseModel):
    project_id: uuid.UUID
    num_nodes: int = Field(ge=2, le=20)
    edges: list[tuple[int, int]]
    reps: int = Field(default=2, ge=1, le=5)
    shots: int = Field(default=1024, gt=0, le=20000)
    max_iterations: int = Field(default=50, ge=1, le=500)
    random_seed: int = 42
    experiment_name: str | None = None


class MaxCutResponse(BaseModel):
    experiment_id: uuid.UUID
    classical_run: ExperimentRunResponse
    qaoa_run: ExperimentRunResponse
    approximation_ratio: float | None
