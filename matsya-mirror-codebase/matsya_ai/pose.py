"""18-point body pose detection via mediapipe Pose.
Keypoints: nose + neck(computed) + shoulders, elbows, wrists, hips, knees,
           ankles + waist-L/R(computed) + mid-hip(computed) = 18 points.
"""
import numpy as np
from PIL import Image, ImageDraw

# MediaPipe Pose landmark indices for the 13 real body joints
_MP_IDX = [0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]
NAMES   = ["nose","l_sho","r_sho","l_elb","r_elb","l_wri","r_wri",
           "l_hip","r_hip","l_kne","r_kne","l_ank","r_ank",
           "neck","mid_hip","l_waist","r_waist","chest"]

_SKELETON = [(1,2),(1,13),(2,13),(1,3),(2,4),(3,5),(4,6),
             (7,8),(7,14),(8,14),(7,9),(8,10),(9,11),(10,12)]


def get_keypoints(img: Image.Image) -> np.ndarray | None:
    """Return (18, 2) float32 in [0,1] or None if detection fails.
    Indices match NAMES list above."""
    try:
        import mediapipe as mp
        pose = mp.solutions.pose.Pose(static_image_mode=True,
                                      min_detection_confidence=0.4,
                                      model_complexity=1)
        rgb = np.array(img.convert("RGB"))
        res = pose.process(rgb)
        pose.close()
        if not res.pose_landmarks:
            return None
        lm = res.pose_landmarks.landmark
        pts = np.array([[lm[i].x, lm[i].y] for i in _MP_IDX], dtype='float32')
    except Exception:
        return None

    # Compute 5 virtual keypoints from real ones
    l_sho, r_sho = pts[1], pts[2]   # shoulders
    l_hip, r_hip = pts[7], pts[8]   # hips

    neck    = (l_sho + r_sho) * 0.5
    mid_hip = (l_hip + r_hip) * 0.5
    l_waist = (l_sho + l_hip) * 0.5
    r_waist = (r_sho + r_hip) * 0.5
    chest   = (neck + mid_hip) * 0.5

    kp18 = np.vstack([pts, neck, mid_hip, l_waist, r_waist, chest])  # (18,2)
    return kp18.astype('float32')


def draw_skeleton(img: Image.Image, kp18: np.ndarray,
                  radius: int = 4, colour: str = "#00FF88") -> Image.Image:
    """Overlay pose skeleton on image for debugging. Returns new PIL image."""
    out  = img.convert("RGB").copy()
    draw = ImageDraw.Draw(out)
    W, H = out.size
    pts  = [(int(x * W), int(y * H)) for x, y in kp18]

    for a, b in _SKELETON:
        if a < len(pts) and b < len(pts):
            draw.line([pts[a], pts[b]], fill=colour, width=2)
    for x, y in pts:
        draw.ellipse([x - radius, y - radius, x + radius, y + radius],
                     fill=colour, outline="white")
    return out
