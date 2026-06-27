"""
Matsya Mirror — Garment Image Processor
Removes mannequin/background and upscales all garment images to 768x1024
Run: python process_garments.py
"""
import os, io, sys

# ── Install dependencies if missing ──────────────────────────────────
def install(pkg):
    import subprocess
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', pkg, '--quiet'])

try:
    from rembg import remove
except ImportError:
    print("Installing rembg...")
    install('rembg')
    from rembg import remove

try:
    from PIL import Image, ImageFilter, ImageEnhance
except ImportError:
    print("Installing Pillow...")
    install('Pillow')
    from PIL import Image, ImageFilter, ImageEnhance

# ── Config ────────────────────────────────────────────────────────────
GARMENTS_DIR = os.path.join(
    os.path.dirname(__file__),
    'matsya-mirror-codebase', 'frontend', 'public', 'garments'
)
TARGET_W, TARGET_H = 768, 1024

# ── Process ───────────────────────────────────────────────────────────
files = [f for f in os.listdir(GARMENTS_DIR) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
print(f"\n✦ Matsya Mirror — Processing {len(files)} garment images\n")

for i, fname in enumerate(files, 1):
    src = os.path.join(GARMENTS_DIR, fname)
    print(f"[{i}/{len(files)}] {fname} ...", end=' ', flush=True)

    with open(src, 'rb') as f:
        raw = f.read()

    # Remove background → transparent RGBA
    out_bytes = remove(raw)
    img = Image.open(io.BytesIO(out_bytes)).convert('RGBA')

    # Auto-crop to tight bounding box (remove empty transparent space)
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)

    # Sharpen slightly for fabric detail
    img = img.filter(ImageFilter.SHARPEN)

    # Scale to fit 768×1024 with 6% padding on each side
    pad = 0.06
    max_w = int(TARGET_W * (1 - pad * 2))
    max_h = int(TARGET_H * (1 - pad * 2))
    ratio = min(max_w / img.width, max_h / img.height)
    new_w = int(img.width * ratio)
    new_h = int(img.height * ratio)
    img_resized = img.resize((new_w, new_h), Image.LANCZOS)

    # Paste centred on white 768×1024 canvas
    canvas = Image.new('RGBA', (TARGET_W, TARGET_H), (255, 255, 255, 255))
    x = (TARGET_W - new_w) // 2
    y = (TARGET_H - new_h) // 2
    canvas.paste(img_resized, (x, y), img_resized)

    # Save as high-quality JPEG (overwrite original)
    final = canvas.convert('RGB')
    out_path = src.replace('.jpeg', '.jpg')
    final.save(out_path, 'JPEG', quality=97)

    print(f"✓  ({new_w}×{new_h} on white 768×1024)")

print(f"\n✦ All {len(files)} garments processed! Restart your browser and try again.\n")
