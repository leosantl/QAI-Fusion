def _register_and_auth(client, email="quantum@qaifusion-dev.com"):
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
        "/api/v1/projects", json={"name": "Quantum Lab"}, headers=headers
    ).json()["id"]


def test_list_backends(client):
    headers = _register_and_auth(client)
    response = client.get("/api/v1/quantum/backends", headers=headers)
    assert response.status_code == 200
    names = {b["name"] for b in response.json()}
    assert "aer_simulator" in names
    sim = next(b for b in response.json() if b["name"] == "aer_simulator")
    assert sim["available"] is True
    hw = next(b for b in response.json() if b["kind"] == "hardware")
    assert hw["available"] is False


def test_create_bell_circuit_from_template(client):
    headers = _register_and_auth(client, email="bell@qaifusion-dev.com")
    project_id = _create_project(client, headers)

    response = client.post(
        "/api/v1/quantum/circuits",
        json={"project_id": project_id, "name": "Bell state", "template": "bell"},
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["num_qubits"] == 2
    assert body["depth"] == 3  # H, CX, measure
    assert body["gate_count"] == 4  # H + CX + 2x measure (count_ops counts per-qubit measure ops)


def test_execute_bell_circuit_yields_correlated_outcomes(client):
    headers = _register_and_auth(client, email="bell-exec@qaifusion-dev.com")
    project_id = _create_project(client, headers)
    circuit_id = client.post(
        "/api/v1/quantum/circuits",
        json={"project_id": project_id, "name": "Bell state", "template": "bell"},
        headers=headers,
    ).json()["id"]

    response = client.post(
        f"/api/v1/quantum/circuits/{circuit_id}/execute",
        json={"shots": 500},
        headers=headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "COMPLETED"
    counts = body["counts_json"]
    assert sum(counts.values()) == 500
    # Bell state must only ever yield 00 or 11 (no 01/10 cross terms).
    assert set(counts.keys()) <= {"00", "11"}


def test_execute_ghz_circuit_with_params(client):
    headers = _register_and_auth(client, email="ghz@qaifusion-dev.com")
    project_id = _create_project(client, headers)
    circuit_id = client.post(
        "/api/v1/quantum/circuits",
        json={
            "project_id": project_id,
            "name": "GHZ-4",
            "template": "ghz",
            "template_params": {"num_qubits": 4},
        },
        headers=headers,
    ).json()["id"]

    response = client.post(
        f"/api/v1/quantum/circuits/{circuit_id}/execute",
        json={"shots": 300},
        headers=headers,
    )
    body = response.json()
    assert body["status"] == "COMPLETED"
    assert set(body["counts_json"].keys()) <= {"0000", "1111"}


def test_create_custom_circuit_definition(client):
    headers = _register_and_auth(client, email="custom@qaifusion-dev.com")
    project_id = _create_project(client, headers)

    definition = {
        "num_qubits": 1,
        "gates": [{"name": "x", "qubits": [0]}],
        "measure_all": True,
    }
    response = client.post(
        "/api/v1/quantum/circuits",
        json={"project_id": project_id, "name": "X flip", "definition": definition},
        headers=headers,
    )
    assert response.status_code == 201
    circuit_id = response.json()["id"]

    exec_response = client.post(
        f"/api/v1/quantum/circuits/{circuit_id}/execute",
        json={"shots": 100},
        headers=headers,
    )
    assert exec_response.json()["counts_json"] == {"1": 100}


def test_invalid_gate_name_is_rejected_at_creation(client):
    headers = _register_and_auth(client, email="invalid-gate@qaifusion-dev.com")
    project_id = _create_project(client, headers)

    definition = {"num_qubits": 1, "gates": [{"name": "not_a_gate", "qubits": [0]}]}
    response = client.post(
        "/api/v1/quantum/circuits",
        json={"project_id": project_id, "name": "Bad", "definition": definition},
        headers=headers,
    )
    assert response.status_code == 422


def test_circuits_are_isolated_per_organization(client):
    headers_a = _register_and_auth(client, email="circ-org-a@qaifusion-dev.com")
    headers_b = _register_and_auth(client, email="circ-org-b@qaifusion-dev.com")
    project_id = _create_project(client, headers_a)
    circuit_id = client.post(
        "/api/v1/quantum/circuits",
        json={"project_id": project_id, "name": "Bell", "template": "bell"},
        headers=headers_a,
    ).json()["id"]

    response = client.get(f"/api/v1/quantum/circuits/{circuit_id}", headers=headers_b)
    assert response.status_code == 404


def test_requesting_too_many_qubits_fails_validation(client):
    headers = _register_and_auth(client, email="too-many-qubits@qaifusion-dev.com")
    project_id = _create_project(client, headers)

    response = client.post(
        "/api/v1/quantum/circuits",
        json={
            "project_id": project_id,
            "name": "Too big",
            "template": "superposition",
            "template_params": {"num_qubits": 30},
        },
        headers=headers,
    )
    # Circuit can be created (definition is valid); execution should fail
    # cleanly once it exceeds the configured simulator limit.
    assert response.status_code == 201
    circuit_id = response.json()["id"]
    exec_response = client.post(
        f"/api/v1/quantum/circuits/{circuit_id}/execute",
        json={"shots": 10},
        headers=headers,
    )
    body = exec_response.json()
    assert body["status"] == "FAILED"
    assert "limite" in body["error_message"].lower()
