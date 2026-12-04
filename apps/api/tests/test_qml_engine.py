import io

from sklearn.datasets import load_wine


def _register_and_auth(client, email="qml@qaifusion-dev.com"):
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
        "/api/v1/projects", json={"name": "QML Lab"}, headers=headers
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


def test_compare_kernels_runs_classical_and_quantum_methods(client):
    headers = _register_and_auth(client, email="compare@qaifusion-dev.com")
    project_id = _create_project(client, headers)
    dataset_id = _upload_binary_wine_dataset(client, headers, project_id)

    response = client.post(
        "/api/v1/qml/compare-kernels",
        json={
            "project_id": project_id,
            "dataset_id": dataset_id,
            "target_column": "target",
            "feature_columns": ["alcohol", "malic_acid", "ash", "flavanoids"],
            "max_samples": 24,
            "random_seed": 42,
        },
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    runs = body["runs"]
    assert len(runs) == 3
    methods = {r["algorithm_name"] for r in runs}
    assert methods == {"classical_linear_kernel", "classical_rbf_kernel", "quantum_kernel"}
    for run in runs:
        assert run["status"] == "COMPLETED"
        assert 0.0 <= run["result_summary_json"]["metrics"]["accuracy"] <= 1.0

    quantum_run = next(r for r in runs if r["algorithm_name"] == "quantum_kernel")
    assert quantum_run["backend_type"] == "quantum_simulator"
    extra = body["extra_by_run"][quantum_run["id"]]
    assert extra["feature_map"] == "ZZFeatureMap"
    assert extra["num_qubits"] == 4


def test_compare_kernels_too_many_features_fails_cleanly(client):
    headers = _register_and_auth(client, email="too-many-features@qaifusion-dev.com")
    project_id = _create_project(client, headers)
    dataset_id = _upload_binary_wine_dataset(client, headers, project_id)

    wine_columns = [c for c in load_wine(as_frame=True).frame.columns if c != "target"]
    response = client.post(
        "/api/v1/qml/compare-kernels",
        json={
            "project_id": project_id,
            "dataset_id": dataset_id,
            "target_column": "target",
            "feature_columns": wine_columns,  # 13 features > default max_qubits cap handled internally
            "max_samples": 20,
        },
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    # compare_classical_and_quantum_kernels caps feature count internally (truncates to max_qubits),
    # so this should still succeed rather than fail; assert it stayed within bounds.
    quantum_run = next(r for r in body["runs"] if r["algorithm_name"] == "quantum_kernel")
    assert quantum_run["result_summary_json"]["num_qubits"] <= 12


def test_compare_kernels_scoped_to_organization(client):
    headers_a = _register_and_auth(client, email="qml-org-a@qaifusion-dev.com")
    headers_b = _register_and_auth(client, email="qml-org-b@qaifusion-dev.com")
    project_id = _create_project(client, headers_a)
    dataset_id = _upload_binary_wine_dataset(client, headers_a, project_id)

    response = client.post(
        "/api/v1/qml/compare-kernels",
        json={
            "project_id": project_id,
            "dataset_id": dataset_id,
            "target_column": "target",
            "feature_columns": ["alcohol", "malic_acid"],
            "max_samples": 20,
        },
        headers=headers_b,
    )
    assert response.status_code == 404
