import io


def _register_and_auth(client, email="researcher@qaifusion-dev.com"):
    r = client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "QAI Labs",
            "full_name": "Researcher",
            "email": email,
            "password": "supersecret123",
        },
    )
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _create_project(client, headers, name="Wine classification"):
    return client.post("/api/v1/projects", json={"name": name, "description": "d"}, headers=headers)


def test_create_and_list_projects(client):
    headers = _register_and_auth(client)
    r = _create_project(client, headers)
    assert r.status_code == 201
    project_id = r.json()["id"]

    r2 = client.get("/api/v1/projects", headers=headers)
    assert r2.status_code == 200
    assert any(p["id"] == project_id for p in r2.json())


def test_projects_are_isolated_per_organization(client):
    headers_a = _register_and_auth(client, email="org-a@qaifusion-dev.com")
    headers_b = _register_and_auth(client, email="org-b@qaifusion-dev.com")

    created = _create_project(client, headers_a)
    project_id = created.json()["id"]

    r = client.get(f"/api/v1/projects/{project_id}", headers=headers_b)
    assert r.status_code == 404


def test_update_and_delete_project(client):
    headers = _register_and_auth(client, email="crud@qaifusion-dev.com")
    project_id = _create_project(client, headers).json()["id"]

    r = client.patch(
        f"/api/v1/projects/{project_id}", json={"name": "Renamed"}, headers=headers
    )
    assert r.status_code == 200
    assert r.json()["name"] == "Renamed"

    r2 = client.delete(f"/api/v1/projects/{project_id}", headers=headers)
    assert r2.status_code == 204

    r3 = client.get(f"/api/v1/projects/{project_id}", headers=headers)
    assert r3.status_code == 404


def _valid_csv() -> bytes:
    return b"alcohol,malic_acid,target\n13.2,1.78,0\n12.0,2.1,1\n13.5,1.5,0\n"


def test_upload_valid_dataset(client):
    headers = _register_and_auth(client, email="dataset-upload@qaifusion-dev.com")
    project_id = _create_project(client, headers).json()["id"]

    files = {"file": ("wine.csv", io.BytesIO(_valid_csv()), "text/csv")}
    data = {"project_id": project_id, "name": "Wine dataset"}
    r = client.post("/api/v1/datasets/upload", data=data, files=files, headers=headers)
    assert r.status_code == 201
    body = r.json()
    assert body["row_count"] == 3
    assert body["column_count"] == 3
    assert body["is_valid"] is True
    assert body["version_number"] == 1


def test_upload_empty_dataset_is_marked_invalid(client):
    headers = _register_and_auth(client, email="dataset-empty@qaifusion-dev.com")
    project_id = _create_project(client, headers).json()["id"]

    files = {"file": ("empty.csv", io.BytesIO(b""), "text/csv")}
    data = {"project_id": project_id, "name": "Empty dataset"}
    r = client.post("/api/v1/datasets/upload", data=data, files=files, headers=headers)
    assert r.status_code == 201
    assert r.json()["is_valid"] is False


def test_upload_to_other_orgs_project_is_rejected(client):
    headers_a = _register_and_auth(client, email="org-a2@qaifusion-dev.com")
    headers_b = _register_and_auth(client, email="org-b2@qaifusion-dev.com")
    project_id = _create_project(client, headers_a).json()["id"]

    files = {"file": ("wine.csv", io.BytesIO(_valid_csv()), "text/csv")}
    data = {"project_id": project_id, "name": "Wine dataset"}
    r = client.post("/api/v1/datasets/upload", data=data, files=files, headers=headers_b)
    assert r.status_code == 404


def test_get_dataset_and_revalidate(client):
    headers = _register_and_auth(client, email="dataset-get@qaifusion-dev.com")
    project_id = _create_project(client, headers).json()["id"]

    files = {"file": ("wine.csv", io.BytesIO(_valid_csv()), "text/csv")}
    data = {"project_id": project_id, "name": "Wine dataset"}
    upload_response = client.post(
        "/api/v1/datasets/upload", data=data, files=files, headers=headers
    )
    dataset_id = upload_response.json()["dataset_id"]

    get_response = client.get(f"/api/v1/datasets/{dataset_id}", headers=headers)
    assert get_response.status_code == 200
    assert get_response.json()["name"] == "Wine dataset"
    assert len(get_response.json()["versions"]) == 1

    validate_response = client.post(
        f"/api/v1/datasets/{dataset_id}/validate", headers=headers
    )
    assert validate_response.status_code == 200
    assert validate_response.json()["is_valid"] is True


def test_list_datasets_for_project(client):
    headers = _register_and_auth(client, email="dataset-list@qaifusion-dev.com")
    project_id = _create_project(client, headers).json()["id"]

    files = {"file": ("wine.csv", io.BytesIO(_valid_csv()), "text/csv")}
    data = {"project_id": project_id, "name": "Wine dataset"}
    client.post("/api/v1/datasets/upload", data=data, files=files, headers=headers)

    files2 = {"file": ("other.csv", io.BytesIO(_valid_csv()), "text/csv")}
    data2 = {"project_id": project_id, "name": "Other dataset"}
    client.post("/api/v1/datasets/upload", data=data2, files=files2, headers=headers)

    r = client.get(f"/api/v1/datasets?project_id={project_id}", headers=headers)
    assert r.status_code == 200
    names = {d["name"] for d in r.json()}
    assert names == {"Wine dataset", "Other dataset"}
    assert all(len(d["versions"]) == 1 for d in r.json())


def test_list_datasets_scoped_to_organization(client):
    headers_a = _register_and_auth(client, email="dataset-list-a@qaifusion-dev.com")
    headers_b = _register_and_auth(client, email="dataset-list-b@qaifusion-dev.com")
    project_id = _create_project(client, headers_a).json()["id"]

    r = client.get(f"/api/v1/datasets?project_id={project_id}", headers=headers_b)
    assert r.status_code == 404


def test_upload_new_version_of_existing_dataset(client):
    headers = _register_and_auth(client, email="dataset-version@qaifusion-dev.com")
    project_id = _create_project(client, headers).json()["id"]

    files = {"file": ("wine.csv", io.BytesIO(_valid_csv()), "text/csv")}
    data = {"project_id": project_id, "name": "Wine dataset"}
    first = client.post("/api/v1/datasets/upload", data=data, files=files, headers=headers)
    dataset_id = first.json()["dataset_id"]
    assert first.json()["version_number"] == 1

    more_rows = _valid_csv() + b"13.0,1.9,1\n"
    files2 = {"file": ("wine_v2.csv", io.BytesIO(more_rows), "text/csv")}
    data2 = {"project_id": project_id, "name": "Wine dataset", "dataset_id": dataset_id}
    second = client.post("/api/v1/datasets/upload", data=data2, files=files2, headers=headers)
    assert second.status_code == 201
    assert second.json()["dataset_id"] == dataset_id
    assert second.json()["version_number"] == 2
    assert second.json()["row_count"] == 4
