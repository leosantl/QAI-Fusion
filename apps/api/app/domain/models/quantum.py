import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.models.enums import RunStatus
from app.domain.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.infrastructure.database import Base


class QuantumCircuit(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "quantum_circuits"

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    template: Mapped[str | None] = mapped_column(String(50), nullable=True)
    definition_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    num_qubits: Mapped[int] = mapped_column(Integer, nullable=False)
    depth: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    gate_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    project = relationship("Project", back_populates="quantum_circuits")
    executions: Mapped[list["CircuitExecution"]] = relationship(
        back_populates="circuit", cascade="all, delete-orphan"
    )


class CircuitExecution(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "circuit_executions"

    circuit_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("quantum_circuits.id", ondelete="CASCADE"), nullable=False
    )
    backend_name: Mapped[str] = mapped_column(String(100), nullable=False)
    shots: Mapped[int] = mapped_column(Integer, nullable=False, default=1024)
    status: Mapped[RunStatus] = mapped_column(
        Enum(RunStatus, name="run_status_circuit"), nullable=False, default=RunStatus.PENDING
    )
    counts_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    execution_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    circuit: Mapped[QuantumCircuit] = relationship(back_populates="executions")
