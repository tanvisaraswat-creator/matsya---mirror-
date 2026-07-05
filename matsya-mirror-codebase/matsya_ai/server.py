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
_INDIAN = _CKPTS / "matsya_indian_final.pkl"
_BASE   = _CKPTS / "matsya_final.pkl"

# Prefer Indian fine-tuned model; fall back to base
def _resolve_checkpoint() -> str:
    env = os.getenv("MATSYA_CHECKPOINT", "")
    if env and Path(env).exists(): return env
    if _INDIAN.exists():           return str(_INDIAN)
    return str(_BASE)

CHECKPOINT = _resolve_checkpoint()

app = FastAPI(title="Matsya AI", version="1.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

_ready = False
_enc = _dec = None


@app.on_event("startup")
async def startup():
    global _ready, _enc, _dec
    try:
        _enc, _dec = load_model(CHECKPOINT)
        _ready = True
        print(f"[matsya-server] ready  checkpoint={Path(CHECKPOINT).name}")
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
    return {
        "checkpoint":       ckpt_path.name,
        "checkpoint_path":  str(ckpt_path),
        "is_indian_model":  "indian" in ckpt_path.name,
        "indian_available": _INDIAN.exists(),
        "base_available":   _BASE.exists(),
        "architecture": {
            "enc": list(_enc.shape) if _enc is not None else None,
            "dec": list(_dec.shape) if _dec is not None else None,
            "infer_res": "384x384 -> 768x1024",
        },
        "model_loaded": _ready,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("matsya_ai.server:app", host="0.0.0.0", port=8001, reload=False)
