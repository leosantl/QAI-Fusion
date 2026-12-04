import time
from dataclasses import dataclass, field

import networkx as nx
import numpy as np
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from scipy.optimize import minimize

from optimization_engine.maxcut import cut_value


class QAOALimitError(Exception):
    pass


@dataclass
class QAOAResult:
    best_partition: list[int]
    achieved_cut_value: int
    expected_cut_value: float
    optimizer_iterations: int
    num_qubits: int
    depth: int
    shots: int
    reps: int
    execution_time_ms: int
    counts: dict[str, int]
    convergence_history: list[float] = field(default_factory=list)


def _qaoa_circuit(graph: nx.Graph, gammas: np.ndarray, betas: np.ndarray) -> QuantumCircuit:
    n = graph.number_of_nodes()
    qc = QuantumCircuit(n, n)
    qc.h(range(n))
    for gamma, beta in zip(gammas, betas):
        for u, v in graph.edges():
            qc.cx(u, v)
            qc.rz(2 * gamma, v)
            qc.cx(u, v)
        for q in range(n):
            qc.rx(2 * beta, q)
    qc.measure(range(n), range(n))
    return qc


def _expected_cut_from_counts(graph: nx.Graph, counts: dict[str, int], shots: int) -> float:
    total = 0.0
    for bitstring, count in counts.items():
        bits = [int(b) for b in bitstring[::-1]]  # Qiskit bit order: qubit 0 is the rightmost char.
        total += cut_value(graph, bits) * count
    return total / shots


def run_qaoa_maxcut(
    graph: nx.Graph,
    reps: int = 1,
    shots: int = 1024,
    max_iterations: int = 50,
    random_seed: int = 42,
    max_qubits: int = 15,
) -> QAOAResult:
    n = graph.number_of_nodes()
    if n > max_qubits:
        raise QAOALimitError(f"QAOA usaria {n} qubits; limite configurado é {max_qubits}.")

    backend = AerSimulator(seed_simulator=random_seed)
    rng = np.random.default_rng(random_seed)
    history: list[float] = []

    def objective(params: np.ndarray) -> float:
        gammas, betas = params[:reps], params[reps:]
        qc = _qaoa_circuit(graph, gammas, betas)
        counts = backend.run(qc, shots=shots).result().get_counts()
        expected = _expected_cut_from_counts(graph, counts, shots)
        history.append(expected)
        return -expected  # COBYLA minimizes; we want to maximize the cut.

    x0 = rng.uniform(0, np.pi, size=2 * reps)
    start = time.perf_counter()
    opt_result = minimize(
        objective, x0, method="COBYLA", options={"maxiter": max_iterations, "disp": False}
    )
    elapsed_ms = int((time.perf_counter() - start) * 1000)

    best_gammas, best_betas = opt_result.x[:reps], opt_result.x[reps:]
    final_qc = _qaoa_circuit(graph, best_gammas, best_betas)
    final_counts = backend.run(final_qc, shots=shots).result().get_counts()
    best_bitstring = max(final_counts, key=final_counts.get)
    best_partition = [int(b) for b in best_bitstring[::-1]]

    return QAOAResult(
        best_partition=best_partition,
        achieved_cut_value=cut_value(graph, best_partition),
        expected_cut_value=-opt_result.fun,
        optimizer_iterations=int(opt_result.nfev),
        num_qubits=n,
        depth=final_qc.depth(),
        shots=shots,
        reps=reps,
        execution_time_ms=elapsed_ms,
        counts={str(k): int(v) for k, v in final_counts.items()},
        convergence_history=history,
    )
