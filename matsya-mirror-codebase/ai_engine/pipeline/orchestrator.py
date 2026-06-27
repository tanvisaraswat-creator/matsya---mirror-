"""
Matsya Mirror Try-On Pipeline Orchestrator
Coordinates all 10 AI pipeline stages
"""
import asyncio
import logging
import time
from pathlib import Path
from typing import Optional
import torch

from models.vision.quality_checker import ImageQualityChecker
from models.vision.pose_estimator import PoseEstimator
from models.vision.body_parser import BodyParser
from models.vision.cloth_segmentor import ClothSegmentor
from models.tryon.idm_vton import IDMVTONModel
from models.tryon.ootd_diffusion import OOTDiffusionModel
from models.enhancement.gfpgan_restorer import GFPGANRestorer
from models.enhancement.realesrgan_upscaler import RealESRGANUpscaler
from models.animation.animate_diff import AnimateDiffEngine

logger = logging.getLogger(__name__)


class TryOnOrchestrator:
    """
    Orchestrates the full 10-stage AI try-on pipeline.
    Manages model lifecycle, GPU memory, and fallback logic.
    """
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.quality_checker:   Optional[ImageQualityChecker]    = None
        self.pose_estimator:    Optional[PoseEstimator]           = None
        self.body_parser:       Optional[BodyParser]              = None
        self.cloth_segmentor:   Optional[ClothSegmentor]          = None
        self.primary_model:     Optional[IDMVTONModel]            = None
        self.fallback_model:    Optional[OOTDiffusionModel]       = None
        self.face_restorer:     Optional[GFPGANRestorer]          = None
        self.upscaler:          Optional[RealESRGANUpscaler]       = None
        self.animation_engine:  Optional[AnimateDiffEngine]        = None
        self._initialized = False

    async def initialize(self):
        """Load all models into GPU memory with warm-up."""
        logger.info("Loading AI pipeline models...")
        start = time.time()

        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._load_models)

        elapsed = time.time() - start
        logger.info(f"✅ All models loaded in {elapsed:.1f}s")
        self._initialized = True

    def _load_models(self):
        self.quality_checker  = ImageQualityChecker()
        self.pose_estimator   = PoseEstimator(device=self.device)
        self.body_parser      = BodyParser(device=self.device)
        self.cloth_segmentor  = ClothSegmentor(device=self.device)
        self.primary_model    = IDMVTONModel(device=self.device)
        self.face_restorer    = GFPGANRestorer(device=self.device)
        self.upscaler         = RealESRGANUpscaler(device=self.device)
        # Animation loaded lazily (saves VRAM)
        logger.info("Core pipeline models loaded")

    async def run_tryon(self, job_id: str, user_image_path: str, garment_image_path: str) -> dict:
        """
        Execute the full try-on pipeline for a job.
        Returns dict with result_image_path and quality_metrics.
        """
        if not self._initialized:
            raise RuntimeError("Orchestrator not initialized")

        logger.info(f"[{job_id}] Starting try-on pipeline")
        metrics = {}

        # Stage 1-2: Quality Check
        t = time.time()
        quality = await self._run_in_executor(
            self.quality_checker.analyze, user_image_path
        )
        metrics['quality_check_ms'] = int((time.time()-t)*1000)
        logger.info(f"[{job_id}] Quality: {quality['score']:.2f} — {quality['passed']}")

        # Stage 3: Pose Estimation
        t = time.time()
        pose_data = await self._run_in_executor(
            self.pose_estimator.estimate, user_image_path
        )
        metrics['pose_ms'] = int((time.time()-t)*1000)

        # Stage 4: Human Parsing
        t = time.time()
        body_mask = await self._run_in_executor(
            self.body_parser.parse, user_image_path
        )
        metrics['parsing_ms'] = int((time.time()-t)*1000)

        # Stage 5: Garment Segmentation
        t = time.time()
        garment_data = await self._run_in_executor(
            self.cloth_segmentor.segment, garment_image_path
        )
        metrics['segmentation_ms'] = int((time.time()-t)*1000)

        # Stage 6-7: Try-On Generation (IDM-VTON)
        t = time.time()
        try:
            result_image = await self._run_in_executor(
                self.primary_model.generate,
                user_image_path, garment_image_path,
                body_mask, garment_data, pose_data,
            )
            metrics['model_used'] = 'idm_vton'
        except Exception as e:
            logger.warning(f"[{job_id}] IDM-VTON failed: {e}. Falling back to OOTDiffusion.")
            if self.fallback_model is None:
                self.fallback_model = OOTDiffusionModel(device=self.device)
            result_image = await self._run_in_executor(
                self.fallback_model.generate,
                user_image_path, garment_image_path, body_mask,
            )
            metrics['model_used'] = 'ootd_fallback'
        metrics['generation_ms'] = int((time.time()-t)*1000)

        # Stage 8: Face Restoration (GFPGAN)
        t = time.time()
        result_image = await self._run_in_executor(
            self.face_restorer.restore, result_image, user_image_path
        )
        metrics['face_restore_ms'] = int((time.time()-t)*1000)

        # Stage 9: HD Upscaling (RealESRGAN)
        t = time.time()
        result_image_hd = await self._run_in_executor(
            self.upscaler.upscale, result_image, scale=4
        )
        metrics['upscale_ms'] = int((time.time()-t)*1000)

        # Save result
        output_path = f"/tmp/results/{job_id}_result.png"
        result_image_hd.save(output_path)

        total_ms = sum(v for k, v in metrics.items() if k.endswith('_ms'))
        logger.info(f"[{job_id}] ✅ Pipeline complete in {total_ms}ms")

        return {
            "result_image_path": output_path,
            "metrics": metrics,
            "total_ms": total_ms,
        }

    async def _run_in_executor(self, fn, *args):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, fn, *args)
