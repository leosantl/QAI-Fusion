import time
from dataclasses import dataclass

import numpy as np
from qiskit.circuit.library import ZZFeatureMap
from qiskit.quantum_info import Statevector


class QuantumKernelLimitError(Exception):
    pass


@dataclass
class QuantumKernelResult:
    kernel_train: np.ndarray
    kernel_test: np.ndarray
    num_qubits: int
    circuit_depth: int
    matrix_build_time_ms: int


def build_feature_map(num_features: int, reps: int = 2) -> ZZFeatureMap:
    return ZZFeatureMap(feature_dimension=num_features, reps=reps)


def _statevectors(X: np.ndarray, feature_map: ZZFeatureMap) -> list[Statevector]:
    statevectors = []
    for row in X:
        bound_circuit = feature_map.assign_parameters(row)
        statevectors.append(Statevector.from_instruction(bound_circuit))
    return statevectors


def _fidelity_matrix(svs_a: list[Statevector], svs_b: list[Statevector]) -> np.ndarray:
    matrix = np.zeros((len(svs_a), len(svs_b)))
    for i, sv_i in enumerate(svs_a):
        for j, sv_j in enumerate(svs_b):
            matrix[i, j] = np.abs(sv_i.inner(sv_j)) ** 2
    return matrix


def compute_quantum_kernel(
    X_train: np.ndarray,
    X_test: np.ndarray,
    reps: int = 2,
    max_qubits: int = 12,
) -> QuantumKernelResult:
    num_features = X_train.shape[1]
    if num_features > max_qubits:
        raise QuantumKernelLimitError(
            f"O feature map usaria {num_features} qubits (1 por feature); "
            f"limite configurado é {max_qubits}. Reduza as features (ex.: PCA)."
        )

    feature_map = build_feature_map(num_features, reps)

    start = time.perf_counter()
    train_statevectors = _statevectors(X_train, feature_map)
    test_statevectors = _statevectors(X_test, feature_map) if len(X_test) else []

    kernel_train = _fidelity_matrix(train_statevectors, train_statevectors)
    kernel_test = (
        _fidelity_matrix(test_statevectors, train_statevectors)
        if test_statevectors
        else np.zeros((0, len(train_statevectors)))
    )
    elapsed_ms = int((time.perf_counter() - start) * 1000)

    return QuantumKernelResult(
        kernel_train=kernel_train,
        kernel_test=kernel_test,
        num_qubits=num_features,
        circuit_depth=feature_map.decompose().depth(),
        matrix_build_time_ms=elapsed_ms,
    )
