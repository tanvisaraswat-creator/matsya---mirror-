"""
Matsya AI — Core model definitions (ONNX / NumPy CPU-only, Python 3.13 safe).
ClothWarper     → TPS-based garment warping
TryOnGenerator  → U-Net fusion (person + warped garment → result)
MatsyaAI        → orchestrates both modules
"""
import numpy as np
from PIL import Image
from .utils import pil_to_tensor, tensor_to_pil, resize_to


# ── Thin-Plate-Spline helpers ─────────────────────────────────────────────────

def _tps_grid(theta: np.ndarray, h: int, w: int) -> np.ndarray:
    """Compute sampling grid from TPS params (B,18) → (B,H,W,2)."""
    ys = np.linspace(-1, 1, h)
    xs = np.linspace(-1, 1, w)
    grid_y, grid_x = np.meshgrid(ys, xs, indexing="ij")  # (H,W)
    affine = theta[:, :6].reshape(-1, 2, 3)               # (B,2,3)
    ones   = np.ones((1, h * w), dtype="float32")
    coords = np.stack([grid_x.ravel(), grid_y.ravel()], 0)  # (2,H*W)
    coords = np.concatenate([coords, ones], 0)               # (3,H*W)
    warped = affine @ coords                                  # (B,2,H*W)
    return warped.transpose(0, 2, 1).reshape(-1, h, w, 2)


def _grid_sample(src: np.ndarray, grid: np.ndarray) -> np.ndarray:
    """Bilinear sampling. src:(B,C,H,W) grid:(B,H,W,2) → (B,C,H,W)."""
    B, C, H, W = src.shape
    gx = ((grid[..., 0] + 1) / 2 * (W - 1)).clip(0, W - 1)
    gy = ((grid[..., 1] + 1) / 2 * (H - 1)).clip(0, H - 1)
    x0, y0 = gx.astype(int), gy.astype(int)
    x1 = (x0 + 1).clip(0, W - 1)
    y1 = (y0 + 1).clip(0, H - 1)
    wa = (x1 - gx) * (y1 - gy)
    wb = (x1 - gx) * (gy - y0)
    wc = (gx - x0) * (y1 - gy)
    wd = (gx - x0) * (gy - y0)
    out = np.zeros((B, C, H, W), dtype="float32")
    for c in range(C):
        out[:, c] = (wa * src[:, c, y0, x0] + wb * src[:, c, y1, x0]
                   + wc * src[:, c, y0, x1] + wd * src[:, c, y1, x1])
    return out


# ── ClothWarper ───────────────────────────────────────────────────────────────

class ClothWarper:
    """TPS network — warps garment tensor to body shape using pose keypoints."""

    def __init__(self, grid_size: int = 5):
        self.grid_size = grid_size
        rng = np.random.default_rng(42)
        n_params = 6 + grid_size * grid_size * 2
        self.W = rng.normal(0, 0.01, (n_params, 256)).astype("float32")

    def forward(self, garment_t: np.ndarray, pose_t: np.ndarray) -> np.ndarray:
        """garment_t: (1,3,H,W), pose_t: (1,17,2) → warped (1,3,H,W)."""
        H, W = garment_t.shape[2:]
        flat = pose_t.reshape(1, -1)                   # (1,34)
        pad  = np.zeros((1, 256 - 34), dtype="float32")
        feat = np.concatenate([flat, pad], axis=1)     # (1,256)
        theta = np.tanh(feat @ self.W.T)               # (1,n_params)
        grid  = _tps_grid(theta, H, W)                 # (1,H,W,2)
        return _grid_sample(garment_t, grid)


# ── TryOnGenerator ────────────────────────────────────────────────────────────

class TryOnGenerator:
    """Lightweight U-Net fusion: person + warped garment → try-on result."""

    def __init__(self, channels: int = 16):
        rng = np.random.default_rng(0)
        self.enc = rng.normal(0, 0.02, (channels, 6, 3, 3)).astype("float32")
        self.dec = rng.normal(0, 0.02, (3, channels, 3, 3)).astype("float32")

    @staticmethod
    def _conv(x: np.ndarray, kernel: np.ndarray) -> np.ndarray:
        B, C_in, H, W = x.shape
        C_out, _, kH, kW = kernel.shape
        pH, pW = kH // 2, kW // 2
        xp = np.pad(x, ((0,0),(0,0),(pH,pH),(pW,pW)), mode="reflect")
        out = np.zeros((B, C_out, H, W), dtype="float32")
        for oc in range(C_out):
            for ic in range(C_in):
                for ki in range(kH):
                    for kj in range(kW):
                        out[:, oc] += kernel[oc, ic, ki, kj] * xp[:, ic, ki:ki+H, kj:kj+W]
        return np.maximum(out, 0)  # ReLU

    def forward(self, person_t: np.ndarray, warped_t: np.ndarray) -> np.ndarray:
        """Inputs (1,3,H,W) → (1,3,H,W)."""
        x   = np.concatenate([person_t, warped_t], axis=1)  # (1,6,H,W)
        enc = self._conv(x,   self.enc)                      # (1,16,H,W)
        out = self._conv(enc, self.dec)                      # (1,3,H,W)
        return out.clip(0, 1)


# ── MatsyaAI ─────────────────────────────────────────────────────────────────

class MatsyaAI:
    """Top-level model — wraps warper + generator with pose extraction."""

    def __init__(self):
        self.warper    = ClothWarper()
        self.generator = TryOnGenerator()
        self._mp_pose  = None

    def _get_pose(self, pil_img: Image.Image) -> np.ndarray:
        """Extract 17 keypoints via mediapipe; fall back to centre grid."""
        try:
            import mediapipe as mp
            if self._mp_pose is None:
                self._mp_pose = mp.solutions.pose.Pose(static_image_mode=True)
            import numpy as np
            rgb = np.array(pil_img)
            res = self._mp_pose.process(rgb)
            if res.pose_landmarks:
                lm = res.pose_landmarks.landmark[:17]
                return np.array([[p.x, p.y] for p in lm], dtype="float32")
        except Exception:
            pass
        return np.zeros((17, 2), dtype="float32") + 0.5

    def forward(self, person: Image.Image, garment: Image.Image) -> Image.Image:
        H, W = 256, 192
        person_r  = resize_to(person,  W, H)
        garment_r = resize_to(garment, W, H)

        p_t = pil_to_tensor(person_r)[None]   # (1,3,H,W)
        g_t = pil_to_tensor(garment_r)[None]

        pose    = self._get_pose(person_r)[None]          # (1,17,2)
        warped  = self.warper.forward(g_t, pose)          # (1,3,H,W)
        result  = self.generator.forward(p_t, warped)     # (1,3,H,W)

        return tensor_to_pil(result[0])

    def save(self, path: str):
        import pickle
        with open(path, "wb") as f:
            pickle.dump({"warper_W": self.warper.W, "gen_enc": self.generator.enc, "gen_dec": self.generator.dec}, f)

    def load(self, path: str):
        import pickle
        with open(path, "rb") as f:
            d = pickle.load(f)
        self.warper.W        = d["warper_W"]
        self.generator.enc   = d["gen_enc"]
        self.generator.dec   = d["gen_dec"]
        return self
