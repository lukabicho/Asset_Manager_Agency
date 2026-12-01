import base64
from datetime import datetime, UTC

from app.api.deps import get_minio_manager, get_mongo_manager
from app.core.celery_app import celery_app
from app.schemas.asset import AssetType

@celery_app.task(name="process_asset_upload")
def asset_upload_task(
        asset_id: int,
        agency_id: int,
        project_id: int,
        asset_type: AssetType,
        filename: str,
        content_type: str,
        encoded: str
):
    minio_manager = get_minio_manager()
    mongo_manager = get_mongo_manager()

    data = base64.b64decode(encoded)
    prefix =f"{agency_id}/{project_id}/assets/{asset_id}"

    stored_formats = minio_manager.insert_asset(
        prefix=prefix,
        bucket_name=asset_type,
        asset_name=filename,
        data=data,
        content_type=content_type,
    )

    metadata = {
        "asset_id": asset_id,
        "agency_id": agency_id,
        "project_id": project_id,
        "asset_type": asset_type,
        "filename": filename,
        "content_type": content_type,
        "formats": stored_formats,
        "created_at": datetime.now(UTC)
    }
    return mongo_manager.insert(collection=asset_type, data=metadata)

@celery_app.task(name="delete_asset")
def asset_delete_task(
        agency_id: int,
        project_id: int,
        asset_id: int,
        asset_type: str
):
    minio_manager = get_minio_manager()
    mongo_manager = get_mongo_manager()

    prefix = f"{agency_id}/{project_id}/assets/{asset_id}"
    minio_manager.delete(bucket_name=asset_type, prefix=prefix)
    mongo_manager.delete_one(
        collection=asset_type,
        query={"agency_id": agency_id, "project_id": project_id, "asset_id": asset_id}
    )

@celery_app.task(name="delete_assets_in_bulk")
def asset_delete_bulk_task(prefix: str, query: dict):
    minio_manager = get_minio_manager()
    mongo_manager = get_mongo_manager()

    for asset_type in AssetType:
        minio_manager.delete(bucket_name=asset_type.value, prefix=prefix)
        mongo_manager.delete_all(collection=asset_type.value, query=query)