"""Quick end-to-end test: POST to /tryon, save result image."""
import base64, json, time
import urllib.request
from pathlib import Path

BASE = Path(__file__).parent

def load_b64(path: Path) -> str:
    data = path.read_bytes()
    ext  = path.suffix.lower().replace(".", "")
    mime = "png" if ext == "png" else "jpeg"
    return f"data:image/{mime};base64," + base64.b64encode(data).decode()

garments_dir = BASE / "frontend/public/garments"

tests = [
    ("champagne-saree.jpg",  "peach-lehenga.jpg",   "saree_result.jpg"),
    ("gold-lehenga.jpg",     "peach-lehenga.jpg",   "lehenga_result.jpg"),
    ("blue-anarkali.jpg",    "peach-lehenga.jpg",   "anarkali_result.jpg"),
]

for garment_name, person_name, out_name in tests:
    person_b64  = load_b64(garments_dir / person_name)
    garment_b64 = load_b64(garments_dir / garment_name)
    payload = json.dumps({"person_image": person_b64, "garment_image": garment_b64}).encode()

    req = urllib.request.Request(
        "http://localhost:8001/tryon",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read())
    ms = (time.time() - t0) * 1000

    out = BASE / out_name
    out.write_bytes(base64.b64decode(data["result_image"]))
    print(f"[{garment_name:26s}] server={data['time_ms']:6.1f}ms  round-trip={ms:6.0f}ms  -> {out_name}")
