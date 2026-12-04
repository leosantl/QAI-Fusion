import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.models.enums import RunStatus


class CircuitCreateRequest(BaseModel):
    project_id: uuid.UUID
    name: str = Field(min_length=1, max_length=200)
    template: str | None = None
    template_params: dict[str, Any] = Field(default_factory=dict)
    definition: dict[str, Any] | None = None

    @model_validator(mode="after")
    def _one_source_of_truth(self) -> "CircuitCreateRequest":
        if not self.template and not self.definition:
            raise ValueError("Informe 'template' ou 'definition'.")
        if self.template and self.definition:
            raise ValueError("Informe apenas um: 'template' ou 'definition'.")
        return self


class CircuitResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    template: str | None
    definition_json: dict[str, Any]
    num_qubits: int
    depth: int
    gate_count: int
    created_at: datetime


class ExecuteCircuitRequest(BaseModel):
    shots: int = Field(default=1024, gt=0)


class CircuitExecutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    circuit_id: uuid.UUID
    backend_name: str
    shots: int
    status: RunStatus
    counts_json: dict[str, int] | None
    execution_time_ms: int | None
    error_message: str | None
    created_at: datetime


class BackendInfo(BaseModel):
    name: str
    kind: str
    description: str
    available: bool
