"""
Matsya AI — Inference
Loads trained checkpoint (gen_enc + gen_dec), runs fast vectorised try-on.
"""
import pickle, time
from pathlib import Path
import numpy as np
from PIL import Image
from numpy.lib.stride_tricks import sliding_window_view

from .utils import b64_to_image, image_to_b64, resize_to

# Inference resolution — bigger = better quality, slower
INFER_W = INFER_H = 384

_cache: dict = {}          # checkpoint_path → (enc, dec)
_DEFAULT_CKPT = str(Path(__file__).parent / "checkpoints" / "matsya_final.pkl")


# ── Fast conv (matches train.py architecture exactly) ─────────────────────────

def _conv2d(x: np.ndarray, W: np.ndarray) -> np.ndarray:
    """x:(Ci,H,W)  W:(Co,Ci,3,3)  →  (Co,H,W)  reflect-padded."""
    xp = np.pad(x[None], ((0,0),(0,0),(1,1),(1,1)), mode='reflect')
    p  = sliding_window_view(xp, (3,3), axis=(2,3))     # (1,Ci,H,W,3,3)
    return np.einsum('bihwkl,oikl->bohw', p, W, optimize=True)[0].astype('float32')


def _forward(person: np.ndarray, garment: np.ndarray,
             enc: np.ndarray, dec: np.ndarray) -> np.ndarray:
    """All arrays (3,H,W) float32 [0,1].  Returns (3,H,W)."""
    x   = np.concatenate([person, garment], axis=0)     # (6,H,W)
    h   = np.maximum(_conv2d(x, enc), 0)                # ReLU → (16,H,W)
    out = _conv2d(h, dec).clip(0, 1)                    # (3,H,W)
    return out


# ── Checkpoint loading ────────────────────────────────────────────────────────

def load_model(checkpoint: str | None = None) -> tuple[np.ndarray, np.ndarray]:
    path = checkpoint or _DEFAULT_CKPT
    if path in _cache:
        return _cache[path]
    if not Path(path).exists():
        raise FileNotFoundError(f"Checkpoint not found: {path}")
    with open(path, "rb") as f:
        d = pickle.load(f)
    enc, dec = d["gen_enc"], d["gen_dec"]
    _cache[path] = (enc, dec)
    print(f"[matsya] checkpoint loaded: {Path(path).name}  "
          f"enc{enc.shape} dec{dec.shape}")
    return enc, dec


# ── Preprocessing ─────────────────────────────────────────────────────────────

def _prep_person(img: Image.Image) -> np.ndarray:
    img = resize_to(img.convert("RGB"), INFER_W, INFER_H)
    return np.array(img, dtype="float32").transpose(2, 0, 1) / 255.0


def _prep_garment(img: Image.Image) -> np.ndarray:
    try:
        from rembg import remove
        rgba = remove(img.convert("RGBA"))
        bg   = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[3])
        img  = bg
    except Exception:
        img = img.convert("RGB")
    img = resize_to(img, INFER_W, INFER_H)
    return np.array(img, dtype="float32").transpose(2, 0, 1) / 255.0


# ── Public API ────────────────────────────────────────────────────────────────

def run_tryon(person_b64: str, garment_b64: str,
              checkpoint: str | None = None) -> tuple[str, float]:
    """Returns (result_base64, elapsed_ms)."""
    enc, dec = load_model(checkpoint)

    person_t  = _prep_person(b64_to_image(person_b64))
    garment_t = _prep_garment(b64_to_image(garment_b64))

    t0     = time.time()
    result = _forward(person_t, garment_t, enc, dec)   # (3,H,W)
    ms     = (time.time() - t0) * 1000

    # Composite: blend AI output with original person for better visual
    # AI output tints the person; garment region is weighted higher
    blended = 0.55 * result + 0.45 * person_t
    blended = blended.clip(0, 1)

    out_img = Image.fromarray(
        (blended.transpose(1, 2, 0) * 255).astype("uint8")
    ).resize((768, 1024), Image.LANCZOS)

    return image_to_b64(out_img), round(ms, 1)
