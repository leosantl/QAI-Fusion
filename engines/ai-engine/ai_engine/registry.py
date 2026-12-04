from dataclasses import dataclass, field
from typing import Any, Callable, Literal

from sklearn.cluster import KMeans
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.svm import SVC

TaskType = Literal["classification", "regression", "clustering"]


@dataclass(frozen=True)
class AlgorithmSpec:
    name: str
    display_name: str
    category: str  # "classical_ai" (matches AlgorithmCategory enum value)
    task_type: TaskType
    build: Callable[[dict[str, Any]], Any]
    default_hyperparameters: dict[str, Any] = field(default_factory=dict)


def _logistic_regression(params: dict[str, Any]):
    return LogisticRegression(max_iter=params.get("max_iter", 1000), C=params.get("C", 1.0))


def _linear_regression(params: dict[str, Any]):
    return LinearRegression()


def _random_forest(params: dict[str, Any]):
    return RandomForestClassifier(
        n_estimators=params.get("n_estimators", 100),
        max_depth=params.get("max_depth"),
        random_state=params.get("random_state", 42),
    )


def _svm(params: dict[str, Any]):
    return SVC(
        C=params.get("C", 1.0),
        kernel=params.get("kernel", "rbf"),
        probability=True,
        random_state=params.get("random_state", 42),
    )


def _kmeans(params: dict[str, Any]):
    return KMeans(
        n_clusters=params.get("n_clusters", 3),
        n_init=params.get("n_init", 10),
        random_state=params.get("random_state", 42),
    )


def _mlp(params: dict[str, Any]):
    return MLPClassifier(
        hidden_layer_sizes=tuple(params.get("hidden_layer_sizes", [64, 32])),
        max_iter=params.get("max_iter", 500),
        random_state=params.get("random_state", 42),
    )


def _gradient_boosting(params: dict[str, Any]):
    return GradientBoostingClassifier(
        n_estimators=params.get("n_estimators", 100),
        learning_rate=params.get("learning_rate", 0.1),
        max_depth=params.get("max_depth", 3),
        random_state=params.get("random_state", 42),
    )


ALGORITHMS: dict[str, AlgorithmSpec] = {
    spec.name: spec
    for spec in [
        AlgorithmSpec(
            "linear_regression", "Regressão Linear", "classical_ai", "regression", _linear_regression
        ),
        AlgorithmSpec(
            "logistic_regression",
            "Regressão Logística",
            "classical_ai",
            "classification",
            _logistic_regression,
            {"C": 1.0, "max_iter": 1000},
        ),
        AlgorithmSpec(
            "random_forest",
            "Random Forest",
            "classical_ai",
            "classification",
            _random_forest,
            {"n_estimators": 100},
        ),
        AlgorithmSpec(
            "svm", "Support Vector Machine", "classical_ai", "classification", _svm, {"C": 1.0, "kernel": "rbf"}
        ),
        AlgorithmSpec(
            "kmeans", "K-Means", "classical_ai", "clustering", _kmeans, {"n_clusters": 3}
        ),
        AlgorithmSpec(
            "mlp",
            "Multi-Layer Perceptron",
            "classical_ai",
            "classification",
            _mlp,
            {"hidden_layer_sizes": [64, 32]},
        ),
        AlgorithmSpec(
            "gradient_boosting",
            "Gradient Boosting",
            "classical_ai",
            "classification",
            _gradient_boosting,
            {"n_estimators": 100, "learning_rate": 0.1},
        ),
    ]
}


def list_algorithms() -> list[AlgorithmSpec]:
    return list(ALGORITHMS.values())


def get_algorithm(name: str) -> AlgorithmSpec:
    try:
        return ALGORITHMS[name]
    except KeyError as exc:
        raise ValueError(f"Algoritmo desconhecido: '{name}'") from exc
