from datetime import datetime
from enum import Enum
from pydantic import BaseModel, field_validator, model_validator

from app.core.exceptions import AssetTypeValidationError

class AssetType(str, Enum):
    """Enum representing asset type."""
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"


class ValidImageFormats(str, Enum):
    base = "base"
    vertical = "vertical"
    landscape = "landscape"
    square = "square"
    portrait = "portrait"

ALLOWED_PREFIXES = {
    AssetType.IMAGE: "image/",
    AssetType.VIDEO: "video/",
    AssetType.AUDIO: "audio/",
}

class AssetValidation(BaseModel):
    asset_type: AssetType
    filename: str
    content_type: str

    @model_validator(mode="after")
    def check_content_type_matches_asset_type(self):
        """Validates that uploaded files are one of accepted AssetTypes(IMAGE, VIDEO, AUDIO)."""
        allowed = ALLOWED_PREFIXES[self.asset_type]
        if not self.content_type.startswith(allowed):
            raise AssetTypeValidationError(
                f"Content Type '{self.content_type}' is invalid, it must be {self.asset_type.value}"
            )
        return self

class AssetDownload(BaseModel):
    asset_type: AssetType
    format: str = "base"

    @model_validator(mode="after")
    def check_format_for_asset_type(self):
        """Validates that asset formats matches one of the supported formats."""
        if self.asset_type == AssetType.IMAGE:
            if self.format not in ValidImageFormats:
                raise AssetTypeValidationError(f"Format must be one of {ValidImageFormats}")
        elif self.format != "base":
            raise AssetTypeValidationError(f"Non-image assets only support 'base' format")
        return self

class AssetQueuedResponse(BaseModel):
    asset_id: int
    agency_id: int
    project_id: int
    asset_type: AssetType
    filename: str
    status: str = "processing"


class AssetMetadataResponse(BaseModel):
    asset_id: int
    agency_id: int
    project_id: int
    asset_type: AssetType
    filename: str
    content_type: str
    formats: list[str]
    created_at: datetime


class AssetDownloadResponse(BaseModel):
    asset_id: int
    format: str
    download_url: str