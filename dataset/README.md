# Matsya AI — Dataset & Training

## Step-by-step to train your own try-on model

### Step 1 — Collect data
```
cd C:\Users\Tanvi\Desktop\matsya\dataset
pip install playwright requests pillow tqdm
playwright install chromium
python myntra_scraper.py
```
Scrapes Myntra for Indian ethnic wear pairs.
Target: 50,000 pairs minimum.

### Step 2 — Verify data
```
python verify_dataset.py
```
Shows quality stats and category breakdown.

### Step 3 — Fine-tune IDM-VTON on your data
```
# On a rented GPU (RunPod A100)
git clone https://github.com/yisol/IDM-VTON
cd IDM-VTON
pip install -r requirements.txt
python train.py --dataset_path ./pairs --output_dir ./matsya_model
```

### Step 4 — Export and host
```
# Convert to ONNX for fast inference
python export_onnx.py --model ./matsya_model

# Host on FastAPI
python -m uvicorn matsya_ai_server:app --port 8001
```

### Step 5 — Connect to Matsya Mirror
Update .env.local:
```
MATSYA_AI_URL=http://your-gpu-server:8001
```

---

## Dataset folder structure
```
dataset/
  pairs/
    00000/
      model.jpg     ← person wearing the outfit
      garment.jpg   ← flat garment image
      meta.json     ← name, category, price, url
    00001/
      ...
  pairs.csv         ← index of all pairs
  myntra_scraper.py
  verify_dataset.py
```

## Category targets
| Category | Pairs needed | Why |
|----------|-------------|-----|
| Lehenga | 10,000 | Complex 3-piece, hardest |
| Saree | 10,000 | 6-yard draping, unique |
| Anarkali | 8,000 | Flared silhouette |
| Salwar suit | 8,000 | Most common |
| Sharara/Gharara | 5,000 | Wide leg, distinctive |
| Kurta sets | 5,000 | Casual ethnic |
| Ethnic sets | 4,000 | Co-ord sets |
| **Total** | **50,000** | Minimum for good quality |

## GPU cost estimate (RunPod)
| GPU | Cost/hr | Training time | Total cost |
|-----|---------|--------------|-----------|
| RTX 4090 | ₹150 | 2 weeks | ₹50,400 |
| A100 40GB | ₹500 | 5 days | ₹60,000 |
| 4× A100 80GB | ₹2,000 | 3 days | ₹1,44,000 |
