"""
Matsya Mirror — FastAPI Backend (MVP / Local Dev)
Self-contained: no database needed, mock data included.
Run: uvicorn main:app --reload --port 8000
Docs: http://localhost:8000/api/docs
"""
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import uuid, time, random

app = FastAPI(
    title="Matsya Mirror API",
    description="AI Virtual Trial Room — Identity-Preserving Virtual Try-On for Luxury Indian Fashion",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

app.add_middleware(CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── MOCK DATA ──────────────────────────────────────────
MOCK_GARMENTS = [
    {"id":"1","name":"Mystic Silk Lehenga",    "category":"lehenga", "brand":"Matsya Luxe",   "price":18500,"emoji":"🥻","desc":"Deep plum silk with zari embroidery"},
    {"id":"2","name":"Royal Blue Anarkali",     "category":"anarkali","brand":"Matsya Ethnic", "price":12800,"emoji":"👗","desc":"Floor-length georgette with thread embroidery"},
    {"id":"3","name":"Ivory Bridal Saree",      "category":"saree",   "brand":"Matsya Bridal", "price":24000,"emoji":"👘","desc":"Kanjivaram silk with gold zari border"},
    {"id":"4","name":"Emerald Chikankari Kurti","category":"kurti",   "brand":"Matsya Casual", "price":4200, "emoji":"🧥","desc":"Fine cotton chikankari embroidery"},
    {"id":"5","name":"Champagne Gown",          "category":"gown",    "brand":"Matsya Evening","price":15600,"emoji":"👗","desc":"Champagne satin gown with sequin work"},
    {"id":"6","name":"Red Banarasi Lehenga",    "category":"lehenga", "brand":"Matsya Bridal", "price":32000,"emoji":"🥻","desc":"Bridal red Banarasi silk with antique gold zari"},
    {"id":"7","name":"Turquoise Sharara Set",   "category":"sharara", "brand":"Matsya Festive","price":8900, "emoji":"👘","desc":"Turquoise silk sharara with embroidered kurti"},
    {"id":"8","name":"Blush Pink Salwar Suit",  "category":"salwar",  "brand":"Matsya Casual", "price":5400, "emoji":"🧥","desc":"Blush pink cotton silk with block print"},
]

sessions_db = {}
jobs_db     = {}
wardrobe_db = []


# ── SCHEMAS ────────────────────────────────────────────
class TryOnRequest(BaseModel):
    garment_id: str

class WardrobeSave(BaseModel):
    job_id: str
    collection_name: Optional[str] = "My Wardrobe"
    notes: Optional[str] = ""


# ── ENDPOINTS ──────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "healthy", "service": "matsya-mirror-api", "version": "1.0.0", "mode": "mvp-mock"}


# Catalog
@app.get("/v1/catalog/garments")
def list_garments(category: Optional[str] = None):
    if category:
        return [g for g in MOCK_GARMENTS if g["category"] == category.lower()]
    return MOCK_GARMENTS

@app.get("/v1/catalog/garments/{garment_id}")
def get_garment(garment_id: str):
    g = next((g for g in MOCK_GARMENTS if g["id"] == garment_id), None)
    if not g:
        raise HTTPException(404, "Garment not found")
    return g


# Try-On Sessions
@app.post("/v1/tryon/sessions")
async def create_session(file: UploadFile = File(...)):
    session_id = str(uuid.uuid4())
    sessions_db[session_id] = {
        "id": session_id,
        "filename": file.filename,
        "status": "active",
        "quality_score": round(random.uniform(0.85, 0.98), 2),
        "quality_details": {
            "lighting": random.randint(82, 98),
            "pose":     random.randint(85, 97),
            "focus":    random.randint(88, 99),
            "overall":  random.randint(86, 97),
        },
        "created_at": time.time(),
    }
    return sessions_db[session_id]

@app.get("/v1/tryon/sessions/{session_id}")
def get_session(session_id: str):
    s = sessions_db.get(session_id)
    if not s:
        raise HTTPException(404, "Session not found")
    return s

@app.post("/v1/tryon/sessions/{session_id}/try")
def start_tryon(session_id: str, body: TryOnRequest):
    if session_id not in sessions_db:
        raise HTTPException(404, "Session not found")
    job_id = str(uuid.uuid4())
    jobs_db[job_id] = {
        "id":          job_id,
        "session_id":  session_id,
        "garment_id":  body.garment_id,
        "status":      "queued",
        "created_at":  time.time(),
    }
    # Simulate completion after a moment
    jobs_db[job_id]["status"] = "completed"
    jobs_db[job_id]["result_image_url"] = f"/mock-result/{job_id}.jpg"
    jobs_db[job_id]["inference_time_ms"] = random.randint(2800, 4200)
    return jobs_db[job_id]

@app.get("/v1/tryon/jobs/{job_id}")
def get_job(job_id: str):
    j = jobs_db.get(job_id)
    if not j:
        raise HTTPException(404, "Job not found")
    return j

@app.get("/v1/tryon/result/{job_id}")
def get_result(job_id: str):
    j = jobs_db.get(job_id)
    if not j:
        raise HTTPException(404, "Job not found")
    if j["status"] != "completed":
        raise HTTPException(400, "Job not completed yet")
    garment = next((g for g in MOCK_GARMENTS if g["id"] == j["garment_id"]), {})
    return {
        "job_id":           job_id,
        "result_image_url": j.get("result_image_url"),
        "animation_url":    None,
        "inference_time_ms":j.get("inference_time_ms"),
        "garment":          garment,
        "identity_score":   round(random.uniform(0.93, 0.99), 2),
        "quality_score":    round(random.uniform(0.90, 0.98), 2),
    }


# Wardrobe
@app.get("/v1/wardrobe")
def get_wardrobe():
    return wardrobe_db

@app.post("/v1/wardrobe")
def save_to_wardrobe(body: WardrobeSave):
    item = {"id": str(uuid.uuid4()), **body.dict(), "saved_at": time.time()}
    wardrobe_db.append(item)
    return item


# Admin / Stats
@app.get("/v1/admin/stats")
def admin_stats():
    return {
        "total_sessions":    len(sessions_db),
        "total_jobs":        len(jobs_db),
        "completed_jobs":    sum(1 for j in jobs_db.values() if j["status"] == "completed"),
        "wardrobe_saves":    len(wardrobe_db),
        "avg_inference_ms":  3200,
        "model":             "IDM-VTON (mock)",
        "gpu":               "Simulated (no GPU in dev mode)",
    }


# ── UPGRADED TRY-ON ENDPOINT (future API integration ready) ───────
class TryOnV2Request(BaseModel):
    user_image_b64:    str
    garment_image_b64: str
    category:          Optional[str] = "upperbody"
    event_mode:        Optional[str] = "all"
    hair_choice:       Optional[str] = None
    shoe_choice:       Optional[str] = None
    jewel_choice:      Optional[str] = None
    style_metadata:    Optional[dict] = {}

class TryOnV2Response(BaseModel):
    request_id:        str
    status:            str
    result_image_b64:  Optional[str] = None
    confidence_labels: dict
    styling_metadata:  dict
    processing_ms:     int
    mock:              bool = True

@app.post("/api/tryon", response_model=TryOnV2Response, tags=["Virtual Try-On"])
async def tryon_v2(body: TryOnV2Request):
    """
    Primary virtual try-on endpoint.
    Currently returns mock data.
    Future: forward to fal.ai FASHN Try-On v1.5 or IDM-VTON.
    """
    # TODO: Replace with real API call:
    # import httpx
    # result = await httpx.post("https://queue.fal.run/fashn/tryon/v1.5", ...)

    await __import__('asyncio').sleep(random.uniform(1.2, 2.4))  # simulate inference

    confidence = {
        "identity_preserved":    round(random.uniform(0.93, 0.99), 2),
        "fabric_drape_quality":  round(random.uniform(0.88, 0.97), 2),
        "fit_calibration":       round(random.uniform(0.90, 0.98), 2),
        "lighting_match":        round(random.uniform(0.85, 0.96), 2),
        "embroidery_retained":   round(random.uniform(0.89, 0.98), 2),
        "overall_quality":       round(random.uniform(0.91, 0.97), 2),
    }

    styling = {
        "event_mode":     body.event_mode,
        "hair_applied":   body.hair_choice,
        "shoes_noted":    body.shoe_choice,
        "jewellery_noted":body.jewel_choice,
        "style_tip":      "Pair with gold juttis and a silk potli bag to complete the look.",
        "occasion_match": "Wedding · Reception · Festive",
    }

    return TryOnV2Response(
        request_id        = str(uuid.uuid4()),
        status            = "completed",
        result_image_b64  = None,  # swap in real base64 when API is live
        confidence_labels = confidence,
        styling_metadata  = styling,
        processing_ms     = random.randint(1200, 3800),
        mock              = True,
    )

@app.get("/api/tryon/{request_id}", tags=["Virtual Try-On"])
def get_tryon_status(request_id: str):
    """Poll try-on status by request ID."""
    return {"request_id": request_id, "status": "completed", "mock": True}


# ── REAL AI TRY-ON via HuggingFace IDM-VTON ──────────────────────────
from concurrent.futures import ThreadPoolExecutor
import asyncio

_executor   = ThreadPoolExecutor(max_workers=2)
ai_jobs_db: dict = {}   # job_id -> {status, result_image, error}

class AITryOnSubmit(BaseModel):
    user_image_b64:    str
    garment_image_b64: str
    garment_desc:      Optional[str] = "Indian ethnic outfit"

@app.post("/api/ai-tryon/submit", tags=["AI Try-On"])
async def submit_ai_tryon(body: AITryOnSubmit):
    """
    Submits a real AI try-on job to HuggingFace IDM-VTON.
    Returns a job_id to poll.
    """
    job_id = str(uuid.uuid4())
    ai_jobs_db[job_id] = {"status": "processing"}

    def run_job():
        try:
            from ai_engine.hf_tryon import run_idm_vton, run_ootdiffusion
            print(f"[AI Job {job_id}] Starting IDM-VTON inference...")
            try:
                result = run_idm_vton(
                    body.user_image_b64,
                    body.garment_image_b64,
                    body.garment_desc or "Indian ethnic outfit"
                )
            except Exception as e1:
                print(f"[AI Job {job_id}] IDM-VTON failed: {e1}, trying OOTDiffusion...")
                result = run_ootdiffusion(
                    body.user_image_b64,
                    body.garment_image_b64,
                    body.garment_desc or "Indian ethnic outfit"
                )
            ai_jobs_db[job_id] = {"status": "done", "result_image": result}
            print(f"[AI Job {job_id}] Done!")
        except Exception as e:
            print(f"[AI Job {job_id}] Failed: {e}")
            ai_jobs_db[job_id] = {"status": "failed", "error": str(e)}

    _executor.submit(run_job)
    return {"job_id": job_id, "status": "processing"}


@app.get("/api/ai-tryon/poll/{job_id}", tags=["AI Try-On"])
def poll_ai_tryon(job_id: str):
    """Poll the status of an AI try-on job."""
    job = ai_jobs_db.get(job_id)
    if not job:
        return {"status": "not_found"}
    return job
