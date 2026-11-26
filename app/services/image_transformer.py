"""Resizes images to different sizes"""
from io import BytesIO
from PIL import Image, ImageFilter


class ImageTransformer:
    @staticmethod
    def base(data: bytes, img_format: str) -> bytes:
        return data

    @staticmethod
    def vertical(data: bytes, img_format: str) -> bytes:
        return ImageTransformer._resize(data, (1080, 1920), img_format)

    @staticmethod
    def landscape(data: bytes, img_format: str) -> bytes:
        return ImageTransformer._resize(data, (1920, 1080), img_format)

    @staticmethod
    def square(data: bytes, img_format: str) -> bytes:
        return ImageTransformer._resize(data, (1080, 1080), img_format)

    @staticmethod
    def portrait(data: bytes, img_format: str) -> bytes:
        img = Image.open(BytesIO(data)).resize((1080, 1350), Image.Resampling.LANCZOS)
        img = img.filter(ImageFilter.SMOOTH)
        out = BytesIO()
        img.save(out, format=img_format)
        return out.getvalue()

    @staticmethod
    def _resize(data: bytes, size: tuple[int, int], img_format: str) -> bytes:
        img = Image.open(BytesIO(data)).resize(size, Image.Resampling.LANCZOS)
        out = BytesIO()
        img.save(out, format=img_format)
        return out.getvalue()