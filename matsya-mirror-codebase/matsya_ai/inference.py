"""
Matsya AI — GAN inference pipeline
Step 1: Extract body pose (mediapipe)
Step 2: Warp garment to body shape (TPS)
Step 3: Generate try-on (U-Net GAN or numpy fallback)
Step 4: Blend + upsample to 768×1024
"""
import time
from pathlib import Path

import numpy as np
from PIL import Image

from .utils import b64_to_image, image_to_b64, resize_to
from .model import load_checkpoint
from .warp  import warp_garment

INFER_W = INFER_H = 256          # GAN inference resolution
OUT_W, OUT_H      = 768, 1024    # final output size

_CKPT_DIR    = Path(__file__).parent / "checkpoints"
_GAN_CKPT    = _CKPT_DIR / "matsya_gan_final.pkl"
_INDIAN_CKPT = _CKPT_DIR / "matsya_indian_final.pkl"
_BASE_CKPT   = _CKPT_DIR / "matsya_final.pkl"

_cache: dict = {}


def _resolve_default() -> str:
    for p in [_GAN_CKPT, _INDIAN_CKPT, _BASE_CKPT]:
        if p.exists():
            return str(p)
    raise FileNotFoundError("No checkpoint found in matsya_ai/checkpoints/")


def load_model(checkpoint: str | None = None):
    """Return (model, meta). Caches per checkpoint path."""
    path = checkpoint or _resolve_default()
    if path not in _cache:
        if not Path(path).exists():
            raise FileNotFoundError(f"Checkpoint not found: {path}")
        model, meta = load_checkpoint(path)
        _cache[path] = (model, meta)
        print(f"[matsya] loaded: {Path(path).name}  type={meta.get('type','numpy')}")
    return _cache[path]


def _prep(img: Image.Image, w: int = INFER_W, h: int = INFER_H) -> np.ndarray:
    """PIL → (3,H,W) float32 in [0,1]."""
    arr = np.array(resize_to(img.convert("RGB"), w, h), dtype='float32')
    return arr.transpose(2, 0, 1) / 255.0


def _remove_bg(img: Image.Image) -> Image.Image:
    try:
        from rembg import remove
        rgba = remove(img.convert("RGBA"))
        bg   = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[3])
        return bg
    except Exception:
        return img.convert("RGB")


def _gan_forward(model, person_t: np.ndarray, garment_t: np.ndarray) -> np.ndarray:
    """Run forward pass. Returns (3,H,W) float32 [0,1]."""
    from .model import _NumpyGen
    if isinstance(model, _NumpyGen):
        return model(person_t, garment_t)   # numpy path: separate args
    # PyTorch Generator
    import torch
    p   = torch.from_numpy(person_t  * 2 - 1).unsqueeze(0)   # [-1,1]
    g   = torch.from_numpy(garment_t * 2 - 1).unsqueeze(0)
    inp = torch.cat([p, g], 1)
    with torch.no_grad():
        out = model(inp)[0]                  # (3,H,W) Tanh output
    return (out.numpy() * 0.5 + 0.5).clip(0, 1)


def run_tryon(person_b64: str, garment_b64: str,
              checkpoint: str | None = None) -> tuple[str, float]:
    """4-step try-on. Returns (result_base64_jpeg, server_ms)."""
    model, _ = load_model(checkpoint)

    person_pil  = b64_to_image(person_b64)
    garment_pil = b64_to_image(garment_b64)

    # Step 1+2: pose-guided garment warp
    garment_warped = warp_garment(person_pil, garment_pil)

    # Step 3: background removal + GAN generate
    garment_warped = _remove_bg(garment_warped)
    person_t  = _prep(person_pil)
    garment_t = _prep(garment_warped)

    t0     = time.time()
    result = _gan_forward(model, person_t, garment_t)   # (3,H,W) [0,1]
    ms     = (time.time() - t0) * 1000

    # Step 4: blend AI output with original person, upsample
    blended = (0.6 * result + 0.4 * person_t).clip(0, 1)
    out_img = Image.fromarray(
        (blended.transpose(1, 2, 0) * 255).astype("uint8")
    ).resize((OUT_W, OUT_H), Image.LANCZOS)

    return image_to_b64(out_img), round(ms, 1)
