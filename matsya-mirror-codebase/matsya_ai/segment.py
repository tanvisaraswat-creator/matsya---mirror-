"""Body segmentation: background removal + torso mask extraction.
Returns mask array: 0=background, 1=body, 2=torso region.
"""
import numpy as np
from PIL import Image, ImageDraw


def remove_background(img: Image.Image) -> tuple[Image.Image, np.ndarray]:
    """Remove background via rembg. Returns (rgb_white_bg, body_mask HxW uint8)."""
    try:
        from rembg import remove
        rgba = remove(img.convert("RGBA"))
        alpha = np.array(rgba.split()[3])        # (H,W) 0-255
        mask  = (alpha > 128).astype(np.uint8)   # binary body mask
        bg    = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[3])
        return bg, mask
    except Exception:
        arr = np.array(img.convert("RGB"))
        mask = np.ones(arr.shape[:2], dtype=np.uint8)
        return img.convert("RGB"), mask


def _selfie_mask(img: Image.Image) -> np.ndarray | None:
    """mediapipe selfie segmentation → person probability map."""
    try:
        import mediapipe as mp
        seg = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)
        rgb = np.array(img.convert("RGB"))
        res = seg.process(rgb)
        seg.close()
        if res.segmentation_mask is None:
            return None
        return (res.segmentation_mask > 0.5).astype(np.uint8)
    except Exception:
        return None


def _torso_polygon(kp18: np.ndarray, W: int, H: int) -> list[tuple[int, int]] | None:
    """Build torso polygon from keypoints [l_sho, r_sho, r_waist, r_hip,
    l_hip, l_waist] — indices 1,2,16,8,7,15 from pose.NAMES."""
    try:
        idx = [1, 2, 16, 8, 7, 15]           # shoulder→waist→hip loop
        pts = [(int(kp18[i, 0] * W), int(kp18[i, 1] * H)) for i in idx]
        return pts
    except Exception:
        return None


def get_masks(img: Image.Image,
              kp18: np.ndarray | None = None) -> dict[str, np.ndarray]:
    """
    Returns dict with keys:
      'body'  — (H,W) uint8, 1=person pixels
      'torso' — (H,W) uint8, 1=torso region (garment placement zone)
      'combined' — (H,W) uint8, 0=bg, 1=body, 2=torso
    """
    W, H = img.size
    rgb_clean, body_mask = remove_background(img)

    # Refine with selfie segmentation if available
    selfie = _selfie_mask(rgb_clean)
    if selfie is not None and selfie.shape == body_mask.shape:
        body_mask = np.maximum(body_mask, selfie)

    # Torso mask via polygon
    torso_mask = np.zeros((H, W), dtype=np.uint8)
    if kp18 is not None:
        poly = _torso_polygon(kp18, W, H)
        if poly and len(poly) >= 3:
            torso_img = Image.new("L", (W, H), 0)
            ImageDraw.Draw(torso_img).polygon(poly, fill=1)
            torso_mask = np.array(torso_img, dtype=np.uint8)
            torso_mask = torso_mask & body_mask    # clip to body

    combined = body_mask.copy()
    combined[torso_mask == 1] = 2

    return {"body": body_mask, "torso": torso_mask, "combined": combined,
            "clean_img": rgb_clean}
