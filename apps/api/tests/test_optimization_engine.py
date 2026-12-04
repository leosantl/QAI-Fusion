def _register_and_auth(client, email="opt@qaifusion-dev.com"):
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
        "/api/v1/projects", json={"name": "Optimization Lab"}, headers=headers
    ).json()["id"]


def test_maxcut_on_odd_cycle_finds_known_optimum(client):
    headers = _register_and_auth(client, email="maxcut-cycle@qaifusion-dev.com")
    project_id = _create_project(client, headers)

    # 5-node cycle: max-cut is known to be 4 (an odd cycle can't be fully bipartitioned).
    response = client.post(
        "/api/v1/optimization/maxcut",
        json={
            "project_id": project_id,
            "num_nodes": 5,
            "edges": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 0]],
            "reps": 2,
            "shots": 1024,
            "max_iterations": 80,
            "random_seed": 42,
        },
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["classical_run"]["status"] == "COMPLETED"
    assert body["classical_run"]["result_summary_json"]["cut_value"] == 4
    assert body["qaoa_run"]["status"] == "COMPLETED"
    assert body["qaoa_run"]["backend_type"] == "quantum_simulator"
    assert body["approximation_ratio"] is not None
    assert 0.0 < body["approximation_ratio"] <= 1.0


def test_maxcut_with_self_loop_edge_fails_gracefully(client):
    headers = _register_and_auth(client, email="maxcut-invalid@qaifusion-dev.com")
    project_id = _create_project(client, headers)

    response = client.post(
        "/api/v1/optimization/maxcut",
        json={
            "project_id": project_id,
            "num_nodes": 3,
            "edges": [[0, 0]],
        },
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["classical_run"]["status"] == "FAILED"
    assert body["qaoa_run"]["status"] == "CANCELLED"
    assert body["approximation_ratio"] is None


def test_maxcut_runs_are_scoped_to_organization(client):
    headers_a = _register_and_auth(client, email="maxcut-org-a@qaifusion-dev.com")
    headers_b = _register_and_auth(client, email="maxcut-org-b@qaifusion-dev.com")
    project_id = _create_project(client, headers_a)

    response = client.post(
        "/api/v1/optimization/maxcut",
        json={"project_id": project_id, "num_nodes": 3, "edges": [[0, 1], [1, 2]]},
        headers=headers_b,
    )
    assert response.status_code == 404
