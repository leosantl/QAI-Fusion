import io

from sklearn.datasets import load_wine


def _register_and_auth(client, email="hybrid@qaifusion-dev.com"):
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
        "/api/v1/projects", json={"name": "Hybrid Lab"}, headers=headers
    ).json()["id"]


def _upload_binary_wine_dataset(client, headers, project_id) -> str:
    wine = load_wine(as_frame=True).frame
    binary_wine = wine[wine["target"] != 2].reset_index(drop=True)
    csv_bytes = binary_wine.to_csv(index=False).encode("utf-8")
    files = {"file": ("wine_binary.csv", io.BytesIO(csv_bytes), "text/csv")}
    data = {"project_id": project_id, "name": "Wine (binary)"}
    response = client.post("/api/v1/datasets/upload", data=data, files=files, headers=headers)
    assert response.status_code == 201
    return response.json()["dataset_id"]


def test_classical_mode_runs_only_the_classical_algorithm(client):
    headers = _register_and_auth(client, email="hybrid-classical@qaifusion-dev.com")
    project_id = _create_project(client, headers)
    dataset_id = _upload_binary_wine_dataset(client, headers, project_id)

    response = client.post(
        "/api/v1/hybrid/run",
        json={
            "project_id": project_id,
            "dataset_id": dataset_id,
            "mode": "classical",
            "algorithm_name": "logistic_regression",
            "target_column": "target",
            "random_seed": 42,
        },
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["mode"] == "classical"
    assert len(body["runs"]) == 1
    assert body["runs"][0]["backend_type"] == "classical"
    assert body["comparison_summary"] is None


def test_quantum_mode_runs_only_the_quantum_kernel(client):
    headers = _register_and_auth(client, email="hybrid-quantum@qaifusion-dev.com")
    project_id = _create_project(client, headers)
    dataset_id = _upload_binary_wine_dataset(client, headers, project_id)

    response = client.post(
        "/api/v1/hybrid/run",
        json={
            "project_id": project_id,
            "dataset_id": dataset_id,
            "mode": "quantum",
            "target_column": "target",
            "feature_columns": ["alcohol", "malic_acid", "ash", "flavanoids"],
            "max_samples": 24,
            "random_seed": 42,
        },
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert len(body["runs"]) == 1
    run = body["runs"][0]
    assert run["algorithm_name"] == "quantum_kernel"
    assert run["backend_type"] == "quantum_simulator"
    assert run["status"] == "COMPLETED"
    assert body["comparison_summary"] is None


def test_hybrid_mode_runs_both_and_builds_comparison_without_declaring_a_winner(client):
    headers = _register_and_auth(client, email="hybrid-both@qaifusion-dev.com")
    project_id = _create_project(client, headers)
    dataset_id = _upload_binary_wine_dataset(client, headers, project_id)

    response = client.post(
        "/api/v1/hybrid/run",
        json={
            "project_id": project_id,
            "dataset_id": dataset_id,
            "mode": "hybrid",
            "algorithm_name": "logistic_regression",
            "target_column": "target",
            "feature_columns": ["alcohol", "malic_acid", "ash", "flavanoids"],
            "max_samples": 24,
            "random_seed": 42,
        },
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert len(body["runs"]) == 2
    backend_types = {r["backend_type"] for r in body["runs"]}
    assert backend_types == {"classical", "quantum_simulator"}

    summary = body["comparison_summary"]
    assert summary is not None
    assert summary["metric_compared"] == "accuracy"
    assert len(summary["runs"]) == 2
    assert summary["highest_accuracy_run_id"] in summary["runs"]
    assert "não implica" in summary["note"]


def test_benchmark_mode_runs_classical_algorithm_and_all_three_kernels(client):
    headers = _register_and_auth(client, email="hybrid-benchmark@qaifusion-dev.com")
    project_id = _create_project(client, headers)
    dataset_id = _upload_binary_wine_dataset(client, headers, project_id)

    response = client.post(
        "/api/v1/hybrid/run",
        json={
            "project_id": project_id,
            "dataset_id": dataset_id,
            "mode": "benchmark",
            "algorithm_name": "logistic_regression",
            "target_column": "target",
            "feature_columns": ["alcohol", "malic_acid", "ash", "flavanoids"],
            "max_samples": 24,
            "random_seed": 42,
        },
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert len(body["runs"]) == 4
    algorithm_names = {r["algorithm_name"] for r in body["runs"]}
    assert algorithm_names == {
        "logistic_regression",
        "classical_linear_kernel",
        "classical_rbf_kernel",
        "quantum_kernel",
    }
    assert body["comparison_summary"] is not None
    assert len(body["comparison_summary"]["runs"]) == 4


def test_classical_mode_without_algorithm_name_fails_with_400(client):
    headers = _register_and_auth(client, email="hybrid-missing-algo@qaifusion-dev.com")
    project_id = _create_project(client, headers)
    dataset_id = _upload_binary_wine_dataset(client, headers, project_id)

    response = client.post(
        "/api/v1/hybrid/run",
        json={"project_id": project_id, "dataset_id": dataset_id, "mode": "classical"},
        headers=headers,
    )
    assert response.status_code == 400


def test_hybrid_runs_are_scoped_to_organization(client):
    headers_a = _register_and_auth(client, email="hybrid-org-a@qaifusion-dev.com")
    headers_b = _register_and_auth(client, email="hybrid-org-b@qaifusion-dev.com")
    project_id = _create_project(client, headers_a)
    dataset_id = _upload_binary_wine_dataset(client, headers_a, project_id)

    response = client.post(
        "/api/v1/hybrid/run",
        json={
            "project_id": project_id,
            "dataset_id": dataset_id,
            "mode": "classical",
            "algorithm_name": "logistic_regression",
            "target_column": "target",
        },
        headers=headers_b,
    )
    assert response.status_code == 404
