from io import BytesIO
from urllib.parse import urlparse
from minio import Minio

from app.services.image_transformer import ImageTransformer
from app.core.config import settings

class MinioManager:
    FORMAT = {
        "base": ImageTransformer.base,
        "vertical": ImageTransformer.vertical,
        "landscape": ImageTransformer.landscape,
        "square": ImageTransformer.square,
        "portrait": ImageTransformer.portrait,
    }

    def __init__(
            self,
            endpoint: str = settings.MINIO_ENDPOINT,
            public_url: str = settings.MINIO_URL,
            access_key: str = settings.MINIO_ROOT_USER,
            secret_key: str = settings.MINIO_ROOT_PASSWORD,
            secure: bool = settings.MINIO_SECURE,
    ):
        self._client = Minio(
            endpoint=endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure,
        )

        self._signer = Minio(
            endpoint=endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure,
            region="us-east-1"
        )

    def _ensure_bucket(self, bucket_name: str):
        """Check and create a bucket if it doesn't exist"""
        if not self._client.bucket_exists(bucket_name):
            self._client.make_bucket(bucket_name)

    def insert_asset(
            self,
            prefix: str,
            bucket_name: str,
            asset_name: str,
            data: bytes,
            content_type: str,
            # generate_variants: bool = False,
    ):
        """upload assets to minio"""
        self._ensure_bucket(bucket_name)

        if content_type.startswith("image/"):
            transforms = self.FORMAT
        else:
            transforms = {"base": ImageTransformer.base}

        stored_formats: list[str] = []
        for format_name, transform_fn in transforms.items():
            transformed_bytes = transform_fn(data)
            object_name = f"{prefix}/{format_name}/{asset_name}"
            self._client.put_object(
                bucket_name = bucket_name,
                object_name = object_name,
                data = BytesIO(transformed_bytes),
                length = len(transformed_bytes),
                content_type = content_type,
            )
            stored_formats.append(format_name)

        return stored_formats