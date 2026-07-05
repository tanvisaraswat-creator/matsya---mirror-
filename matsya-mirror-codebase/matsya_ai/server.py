"""
Matsya AI Server — FastAPI on port 8001
POST /tryon       → {person_image, garment_image} → {result_image, time_ms}
GET  /health      → {model_loaded, gpu, version, checkpoint}
GET  /model-info  → checkpoint details + architecture info
"""
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .inference import load_model, run_tryon

_HERE   = Path(__file__).parent
_CKPTS  = _HERE / "checkpoints"
_GAN    = _CKPTS / "matsya_gan_final.pkl"
_INDIAN = _CKPTS / "matsya_indian_final.pkl"
_BASE   = _CKPTS / "matsya_final.pkl"

def _resolve_checkpoint() -> str:
    env = os.getenv("MATSYA_CHECKPOINT", "")
    if env and Path(env).exists(): return env
    for p in [_GAN, _INDIAN, _BASE]:
        if p.exists(): return str(p)
    return str(_BASE)

CHECKPOINT = _resolve_checkpoint()

app = FastAPI(title="Matsya AI", version="1.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

_ready = False
_model = _meta = None


@app.on_event("startup")
async def startup():
    global _ready, _model, _meta
    try:
        _model, _meta = load_model(CHECKPOINT)
        _ready = True
        print(f"[matsya-server] ready  checkpoint={Path(CHECKPOINT).name}"
              f"  type={_meta.get('type','numpy')}")
    except Exception as e:
        print(f"[matsya-server] WARNING — {e}")


class TryOnRequest(BaseModel):
    person_image:  str
    garment_image: str

class TryOnResponse(BaseModel):
    result_image: str
    time_ms:      float


@app.post("/tryon", response_model=TryOnResponse)
async def tryon(req: TryOnRequest):
    if not req.person_image or not req.garment_image:
        raise HTTPException(400, "person_image and garment_image are required")
    try:
        b64, ms = run_tryon(req.person_image, req.garment_image, CHECKPOINT)
        return TryOnResponse(result_image=b64, time_ms=ms)
    except FileNotFoundError as e:
        raise HTTPException(503, f"Model not ready: {e}")
    except Exception as e:
        raise HTTPException(500, str(e))


@app.get("/health")
async def health():
    gpu = False
    try:
        import subprocess
        gpu = subprocess.run(["nvidia-smi"], capture_output=True, timeout=3).returncode == 0
    except Exception:
        pass
    return {"model_loaded": _ready, "gpu": gpu,
            "version": "1.1.0", "checkpoint": Path(CHECKPOINT).name}


@app.get("/model-info")
async def model_info():
    ckpt_path = Path(CHECKPOINT)
    model_type = _meta.get("type", "numpy") if _meta else "unknown"
    return {
        "checkpoint":       ckpt_path.name,
        "is_indian_model":  "indian" in ckpt_path.name,
        "model_type":       model_type,
        "gan_available":    _GAN.exists(),
        "indian_available": _INDIAN.exists(),
        "base_available":   _BASE.exists(),
        "architecture":     "U-Net GAN (64→512) + PatchGAN" if model_type == "gan"
                            else "2-layer CNN (numpy)",
        "infer_res":        "256x256 → 768x1024",
        "model_loaded":     _ready,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("matsya_ai.server:app", host="0.0.0.0", port=8001, reload=False)
