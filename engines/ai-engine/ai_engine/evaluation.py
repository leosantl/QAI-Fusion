from typing import Any

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    recall_score,
    silhouette_score,
)


def compute_classification_metrics(y_true, y_pred) -> dict[str, Any]:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, average="weighted", zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, average="weighted", zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
    }


def compute_regression_metrics(y_true, y_pred) -> dict[str, Any]:
    mse = float(mean_squared_error(y_true, y_pred))
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "mse": mse,
        "rmse": float(np.sqrt(mse)),
    }


def compute_clustering_metrics(X, labels, inertia: float | None = None) -> dict[str, Any]:
    n_clusters = len(set(labels))
    metrics: dict[str, Any] = {"n_clusters": n_clusters}
    if inertia is not None:
        metrics["inertia"] = float(inertia)
    if 1 < n_clusters < len(X):
        metrics["silhouette_score"] = float(silhouette_score(X, labels))
    return metrics
