"""
Matsya Mirror — Dataset Preparation
Repo  : forgeml/viton_hd (HuggingFace)
Output: dataset/viton_hd/   ← raw download
        dataset/pairs/{id}/model.jpg + garment.png
        dataset/pairs.csv
"""
import csv, json
from pathlib import Path
from PIL import Image
from huggingface_hub import snapshot_download
from tqdm import tqdm

REPO_ID   = "forgeml/viton_hd"
BASE      = Path(__file__).parent
RAW_DIR   = BASE / "viton_hd"
PAIRS_DIR = BASE / "pairs"
CSV_PATH  = BASE / "pairs.csv"
W, H      = 768, 1024


def download() -> Path:
    print(f"[download] {REPO_ID} → {RAW_DIR}")
    path = snapshot_download(
        repo_id=REPO_ID,
        repo_type="dataset",
        local_dir=str(RAW_DIR),
    )
    return Path(path)


def find_pairs(root: Path) -> list[tuple[str, Path, Path]]:
    """Scan train/ and test/ splits for (id, model_path, garment_path)."""
    pairs = []
    for split in ("train", "test"):
        for model_dir in (root / split / "image", root / split / "img"):
            cloth_dir = model_dir.parent / "cloth"
            if not model_dir.exists() or not cloth_dir.exists():
                continue
            for mf in sorted(model_dir.iterdir()):
                if mf.suffix.lower() not in (".jpg", ".jpeg", ".png"):
                    continue
                gf = cloth_dir / mf.name
                if not gf.exists():
                    gf = cloth_dir / (mf.stem + ".jpg")
                if gf.exists():
                    pairs.append((f"{split}_{mf.stem}", mf, gf))
    return pairs


def process(pair_id: str, model_src: Path, garment_src: Path) -> dict | None:
    out = PAIRS_DIR / pair_id
    out.mkdir(parents=True, exist_ok=True)
    m_dst = out / "model.jpg"
    g_dst = out / "garment.png"
    meta  = out / "meta.json"
    if meta.exists():
        return json.loads(meta.read_text())
    try:
        Image.open(model_src).convert("RGB").resize((W, H), Image.LANCZOS).save(m_dst, "JPEG", quality=95)
        Image.open(garment_src).convert("RGB").resize((W, H), Image.LANCZOS).save(g_dst, "PNG")
        d = {"id": pair_id, "model": str(m_dst), "garment": str(g_dst)}
        meta.write_text(json.dumps(d, indent=2))
        return d
    except Exception as e:
        print(f"  [skip] {pair_id}: {e}")
        return None


def main():
    PAIRS_DIR.mkdir(parents=True, exist_ok=True)
    root   = download()
    pairs  = find_pairs(root)
    if not pairs:
        print("[warn] No pairs found — check folder layout inside the dataset.")
        return
    print(f"[info] {len(pairs)} pairs found, processing…")
    rows = []
    for pid, mf, gf in tqdm(pairs):
        d = process(pid, mf, gf)
        if d:
            rows.append(d)
    with CSV_PATH.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "model", "garment"])
        w.writeheader(); w.writerows(rows)
    print(f"[done] {len(rows)} pairs → {CSV_PATH}")


if __name__ == "__main__":
    main()
