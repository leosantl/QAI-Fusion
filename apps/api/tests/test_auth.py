def _register(client, email="ada@qaifusion-dev.com"):
    return client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "QAI Labs",
            "full_name": "Ada Lovelace",
            "email": email,
            "password": "supersecret123",
        },
    )


def test_register_creates_user_and_returns_tokens(client):
    response = _register(client)
    assert response.status_code == 201
    body = response.json()
    assert "access_token" in body
    assert "refresh_token" in body


def test_register_duplicate_email_is_rejected(client):
    _register(client)
    response = _register(client)
    assert response.status_code == 409


def test_login_with_correct_credentials_succeeds(client):
    _register(client, email="login@qaifusion-dev.com")
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "login@qaifusion-dev.com", "password": "supersecret123"},
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_with_wrong_password_is_rejected(client):
    _register(client, email="wrongpw@qaifusion-dev.com")
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "wrongpw@qaifusion-dev.com", "password": "not-the-password"},
    )
    assert response.status_code == 401


def test_me_requires_valid_token(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 403

    register_response = _register(client, email="me@qaifusion-dev.com")
    token = register_response.json()["access_token"]
    me_response = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert me_response.status_code == 200
    assert me_response.json()["email"] == "me@qaifusion-dev.com"


def test_refresh_token_issues_new_access_token(client):
    register_response = _register(client, email="refresh@qaifusion-dev.com")
    refresh_token = register_response.json()["refresh_token"]

    response = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_refresh_rejects_access_token_used_as_refresh(client):
    register_response = _register(client, email="wrongtype@qaifusion-dev.com")
    access_token = register_response.json()["access_token"]

    response = client.post("/api/v1/auth/refresh", json={"refresh_token": access_token})
    assert response.status_code == 401
