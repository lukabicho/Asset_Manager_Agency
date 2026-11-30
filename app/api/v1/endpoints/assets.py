from datetime import datetime, UTC
from fastapi import APIRouter, status, Form, Depends, UploadFile, File
from fastapi.responses import RedirectResponse

from app.api.deps import get_current_user, get_project_manager, get_redis_manager, get_minio_manager, get_mongo_manager, get_agency_manager
from app.schemas.asset import AssetMetadataResponse, AssetType, AssetValidation, AssetDownload, AssetDownloadResponse, ValidImageFormats
from app.managers.project_manager import ProjectManager
from app.managers.redis_manager import RedisManager
from app.managers.mongo_manager import MongoManager
from app.managers.minio_manager import MinioManager
from app.managers.agency_manager import AgencyManager
from app.models.user import User
from app.core.exceptions import AssetTypeValidationError, AssetNotFoundError, FileTooLargeError
from app.core.config import settings

router = APIRouter(
    prefix="",
    tags=["assets"]
)

@router.post("/agencies/{agency_id}/projects/{project_id}/assets", response_model=AssetMetadataResponse, status_code=status.HTTP_201_CREATED)
def create_asset(
        agency_id: int,
        project_id: int,
        asset_type: AssetType = Form(...),
        file: UploadFile = File(...),
        current_user: User = Depends(get_current_user),
        project_manager: ProjectManager = Depends(get_project_manager),
        redis_manager: RedisManager = Depends(get_redis_manager),
        mongo_manager: MongoManager = Depends(get_mongo_manager),
        minio_manager: MinioManager = Depends(get_minio_manager),
):
    """Creates a new asset in the bucket"""
    project_manager.project_owner_validation(
        agency_id=agency_id,
        project_id=project_id,
        owner_id=current_user.id,
    )

    validated = AssetValidation(
        asset_type=asset_type,
        filename=file.filename or "",
        content_type=file.content_type or "",
    )

    max_bytes = settings.MAX_UPLOAD_SIZE_BYTES

    data = file.file.read(max_bytes + 1)
    if not data:
        raise AssetTypeValidationError (f"Uploaded file is empty")
    if len(data) > max_bytes:
        raise FileTooLargeError(f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB")

    asset_id = redis_manager.next_asset_id()
    prefix = f"{agency_id}/{project_id}/assets/{asset_id}"

    stored_format = minio_manager.insert_asset(
        prefix=prefix,
        bucket_name=validated.asset_type.value,
        asset_name=validated.filename,
        data=data,
        content_type=validated.content_type,
    )

    metadata = {
        "asset_id": asset_id,
        "agency_id": agency_id,
        "project_id": project_id,
        "asset_type": validated.asset_type.value,
        "filename": validated.filename,
        "content_type": validated.content_type,
        "formats": stored_format,
        "created_at": datetime.now(UTC)
    }

    return mongo_manager.insert(collection=validated.asset_type.value, data=metadata)

@router.get("/agencies/{agency_id}/projects/{project_id}/assets", response_model=list[AssetMetadataResponse])
def list_project_assets(
        agency_id: int,
        project_id: int,
        asset_type: AssetType | None = None,
        current_user: User = Depends(get_current_user),
        project_manager: ProjectManager = Depends(get_project_manager),
        mongo_manager: MongoManager = Depends(get_mongo_manager),
):
    """List all assets in the bucket"""
    project_manager.project_owner_validation(
        agency_id=agency_id,
        project_id=project_id,
        owner_id=current_user.id,
    )
    collections = [asset_type.value] if asset_type else [asset.value for asset in AssetType]
    return mongo_manager.get_collections(collections=collections, query={"agency_id": agency_id, "project_id": project_id})

@router.get("/agencies/{agency_id}/assets", response_model=list[AssetMetadataResponse])
def list_agency_assets(
        agency_id: int,
        asset_type: AssetType | None = None,
        current_user: User = Depends(get_current_user),
        agency_manager: AgencyManager = Depends(get_agency_manager),
        mongo_manager: MongoManager = Depends(get_mongo_manager)
):
    agency_manager.agency_owner_validation(
        agency_id=agency_id,
        owner_id=current_user.id,
    )
    collections = [asset_type.value] if asset_type else [asset.value for asset in AssetType]
    return mongo_manager.get_collections(collections=collections, query={"agency_id": agency_id})

@router.get("/agencies/{agency_id}/projects/{project_id}/assets/{asset_id}/download", response_model=AssetDownloadResponse)
def download_asset(
        agency_id: int,
        project_id: int,
        asset_id: int,
        asset_type: AssetType,
        format_type: ValidImageFormats,
        redirect: bool = False,
        current_user: User = Depends(get_current_user),
        project_manager: ProjectManager = Depends(get_project_manager),
        mongo_manager: MongoManager = Depends(get_mongo_manager),
        minio_manager: MinioManager = Depends(get_minio_manager)
):
    project_manager.project_owner_validation(
        agency_id=agency_id,
        project_id=project_id,
        owner_id=current_user.id,
    )

    validated = AssetDownload(asset_type=asset_type, format=format_type)

    ast = mongo_manager.get_one(collection=validated.asset_type.value, query={"agency_id": agency_id, "project_id": project_id, "asset_id": asset_id})
    if not ast:
        raise AssetNotFoundError(f"Asset {asset_id} not found")

    object_name = f"{agency_id}/{project_id}/assets/{asset_id}/{validated.format}/{ast['filename']}"
    if not minio_manager.exists(bucket_name=validated.asset_type.value, object_name=object_name):
        raise AssetNotFoundError(f"Asset file for format '{validated.format}' not found in storage")

    download_url = minio_manager.get_presigned_url(bucket_name=validated.asset_type.value, object_name=object_name, filename=ast['filename'])

    if redirect:
        return RedirectResponse(url=download_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)

    return AssetDownloadResponse(asset_id=asset_id, format=validated.format,download_url=download_url)

@router.delete("/agencies/{agency_id}/projects/{project_id}/assets/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_asset(
        agency_id: int,
        project_id: int,
        asset_id: int,
        asset_type: AssetType,
        current_user: User = Depends(get_current_user),
        project_manager: ProjectManager = Depends(get_project_manager),
        mongo_manager: MongoManager = Depends(get_mongo_manager),
        minio_manager: MinioManager = Depends(get_minio_manager)
):
    project_manager.project_owner_validation(
        agency_id=agency_id,
        project_id=project_id,
        owner_id=current_user.id,
    )

    query = {"agency_id": agency_id, "project_id": project_id, "asset_id": asset_id}
    if not mongo_manager.exists(collection=asset_type.value, query=query):
        raise AssetNotFoundError(f"Asset {asset_id} not found")
    prefix = f"{agency_id}/{project_id}/assets/{asset_id}"
    minio_manager.delete(bucket_name=asset_type.value, prefix=prefix)
    mongo_manager.delete_one(collection=asset_type.value, query=query)
