"""
Matsya Mirror — Indian Ethnic Wear Dataset Scraper v2
Uses Myntra's search API directly (no browser needed)
For academic/research purposes only.

Run: python myntra_scraper.py
"""

import os, json, time, random, re, csv, io
from pathlib import Path
import requests
from PIL import Image

OUTPUT_DIR = Path(__file__).parent / 'pairs'
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

MAX_PRODUCTS = 500   # start small, increase later

HEADERS = {
    'User-Agent':      'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Accept':          'application/json, text/plain, */*',
    'Accept-Language': 'en-IN,en;q=0.9',
    'Referer':         'https://www.myntra.com/',
    'Origin':          'https://www.myntra.com',
}

SEARCH_TERMS = [
    'lehenga', 'saree', 'anarkali', 'salwar suit',
    'sharara', 'kurta set', 'ethnic dress', 'palazzo suit',
    'gharara', 'indo western', 'churidar', 'patiala suit'
]

session = requests.Session()
session.headers.update(HEADERS)

def search_myntra(query: str, page: int = 1) -> list[dict]:
    """Call Myntra search API"""
    try:
        url = f'https://www.myntra.com/gateway/v2/search/{query.replace(" ", "%20")}'
        params = {
            'rawQuery':   query,
            'p':          page,
            'rows':       50,
            'o':          (page - 1) * 50,
            'plaEnabled': 'false',
        }
        r = session.get(url, params=params, timeout=15)
        if r.status_code == 200:
            data = r.json()
            return data.get('searchData', {}).get('results', {}).get('products', [])
    except Exception as e:
        print(f'  search error: {e}')
    return []

def get_product_images(product_id: int) -> list[str]:
    """Get all image URLs for a product"""
    try:
        url = f'https://www.myntra.com/gateway/v2/product/{product_id}'
        r   = session.get(url, timeout=15)
        if r.status_code == 200:
            data   = r.json()
            style  = data.get('style', {})
            media  = style.get('media', {})
            images = media.get('albums', [{}])[0].get('images', [])
            return [img.get('secureSrc', img.get('src', '')) for img in images if img]
    except:
        pass
    return []

def download_img(url: str, path: Path, size=(768, 1024)) -> bool:
    try:
        # Fix Myntra image URL for full resolution
        url = re.sub(r'h_\d+,', 'h_1080,', url)
        url = re.sub(r'q_\d+', 'q_95', url)

        r = session.get(url, timeout=20)
        if r.status_code != 200:
            return False

        img = Image.open(io.BytesIO(r.content)).convert('RGB')

        # Resize preserving aspect ratio, pad to target size
        img.thumbnail(size, Image.LANCZOS)
        canvas = Image.new('RGB', size, (255, 255, 255))
        offset = ((size[0] - img.width) // 2, (size[1] - img.height) // 2)
        canvas.paste(img, offset)
        canvas.save(path, 'JPEG', quality=95)
        return True
    except Exception as e:
        return False

# ── Main ──────────────────────────────────────────────────────────────
print('\n✦ Matsya Mirror — Dataset Scraper\n')

pairs_index = []
pair_count  = 0
seen_ids    = set()

for term in SEARCH_TERMS:
    if pair_count >= MAX_PRODUCTS:
        break

    print(f'\n  Searching: "{term}"')

    for page in range(1, 6):   # up to 5 pages per term
        if pair_count >= MAX_PRODUCTS:
            break

        products = search_myntra(term, page)
        if not products:
            break

        print(f'  Page {page}: {len(products)} products found')

        for product in products:
            if pair_count >= MAX_PRODUCTS:
                break

            pid = product.get('productId') or product.get('id')
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)

            name     = product.get('productDisplayName', '')
            brand    = product.get('brand', {}).get('name', '') if isinstance(product.get('brand'), dict) else product.get('brand', '')
            category = product.get('primaryColour', term)
            price    = product.get('price', {}).get('discounted', 0) if isinstance(product.get('price'), dict) else 0

            # Get image URLs from search result first (faster)
            search_images = product.get('images', [])
            if not search_images:
                search_images = product.get('media', {}).get('images', []) if isinstance(product.get('media'), dict) else []

            # Extract URLs
            img_urls = []
            for img in search_images:
                src = img.get('secureSrc') or img.get('src') or ''
                if src:
                    img_urls.append(src)

            # If less than 2 images in search result, fetch product page
            if len(img_urls) < 2:
                time.sleep(random.uniform(0.5, 1.0))
                img_urls = get_product_images(pid)

            if len(img_urls) < 2:
                continue

            # Save pair
            pair_dir = OUTPUT_DIR / f'{pair_count:05d}'
            pair_dir.mkdir(exist_ok=True)

            model_url   = img_urls[0]   # front model shot
            garment_url = img_urls[-1]  # detail/flat shot

            ok1 = download_img(model_url,   pair_dir / 'model.jpg')
            ok2 = download_img(garment_url, pair_dir / 'garment.jpg')

            if ok1 and ok2:
                meta = {
                    'id': pid, 'name': name, 'brand': brand,
                    'category': term, 'price': price,
                    'model_url': model_url, 'garment_url': garment_url,
                }
                with open(pair_dir / 'meta.json', 'w') as f:
                    json.dump(meta, f)

                pairs_index.append({
                    'pair_id':  f'{pair_count:05d}',
                    'model':    str(pair_dir / 'model.jpg'),
                    'garment':  str(pair_dir / 'garment.jpg'),
                    'category': term, 'name': name,
                })
                pair_count += 1
                print(f'    ✓ [{pair_count}] {name[:50]}')
            else:
                # Clean up empty dir
                try: pair_dir.rmdir()
                except: pass

            time.sleep(random.uniform(0.8, 1.5))

# Save CSV
csv_path = OUTPUT_DIR.parent / 'pairs.csv'
with open(csv_path, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['pair_id','model','garment','category','name'])
    w.writeheader()
    w.writerows(pairs_index)

print(f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ✦ Done!  Collected {pair_count} training pairs
  Saved to: {OUTPUT_DIR}
  CSV:      {csv_path}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
