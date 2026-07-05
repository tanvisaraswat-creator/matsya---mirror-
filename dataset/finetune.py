"""
Fine-tune Matsya AI on Indian ethnic wear pairs.
Loads matsya_final.pkl, trains on indian_pairs.csv, saves matsya_indian_final.pkl.
Usage: python dataset/finetune.py
"""
import csv, time, pickle, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from numpy.lib.stride_tricks import sliding_window_view

sys.path.insert(0, str(Path(__file__).parent.parent / "matsya-mirror-codebase"))

BASE_CKPT  = Path(__file__).parent.parent / "matsya-mirror-codebase/matsya_ai/checkpoints/matsya_final.pkl"
OUT_CKPT   = Path(__file__).parent.parent / "matsya-mirror-codebase/matsya_ai/checkpoints/matsya_indian_final.pkl"
CSV_PATH   = Path(__file__).parent / "indian_pairs.csv"   # 5000 pairs
H = W      = 96
EPOCHS, BATCH, LR = 30, 16, 1e-4


def conv2d(x, K):
    xp = np.pad(x, ((0,0),(0,0),(1,1),(1,1)), mode='reflect')
    p  = sliding_window_view(xp, (3,3), axis=(2,3))
    return np.einsum('bihwkl,oikl->bohw', p, K, optimize=True).astype('float32')

def dW(dout, x):
    xp = np.pad(x, ((0,0),(0,0),(1,1),(1,1)), mode='reflect')
    p  = sliding_window_view(xp, (3,3), axis=(2,3))
    return np.einsum('bohw,bihwkl->oikl', dout, p, optimize=True).astype('float32')

def dx(dout, K):
    Kt = K[:,:,::-1,::-1].transpose(1,0,2,3)
    dp = np.pad(dout, ((0,0),(0,0),(1,1),(1,1)), mode='constant')
    p  = sliding_window_view(dp, (3,3), axis=(2,3))
    return np.einsum('bihwkl,oikl->bohw', p, Kt, optimize=True).astype('float32')


class Adam:
    def __init__(self, lr):
        self.lr=lr; self.m={}; self.v={}; self.t=0
    def step(self, params, grads):
        self.t += 1
        bc1, bc2 = 1-0.9**self.t, 1-0.999**self.t
        for k,g in grads.items():
            self.m.setdefault(k, np.zeros_like(params[k]))
            self.v.setdefault(k, np.zeros_like(params[k]))
            self.m[k] = 0.9*self.m[k] + 0.1*g
            self.v[k] = 0.999*self.v[k] + 0.001*g*g
            params[k] -= self.lr*(self.m[k]/bc1)/(np.sqrt(self.v[k]/bc2)+1e-8)


def load_pairs():
    rows = []
    with CSV_PATH.open() as f:
        for r in csv.DictReader(f):
            m, g = Path(r['model']), Path(r['garment'])
            if m.exists() and g.exists(): rows.append((m, g))
    return rows

def load_img(p):
    return (np.array(Image.open(p).convert('RGB').resize((W,H), Image.LANCZOS),
                     dtype='float32').transpose(2,0,1) / 255.0)

def load_pair(paths):
    return load_img(paths[0]), load_img(paths[1])


def main():
    with open(BASE_CKPT, 'rb') as f: d = pickle.load(f)
    enc = d['gen_enc'].copy(); dec = d['gen_dec'].copy()
    opt = Adam(LR)
    params = {'enc': enc, 'dec': dec}

    pairs = load_pairs()
    if not pairs: print('[error] indian_pairs.csv empty'); return
    print(f'[finetune] {len(pairs)} pairs | {EPOCHS} epochs | batch {BATCH} | lr {LR}')
    print(f'  base: {BASE_CKPT.name}  ->  out: {OUT_CKPT.name}')

    rng = np.random.default_rng(7)
    idx = list(range(len(pairs)))
    steps_per_epoch = len(pairs) // BATCH

    with ThreadPoolExecutor(max_workers=4) as pool:
        for epoch in range(1, EPOCHS+1):
            t0 = time.time(); rng.shuffle(idx)
            epoch_loss = 0.0; step = 0

            for start in range(0, len(idx)-BATCH+1, BATCH):
                batch = [pairs[idx[i]] for i in range(start, start+BATCH)]
                imgs  = [f.result() for f in [pool.submit(load_pair, p) for p in batch]]
                persons  = np.stack([im[0] for im in imgs])
                garments = np.stack([im[1] for im in imgs])

                x     = np.concatenate([persons, garments], axis=1)
                h_pre = conv2d(x, params['enc'])
                h     = np.maximum(h_pre, 0)
                out   = conv2d(h, params['dec']).clip(0, 1)

                loss  = float(np.mean(np.abs(out - persons)))
                dout  = np.sign(out - persons) / out.size * ((out>0)*(out<1))
                dDec  = dW(dout, h)
                dh    = dx(dout, params['dec']) * (h_pre > 0)
                dEnc  = dW(dh, x)
                opt.step(params, {'enc': dEnc/BATCH, 'dec': dDec/BATCH})

                epoch_loss += loss; step += 1
                if step % 50 == 0:
                    print(f'  ep{epoch:02d} step {step:03d}/{steps_per_epoch} | loss {epoch_loss/step:.4f}')

            print(f'Epoch {epoch:02d}/{EPOCHS} | loss {epoch_loss/max(step,1):.4f} | {time.time()-t0:.1f}s')
            if epoch % 5 == 0:
                ckpt = OUT_CKPT.parent / f'matsya_indian_ep{epoch:02d}.pkl'
                with open(ckpt,'wb') as f:
                    pickle.dump({'warper_W': d['warper_W'], 'gen_enc': params['enc'], 'gen_dec': params['dec']}, f)
                print(f'  [saved] {ckpt.name}')

    with open(OUT_CKPT,'wb') as f:
        pickle.dump({'warper_W': d['warper_W'], 'gen_enc': params['enc'], 'gen_dec': params['dec']}, f)
    print(f'[done] -> {OUT_CKPT}')


if __name__ == '__main__':
    main()
