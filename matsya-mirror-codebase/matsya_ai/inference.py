"""
Matsya AI — v2 inference pipeline
Step 1: pose.py   → 18 body keypoints
Step 2: segment.py → torso mask (where garment goes)
Step 3: warp.py   → TPS-warp garment to body shape
Step 4: model.py  → GAN forward (two-branch + cross-attention)
Step 5: blend warped garment onto person using torso mask
"""
import time
from pathlib import Path

import numpy as np
from PIL import Image

from .utils    import b64_to_image, image_to_b64, resize_to
from .model    import load_checkpoint, _NumpyGen
from .pose     import get_keypoints
from .segment  import get_masks, remove_background
from .warp     import warp_garment

INFER_W = INFER_H = 256
OUT_W, OUT_H      = 768, 1024

_CKPT_DIR  = Path(__file__).parent / "checkpoints"
_V2_CKPT   = _CKPT_DIR / "matsya_v2_final.pkl"
_GAN_CKPT  = _CKPT_DIR / "matsya_gan_final.pkl"
_IND_CKPT  = _CKPT_DIR / "matsya_indian_final.pkl"
_BASE_CKPT = _CKPT_DIR / "matsya_final.pkl"

_cache: dict = {}


def _resolve_default() -> str:
    for p in [_V2_CKPT, _GAN_CKPT, _IND_CKPT, _BASE_CKPT]:
        if p.exists():
            return str(p)
    raise FileNotFoundError("No checkpoint in matsya_ai/checkpoints/")


def load_model(checkpoint: str | None = None):
    path = checkpoint or _resolve_default()
    if path not in _cache:
        if not Path(path).exists():
            raise FileNotFoundError(f"Checkpoint not found: {path}")
        model, meta = load_checkpoint(path)
        _cache[path] = (model, meta)
        print(f"[matsya] loaded: {Path(path).name}  type={meta.get('type','numpy')}")
    return _cache[path]


def _prep(img: Image.Image) -> np.ndarray:
    arr = np.array(resize_to(img.convert("RGB"), INFER_W, INFER_H), dtype='float32')
    return arr.transpose(2, 0, 1) / 255.0


def _forward(model, person_t: np.ndarray, garment_t: np.ndarray) -> np.ndarray:
    """Returns (3,H,W) float32 [0,1]."""
    if isinstance(model, _NumpyGen):
        return model(person_t, garment_t)
    import torch
    p = torch.from_numpy(person_t  * 2 - 1).unsqueeze(0)
    g = torch.from_numpy(garment_t * 2 - 1).unsqueeze(0)
    with torch.no_grad():
        out = model(p, g)[0]             # two-branch forward
    return (out.numpy() * 0.5 + 0.5).clip(0, 1)


def run_tryon(person_b64: str, garment_b64: str,
              checkpoint: str | None = None) -> tuple[str, float]:
    """5-step pipeline. Returns (result_base64_jpeg, server_ms)."""
    model, _ = load_model(checkpoint)

    person_pil  = b64_to_image(person_b64)
    garment_pil = b64_to_image(garment_b64)

    # Step 1: extract 18 body keypoints from person
    kp18 = get_keypoints(person_pil)          # (18,2) or None

    # Step 2: segment body + get torso mask
    masks = get_masks(person_pil, kp18)
    torso_mask = masks["torso"]               # (H,W) uint8, 1=torso

    # Step 3: warp garment to fit body shape
    garment_warped = warp_garment(garment_pil, kp18)

    # Remove garment background, resize both to inference res
    garment_clean, _ = remove_background(garment_warped)
    person_t  = _prep(person_pil)
    garment_t = _prep(garment_clean)

    # Step 4: GAN forward
    t0     = time.time()
    result = _forward(model, person_t, garment_t)   # (3,H,W) [0,1]
    ms     = (time.time() - t0) * 1000

    # Step 5: mask-guided blend
    # Resize torso mask to inference res
    torso_rs = np.array(
        Image.fromarray(torso_mask * 255).resize((INFER_W, INFER_H),
                                                  Image.NEAREST)
    ) / 255.0                                       # (H,W) float [0,1]
    torso_rs = torso_rs[None]                       # (1,H,W) for broadcast

    # Where torso=1: blend GAN result strongly; elsewhere: keep person
    alpha   = 0.75 * torso_rs + 0.45 * (1 - torso_rs)
    blended = (alpha * result + (1 - alpha) * person_t).clip(0, 1)

    out_img = Image.fromarray(
        (blended.transpose(1, 2, 0) * 255).astype("uint8")
    ).resize((OUT_W, OUT_H), Image.LANCZOS)

    return image_to_b64(out_img), round(ms, 1)
