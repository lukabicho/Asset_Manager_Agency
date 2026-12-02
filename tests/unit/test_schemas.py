"""Unit tests for Pydantic schemas and custom validators."""
import pytest
from pydantic import ValidationError

from app.core.exceptions import AssetTypeValidationError
from app.schemas.agency import AgencyCreate
from app.schemas.asset import AssetDownload, AssetType, AssetValidation, ValidImageFormats
from app.schemas.user import UserCreate


def test_asset_validation_accepts_matching_mime():
    validated = AssetValidation(
        asset_type=AssetType.IMAGE,
        filename="banner.png",
        content_type="image/png",
    )
    assert validated.asset_type == AssetType.IMAGE
    assert validated.filename == "banner.png"


def test_asset_validation_rejects_mismatched_mime():
    with pytest.raises(AssetTypeValidationError):
        AssetValidation(
            asset_type=AssetType.IMAGE,
            filename="clip.mp4",
            content_type="video/mp4",
        )


def test_asset_download_accepts_all_valid_image_formats():
    for fmt in ValidImageFormats:
        dl = AssetDownload(asset_type=AssetType.IMAGE, format=fmt)
        assert dl.format == fmt.value


def test_asset_download_rejects_invalid_image_format():
    with pytest.raises(AssetTypeValidationError):
        AssetDownload(asset_type=AssetType.IMAGE, format="ultrawide")


def test_asset_download_rejects_non_base_format_for_video_and_audio():
    with pytest.raises(AssetTypeValidationError):
        AssetDownload(asset_type=AssetType.VIDEO, format="square")
    with pytest.raises(AssetTypeValidationError):
        AssetDownload(asset_type=AssetType.AUDIO, format="portrait")


def test_asset_download_accepts_base_format_for_non_image():
    dl = AssetDownload(asset_type=AssetType.VIDEO, format="base")
    assert dl.format == "base"


def test_user_create_rejects_short_password_and_invalid_email():
    with pytest.raises(ValidationError):
        UserCreate(email="not-an-email", username="alice", password="strongpassword")
    with pytest.raises(ValidationError):
        UserCreate(email="alice@example.com", username="alice", password="123")


def test_agency_create_rejects_empty_name():
    with pytest.raises(ValidationError):
        AgencyCreate(name="")
