import time
from dataclasses import dataclass

from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator


class QuantumExecutionLimitError(Exception):
    pass


@dataclass
class SimulationResult:
    counts: dict[str, int]
    num_qubits: int
    depth: int
    gate_count: int
    shots: int
    execution_time_ms: int
    backend_name: str = "aer_simulator"


def simulate_circuit(
    circuit: QuantumCircuit,
    shots: int = 1024,
    max_qubits: int = 20,
    max_shots: int = 20000,
) -> SimulationResult:
    if circuit.num_qubits > max_qubits:
        raise QuantumExecutionLimitError(
            f"Circuito usa {circuit.num_qubits} qubits; limite configurado é {max_qubits}."
        )
    if shots > max_shots:
        raise QuantumExecutionLimitError(f"shots={shots} excede o limite configurado de {max_shots}.")
    if shots < 1:
        raise QuantumExecutionLimitError("shots deve ser ao menos 1.")

    backend = AerSimulator()
    start = time.perf_counter()
    job = backend.run(circuit, shots=shots)
    result = job.result()
    elapsed_ms = int((time.perf_counter() - start) * 1000)

    counts = {str(k): int(v) for k, v in result.get_counts().items()}
    gate_count = sum(circuit.count_ops().values())

    return SimulationResult(
        counts=counts,
        num_qubits=circuit.num_qubits,
        depth=circuit.depth(),
        gate_count=gate_count,
        shots=shots,
        execution_time_ms=elapsed_ms,
    )
