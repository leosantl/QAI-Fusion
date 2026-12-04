import io
from datetime import datetime, timezone
from typing import Any

import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.application.services.ai_engine_service import run_training
from app.application.services.dataset_service import get_dataset_or_404
from app.application.services.experiment_service import get_or_create_experiment
from app.domain.models import Experiment, ExperimentRun, Project
from app.domain.models.enums import BackendType, OrchestratorMode, RunStatus
from app.infrastructure.storage import ObjectStorage
from app.schemas.ai import TrainRequest
from app.schemas.hybrid import HybridRunRequest
from qml_engine.comparison import (
    ComparisonError,
    KernelRunResult,
    compare_classical_and_quantum_kernels,
    run_quantum_kernel_only,
)

EXPERIMENT_CODE = "QAI-EXP-004"
SCIENTIFIC_QUESTION = (
    "Como algoritmos clássicos e quânticos se comparam, sob as mesmas condições, "
    "neste dataset e problema?"
)
OBJECTIVE = (
    "Executar e registrar, lado a lado e sem presumir vantagem quântica, execuções "
    "clássicas e quânticas de um mesmo experimento, para comparação factual."
)


def _default_experiment_name(mode: OrchestratorMode) -> str:
    return f"Orquestração Híbrida ({mode.value})"


def _load_dataset_df(db: Session, storage: ObjectStorage, project: Project, dataset_id) -> pd.DataFrame:
    dataset = get_dataset_or_404(db, project.organization_id, dataset_id)
    if not dataset.versions:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Dataset não possui versões")
    latest = max(dataset.versions, key=lambda v: v.version_number)
    raw_bytes = storage.read_bytes(f"datasets/{dataset.id}/v{latest.version_number}.csv")
    return pd.read_csv(io.BytesIO(raw_bytes))


def _persist_kernel_result(
    db: Session, experiment: Experiment, run_number: int, result: KernelRunResult, random_seed: int
) -> ExperimentRun:
    backend_type = (
        BackendType.QUANTUM_SIMULATOR if result.method == "quantum_kernel" else BackendType.CLASSICAL
    )
    run = ExperimentRun(
        experiment_id=experiment.id,
        run_number=run_number,
        status=RunStatus.COMPLETED,
        backend_type=backend_type,
        backend_name="aer_simulator" if backend_type == BackendType.QUANTUM_SIMULATOR else "scikit-learn",
        algorithm_name=result.method,
        random_seed=random_seed,
        config_json={k: v for k, v in result.extra.items() if k in ("feature_map_reps", "kernel")},
        execution_time_ms=result.build_time_ms + result.fit_predict_time_ms,
        result_summary_json={"metrics": result.metrics, **result.extra},
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
    )
    db.add(run)
    db.flush()
    return run


def _persist_failed_quantum_run(
    db: Session, experiment: Experiment, run_number: int, random_seed: int, error: str
) -> ExperimentRun:
    run = ExperimentRun(
        experiment_id=experiment.id,
        run_number=run_number,
        status=RunStatus.FAILED,
        backend_type=BackendType.QUANTUM_SIMULATOR,
        backend_name="aer_simulator",
        algorithm_name="quantum_kernel",
        random_seed=random_seed,
        error_message=error,
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
    )
    db.add(run)
    db.flush()
    return run


def _run_quantum_kernel(
    db: Session, storage: ObjectStorage, experiment: Experiment, project: Project, payload: HybridRunRequest
) -> ExperimentRun:
    df = _load_dataset_df(db, storage, project, payload.dataset_id)
    base_run_number = len(experiment.runs)
    try:
        result = run_quantum_kernel_only(
            df,
            target_column=payload.target_column,
            feature_columns=payload.feature_columns,
            max_samples=payload.max_samples,
            test_size=payload.test_size,
            random_seed=payload.random_seed,
            feature_map_reps=payload.feature_map_reps,
        )
    except ComparisonError as exc:
        run = _persist_failed_quantum_run(db, experiment, base_run_number + 1, payload.random_seed, str(exc))
        db.commit()
        db.refresh(run)
        return run

    run = _persist_kernel_result(db, experiment, base_run_number + 1, result, payload.random_seed)
    db.commit()
    db.refresh(run)
    return run


