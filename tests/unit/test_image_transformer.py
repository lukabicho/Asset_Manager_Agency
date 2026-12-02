"""Unit tests for Pillow image transformations."""
from io import BytesIO
from PIL import Image
import pytest

from app.services.image_transformer import ImageTransformer


@pytest.fixture()
def sample_png_bytes() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (64, 64), color=(255, 0, 0)).save(buf, format="PNG")
    return buf.getvalue()


def _dimensions(data: bytes) -> tuple[int, int]:
    with Image.open(BytesIO(data)) as img:
        return img.size


def test_base_returns_original_bytes(sample_png_bytes):
    assert ImageTransformer.base(sample_png_bytes) == sample_png_bytes


def test_vertical_resize(sample_png_bytes):
    assert _dimensions(ImageTransformer.vertical(sample_png_bytes)) == (1080, 1920)


def test_landscape_resize(sample_png_bytes):
    assert _dimensions(ImageTransformer.landscape(sample_png_bytes)) == (1920, 1080)


def test_square_resize(sample_png_bytes):
    assert _dimensions(ImageTransformer.square(sample_png_bytes)) == (1080, 1080)


def test_portrait_resize(sample_png_bytes):
    assert _dimensions(ImageTransformer.portrait(sample_png_bytes)) == (1080, 1350)
