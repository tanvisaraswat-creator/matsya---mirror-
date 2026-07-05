"""Garment warping: mediapipe body keypoints → TPS transform → fitted garment."""
import numpy as np
from PIL import Image


# ── Keypoint extraction ───────────────────────────────────────────────────────

# MediaPipe landmark indices used for garment fitting
# 11=L-shoulder, 12=R-shoulder, 13=L-elbow, 14=R-elbow, 23=L-hip, 24=R-hip
_KP_IDX = [11, 12, 13, 14, 23, 24]


def get_body_keypoints(img: Image.Image) -> np.ndarray | None:
    """Extract 6 torso keypoints via mediapipe. Returns (6,2) float32 [0,1] or None."""
    try:
        import mediapipe as mp
        pose = mp.solutions.pose.Pose(static_image_mode=True,
                                      min_detection_confidence=0.4)
        rgb = np.array(img.convert("RGB"))
        res = pose.process(rgb)
        pose.close()
        if not res.pose_landmarks:
            return None
        lm = res.pose_landmarks.landmark
        pts = np.array([[lm[i].x, lm[i].y] for i in _KP_IDX], dtype='float32')
        return pts  # (6, 2) in [0, 1]
    except Exception:
        return None


# ── TPS warp ──────────────────────────────────────────────────────────────────

def _tps_weights(src: np.ndarray, dst: np.ndarray) -> np.ndarray | None:
    """Solve TPS system. Returns weight matrix (n+3, 2) or None on failure."""
    n = len(src)
    r2 = np.sum((src[:, None] - src[None]) ** 2, axis=2).astype('float64')
    with np.errstate(divide='ignore', invalid='ignore'):
        K = np.where(r2 > 0, r2 * np.log(np.maximum(r2, 1e-12)), 0.0)
    P = np.hstack([np.ones((n, 1)), src]).astype('float64')
    L = np.block([[K, P], [P.T, np.zeros((3, 3))]])
    Y = np.vstack([dst.astype('float64'), np.zeros((3, 2))])
    try:
        return np.linalg.solve(L, Y)          # (n+3, 2)
    except np.linalg.LinAlgError:
        return None


def _apply_tps(W: np.ndarray, src: np.ndarray, h: int, w: int) -> np.ndarray:
    """Evaluate TPS at every pixel. Returns (H,W,2) sampling grid in [0,1]."""
    n = len(src)
    ys = np.linspace(0, 1, h, dtype='float64')
    xs = np.linspace(0, 1, w, dtype='float64')
    gx, gy = np.meshgrid(xs, ys)
    pts = np.stack([gx.ravel(), gy.ravel()], axis=1)          # (H*W, 2)
    r2p = np.sum((pts[:, None] - src[None]) ** 2, axis=2)      # (H*W, n)
    with np.errstate(divide='ignore', invalid='ignore'):
        Kp = np.where(r2p > 0, r2p * np.log(np.maximum(r2p, 1e-12)), 0.0)
    Pp = np.hstack([np.ones((len(pts), 1)), pts])
    out = (Kp @ W[:n] + Pp @ W[n:]).reshape(h, w, 2)
    return out.astype('float32').clip(0, 1)


def _grid_sample(img: np.ndarray, grid: np.ndarray) -> np.ndarray:
    """Bilinear sampling. img:(H,W,C) grid:(H,W,2)[0,1] → (H,W,C)."""
    H, W = img.shape[:2]
    gx = (grid[..., 0] * (W - 1)).clip(0, W - 1)
    gy = (grid[..., 1] * (H - 1)).clip(0, H - 1)
    x0, y0 = gx.astype(int), gy.astype(int)
    x1 = np.minimum(x0 + 1, W - 1)
    y1 = np.minimum(y0 + 1, H - 1)
    wa = ((x1 - gx) * (y1 - gy))[..., None]
    wb = ((x1 - gx) * (gy - y0))[..., None]
    wc = ((gx - x0) * (y1 - gy))[..., None]
    wd = ((gx - x0) * (gy - y0))[..., None]
    return (wa * img[y0, x0] + wb * img[y1, x0]
          + wc * img[y0, x1] + wd * img[y1, x1]).astype('uint8')


# ── Public API ────────────────────────────────────────────────────────────────

# Flat-garment control points: shoulder-width top, elbow-width mid, hip-width bottom
_GARMENT_SRC = np.array([
    [0.30, 0.08], [0.70, 0.08],   # shoulder L/R
    [0.15, 0.45], [0.85, 0.45],   # elbow L/R
    [0.30, 0.85], [0.70, 0.85],   # hip L/R
], dtype='float32')


def warp_garment(person: Image.Image, garment: Image.Image) -> Image.Image:
    """Warp garment to match person's body shape via TPS.
    Returns warped garment at original garment size; falls back to identity."""
    kp = get_body_keypoints(person)
    if kp is None:
        return garment                 # mediapipe failed → no warp

    W_tps = _tps_weights(_GARMENT_SRC, kp)
    if W_tps is None:
        return garment

    h, w = garment.size[1], garment.size[0]
    grid = _apply_tps(W_tps, _GARMENT_SRC, h, w)
    arr  = np.array(garment.convert("RGB"))
    return Image.fromarray(_grid_sample(arr, grid))