def _run_full_kernel_benchmark(
    db: Session, storage: ObjectStorage, experiment: Experiment, project: Project, payload: HybridRunRequest
) -> list[ExperimentRun]:
    df = _load_dataset_df(db, storage, project, payload.dataset_id)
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
        run = _persist_failed_quantum_run(db, experiment, base_run_number + 1, payload.random_seed, str(exc))
        db.commit()
        db.refresh(run)
        return [run]

    runs = []
    for offset, result in enumerate(results, start=1):
        run = _persist_kernel_result(db, experiment, base_run_number + offset, result, payload.random_seed)
        runs.append(run)
    db.commit()
    for run in runs:
        db.refresh(run)
    return runs


def _extract_accuracy(run: ExperimentRun) -> float | None:
    summary = run.result_summary_json
    if not isinstance(summary, dict):
        return None
    metrics = summary.get("metrics")
    if not isinstance(metrics, dict):
        return None
    accuracy = metrics.get("accuracy")
    return float(accuracy) if isinstance(accuracy, (int, float)) else None


def _build_comparison_summary(runs: list[ExperimentRun]) -> dict[str, Any] | None:
    completed = [r for r in runs if r.status == RunStatus.COMPLETED]
    if len(completed) < 2:
        return None

    comparable: dict[str, dict[str, Any]] = {}
    for run in completed:
        accuracy = _extract_accuracy(run)
        if accuracy is None:
            continue
        comparable[str(run.id)] = {
            "algorithm_name": run.algorithm_name,
            "backend_type": run.backend_type.value,
            "accuracy": accuracy,
            "execution_time_ms": run.execution_time_ms,
        }

    if not comparable:
        return {
            "note": (
                "Execuções concluídas, mas sem métrica de acurácia comparável entre si "
                "nesta rodada (ex.: tarefa de regressão em vez de classificação)."
            )
        }

    best_run_id = max(comparable, key=lambda rid: comparable[rid]["accuracy"])
    return {
        "metric_compared": "accuracy",
        "runs": comparable,
        "highest_accuracy_run_id": best_run_id,
        "note": (
            "Comparação restrita a esta amostra e configuração; não implica vantagem "
            "geral de nenhum backend (clássico ou quântico) para outros datasets, "
            "tamanhos de problema ou hiperparâmetros."
        ),
    }


def run_hybrid_experiment(
    db: Session, storage: ObjectStorage, project: Project, payload: HybridRunRequest
) -> tuple[Experiment, list[ExperimentRun], dict[str, Any] | None]:
    experiment = get_or_create_experiment(
        db,
        project,
        payload.experiment_name or _default_experiment_name(payload.mode),
        code=EXPERIMENT_CODE,
        scientific_question=SCIENTIFIC_QUESTION,
        objective=OBJECTIVE,
    )

    runs: list[ExperimentRun] = []

    needs_classical = payload.mode in (
        OrchestratorMode.CLASSICAL,
        OrchestratorMode.HYBRID,
        OrchestratorMode.BENCHMARK,
    )
    needs_quantum_only = payload.mode in (OrchestratorMode.QUANTUM, OrchestratorMode.HYBRID)
    needs_benchmark = payload.mode == OrchestratorMode.BENCHMARK

    if needs_classical:
        if not payload.algorithm_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="algorithm_name é obrigatório para os modos CLASSICAL, HYBRID e BENCHMARK.",
            )
        train_payload = TrainRequest(
            project_id=project.id,
            dataset_id=payload.dataset_id,
            algorithm_name=payload.algorithm_name,
            target_column=payload.target_column,
            hyperparameters=payload.hyperparameters,
            test_size=payload.test_size,
            random_seed=payload.random_seed,
            experiment_name=experiment.name,
        )
        classical_run = run_training(db, storage, project, train_payload)
        runs.append(classical_run)

    if needs_quantum_only and not needs_benchmark:
        if not payload.target_column:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="target_column é obrigatório para os modos QUANTUM e HYBRID.",
            )
        quantum_run = _run_quantum_kernel(db, storage, experiment, project, payload)
        runs.append(quantum_run)

    if needs_benchmark:
        if not payload.target_column:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="target_column é obrigatório para o modo BENCHMARK.",
            )
        runs.extend(_run_full_kernel_benchmark(db, storage, experiment, project, payload))

    comparison_summary = _build_comparison_summary(runs)
    return experiment, runs, comparison_summary
