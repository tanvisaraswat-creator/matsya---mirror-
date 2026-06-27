"""
Try-On API Router
Handles virtual try-on session lifecycle
"""
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, BackgroundTasks
from uuid import uuid4
from datetime import datetime

from schemas.tryon import (
    TryOnSessionCreate, TryOnSessionResponse,
    TryOnJobCreate, TryOnJobResponse, TryOnResultResponse,
)
from services.tryon_service import TryOnService
from services.storage_service import StorageService
from api.dependencies.auth import get_current_user
from api.middleware.rate_limit import check_tryon_rate_limit
from models.user import User

router = APIRouter()


@router.post("/sessions", response_model=TryOnSessionResponse)
async def create_session(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    tryon_service: TryOnService = Depends(),
    storage_service: StorageService = Depends(),
    _: None = Depends(check_tryon_rate_limit),
):
    """
    Create a new try-on session by uploading a full-body user photo.
    Returns session_id and AI quality analysis scores.
    """
    # Validate file type
    if file.content_type not in ["image/jpeg", "image/png", "image/webp"]:
        raise HTTPException(400, "Only JPEG, PNG, and WebP images are supported")

    # Upload to S3 with encryption
    image_url = await storage_service.upload_user_image(
        file=file,
        user_id=str(current_user.id),
    )

    # Create session + run quality check
    session = await tryon_service.create_session(
        user_id=current_user.id,
        user_image_url=image_url,
    )

    return session


@router.get("/sessions/{session_id}", response_model=TryOnSessionResponse)
async def get_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    tryon_service: TryOnService = Depends(),
):
    """Get session status and quality score."""
    session = await tryon_service.get_session(session_id, current_user.id)
    if not session:
        raise HTTPException(404, "Session not found")
    return session


@router.post("/sessions/{session_id}/try", response_model=TryOnJobResponse)
async def start_tryon(
    session_id: str,
    job_data: TryOnJobCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    tryon_service: TryOnService = Depends(),
):
    """
    Submit a garment for virtual try-on.
    Queues AI job and returns job_id for polling.
    """
    job = await tryon_service.submit_tryon_job(
        session_id=session_id,
        garment_id=job_data.garment_id,
        user_id=current_user.id,
    )
    return job


@router.get("/jobs/{job_id}", response_model=TryOnJobResponse)
async def get_job_status(
    job_id: str,
    current_user: User = Depends(get_current_user),
    tryon_service: TryOnService = Depends(),
):
    """Poll AI job status: queued | processing | completed | failed."""
    job = await tryon_service.get_job(job_id, current_user.id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


@router.get("/result/{job_id}", response_model=TryOnResultResponse)
async def get_result(
    job_id: str,
    current_user: User = Depends(get_current_user),
    tryon_service: TryOnService = Depends(),
):
    """Retrieve completed try-on result: HD image URL + animation URL."""
    result = await tryon_service.get_result(job_id, current_user.id)
    if not result:
        raise HTTPException(404, "Result not available")
    return result


@router.post("/animate/{job_id}")
async def generate_animation(
    job_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    tryon_service: TryOnService = Depends(),
):
    """Trigger AnimateDiff animation generation for a completed try-on."""
    background_tasks.add_task(tryon_service.generate_animation, job_id, current_user.id)
    return {"message": "Animation generation started", "job_id": job_id}


@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    tryon_service: TryOnService = Depends(),
):
    """Delete session and associated user images (GDPR compliance)."""
    await tryon_service.delete_session(session_id, current_user.id)
    return {"message": "Session and associated images deleted"}
