"""
Matsya Mirror — AI Engine Server
GPU-accelerated virtual try-on pipeline
"""
import logging
from fastapi import FastAPI
from contextlib import asynccontextmanager
import torch

from pipeline.orchestrator import TryOnOrchestrator
from pipeline.worker import start_job_worker

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"🤖 AI Engine starting — CUDA available: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        logger.info(f"   GPU: {torch.cuda.get_device_name(0)}")
        logger.info(f"   VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")

    # Warm up models
    orchestrator = TryOnOrchestrator()
    await orchestrator.initialize()
    app.state.orchestrator = orchestrator

    # Start job worker
    import asyncio
    worker_task = asyncio.create_task(start_job_worker(orchestrator))
    yield
    worker_task.cancel()

app = FastAPI(title="Matsya Mirror AI Engine", lifespan=lifespan)

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "cuda": torch.cuda.is_available(),
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU",
    }
