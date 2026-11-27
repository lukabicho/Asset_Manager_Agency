"""Resizes images to different sizes"""
from io import BytesIO
from PIL import Image, ImageFilter


class ImageTransformer:
    @staticmethod
    def _resize(data: bytes, size: tuple[int, int]) -> bytes:
        img = Image.open(BytesIO(data)).resize(size, Image.Resampling.LANCZOS)
        out = BytesIO()
        img.save(out, format="PNG")
        return out.getvalue()

    @staticmethod
    def base(data: bytes) -> bytes:
        return data

    @staticmethod
    def vertical(data: bytes) -> bytes:
        return ImageTransformer._resize(data, (1080, 1920))

    @staticmethod
    def landscape(data: bytes) -> bytes:
        return ImageTransformer._resize(data, (1920, 1080))

    @staticmethod
    def square(data: bytes) -> bytes:
        return ImageTransformer._resize(data, (1080, 1080))

    @staticmethod
    def portrait(data: bytes) -> bytes:
        img = Image.open(BytesIO(data)).resize((1080, 1350), Image.Resampling.LANCZOS)
        img = img.filter(ImageFilter.SMOOTH)
        out = BytesIO()
        img.save(out, format="PNG")
        return out.getvalue()


