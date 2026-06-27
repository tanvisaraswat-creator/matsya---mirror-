# Matsya Mirror 🪞

**AI-powered virtual try-on for Indian ethnic wear** — try on lehengas, sarees, kurtas and more from your phone or laptop, without stepping into a fitting room.

---

## What it does

Upload your photo + select an outfit → Matsya Mirror drapes the garment onto your body using a custom-trained AI model. No third-party APIs. No data sent to the cloud. Everything runs locally.

- Pose estimation via MediaPipe (17 keypoints)
- Garment background removal via rembg
- TPS cloth warping + U-Net fusion, trained on VITON-HD
- Canvas composite fallback when AI server is offline

---

## Tech Stack

| Layer | Tech |
|---|---|
| Frontend | Next.js 14 (App Router), TypeScript |
| Backend | FastAPI + Uvicorn (port 8000) |
| AI Server | FastAPI + Uvicorn (port 8001) |
| AI Model | Custom — NumPy + Adam, no PyTorch |
| Pose | MediaPipe |
| Bg Remove | rembg |
| Dataset | VITON-HD (`forgeml/viton_hd`) |

---

## Project Structure

```
matsya/
  matsya-mirror-codebase/
    frontend/          — Next.js app (port 3000)
    backend/           — FastAPI main server (port 8000)
    matsya_ai/         — Custom AI model + training + inference server
      model.py         — ClothWarper (TPS) + TryOnGenerator (U-Net)
      train.py         — Vectorised batch training, Adam optimiser
      inference.py     — load_model() + run_tryon()
      server.py        — FastAPI AI server (port 8001)
      utils.py         — Shared image helpers
  dataset/
    prepare.py         — Download VITON-HD via HuggingFace
    extract.py         — Extract parquet files → pairs/
    pairs.csv          — Index of model + garment image paths
```

---

## How to Run

### 1. Frontend
```bash
cd matsya-mirror-codebase/frontend
npm install
npm run dev
# → http://localhost:3000
```

### 2. AI Server
```bash
cd matsya-mirror-codebase
pip install fastapi uvicorn pillow numpy scipy mediapipe rembg
python -m matsya_ai.server
# → http://localhost:8001
```

### 3. Backend (optional)
```bash
cd matsya-mirror-codebase/backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 4. Environment
Create `frontend/.env.local`:
```
MATSYA_AI_URL=http://localhost:8001
```

---

## Dataset

**VITON-HD** — 2,912 person + garment pairs extracted from `forgeml/viton_hd` on HuggingFace.

```bash
# Download and extract
python dataset/extract.py
```

Images resized to 768×1024 for storage, downscaled to 96×96 during training for CPU speed.

---

## Training

Custom 2-layer conv model trained with real backpropagation + Adam on CPU (no GPU needed).

```bash
cd matsya-mirror-codebase
python -m matsya_ai.train \
  --csv dataset/pairs.csv \
  --epochs 10 \
  --batch 8 \
  --lr 5e-4 \
  --out matsya_ai/checkpoints
```

**Results (10 epochs, ~11 minutes on laptop CPU):**

| Epoch | Loss |
|---|---|
| 1 | 0.0951 |
| 4 | 0.0233 |
| 8 | 0.0180 |
| 10 | 0.0169 |

Loss dropped from **0.37 → 0.017** — 95% reduction. Checkpoints saved every 2 epochs.

---

## API

### AI Server — `POST /tryon`
```json
// Request
{ "person_image": "<base64>", "garment_image": "<base64>" }

// Response
{ "result_image": "<base64>", "time_ms": 840 }
```

### AI Server — `GET /health`
```json
{ "model_loaded": true, "gpu": false, "version": "1.0.0" }
```

---

## Author

**Tanvi** — built Matsya Mirror end to end: dataset pipeline, custom AI model, training loop, inference server, and Next.js frontend.

---

## License

MIT
