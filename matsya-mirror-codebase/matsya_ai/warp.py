"""Garment warping: keypoint-driven TPS transform fits garment to body.
Matches shoulder width, torso length, and waist of the specific person.
"""
import numpy as np
from PIL import Image


# ── TPS core ──────────────────────────────────────────────────────────────────

def _tps_weights(src: np.ndarray, dst: np.ndarray) -> np.ndarray | None:
    n = len(src)
    r2 = np.sum((src[:, None] - src[None]) ** 2, axis=2).astype('float64')
    with np.errstate(divide='ignore', invalid='ignore'):
        K = np.where(r2 > 0, r2 * np.log(np.maximum(r2, 1e-12)), 0.0)
    P = np.hstack([np.ones((n, 1)), src]).astype('float64')
    L = np.block([[K, P], [P.T, np.zeros((3, 3))]])
    Y = np.vstack([dst.astype('float64'), np.zeros((3, 2))])
    try:
        return np.linalg.solve(L, Y)
    except np.linalg.LinAlgError:
        return None


def _apply_tps(W: np.ndarray, src: np.ndarray, h: int, w: int) -> np.ndarray:
    n = len(src)
    ys = np.linspace(0, 1, h, dtype='float64')
    xs = np.linspace(0, 1, w, dtype='float64')
    gx, gy = np.meshgrid(xs, ys)
    pts = np.stack([gx.ravel(), gy.ravel()], axis=1)
    r2p = np.sum((pts[:, None] - src[None]) ** 2, axis=2)
    with np.errstate(divide='ignore', invalid='ignore'):
        Kp = np.where(r2p > 0, r2p * np.log(np.maximum(r2p, 1e-12)), 0.0)
    Pp = np.hstack([np.ones((len(pts), 1)), pts])
    return (Kp @ W[:n] + Pp @ W[n:]).reshape(h, w, 2).astype('float32').clip(0, 1)


def _grid_sample(img: np.ndarray, grid: np.ndarray) -> np.ndarray:
    """Bilinear sampling. img:(H,W,C) grid:(H,W,2)[0,1] → (H,W,C) uint8."""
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


# ── Control-point mapping ─────────────────────────────────────────────────────

# kp18 indices (from pose.NAMES): 1=l_sho,2=r_sho,3=l_elb,4=r_elb,
#   7=l_hip,8=r_hip,13=neck,14=mid_hip,15=l_waist,16=r_waist,17=chest
_KP_IDX = [1, 2, 3, 4, 7, 8, 13, 14, 17]   # 9 body keypoints

# Corresponding positions on a standard flat garment (normalized [0,1])
_GARMENT_SRC = np.array([
    [0.25, 0.08],   # l_shoulder
    [0.75, 0.08],   # r_shoulder
    [0.10, 0.45],   # l_elbow
    [0.90, 0.45],   # r_elbow
    [0.28, 0.92],   # l_hip
    [0.72, 0.92],   # r_hip
    [0.50, 0.02],   # neck
    [0.50, 0.95],   # mid_hip
    [0.50, 0.50],   # chest
], dtype='float32')


def warp_garment(garment: Image.Image,
                 kp18: np.ndarray | None = None) -> Image.Image:
    """Warp flat garment to match body shape using 18-pt keypoints.
    kp18: (18,2) float32 from pose.get_keypoints(). Falls back to identity.
    """
    if kp18 is None:
        return garment

    # Extract body control points
    dst_pts = kp18[_KP_IDX].astype('float32')   # (9,2) normalized body pts

    W_tps = _tps_weights(_GARMENT_SRC, dst_pts)
    if W_tps is None:
        return garment

    h, w = garment.size[1], garment.size[0]
    grid = _apply_tps(W_tps, _GARMENT_SRC, h, w)
    arr  = np.array(garment.convert("RGB"))
    return Image.fromarray(_grid_sample(arr, grid))
