import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user, get_db
from app.application.services.project_service import get_project_or_404
from app.application.services.quantum_service import (
    create_circuit,
    execute_circuit,
    get_circuit_or_404,
)
from app.core.config import get_settings
from app.domain.models import User
from app.schemas.quantum import (
    BackendInfo,
    CircuitCreateRequest,
    CircuitExecutionResponse,
    CircuitResponse,
    ExecuteCircuitRequest,
)

router = APIRouter(prefix="/quantum", tags=["quantum"])


@router.get("/backends", response_model=list[BackendInfo])
def backends() -> list[BackendInfo]:
    settings = get_settings()
    return [
        BackendInfo(
            name="aer_simulator",
            kind="simulator",
            description=(
                f"Simulador local Qiskit Aer (até {settings.quantum_max_qubits} qubits, "
                f"até {settings.quantum_max_shots} shots)."
            ),
            available=True,
        ),
        BackendInfo(
            name="ibm_quantum_remote",
            kind="hardware",
            description="Hardware quântico real via IBM Quantum — requer credenciais e autorização.",
            available=False,
        ),
    ]


@router.post("/circuits", response_model=CircuitResponse, status_code=201)
def create(
    payload: CircuitCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CircuitResponse:
    project = get_project_or_404(db, current_user.organization_id, payload.project_id)
    return create_circuit(db, project, payload)


@router.post("/circuits/{circuit_id}/execute", response_model=CircuitExecutionResponse)
def execute(
    circuit_id: uuid.UUID,
    payload: ExecuteCircuitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CircuitExecutionResponse:
    circuit = get_circuit_or_404(db, current_user.organization_id, circuit_id)
    return execute_circuit(db, circuit, payload.shots)


@router.get("/circuits/{circuit_id}", response_model=CircuitResponse)
def get_one(
    circuit_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CircuitResponse:
    return get_circuit_or_404(db, current_user.organization_id, circuit_id)
