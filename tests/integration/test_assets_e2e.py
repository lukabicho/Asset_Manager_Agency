"""End-to-end integration tests for asset upload, listing, presigned download, and delete."""
from app.core.config import settings


def _create_agency_and_project(client, auth_headers) -> tuple[int, int]:
    agency_id = client.post("/api/v1/agencies/", json={"name": "MediaHouse"}, headers=auth_headers).json()["id"]
    project_id = client.post(
        f"/api/v1/agencies/{agency_id}/projects/",
        json={"name": "Launch"},
        headers=auth_headers,
    ).json()["id"]
    return agency_id, project_id


def test_asset_full_lifecycle_e2e(client, auth_headers, sample_png_bytes, test_minio):
    agency_id, project_id = _create_agency_and_project(client, auth_headers)

    try:
        # 1. Upload image -> 202 Accepted (runs Celery task eagerly into real MinIO + Mongo)
        upload = client.post(
            f"/api/v1/agencies/{agency_id}/projects/{project_id}/assets",
            data={"asset_type": "image"},
            files={"file": ("banner.png", sample_png_bytes, "image/png")},
            headers=auth_headers,
        )
        assert upload.status_code == 202
        body = upload.json()
        assert body["status"] == "processing"
        asset_id = body["asset_id"]

        # 2. List project and agency assets from real MongoDB
        proj_assets = client.get(
            f"/api/v1/agencies/{agency_id}/projects/{project_id}/assets",
            headers=auth_headers,
        )
        assert proj_assets.status_code == 200
        assert len(proj_assets.json()) == 1
        assert set(proj_assets.json()[0]["formats"]) == {
            "base",
            "vertical",
            "landscape",
            "square",
            "portrait",
        }

        agency_assets = client.get(f"/api/v1/agencies/{agency_id}/assets", headers=auth_headers)
        assert agency_assets.status_code == 200
        assert len(agency_assets.json()) == 1

        # 3. Pre-signed download URL for a generated variant
        dl = client.get(
            f"/api/v1/agencies/{agency_id}/projects/{project_id}/assets/{asset_id}/download",
            params={"asset_type": "image", "format_type": "square"},
            headers=auth_headers,
        )
        assert dl.status_code == 200
        assert f"/{agency_id}/{project_id}/assets/{asset_id}/square/banner.png" in dl.json()["download_url"]
        assert "X-Amz-Signature=" in dl.json()["download_url"]

        # 4. Delete asset -> 204 & removes objects from real MinIO and doc from real MongoDB
        deleted = client.delete(
            f"/api/v1/agencies/{agency_id}/projects/{project_id}/assets/{asset_id}",
            params={"asset_type": "image"},
            headers=auth_headers,
        )
        assert deleted.status_code == 204
        assert not test_minio.exists("image", f"{agency_id}/{project_id}/assets/{asset_id}/base/banner.png")

        after_delete = client.get(
            f"/api/v1/agencies/{agency_id}/projects/{project_id}/assets",
            headers=auth_headers,
        )
        assert after_delete.json() == []
    finally:
        test_minio.delete(bucket_name="image", prefix=f"{agency_id}")


def test_asset_upload_validation_errors(client, auth_headers):
    agency_id, project_id = _create_agency_and_project(client, auth_headers)

    # Mismatched MIME -> 422
    bad_mime = client.post(
        f"/api/v1/agencies/{agency_id}/projects/{project_id}/assets",
        data={"asset_type": "image"},
        files={"file": ("clip.mp4", b"fake-mp4", "video/mp4")},
        headers=auth_headers,
    )
    assert bad_mime.status_code == 422

    # Empty file -> 422
    empty = client.post(
        f"/api/v1/agencies/{agency_id}/projects/{project_id}/assets",
        data={"asset_type": "image"},
        files={"file": ("empty.png", b"", "image/png")},
        headers=auth_headers,
    )
    assert empty.status_code == 422

    # Oversized file -> 413
    too_big = client.post(
        f"/api/v1/agencies/{agency_id}/projects/{project_id}/assets",
        data={"asset_type": "image"},
        files={"file": ("huge.png", b"x" * (settings.MAX_UPLOAD_SIZE_BYTES + 1), "image/png")},
        headers=auth_headers,
    )
    assert too_big.status_code == 413
