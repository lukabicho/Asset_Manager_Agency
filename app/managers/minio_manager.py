from datetime import timedelta
from io import BytesIO
from urllib.parse import urlparse
from minio import Minio
from minio.error import S3Error
from minio.deleteobjects import DeleteObject

from app.services.image_transformer import ImageTransformer
from app.core.config import settings
from app.core.exceptions import AssetStorageError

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

        # parsed = urlparse(public_url.strip().strip('"').strip("'"))
        # public_url = str(parsed.netloc or parsed.path.rstrip("/"))
        # public_secure = parsed.scheme == "https" if parsed.scheme else secure

        self._client = Minio(
            endpoint=endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure,
        )

        self._signer = Minio(
            endpoint=public_url,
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

    def exists(self, bucket_name: str, object_name: str):
        """Check if an object exists in minio"""
        try:
            self._client.stat_object(bucket_name, object_name)
            return True
        except S3Error:
            return False

    def get_presigned_url(self, bucket_name: str, object_name: str, filename: str | None= None, expires_in: int = 3600):
        """Generate a presigned url to share an object with a bucket"""
        response_headers = None
        if filename:
            response_headers = {
                "response-content-disposition": f'attachment; filename="{filename}"'
            }
        return self._signer.presigned_get_object(
            bucket_name=bucket_name,
            object_name=object_name,
            expires=timedelta(seconds=expires_in),
            response_headers=response_headers
        )

    def delete(self, bucket_name: str, prefix: str):
        if not self._client.bucket_exists(bucket_name):
            return 0

        prefix = f"{prefix.rstrip('/')}/"
        objects = self._client.list_objects(bucket_name, prefix=prefix, recursive=True)
        delete_list = [DeleteObject(obj.object_name) for obj in objects]
        if not delete_list:
             return 0

        errors = list(self._client.remove_objects(bucket_name, delete_list))
        if errors:
            raise AssetStorageError (f"Error deleting objects: {errors}")

        return len(delete_list)