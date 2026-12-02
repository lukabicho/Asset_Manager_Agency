"""Integration tests for authentication, JWT rotation, Redis blacklist, and rate limiting."""


def test_register_login_me_refresh_and_logout(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "bob@example.com", "username": "bob", "password": "secretpassword"},
    )
    assert reg.status_code == 201
    assert reg.json()["username"] == "bob"

    dup_email = client.post(
        "/api/v1/auth/register",
        json={"email": "bob@example.com", "username": "bob2", "password": "secretpassword"},
    )
    assert dup_email.status_code == 409

    dup_username = client.post(
        "/api/v1/auth/register",
        json={"email": "bob2@example.com", "username": "bob", "password": "secretpassword"},
    )
    assert dup_username.status_code == 409

    bad_login = client.post(
        "/api/v1/auth/login",
        data={"username": "bob", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401

    login = client.post(
        "/api/v1/auth/login",
        data={"username": "bob", "password": "secretpassword"},
    )
    assert login.status_code == 200
    tokens = login.json()

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "bob@example.com"

    # Refresh rotates and blacklists old refresh token in real Redis
    refreshed = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refreshed.status_code == 200
    reused = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert reused.status_code == 401

    # Logout blacklists new refresh token
    new_refresh = refreshed.json()["refresh_token"]
    logout = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": new_refresh},
        headers={"Authorization": f"Bearer {refreshed.json()['access_token']}"},
    )
    assert logout.status_code == 204
    after_logout = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})
    assert after_logout.status_code == 401


def test_rate_limit_enforced_in_redis(client, auth_headers):
    for _ in range(10):
        resp = client.get("/api/v1/auth/me", headers=auth_headers)
        assert resp.status_code == 200

    limited = client.get("/api/v1/auth/me", headers=auth_headers)
    assert limited.status_code == 429
