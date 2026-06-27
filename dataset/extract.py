"""
Matsya Mirror — Extract VITON-HD parquet files
Input : C:/Users/Tanvi/Desktop/matsya/*.parquet
Output: dataset/pairs/{id}/model.jpg + garment.jpg
        dataset/pairs.csv
"""
import csv, glob, io
from pathlib import Path
import pandas as pd
from PIL import Image
from tqdm import tqdm

PARQUET_GLOB = r"C:\Users\Tanvi\Desktop\matsya\*.parquet"
PAIRS_DIR    = Path(__file__).parent / "pairs"
CSV_PATH     = Path(__file__).parent / "pairs.csv"
W, H         = 768, 1024


def decode(cell) -> Image.Image:
    return Image.open(io.BytesIO(cell["bytes"])).convert("RGB")


def resize(img: Image.Image) -> Image.Image:
    return img.resize((W, H), Image.LANCZOS)


def process(pair_id: str, model_img: Image.Image, garment_img: Image.Image) -> dict | None:
    out = PAIRS_DIR / pair_id
    out.mkdir(parents=True, exist_ok=True)
    m_dst = out / "model.jpg"
    g_dst = out / "garment.jpg"
    if m_dst.exists() and g_dst.exists():
        return {"id": pair_id, "model": str(m_dst), "garment": str(g_dst)}
    try:
        resize(model_img).save(m_dst,   "JPEG", quality=95)
        resize(garment_img).save(g_dst, "JPEG", quality=95)
        return {"id": pair_id, "model": str(m_dst), "garment": str(g_dst)}
    except Exception as e:
        print(f"  [skip] {pair_id}: {e}")
        return None


def main():
    PAIRS_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(glob.glob(PARQUET_GLOB))
    if not files:
        print("[error] No parquet files found at:", PARQUET_GLOB); return
    print(f"[info] {len(files)} parquet file(s) found")

    rows, global_idx = [], 0
    for fpath in files:
        fname = Path(fpath).stem[:8]
        print(f"[read] {Path(fpath).name}")
        df = pd.read_parquet(fpath, engine="pyarrow", columns=["image", "cloth"])
        for _, row in tqdm(df.iterrows(), total=len(df), desc=Path(fpath).name[:30]):
            pair_id = f"{fname}_{global_idx:05d}"
            try:
                model_img   = decode(row["image"])
                garment_img = decode(row["cloth"])
            except Exception as e:
                print(f"  [decode error] {pair_id}: {e}")
                global_idx += 1
                continue
            d = process(pair_id, model_img, garment_img)
            if d:
                rows.append(d)
            global_idx += 1

    with CSV_PATH.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "model", "garment"])
        w.writeheader()
        w.writerows(rows)

    print(f"\n[done] {len(rows)} pairs saved -> {CSV_PATH}")


if __name__ == "__main__":
    main()
