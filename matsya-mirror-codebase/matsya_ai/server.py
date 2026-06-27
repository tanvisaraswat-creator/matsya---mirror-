"""
Matsya AI Server — FastAPI on port 8001
POST /tryon  → {person_image, garment_image} → {result_image, time_ms}
GET  /health → {model_loaded, gpu, version}
"""
import os, time
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .inference import load_model, run_tryon

app = FastAPI(title="Matsya AI", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

CHECKPOINT = os.getenv("MATSYA_CHECKPOINT", "")
_model     = None


@app.on_event("startup")
async def startup():
    global _model
    _model = load_model(CHECKPOINT or None)


class TryOnRequest(BaseModel):
    person_image:  str   # base64
    garment_image: str   # base64


class TryOnResponse(BaseModel):
    result_image: str    # base64
    time_ms:      float


@app.post("/tryon", response_model=TryOnResponse)
async def tryon(req: TryOnRequest):
    if not req.person_image or not req.garment_image:
        raise HTTPException(400, "person_image and garment_image are required")
    try:
        t0 = time.time()
        result_b64 = run_tryon(req.person_image, req.garment_image, CHECKPOINT or None)
        elapsed    = (time.time() - t0) * 1000
        return TryOnResponse(result_image=result_b64, time_ms=round(elapsed, 1))
    except Exception as e:
        raise HTTPException(500, str(e))


@app.get("/health")
async def health():
    gpu_available = False
    try:
        import subprocess
        r = subprocess.run(["nvidia-smi"], capture_output=True, timeout=3)
        gpu_available = r.returncode == 0
    except Exception:
        pass
    return {"model_loaded": _model is not None, "gpu": gpu_available, "version": "1.0.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("matsya_ai.server:app", host="0.0.0.0", port=8001, reload=False)
