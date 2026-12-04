import io
import time
import uuid
from datetime import datetime, timezone

import joblib
import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_engine.training import TrainingError, predict as ai_predict, train_and_evaluate
from app.application.services.dataset_service import get_dataset_or_404
from app.domain.models import Artifact, Experiment, ExperimentRun, Metric, Project
from app.domain.models.enums import BackendType, RunStatus
from app.infrastructure.storage import ObjectStorage
from app.schemas.ai import TrainRequest


def _get_or_create_experiment(db: Session, project: Project, name: str | None, algorithm_name: str) -> Experiment:
    experiment_name = name or f"Treinamento — {algorithm_name}"
    stmt = select(Experiment).where(
        Experiment.project_id == project.id, Experiment.name == experiment_name
    )
    experiment = db.execute(stmt).scalar_one_or_none()
    if experiment is None:
        experiment = Experiment(project_id=project.id, name=experiment_name)
        db.add(experiment)
        db.flush()
    return experiment


def _latest_version_bytes(storage: ObjectStorage, dataset) -> tuple[bytes, uuid.UUID]:
    if not dataset.versions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Dataset não possui versões"
        )
    latest = max(dataset.versions, key=lambda v: v.version_number)
    key = f"datasets/{dataset.id}/v{latest.version_number}.csv"
    return storage.read_bytes(key), latest.id


def run_training(
    db: Session,
    storage: ObjectStorage,
    project: Project,
    payload: TrainRequest,
) -> ExperimentRun:
    dataset = get_dataset_or_404(db, project.organization_id, payload.dataset_id)
    raw_bytes, dataset_version_id = _latest_version_bytes(storage, dataset)
    df = pd.read_csv(io.BytesIO(raw_bytes))

    experiment = _get_or_create_experiment(db, project, payload.experiment_name, payload.algorithm_name)
    run_number = len(experiment.runs) + 1

    run = ExperimentRun(
        experiment_id=experiment.id,
        run_number=run_number,
        status=RunStatus.RUNNING,
        backend_type=BackendType.CLASSICAL,
        backend_name="scikit-learn",
        algorithm_name=payload.algorithm_name,
        dataset_version_id=dataset_version_id,
        random_seed=payload.random_seed,
        config_json=payload.hyperparameters,
        started_at=datetime.now(timezone.utc),
    )
    db.add(run)
    db.flush()

    start = time.perf_counter()
    try:
        result = train_and_evaluate(
            df,
            payload.algorithm_name,
            target_column=payload.target_column,
            hyperparameters=payload.hyperparameters,
            test_size=payload.test_size,
            random_seed=payload.random_seed,
        )
    except (TrainingError, ValueError) as exc:
        run.status = RunStatus.FAILED
        run.error_message = str(exc)
        run.completed_at = datetime.now(timezone.utc)
        run.execution_time_ms = int((time.perf_counter() - start) * 1000)
        db.commit()
        db.refresh(run)
        return run

    elapsed_ms = int((time.perf_counter() - start) * 1000)

    model_bytes = io.BytesIO()
    joblib.dump(result.model, model_bytes)
    storage_key = f"models/{run.id}.joblib"
    storage_path = storage.save_bytes(storage_key, model_bytes.getvalue())

    run.status = RunStatus.COMPLETED
    run.completed_at = datetime.now(timezone.utc)
    run.execution_time_ms = elapsed_ms
    run.result_summary_json = {
        "task_type": result.task_type,
        "metrics": result.metrics,
        "n_train": result.n_train,
        "n_test": result.n_test,
        "feature_names": result.feature_names,
        "target_column": result.target_column,
    }
    db.add(
        Artifact(
            experiment_run_id=run.id,
            name=f"model_{payload.algorithm_name}.joblib",
            storage_path=storage_path,
            content_type="application/octet-stream",
            size_bytes=model_bytes.getbuffer().nbytes,
        )
    )
    for metric_name, metric_value in result.metrics.items():
        if isinstance(metric_value, (int, float)):
            db.add(Metric(experiment_run_id=run.id, name=metric_name, value=float(metric_value)))

    db.commit()
    db.refresh(run)
    return run


def run_prediction(
    db: Session, storage: ObjectStorage, organization_id: uuid.UUID, experiment_run_id: uuid.UUID, records: list[dict]
):
    run = db.get(ExperimentRun, experiment_run_id)
    if run is None or run.experiment.project.organization_id != organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execução não encontrada")
    if run.status != RunStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A execução não foi concluída com sucesso; não há modelo treinado para prever.",
        )

    storage_key = f"models/{run.id}.joblib"
    model_bytes = storage.read_bytes(storage_key)
    model = joblib.load(io.BytesIO(model_bytes))

    df = pd.DataFrame.from_records(records)
    predictions = ai_predict(model, df)
    return predictions.tolist()
