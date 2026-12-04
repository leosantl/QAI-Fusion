import time
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.models import Experiment, ExperimentRun, Project
from app.domain.models.enums import BackendType, RunStatus
from app.schemas.optimization import MaxCutRequest
from optimization_engine.maxcut import GraphDefinitionError, build_graph, classical_exact_maxcut
from optimization_engine.qaoa import QAOALimitError, run_qaoa_maxcut


def _get_or_create_experiment(db: Session, project: Project, name: str | None) -> Experiment:
    experiment_name = name or "Max-Cut: QAOA vs. exato"
    stmt = select(Experiment).where(
        Experiment.project_id == project.id, Experiment.name == experiment_name
    )
    experiment = db.execute(stmt).scalar_one_or_none()
    if experiment is None:
        experiment = Experiment(
            project_id=project.id,
            name=experiment_name,
            code="QAI-EXP-003",
            scientific_question="QAOA aproxima a solução ótima de Max-Cut em grafos pequenos?",
            objective="Comparar o corte obtido por QAOA com a solução exata clássica.",
        )
        db.add(experiment)
        db.flush()
    return experiment


def run_maxcut_comparison(
    db: Session, project: Project, payload: MaxCutRequest
) -> tuple[Experiment, ExperimentRun, ExperimentRun, float | None]:
    experiment = _get_or_create_experiment(db, project, payload.experiment_name)
    base_run_number = len(experiment.runs)

    classical_run = ExperimentRun(
        experiment_id=experiment.id,
        run_number=base_run_number + 1,
        status=RunStatus.RUNNING,
        backend_type=BackendType.CLASSICAL,
        backend_name="brute-force",
        algorithm_name="maxcut_exact",
        random_seed=payload.random_seed,
        config_json={"num_nodes": payload.num_nodes, "edges": payload.edges},
        started_at=datetime.now(timezone.utc),
    )
    db.add(classical_run)
    db.flush()

    try:
        graph = build_graph(payload.edges, payload.num_nodes)
    except GraphDefinitionError as exc:
        classical_run.status = RunStatus.FAILED
        classical_run.error_message = str(exc)
        classical_run.completed_at = datetime.now(timezone.utc)
        qaoa_run = ExperimentRun(
            experiment_id=experiment.id,
            run_number=base_run_number + 2,
            status=RunStatus.CANCELLED,
            backend_type=BackendType.QUANTUM_SIMULATOR,
            backend_name="aer_simulator",
            algorithm_name="qaoa_maxcut",
            random_seed=payload.random_seed,
            error_message="Cancelado: definição do grafo é inválida.",
        )
        db.add(qaoa_run)
        db.commit()
        db.refresh(classical_run)
        db.refresh(qaoa_run)
        return experiment, classical_run, qaoa_run, None

    start = time.perf_counter()
    exact = classical_exact_maxcut(graph)
    classical_elapsed_ms = int((time.perf_counter() - start) * 1000)

    classical_run.status = RunStatus.COMPLETED
    classical_run.execution_time_ms = classical_elapsed_ms
    classical_run.completed_at = datetime.now(timezone.utc)
    classical_run.result_summary_json = {
        "cut_value": exact["cut_value"],
        "partition": exact["partition"],
    }

    qaoa_run = ExperimentRun(
        experiment_id=experiment.id,
        run_number=base_run_number + 2,
        status=RunStatus.RUNNING,
        backend_type=BackendType.QUANTUM_SIMULATOR,
        backend_name="aer_simulator",
        algorithm_name="qaoa_maxcut",
        random_seed=payload.random_seed,
        config_json={
            "reps": payload.reps,
            "shots": payload.shots,
            "max_iterations": payload.max_iterations,
        },
        started_at=datetime.now(timezone.utc),
    )
    db.add(qaoa_run)
    db.flush()

    try:
        qaoa_result = run_qaoa_maxcut(
            graph,
            reps=payload.reps,
            shots=payload.shots,
            max_iterations=payload.max_iterations,
            random_seed=payload.random_seed,
        )
    except QAOALimitError as exc:
        qaoa_run.status = RunStatus.FAILED
        qaoa_run.error_message = str(exc)
        qaoa_run.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(classical_run)
        db.refresh(qaoa_run)
        return experiment, classical_run, qaoa_run, None

    approximation_ratio = (
        qaoa_result.achieved_cut_value / exact["cut_value"] if exact["cut_value"] > 0 else None
    )

    qaoa_run.status = RunStatus.COMPLETED
    qaoa_run.execution_time_ms = qaoa_result.execution_time_ms
    qaoa_run.completed_at = datetime.now(timezone.utc)
    qaoa_run.result_summary_json = {
        "achieved_cut_value": qaoa_result.achieved_cut_value,
        "expected_cut_value": qaoa_result.expected_cut_value,
        "best_partition": qaoa_result.best_partition,
        "optimizer_iterations": qaoa_result.optimizer_iterations,
        "num_qubits": qaoa_result.num_qubits,
        "depth": qaoa_result.depth,
        "approximation_ratio": approximation_ratio,
        "exact_cut_value": exact["cut_value"],
    }

    db.commit()
    db.refresh(classical_run)
    db.refresh(qaoa_run)
    return experiment, classical_run, qaoa_run, approximation_ratio
