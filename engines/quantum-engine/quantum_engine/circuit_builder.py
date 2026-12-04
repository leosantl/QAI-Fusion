from typing import Any

from qiskit import QuantumCircuit

SUPPORTED_GATES = {"h", "x", "y", "z", "cx", "cz", "rx", "ry", "rz", "swap"}


class CircuitDefinitionError(Exception):
    pass


def _apply_gate(qc: QuantumCircuit, name: str, qubits: list[int], params: list[float]) -> None:
    if name == "h":
        qc.h(qubits[0])
    elif name == "x":
        qc.x(qubits[0])
    elif name == "y":
        qc.y(qubits[0])
    elif name == "z":
        qc.z(qubits[0])
    elif name == "cx":
        qc.cx(qubits[0], qubits[1])
    elif name == "cz":
        qc.cz(qubits[0], qubits[1])
    elif name == "rx":
        qc.rx(params[0], qubits[0])
    elif name == "ry":
        qc.ry(params[0], qubits[0])
    elif name == "rz":
        qc.rz(params[0], qubits[0])
    elif name == "swap":
        qc.swap(qubits[0], qubits[1])
    else:
        raise CircuitDefinitionError(f"Porta não suportada: '{name}'")


def build_circuit_from_definition(definition: dict[str, Any]) -> QuantumCircuit:
    num_qubits = definition.get("num_qubits")
    if not isinstance(num_qubits, int) or num_qubits < 1:
        raise CircuitDefinitionError("num_qubits deve ser um inteiro positivo.")

    gates = definition.get("gates", [])
    if not isinstance(gates, list):
        raise CircuitDefinitionError("gates deve ser uma lista de operações.")

    qc = QuantumCircuit(num_qubits, num_qubits, name=definition.get("name", "circuit"))

    for index, gate_op in enumerate(gates):
        name = str(gate_op.get("name", "")).lower()
        if name not in SUPPORTED_GATES:
            raise CircuitDefinitionError(f"Porta não suportada na posição {index}: '{name}'")
        qubits = gate_op.get("qubits", [])
        params = gate_op.get("params", [])
        for q in qubits:
            if not (0 <= q < num_qubits):
                raise CircuitDefinitionError(
                    f"Qubit {q} fora do intervalo [0, {num_qubits - 1}] na posição {index}."
                )
        try:
            _apply_gate(qc, name, qubits, params)
        except IndexError as exc:
            raise CircuitDefinitionError(
                f"Operandos insuficientes para a porta '{name}' na posição {index}."
            ) from exc

    if definition.get("measure_all", True):
        qc.measure(range(num_qubits), range(num_qubits))

    return qc


def bell_state_definition() -> dict[str, Any]:
    return {
        "name": "bell_state",
        "num_qubits": 2,
        "gates": [
            {"name": "h", "qubits": [0]},
            {"name": "cx", "qubits": [0, 1]},
        ],
        "measure_all": True,
    }


def ghz_state_definition(num_qubits: int = 3) -> dict[str, Any]:
    if num_qubits < 2:
        raise CircuitDefinitionError("GHZ requer ao menos 2 qubits.")
    gates = [{"name": "h", "qubits": [0]}]
    gates.extend({"name": "cx", "qubits": [0, i]} for i in range(1, num_qubits))
    return {"name": "ghz_state", "num_qubits": num_qubits, "gates": gates, "measure_all": True}


def superposition_definition(num_qubits: int = 1) -> dict[str, Any]:
    if num_qubits < 1:
        raise CircuitDefinitionError("A superposição requer ao menos 1 qubit.")
    gates = [{"name": "h", "qubits": [i]} for i in range(num_qubits)]
    return {"name": "superposition", "num_qubits": num_qubits, "gates": gates, "measure_all": True}


def parametrized_definition(num_qubits: int = 2, thetas: list[float] | None = None) -> dict[str, Any]:
    if num_qubits < 1:
        raise CircuitDefinitionError("O circuito parametrizado requer ao menos 1 qubit.")
    thetas = thetas or [0.5] * num_qubits
    if len(thetas) != num_qubits:
        raise CircuitDefinitionError("thetas deve ter um valor por qubit.")

    gates = [{"name": "ry", "qubits": [i], "params": [thetas[i]]} for i in range(num_qubits)]
    gates.extend({"name": "cx", "qubits": [i, i + 1]} for i in range(num_qubits - 1))
    return {
        "name": "parametrized_ansatz",
        "num_qubits": num_qubits,
        "gates": gates,
        "measure_all": True,
    }


TEMPLATES = {
    "bell": lambda params: bell_state_definition(),
    "ghz": lambda params: ghz_state_definition(params.get("num_qubits", 3)),
    "superposition": lambda params: superposition_definition(params.get("num_qubits", 1)),
    "parametrized": lambda params: parametrized_definition(
        params.get("num_qubits", 2), params.get("thetas")
    ),
}


def build_definition_from_template(template: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    params = params or {}
    try:
        builder = TEMPLATES[template]
    except KeyError as exc:
        raise CircuitDefinitionError(f"Template desconhecido: '{template}'") from exc
    return builder(params)
