from datetime import datetime, UTC
from fastapi import APIRouter, status, Form, Depends, UploadFile, File

from app.api.deps import get_current_user, get_project_manager, get_redis_manager, get_minio_manager, get_mongo_manager
from app.schemas.asset import AssetMetadataResponse, AssetType, AssetValidation
from app.managers.project_manager import ProjectManager
from app.managers.redis_manager import RedisManager
from app.managers.mongo_manager import MongoManager
from app.managers.minio_manager import MinioManager
from app.models.user import User
from app.core.exceptions import AssetTypeValidationError

router = APIRouter(
    prefix="/agencies/{agency_id}/projects/{project_id}/assets",
    tags=["assets"]
)

@router.post("/", response_model=AssetMetadataResponse, status_code=status.HTTP_201_CREATED)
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

    data = file.file.read()
    if not data:
        raise AssetTypeValidationError (f"Uploaded file is empty")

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