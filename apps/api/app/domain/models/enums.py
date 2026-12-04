import enum


class UserRole(str, enum.Enum):
    ADMINISTRATOR = "administrator"
    RESEARCHER = "researcher"
    DEVELOPER = "developer"
    VIEWER = "viewer"


class RunStatus(str, enum.Enum):
    PENDING = "PENDING"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    TIMEOUT = "TIMEOUT"


class BackendType(str, enum.Enum):
    CLASSICAL = "classical"
    QUANTUM_SIMULATOR = "quantum_simulator"
    QUANTUM_HARDWARE = "quantum_hardware"
    HYBRID = "hybrid"


class AlgorithmCategory(str, enum.Enum):
    CLASSICAL_AI = "classical_ai"
    QUANTUM_CIRCUIT = "quantum_circuit"
    QUANTUM_ML = "quantum_ml"
    OPTIMIZATION = "optimization"
    HYBRID = "hybrid"


class OrchestratorMode(str, enum.Enum):
    CLASSICAL = "classical"
    QUANTUM = "quantum"
    HYBRID = "hybrid"
    BENCHMARK = "benchmark"
