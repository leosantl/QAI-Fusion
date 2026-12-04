import io

from sklearn.datasets import load_wine


def _register_and_auth(client, email="ai@qaifusion-dev.com"):
    r = client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "QAI Labs",
            "full_name": "Researcher",
            "email": email,
            "password": "supersecret123",
        },
    )
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _create_project(client, headers):
    return client.post(
        "/api/v1/projects", json={"name": "Wine Classification"}, headers=headers
    ).json()["id"]


def _upload_wine_dataset(client, headers, project_id) -> str:
    wine = load_wine(as_frame=True).frame
    csv_bytes = wine.to_csv(index=False).encode("utf-8")
    files = {"file": ("wine.csv", io.BytesIO(csv_bytes), "text/csv")}
    data = {"project_id": project_id, "name": "Wine"}
    response = client.post("/api/v1/datasets/upload", data=data, files=files, headers=headers)
    assert response.status_code == 201
    return response.json()["dataset_id"]


def test_list_algorithms_includes_the_required_catalog(client):
    headers = _register_and_auth(client)
    response = client.get("/api/v1/ai/algorithms", headers=headers)
    assert response.status_code == 200
    names = {a["name"] for a in response.json()}
    assert names == {
        "linear_regression",
        "logistic_regression",
        "random_forest",
        "svm",
        "kmeans",
        "mlp",
        "gradient_boosting",
    }


def test_train_classification_algorithm_persists_real_metrics(client):
    headers = _register_and_auth(client, email="train-classify@qaifusion-dev.com")
    project_id = _create_project(client, headers)
    dataset_id = _upload_wine_dataset(client, headers, project_id)

    response = client.post(
        "/api/v1/ai/train",
        json={
            "project_id": project_id,
            "dataset_id": dataset_id,
            "algorithm_name": "random_forest",
            "target_column": "target",
            "random_seed": 42,
        },
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "COMPLETED"
    assert body["algorithm_name"] == "random_forest"
    metrics = body["result_summary_json"]["metrics"]
    assert 0.0 <= metrics["accuracy"] <= 1.0
    assert body["execution_time_ms"] >= 0


def test_train_with_unknown_algorithm_fails_gracefully(client):
    headers = _register_and_auth(client, email="train-bad-algo@qaifusion-dev.com")
    project_id = _create_project(client, headers)
    dataset_id = _upload_wine_dataset(client, headers, project_id)

    response = client.post(
        "/api/v1/ai/train",
        json={
            "project_id": project_id,
            "dataset_id": dataset_id,
            "algorithm_name": "does_not_exist",
            "target_column": "target",
        },
        headers=headers,
    )
    assert response.status_code == 201  # run is created, but marked FAILED — not a 5xx
    body = response.json()
    assert body["status"] == "FAILED"
    assert "desconhecido" in body["error_message"].lower()


def test_train_clustering_algorithm_without_target_column(client):
    headers = _register_and_auth(client, email="train-cluster@qaifusion-dev.com")
    project_id = _create_project(client, headers)
    dataset_id = _upload_wine_dataset(client, headers, project_id)

    response = client.post(
        "/api/v1/ai/train",
        json={
            "project_id": project_id,
            "dataset_id": dataset_id,
            "algorithm_name": "kmeans",
            "hyperparameters": {"n_clusters": 3},
        },
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "COMPLETED"
    assert body["result_summary_json"]["metrics"]["n_clusters"] == 3


def test_predict_uses_the_persisted_trained_model(client):
    headers = _register_and_auth(client, email="predict@qaifusion-dev.com")
    project_id = _create_project(client, headers)
    dataset_id = _upload_wine_dataset(client, headers, project_id)

    train_response = client.post(
        "/api/v1/ai/train",
        json={
            "project_id": project_id,
            "dataset_id": dataset_id,
            "algorithm_name": "logistic_regression",
            "target_column": "target",
        },
        headers=headers,
    )
    run_id = train_response.json()["id"]

    wine = load_wine(as_frame=True).frame.drop(columns=["target"])
    records = wine.head(3).to_dict(orient="records")

    predict_response = client.post(
        "/api/v1/ai/predict",
        json={"experiment_run_id": run_id, "records": records},
        headers=headers,
    )
    assert predict_response.status_code == 200
    predictions = predict_response.json()["predictions"]
    assert len(predictions) == 3


def test_models_listing_is_scoped_to_organization(client):
    headers_a = _register_and_auth(client, email="models-a@qaifusion-dev.com")
    headers_b = _register_and_auth(client, email="models-b@qaifusion-dev.com")

    project_id = _create_project(client, headers_a)
    dataset_id = _upload_wine_dataset(client, headers_a, project_id)
    client.post(
        "/api/v1/ai/train",
        json={
            "project_id": project_id,
            "dataset_id": dataset_id,
            "algorithm_name": "logistic_regression",
            "target_column": "target",
        },
        headers=headers_a,
    )

    response_a = client.get("/api/v1/ai/models", headers=headers_a)
    assert len(response_a.json()) == 1

    response_b = client.get("/api/v1/ai/models", headers=headers_b)
    assert len(response_b.json()) == 0
