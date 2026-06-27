"""Shared utilities for Matsya AI — image I/O and preprocessing."""
import base64, io
from PIL import Image


def b64_to_image(b64: str) -> Image.Image:
    if b64.startswith("data:"):
        b64 = b64.split(",", 1)[1]
    return Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")


def image_to_b64(img: Image.Image, fmt: str = "JPEG") -> str:
    buf = io.BytesIO()
    img.save(buf, format=fmt, quality=95)
    return base64.b64encode(buf.getvalue()).decode()


def resize_to(img: Image.Image, w: int = 768, h: int = 1024) -> Image.Image:
    return img.resize((w, h), Image.LANCZOS)


def pil_to_tensor(img: Image.Image):
    """HxWxC uint8 → CHW float32 in [0,1]."""
    import numpy as np
    arr = np.array(img, dtype="float32") / 255.0
    return arr.transpose(2, 0, 1)          # CHW


def tensor_to_pil(t) -> Image.Image:
    """CHW float32 [0,1] → PIL."""
    import numpy as np
    arr = (t.transpose(1, 2, 0).clip(0, 1) * 255).astype("uint8")
    return Image.fromarray(arr)
