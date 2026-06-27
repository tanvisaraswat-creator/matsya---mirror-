"""
Matsya AI — Optimised Training
Vectorised batch einsum · ThreadPool prefetch (4 workers) · Adam · 96x96
Usage: python -m matsya_ai.train --epochs 10 --batch 8
"""
import csv, time, argparse, pickle
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from numpy.lib.stride_tricks import sliding_window_view

TRAIN_H = TRAIN_W = 96    # CPU-safe; 768x1024 dataset images are downscaled here
ENC_CH  = 16


# ── Vectorised conv (entire batch in one einsum) ──────────────────────────────

def conv2d(x: np.ndarray, W: np.ndarray, pad: int = 1) -> np.ndarray:
    """x:(B,Ci,H,W)  W:(Co,Ci,3,3)  →  (B,Co,H,W)  reflect-padded."""
    xp = np.pad(x, ((0,0),(0,0),(pad,pad),(pad,pad)), mode='reflect')
    p  = sliding_window_view(xp, (3,3), axis=(2,3))          # (B,Ci,H,W,3,3)
    return np.einsum('bihwkl,oikl->bohw', p, W, optimize=True).astype('float32')


def dW(dout: np.ndarray, x: np.ndarray, pad: int = 1) -> np.ndarray:
    """Gradient w.r.t. kernel.  dout:(B,Co,H,W)  x:(B,Ci,H,W)  →  (Co,Ci,3,3)."""
    xp = np.pad(x, ((0,0),(0,0),(pad,pad),(pad,pad)), mode='reflect')
    p  = sliding_window_view(xp, (3,3), axis=(2,3))
    return np.einsum('bohw,bihwkl->oikl', dout, p, optimize=True).astype('float32')


def dx(dout: np.ndarray, W: np.ndarray, pad: int = 1) -> np.ndarray:
    """Transposed conv — gradient w.r.t. input.
    dout:(B,Co,H,W)  W:(Co,Ci,3,3)  →  (B,Ci,H,W)."""
    W_t = W[:, :, ::-1, ::-1].transpose(1, 0, 2, 3)          # (Ci,Co,3,3)
    dp  = np.pad(dout, ((0,0),(0,0),(pad,pad),(pad,pad)), mode='constant')
    p   = sliding_window_view(dp, (3,3), axis=(2,3))          # (B,Co,H,W,3,3)
    return np.einsum('bihwkl,oikl->bohw', p, W_t, optimize=True).astype('float32')


# ── Adam ──────────────────────────────────────────────────────────────────────

class Adam:
    def __init__(self, lr: float = 5e-4, b1: float = 0.9, b2: float = 0.999):
        self.lr, self.b1, self.b2 = lr, b1, b2
        self.m: dict = {}; self.v: dict = {}; self.t = 0

    def step(self, params: dict, grads: dict) -> None:
        self.t += 1
        bc1, bc2 = 1 - self.b1**self.t, 1 - self.b2**self.t
        for k, g in grads.items():
            self.m.setdefault(k, np.zeros_like(params[k]))
            self.v.setdefault(k, np.zeros_like(params[k]))
            self.m[k] = self.b1 * self.m[k] + (1 - self.b1) * g
            self.v[k] = self.b2 * self.v[k] + (1 - self.b2) * g * g
            params[k] -= self.lr * (self.m[k]/bc1) / (np.sqrt(self.v[k]/bc2) + 1e-8)


# ── Data loading ──────────────────────────────────────────────────────────────

def load_pairs(csv_path: Path) -> list:
    rows = []
    with csv_path.open() as f:
        for r in csv.DictReader(f):
            m, g = Path(r['model']), Path(r['garment'])
            if m.exists() and g.exists():
                rows.append((m, g))
    return rows


