"""
Matsya Mirror — Dataset Verifier
Run after scraping to check quality of collected pairs.

Run: python verify_dataset.py
"""

import os, json, csv
from pathlib import Path
from PIL import Image

PAIRS_DIR = Path(__file__).parent / 'pairs'

print('\n✦ Verifying dataset...\n')

total = 0
valid = 0
bad   = []

categories = {}

for pair_dir in sorted(PAIRS_DIR.iterdir()):
    if not pair_dir.is_dir():
        continue
    total += 1

    model_path   = pair_dir / 'model.jpg'
    garment_path = pair_dir / 'garment.jpg'
    meta_path    = pair_dir / 'meta.json'

    issues = []

    # Check files exist
    if not model_path.exists():   issues.append('missing model.jpg')
    if not garment_path.exists(): issues.append('missing garment.jpg')

    # Check image quality
    if model_path.exists():
        try:
            img = Image.open(model_path)
            w, h = img.size
            if w < 300 or h < 400:
                issues.append(f'model too small: {w}x{h}')
        except:
            issues.append('model.jpg corrupt')

    if garment_path.exists():
        try:
            img = Image.open(garment_path)
            w, h = img.size
            if w < 300 or h < 300:
                issues.append(f'garment too small: {w}x{h}')
        except:
            issues.append('garment.jpg corrupt')

    # Read meta
    cat = 'unknown'
    if meta_path.exists():
        with open(meta_path) as f:
            meta = json.load(f)
            cat  = meta.get('category', 'unknown')

    if issues:
        bad.append({'pair': pair_dir.name, 'issues': issues})
    else:
        valid += 1
        categories[cat] = categories.get(cat, 0) + 1

print(f'  Total pairs:   {total}')
print(f'  Valid pairs:   {valid}')
print(f'  Bad pairs:     {len(bad)}')
print()
print('  Category breakdown:')
for cat, count in sorted(categories.items(), key=lambda x: -x[1]):
    bar = '█' * min(count // 5, 40)
    print(f'    {cat:<30} {count:>4}  {bar}')

if bad:
    print(f'\n  Bad pairs (first 10):')
    for b in bad[:10]:
        print(f'    {b["pair"]}: {", ".join(b["issues"])}')

print(f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Dataset quality: {valid/max(total,1)*100:.1f}% valid
  {'✓ Ready for training!' if valid >= 1000 else '⚠ Need more data — run scraper again'}
  Minimum recommended: 10,000 pairs
  Ideal for good quality: 50,000+ pairs
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
