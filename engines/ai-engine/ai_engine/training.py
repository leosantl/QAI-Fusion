from dataclasses import dataclass, field
from typing import Any

import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler

from ai_engine.evaluation import (
    compute_classification_metrics,
    compute_clustering_metrics,
    compute_regression_metrics,
)
from ai_engine.registry import AlgorithmSpec, get_algorithm


class TrainingError(Exception):
    pass


@dataclass
class TrainedModel:
    algorithm_name: str
    task_type: str
    scaler: StandardScaler
    estimator: Any
    feature_names: list[str]
    label_encoder: LabelEncoder | None = None


@dataclass
class TrainResult:
    task_type: str
    algorithm_name: str
    hyperparameters: dict[str, Any]
    metrics: dict[str, Any]
    feature_names: list[str]
    target_column: str | None
    n_train: int
    n_test: int
    random_seed: int
    model: TrainedModel = field(repr=False)


def train_and_evaluate(
    df: pd.DataFrame,
    algorithm_name: str,
    target_column: str | None = None,
    hyperparameters: dict[str, Any] | None = None,
    test_size: float = 0.2,
    random_seed: int = 42,
) -> TrainResult:
    spec: AlgorithmSpec = get_algorithm(algorithm_name)
    merged_params = {**spec.default_hyperparameters, **(hyperparameters or {})}

    if spec.task_type == "clustering":
        return _train_clustering(spec, df, merged_params, random_seed)
    return _train_supervised(spec, df, target_column, merged_params, test_size, random_seed)


def _train_clustering(spec: AlgorithmSpec, df: pd.DataFrame, params: dict, random_seed: int) -> TrainResult:
    numeric_df = df.select_dtypes(include="number")
    if numeric_df.shape[1] == 0:
        raise TrainingError("Dataset não possui colunas numéricas para clustering.")

    feature_names = numeric_df.columns.tolist()
    scaler = StandardScaler().fit(numeric_df.to_numpy())
    X_scaled = scaler.transform(numeric_df.to_numpy())

    params = {**params, "random_state": params.get("random_state", random_seed)}
    estimator = spec.build(params)
    labels = estimator.fit_predict(X_scaled)
    metrics = compute_clustering_metrics(X_scaled, labels, getattr(estimator, "inertia_", None))

    model = TrainedModel(
        algorithm_name=spec.name,
        task_type="clustering",
        scaler=scaler,
        estimator=estimator,
        feature_names=feature_names,
    )
    return TrainResult(
        task_type="clustering",
        algorithm_name=spec.name,
        hyperparameters=params,
        metrics=metrics,
        feature_names=feature_names,
        target_column=None,
        n_train=len(numeric_df),
        n_test=0,
        random_seed=random_seed,
        model=model,
    )


def _train_supervised(
    spec: AlgorithmSpec,
    df: pd.DataFrame,
    target_column: str | None,
    params: dict,
    test_size: float,
    random_seed: int,
) -> TrainResult:
    if not target_column:
        raise TrainingError("target_column é obrigatório para algoritmos supervisionados.")
    if target_column not in df.columns:
        raise TrainingError(f"Coluna alvo '{target_column}' não existe no dataset.")

    y_raw = df[target_column]
    X = df.drop(columns=[target_column]).select_dtypes(include="number")
    if X.shape[1] == 0:
        raise TrainingError("Nenhuma coluna numérica disponível como feature.")

    label_encoder: LabelEncoder | None = None
    if spec.task_type == "classification" and not pd.api.types.is_numeric_dtype(y_raw):
        label_encoder = LabelEncoder()
        y = label_encoder.fit_transform(y_raw)
    else:
        y = y_raw.to_numpy()

    stratify = y if spec.task_type == "classification" else None
    try:
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_seed, stratify=stratify
        )
    except ValueError:
        # Classes raras demais para estratificar — cai para split simples.
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_seed
        )

    scaler = StandardScaler().fit(X_train)
    X_train_scaled = scaler.transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    params = {**params, "random_state": params.get("random_state", random_seed)}
    estimator = spec.build(params)
    estimator.fit(X_train_scaled, y_train)
    y_pred = estimator.predict(X_test_scaled)

    if spec.task_type == "classification":
        metrics = compute_classification_metrics(y_test, y_pred)
    else:
        metrics = compute_regression_metrics(y_test, y_pred)

    model = TrainedModel(
        algorithm_name=spec.name,
        task_type=spec.task_type,
        scaler=scaler,
        estimator=estimator,
        feature_names=X.columns.tolist(),
        label_encoder=label_encoder,
    )
    return TrainResult(
        task_type=spec.task_type,
        algorithm_name=spec.name,
        hyperparameters=params,
        metrics=metrics,
        feature_names=X.columns.tolist(),
        target_column=target_column,
        n_train=len(X_train),
        n_test=len(X_test),
        random_seed=random_seed,
        model=model,
    )


def predict(model: TrainedModel, df: pd.DataFrame):
    X = df[model.feature_names].to_numpy()
    X_scaled = model.scaler.transform(X)
    predictions = model.estimator.predict(X_scaled)
    if model.label_encoder is not None:
        predictions = model.label_encoder.inverse_transform(predictions)
    return predictions
