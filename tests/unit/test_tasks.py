"""Unit tests for Celery asset tasks with mocked storage managers."""
import base64
from unittest.mock import MagicMock

from app.schemas.asset import AssetType
from app.tasks.asset_tasks import (
    asset_delete_bulk_task,
    asset_delete_task,
    asset_upload_task,
)


def test_asset_upload_task_decodes_and_stores(monkeypatch):
    mock_minio = MagicMock()
    mock_minio.insert_asset.return_value = ["base", "vertical", "landscape", "square", "portrait"]
    mock_mongo = MagicMock()
    mock_mongo.insert.side_effect = lambda collection, data: data

    monkeypatch.setattr("app.tasks.asset_tasks.get_minio_manager", lambda: mock_minio)
    monkeypatch.setattr("app.tasks.asset_tasks.get_mongo_manager", lambda: mock_mongo)

    raw_bytes = b"fake-png-bytes"
    encoded = base64.b64encode(raw_bytes).decode("ascii")

    result = asset_upload_task(
        asset_id=7,
        agency_id=1,
        project_id=2,
        asset_type="image",
        filename="banner.png",
        content_type="image/png",
        encoded=encoded,
    )

    mock_minio.insert_asset.assert_called_once_with(
        prefix="1/2/assets/7",
        bucket_name="image",
        asset_name="banner.png",
        data=raw_bytes,
        content_type="image/png",
    )
    mock_mongo.insert.assert_called_once()
    assert result["asset_id"] == 7
    assert result["formats"] == ["base", "vertical", "landscape", "square", "portrait"]


def test_asset_delete_task_cleans_minio_and_mongo(monkeypatch):
    mock_minio = MagicMock()
    mock_mongo = MagicMock()

    monkeypatch.setattr("app.tasks.asset_tasks.get_minio_manager", lambda: mock_minio)
    monkeypatch.setattr("app.tasks.asset_tasks.get_mongo_manager", lambda: mock_mongo)

    asset_delete_task(agency_id=1, project_id=2, asset_id=7, asset_type="image")

    mock_minio.delete.assert_called_once_with(bucket_name="image", prefix="1/2/assets/7")
    mock_mongo.delete_one.assert_called_once_with(
        collection="image",
        query={"agency_id": 1, "project_id": 2, "asset_id": 7},
    )


def test_asset_delete_bulk_task_cleans_all_asset_types(monkeypatch):
    mock_minio = MagicMock()
    mock_mongo = MagicMock()

    monkeypatch.setattr("app.tasks.asset_tasks.get_minio_manager", lambda: mock_minio)
    monkeypatch.setattr("app.tasks.asset_tasks.get_mongo_manager", lambda: mock_mongo)

    asset_delete_bulk_task(prefix="1/2/assets", query={"agency_id": 1, "project_id": 2})

    assert mock_minio.delete.call_count == len(AssetType)
    assert mock_mongo.delete_all.call_count == len(AssetType)
