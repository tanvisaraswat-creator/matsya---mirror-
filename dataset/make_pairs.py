"""
Pair VITON-HD person photos with Indian garment images.
Output: dataset/indian_pairs/{id}/model.jpg + garment.jpg
        dataset/indian_pairs.csv
"""
import csv, random, shutil
from pathlib import Path

PAIRS_DIR   = Path(__file__).parent / "pairs"           # VITON-HD persons
GARMENT_DIR = Path(__file__).parent / "indian_garments"
OUT_DIR     = Path(__file__).parent / "indian_pairs"
CSV_PATH    = Path(__file__).parent / "indian_pairs.csv"
N_PAIRS     = 5000
SEED        = 42


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    persons  = sorted(p / "model.jpg" for p in PAIRS_DIR.iterdir()
                      if (p / "model.jpg").exists())
    # use garment.jpg if bg-removed, else fall back to raw.jpg
    garments = []
    for g in GARMENT_DIR.iterdir():
        if (g / "garment.jpg").exists():   garments.append(g / "garment.jpg")
        elif (g / "raw.jpg").exists():     garments.append(g / "raw.jpg")
    garments.sort()

    if not persons:
        print("[error] No person images in dataset/pairs/"); return
    if not garments:
        print("[error] No garments in dataset/indian_garments/"); return

    print(f"[info] {len(persons)} persons | {len(garments)} garments -> {N_PAIRS} pairs")

    rng = random.Random(SEED)
    rows = []
    for i in range(N_PAIRS):
        person  = rng.choice(persons)
        garment = rng.choice(garments)
        uid     = f"indian_{i:05d}"
        dest    = OUT_DIR / uid
        dest.mkdir(parents=True, exist_ok=True)
        m_dst = dest / "model.jpg"
        g_dst = dest / "garment.jpg"
        if not m_dst.exists():
            shutil.copy2(person,  m_dst)
        if not g_dst.exists():
            shutil.copy2(garment, g_dst)
        rows.append({"id": uid, "model": str(m_dst), "garment": str(g_dst)})
        if (i + 1) % 200 == 0:
            print(f"  {i+1}/{N_PAIRS}")

    with CSV_PATH.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "model", "garment"])
        w.writeheader(); w.writerows(rows)

    print(f"[done] {len(rows)} pairs -> {CSV_PATH}")


if __name__ == "__main__":
    main()
