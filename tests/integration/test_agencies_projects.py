"""Integration tests for Agency & Project CRUD, ownership isolation, and constraints."""


def test_agency_and_project_crud_and_constraints(client, auth_headers):
    # Create agency
    agency_resp = client.post("/api/v1/agencies/", json={"name": "Acme"}, headers=auth_headers)
    assert agency_resp.status_code == 201
    agency_id = agency_resp.json()["id"]

    # Update agency
    updated = client.patch(
        f"/api/v1/agencies/{agency_id}",
        json={"name": "Acme Studio"},
        headers=auth_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Acme Studio"

    # List agencies
    listed = client.get("/api/v1/agencies/", headers=auth_headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    # Create project
    proj = client.post(
        f"/api/v1/agencies/{agency_id}/projects/",
        json={"name": "Campaign"},
        headers=auth_headers,
    )
    assert proj.status_code == 200
    project_id = proj.json()["id"]

    # Duplicate project name in same agency -> 409 Conflict
    dup_proj = client.post(
        f"/api/v1/agencies/{agency_id}/projects/",
        json={"name": "Campaign"},
        headers=auth_headers,
    )
    assert dup_proj.status_code == 409

    # Another user cannot access this agency -> 404 Not Found
    client.post(
        "/api/v1/auth/register",
        json={"email": "eve@example.com", "username": "eve", "password": "strongpassword"},
    )
    eve_token = client.post(
        "/api/v1/auth/login",
        data={"username": "eve", "password": "strongpassword"},
    ).json()["access_token"]
    eve_headers = {"Authorization": f"Bearer {eve_token}"}

    forbidden = client.get(f"/api/v1/agencies/{agency_id}/projects/", headers=eve_headers)
    assert forbidden.status_code == 404

    # Delete project and agency -> 204
    assert client.delete(f"/api/v1/agencies/{agency_id}/projects/{project_id}", headers=auth_headers).status_code == 204
    assert client.delete(f"/api/v1/agencies/{agency_id}", headers=auth_headers).status_code == 204
