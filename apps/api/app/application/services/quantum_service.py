import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.domain.models import CircuitExecution, Project, QuantumCircuit
from app.domain.models.enums import RunStatus
from app.schemas.quantum import CircuitCreateRequest
from quantum_engine.circuit_builder import (
    CircuitDefinitionError,
    build_circuit_from_definition,
    build_definition_from_template,
)
from quantum_engine.simulator import QuantumExecutionLimitError, simulate_circuit


def create_circuit(db: Session, project: Project, payload: CircuitCreateRequest) -> QuantumCircuit:
    try:
        definition = (
            build_definition_from_template(payload.template, payload.template_params)
            if payload.template
            else payload.definition
        )
        qc = build_circuit_from_definition(definition)
    except CircuitDefinitionError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    circuit = QuantumCircuit(
        project_id=project.id,
        name=payload.name,
        template=payload.template,
        definition_json=definition,
        num_qubits=qc.num_qubits,
        depth=qc.depth(),
        gate_count=sum(qc.count_ops().values()),
    )
    db.add(circuit)
    db.commit()
    db.refresh(circuit)
    return circuit


def get_circuit_or_404(db: Session, organization_id: uuid.UUID, circuit_id: uuid.UUID) -> QuantumCircuit:
    circuit = db.get(QuantumCircuit, circuit_id)
    if circuit is None or circuit.project.organization_id != organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Circuito não encontrado")
    return circuit


def execute_circuit(db: Session, circuit: QuantumCircuit, shots: int) -> CircuitExecution:
    settings = get_settings()
    execution = CircuitExecution(
        circuit_id=circuit.id,
        backend_name="aer_simulator",
        shots=shots,
        status=RunStatus.RUNNING,
        started_at=datetime.now(timezone.utc),
    )
    db.add(execution)
    db.flush()

    try:
        qc = build_circuit_from_definition(circuit.definition_json)
        result = simulate_circuit(
            qc,
            shots=shots,
            max_qubits=settings.quantum_max_qubits,
            max_shots=settings.quantum_max_shots,
        )
    except (CircuitDefinitionError, QuantumExecutionLimitError) as exc:
        execution.status = RunStatus.FAILED
        execution.error_message = str(exc)
        execution.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(execution)
        return execution

    execution.status = RunStatus.COMPLETED
    execution.counts_json = result.counts
    execution.execution_time_ms = result.execution_time_ms
    execution.completed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(execution)
    return execution
