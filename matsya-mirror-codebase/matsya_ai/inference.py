"""
Matsya AI — Inference helpers
  load_model(checkpoint_path) → MatsyaAI
  run_tryon(person_b64, garment_b64) → result_b64
"""
from pathlib import Path
from PIL import Image
from rembg import remove

from .model import MatsyaAI
from .utils import b64_to_image, image_to_b64, resize_to

_CACHED: dict[str, MatsyaAI] = {}


def load_model(checkpoint_path: str | None = None) -> MatsyaAI:
    key = checkpoint_path or "__fresh__"
    if key in _CACHED:
        return _CACHED[key]

    model = MatsyaAI()
    if checkpoint_path and Path(checkpoint_path).exists():
        model.load(checkpoint_path)
        print(f"[matsya] loaded checkpoint: {checkpoint_path}")
    else:
        print("[matsya] no checkpoint — using fresh weights")

    _CACHED[key] = model
    return model


def _preprocess_person(img: Image.Image) -> Image.Image:
    """Resize to working resolution."""
    return resize_to(img.convert("RGB"), 768, 1024)


def _preprocess_garment(img: Image.Image) -> Image.Image:
    """Remove background then resize."""
    no_bg = remove(img.convert("RGBA"))
    rgb   = Image.new("RGB", no_bg.size, (255, 255, 255))
    rgb.paste(no_bg, mask=no_bg.split()[3])
    return resize_to(rgb, 768, 1024)


def run_tryon(person_b64: str, garment_b64: str,
              checkpoint: str | None = None) -> str:
    model   = load_model(checkpoint)
    person  = _preprocess_person(_decode(person_b64))
    garment = _preprocess_garment(_decode(garment_b64))
    result  = model.forward(person, garment)
    return image_to_b64(resize_to(result, 768, 1024))


def _decode(b64: str) -> Image.Image:
    return b64_to_image(b64)