def _load_one(paths: tuple) -> tuple:
    def _read(p):
        return (np.array(Image.open(p).convert('RGB')
                         .resize((TRAIN_W, TRAIN_H), Image.LANCZOS),
                         dtype='float32').transpose(2, 0, 1) / 255.0)
    return _read(paths[0]), _read(paths[1])


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv',    default='dataset/pairs.csv')
    ap.add_argument('--epochs', type=int,   default=10)
    ap.add_argument('--batch',  type=int,   default=8)
    ap.add_argument('--lr',     type=float, default=5e-4)
    ap.add_argument('--out',    default='matsya_ai/checkpoints')
    args = ap.parse_args()

    ckpt_dir = Path(args.out)
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    pairs = load_pairs(Path(args.csv))
    if not pairs:
        print('[error] pairs.csv empty — run dataset/extract.py first.'); return

    steps_per_epoch = len(pairs) // args.batch
    print(f'[train] {len(pairs)} pairs | {TRAIN_W}x{TRAIN_H} | batch {args.batch} | '
          f'{steps_per_epoch} steps/ep | {args.epochs} epochs | lr {args.lr}')

    rng = np.random.default_rng(42)
    enc = rng.normal(0, 0.02, (ENC_CH, 6, 3, 3)).astype('float32')
    dec = rng.normal(0, 0.02, (3, ENC_CH, 3, 3)).astype('float32')
    params = {'enc': enc, 'dec': dec}
    opt    = Adam(lr=args.lr)
    idx    = list(range(len(pairs)))

    with ThreadPoolExecutor(max_workers=4) as pool:
        for epoch in range(1, args.epochs + 1):
            t0 = time.time()
            rng.shuffle(idx)
            epoch_loss, step = 0.0, 0

            for start in range(0, len(idx) - args.batch + 1, args.batch):
                batch_paths = [pairs[idx[i]] for i in range(start, start + args.batch)]

                # prefetch: 4 threads load images in parallel
                futures = [pool.submit(_load_one, p) for p in batch_paths]
                imgs    = [f.result() for f in futures]

                persons  = np.stack([im[0] for im in imgs])   # (B,3,H,W)
                garments = np.stack([im[1] for im in imgs])   # (B,3,H,W)

                # ── forward ──────────────────────────────────────────────────
                x     = np.concatenate([persons, garments], axis=1)  # (B,6,H,W)
                h_pre = conv2d(x, params['enc'])                      # (B,16,H,W)
                h     = np.maximum(h_pre, 0)                          # ReLU
                out   = conv2d(h, params['dec']).clip(0, 1)           # (B,3,H,W)

                # ── loss + backward ───────────────────────────────────────────
                loss   = float(np.mean(np.abs(out - persons)))
                d_out  = np.sign(out - persons) / out.size
                d_out *= (out > 0) * (out < 1)                        # clip gate

                d_dec  = dW(d_out, h)
                d_h    = dx(d_out, params['dec']) * (h_pre > 0)       # ReLU gate
                d_enc  = dW(d_h,   x)

                opt.step(params, {'enc': d_enc / args.batch,
                                  'dec': d_dec / args.batch})
                epoch_loss += loss
                step       += 1

                if step % 50 == 0:
                    print(f'  ep{epoch:02d} step {step:04d}/{steps_per_epoch} | '
                          f'loss {epoch_loss/step:.4f}')

            elapsed = time.time() - t0
            print(f'Epoch {epoch:02d}/{args.epochs} | '
                  f'loss {epoch_loss/max(step,1):.4f} | {elapsed:.1f}s')

            if epoch % 2 == 0:
                ckpt = ckpt_dir / f'matsya_ep{epoch:02d}.pkl'
                with open(ckpt, 'wb') as f:
                    pickle.dump({'warper_W': np.zeros((56,256), dtype='float32'),
                                 'gen_enc': params['enc'], 'gen_dec': params['dec']}, f)
                print(f'  [saved] {ckpt}')

    final = ckpt_dir / 'matsya_final.pkl'
    with open(final, 'wb') as f:
        pickle.dump({'warper_W': np.zeros((56,256), dtype='float32'),
                     'gen_enc': params['enc'], 'gen_dec': params['dec']}, f)
    print(f'[done] Training complete -> {final}')


if __name__ == '__main__':
    main()
