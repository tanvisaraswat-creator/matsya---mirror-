"""
Matsya Mirror — Garment Image Fixer
Removes mannequin/background from all garment images
Works on Python 3.13, no PyTorch needed
Run: python check_gpu_and_fix.py
"""
import subprocess, sys, os, io

def install(pkg):
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', pkg, '-q',
                           '--break-system-packages'],
                          stderr=subprocess.DEVNULL)

# Install deps
print("\n✦ Installing dependencies...")
for pkg in ['Pillow', 'onnxruntime', 'rembg']:
    try:
        install(pkg)
        print(f"  ✓ {pkg}")
    except:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', pkg, '-q'])
        print(f"  ✓ {pkg}")

from rembg import remove, new_session
from PIL import Image, ImageFilter

GARMENTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
    'matsya-mirror-codebase', 'frontend', 'public', 'garments')

TARGET_W, TARGET_H = 768, 1024

files = [f for f in os.listdir(GARMENTS_DIR)
         if f.lower().endswith(('.jpg', '.jpeg', '.png'))]

print(f"\n✦ Processing {len(files)} garment images...\n")
session = new_session('u2net')

for i, fname in enumerate(files, 1):
    src = os.path.join(GARMENTS_DIR, fname)
    print(f"  [{i}/{len(files)}] {fname}...", end=' ', flush=True)

    with open(src, 'rb') as f:
        raw = f.read()

    out = remove(raw, session=session)
    img = Image.open(io.BytesIO(out)).convert('RGBA')

    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)

    img = img.filter(ImageFilter.SHARPEN)

    ratio = min((TARGET_W * 0.9) / img.width, (TARGET_H * 0.9) / img.height)
    nw, nh = int(img.width * ratio), int(img.height * ratio)
    img = img.resize((nw, nh), Image.LANCZOS)

    canvas = Image.new('RGBA', (TARGET_W, TARGET_H), (255, 255, 255, 255))
    canvas.paste(img, ((TARGET_W - nw) // 2, (TARGET_H - nh) // 2), img)
    canvas.convert('RGB').save(src, 'JPEG', quality=97)
    print(f"✓")

print(f"\n✦ Done! All {len(files)} garments cleaned.\n")
print("  Now restart the frontend and try again at http://localhost:3000/mirror\n")
