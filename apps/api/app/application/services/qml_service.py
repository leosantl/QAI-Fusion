import io
import time
from datetime import datetime, timezone

import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.models import Experiment, ExperimentRun, Project
from app.domain.models.enums import BackendType, RunStatus
from app.infrastructure.storage import ObjectStorage
from app.schemas.qml import CompareKernelsRequest
from qml_engine.comparison import ComparisonError, compare_classical_and_quantum_kernels

from app.application.services.dataset_service import get_dataset_or_404


def _get_or_create_experiment(db: Session, project: Project, name: str | None) -> Experiment:
    experiment_name = name or "Quantum Kernel Comparison"
    stmt = select(Experiment).where(
        Experiment.project_id == project.id, Experiment.name == experiment_name
    )
    experiment = db.execute(stmt).scalar_one_or_none()
    if experiment is None:
        experiment = Experiment(
            project_id=project.id,
            name=experiment_name,
            code="QAI-EXP-002",
            scientific_question="Um kernel quântico supera kernels clássicos neste dataset?",
            objective="Comparar acurácia e custo computacional entre kernels clássicos e quântico.",
        )
        db.add(experiment)
        db.flush()
    return experiment


def run_kernel_comparison(
    db: Session, storage: ObjectStorage, project: Project, payload: CompareKernelsRequest
) -> tuple[Experiment, list[ExperimentRun], dict[str, dict]]:
    dataset = get_dataset_or_404(db, project.organization_id, payload.dataset_id)
    if not dataset.versions:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Dataset não possui versões")
    latest = max(dataset.versions, key=lambda v: v.version_number)
    raw_bytes = storage.read_bytes(f"datasets/{dataset.id}/v{latest.version_number}.csv")
    df = pd.read_csv(io.BytesIO(raw_bytes))

    experiment = _get_or_create_experiment(db, project, payload.experiment_name)
    base_run_number = len(experiment.runs)

    try:
        results = compare_classical_and_quantum_kernels(
            df,
            target_column=payload.target_column,
            feature_columns=payload.feature_columns,
            max_samples=payload.max_samples,
            test_size=payload.test_size,
            random_seed=payload.random_seed,
            feature_map_reps=payload.feature_map_reps,
        )
    except ComparisonError as exc:
        run = ExperimentRun(
            experiment_id=experiment.id,
            run_number=base_run_number + 1,
            status=RunStatus.FAILED,
            backend_type=BackendType.HYBRID,
            backend_name="qml-engine",
            algorithm_name="quantum_kernel_comparison",
            random_seed=payload.random_seed,
            error_message=str(exc),
            started_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc),
        )
        db.add(run)
        db.commit()
        db.refresh(run)
        return experiment, [run], {}

    runs: list[ExperimentRun] = []
    extra_by_run: dict[str, dict] = {}
    for offset, result in enumerate(results, start=1):
        backend_type = (
            BackendType.QUANTUM_SIMULATOR if result.method == "quantum_kernel" else BackendType.CLASSICAL
        )
        run = ExperimentRun(
            experiment_id=experiment.id,
            run_number=base_run_number + offset,
            status=RunStatus.COMPLETED,
            backend_type=backend_type,
            backend_name="aer_simulator" if backend_type == BackendType.QUANTUM_SIMULATOR else "scikit-learn",
            algorithm_name=result.method,
            random_seed=payload.random_seed,
            config_json={
                "feature_map_reps": payload.feature_map_reps,
                "max_samples": payload.max_samples,
            },
            execution_time_ms=result.build_time_ms + result.fit_predict_time_ms,
            result_summary_json={"metrics": result.metrics, **result.extra},
            started_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc),
        )
        db.add(run)
        db.flush()
        runs.append(run)
        extra_by_run[str(run.id)] = result.extra

    db.commit()
    for run in runs:
        db.refresh(run)
    return experiment, runs, extra_by_run
