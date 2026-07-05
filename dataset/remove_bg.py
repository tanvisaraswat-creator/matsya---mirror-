"""
Batch background removal after fast download.
Reads raw.jpg -> writes garment.jpg using rembg, 4 workers.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image
from rembg import remove, new_session

OUT = Path(__file__).parent / "indian_garments"

def process_one(folder: Path, rembg_session) -> bool:
    raw = folder / "raw.jpg"
    dst = folder / "garment.jpg"
    if dst.exists() or not raw.exists():
        return dst.exists()
    try:
        img  = Image.open(raw).convert("RGBA")
        rgba = remove(img, session=rembg_session)
        bg   = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[3])
        bg.save(dst, "JPEG", quality=92)
        return True
    except Exception as e:
        print(f"  [skip] {folder.name}: {e}")
        return False


def main():
    folders = [p for p in OUT.iterdir() if (p / "raw.jpg").exists() and not (p / "garment.jpg").exists()]
    already = sum(1 for p in OUT.iterdir() if (p / "garment.jpg").exists())
    print(f"[rembg] {len(folders)} to process | {already} already done")

    if not folders:
        print("[done] nothing to do"); return

    # rembg session is NOT thread-safe — use 1 worker with pre-loaded model
    # (rembg's onnxruntime is single-threaded anyway; more workers just fight each other)
    rembg_session = new_session("u2net")
    done = 0
    for folder in folders:
        if process_one(folder, rembg_session):
            done += 1
        if done % 50 == 0 and done > 0:
            print(f"  bg removed {done}/{len(folders)}")

    print(f"[done] {done} garment.jpg written")


if __name__ == "__main__":
    main()
