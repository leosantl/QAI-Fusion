import time
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, MinMaxScaler
from sklearn.svm import SVC

from qml_engine.quantum_kernel import QuantumKernelLimitError, compute_quantum_kernel


class ComparisonError(Exception):
    pass


@dataclass
class KernelRunResult:
    method: str
    metrics: dict[str, Any]
    build_time_ms: int
    fit_predict_time_ms: int
    extra: dict[str, Any]


@dataclass
class PreparedSplit:
    X_train: np.ndarray
    X_test: np.ndarray
    y_train: np.ndarray
    y_test: np.ndarray
    feature_names: list[str]


def _classification_metrics(y_true, y_pred) -> dict[str, float]:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, average="weighted", zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, average="weighted", zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
    }


def _prepare_split(
    df: pd.DataFrame,
    target_column: str,
    feature_columns: list[str] | None,
    max_samples: int,
    test_size: float,
    random_seed: int,
    max_qubits: int,
) -> PreparedSplit:
    if target_column not in df.columns:
        raise ComparisonError(f"Coluna alvo '{target_column}' não existe no dataset.")

    working_df = df
    if len(working_df) > max_samples:
        working_df = working_df.sample(n=max_samples, random_state=random_seed)

    y_raw = working_df[target_column]
    candidate_features = feature_columns or [c for c in working_df.columns if c != target_column]
    X_df = working_df[candidate_features].select_dtypes(include="number")
    if X_df.shape[1] == 0:
        raise ComparisonError("Nenhuma coluna numérica disponível como feature.")
    if X_df.shape[1] > max_qubits:
        X_df = X_df.iloc[:, :max_qubits]  # determinístico; exposto em "features_used"

    if not pd.api.types.is_numeric_dtype(y_raw):
        y = LabelEncoder().fit_transform(y_raw)
    else:
        y = y_raw.to_numpy()

    try:
        X_train, X_test, y_train, y_test = train_test_split(
            X_df.to_numpy(), y, test_size=test_size, random_state=random_seed, stratify=y
        )
    except ValueError:
        X_train, X_test, y_train, y_test = train_test_split(
            X_df.to_numpy(), y, test_size=test_size, random_state=random_seed
        )

    # Angle encoding expects bounded inputs — scale to [0, pi].
    scaler = MinMaxScaler(feature_range=(0, np.pi)).fit(X_train)
    return PreparedSplit(
        X_train=scaler.transform(X_train),
        X_test=scaler.transform(X_test),
        y_train=y_train,
        y_test=y_test,
        feature_names=X_df.columns.tolist(),
    )


def _run_classical_kernel(kernel_name: str, method_label: str, split: PreparedSplit) -> KernelRunResult:
    start_fit = time.perf_counter()
    svc = SVC(kernel=kernel_name)
    svc.fit(split.X_train, split.y_train)
    y_pred = svc.predict(split.X_test)
    fit_time_ms = int((time.perf_counter() - start_fit) * 1000)
    return KernelRunResult(
        method=method_label,
        metrics=_classification_metrics(split.y_test, y_pred),
        build_time_ms=0,
        fit_predict_time_ms=fit_time_ms,
        extra={"kernel": kernel_name, "features_used": split.feature_names},
    )


def _run_quantum_kernel(
    split: PreparedSplit, feature_map_reps: int, max_qubits: int
) -> KernelRunResult:
    try:
        qk_result = compute_quantum_kernel(
            split.X_train, split.X_test, reps=feature_map_reps, max_qubits=max_qubits
        )
    except QuantumKernelLimitError as exc:
        raise ComparisonError(str(exc)) from exc

    start_fit = time.perf_counter()
    svc_quantum = SVC(kernel="precomputed")
    svc_quantum.fit(qk_result.kernel_train, split.y_train)
    y_pred_quantum = svc_quantum.predict(qk_result.kernel_test)
    fit_time_ms = int((time.perf_counter() - start_fit) * 1000)

    return KernelRunResult(
        method="quantum_kernel",
        metrics=_classification_metrics(split.y_test, y_pred_quantum),
        build_time_ms=qk_result.matrix_build_time_ms,
        fit_predict_time_ms=fit_time_ms,
        extra={
            "num_qubits": qk_result.num_qubits,
            "circuit_depth": qk_result.circuit_depth,
            "feature_map": "ZZFeatureMap",
            "feature_map_reps": feature_map_reps,
            "features_used": split.feature_names,
            "n_train": len(split.X_train),
            "n_test": len(split.X_test),
            "note": (
                "Kernel calculado por fidelidade exata via Statevector (sem ruído de "
                "shots); custo cresce O(n^2) em número de amostras — por isso o "
                "subsample (max_samples)."
            ),
        },
    )


def compare_classical_and_quantum_kernels(
    df: pd.DataFrame,
    target_column: str,
    feature_columns: list[str] | None = None,
    max_samples: int = 30,
    test_size: float = 0.3,
    random_seed: int = 42,
    feature_map_reps: int = 2,
    max_qubits: int = 12,
) -> list[KernelRunResult]:
    split = _prepare_split(
        df, target_column, feature_columns, max_samples, test_size, random_seed, max_qubits
    )

    results = [
        _run_classical_kernel("linear", "classical_linear_kernel", split),
        _run_classical_kernel("rbf", "classical_rbf_kernel", split),
        _run_quantum_kernel(split, feature_map_reps, max_qubits),
    ]
    return results


def run_quantum_kernel_only(
    df: pd.DataFrame,
    target_column: str,
    feature_columns: list[str] | None = None,
    max_samples: int = 30,
    test_size: float = 0.3,
    random_seed: int = 42,
    feature_map_reps: int = 2,
    max_qubits: int = 12,
) -> KernelRunResult:
    split = _prepare_split(
        df, target_column, feature_columns, max_samples, test_size, random_seed, max_qubits
    )
    return _run_quantum_kernel(split, feature_map_reps, max_qubits)
