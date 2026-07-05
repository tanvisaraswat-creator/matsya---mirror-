"""
Fast parallel download from Harshtherocking/indian-fashion-ecommerce.
10 workers, no rembg (done separately), all class labels, 5000 target.
"""
import json, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from datasets import load_dataset
import requests
from PIL import Image
from io import BytesIO

OUT  = Path(__file__).parent / "indian_garments"
MAX  = 5000
WORKERS = 10

session = requests.Session()
adapter = requests.adapters.HTTPAdapter(pool_connections=WORKERS, pool_maxsize=WORKERS)
session.mount("https://", adapter); session.mount("http://", adapter)
HEADERS = {"User-Agent": "Mozilla/5.0"}


def download_one(task: tuple) -> bool:
    uid, url, label, brand, title = task
    dest = OUT / uid
    if (dest / "raw.jpg").exists():
        return True
    try:
        r = session.get(url, timeout=5, headers=HEADERS)
        r.raise_for_status()
        img = Image.open(BytesIO(r.content)).convert("RGB")
        img = img.resize((384, 512), Image.LANCZOS)
        dest.mkdir(parents=True, exist_ok=True)
        img.save(dest / "raw.jpg", "JPEG", quality=92)
        (dest / "meta.json").write_text(json.dumps(
            {"id": uid, "label": label, "brand": brand, "title": title, "url": url},
            indent=2))
        return True
    except Exception:
        return False


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    already = sum(1 for p in OUT.iterdir() if (p / "raw.jpg").exists())
    print(f"[info] {already} already downloaded, targeting {MAX} total")

    ds = load_dataset("Harshtherocking/indian-fashion-ecommerce",
                      split="train", streaming=True)

    tasks, seen = [], 0
    for row in ds:
        if seen >= MAX * 3:   # oversample to account for failures
            break
        uid = f"{row['class_label']}_{seen:05d}"
        if not (OUT / uid / "raw.jpg").exists():
            tasks.append((uid, row["image_url"], row["class_label"],
                          row.get("brand", ""), row.get("product_title", "")))
        seen += 1

    print(f"[info] {len(tasks)} URLs to fetch with {WORKERS} workers")
    t0 = time.time()
    done = already
    fail = 0

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futs = {pool.submit(download_one, t): t for t in tasks}
        for fut in as_completed(futs):
            if fut.result():
                done += 1
            else:
                fail += 1
            total = done + fail - already
            if total % 100 == 0 and total > 0:
                elapsed = time.time() - t0
                rate = total / elapsed
                print(f"  Downloaded {done}/{MAX} | failed {fail} | {rate:.1f} img/s")
            if done >= MAX:
                pool.shutdown(wait=False, cancel_futures=True)
                break

    print(f"[done] {done} garments saved | {fail} failed | {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
