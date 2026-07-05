"""GAN: U-Net Generator + PatchGAN Discriminator (PyTorch; numpy fallback)."""
import pickle
import numpy as np
from pathlib import Path

try:
    import torch
    import torch.nn as nn
    TORCH = True
except ImportError:
    TORCH = False


# ── PyTorch GAN ───────────────────────────────────────────────────────────────

if TORCH:
    class _Enc(nn.Module):
        def __init__(self, ci, co, norm=True):
            super().__init__()
            layers = [nn.Conv2d(ci, co, 4, 2, 1, bias=not norm)]
            if norm:
                layers.append(nn.InstanceNorm2d(co, affine=True))
            layers.append(nn.LeakyReLU(0.2, inplace=True))
            self.blk = nn.Sequential(*layers)
        def forward(self, x): return self.blk(x)

    class _Dec(nn.Module):
        def __init__(self, ci, co, drop=False):
            super().__init__()
            layers = [nn.ConvTranspose2d(ci, co, 4, 2, 1, bias=False),
                      nn.InstanceNorm2d(co, affine=True)]
            if drop:
                layers.append(nn.Dropout(0.5))
            layers.append(nn.ReLU(inplace=True))
            self.blk = nn.Sequential(*layers)
        def forward(self, x): return self.blk(x)

    class Generator(nn.Module):
        """U-Net: 6ch (person+garment) → 3ch try-on in [-1, 1]."""
        def __init__(self):
            super().__init__()
            self.e1 = _Enc(6,   64,  norm=False)
            self.e2 = _Enc(64,  128)
            self.e3 = _Enc(128, 256)
            self.e4 = _Enc(256, 512)
            self.bn = _Enc(512, 512, norm=False)
            self.d4 = _Dec(512,  512, drop=True)
            self.d3 = _Dec(1024, 256)
            self.d2 = _Dec(512,  128)
            self.d1 = _Dec(256,  64)
            self.out = nn.Sequential(
                nn.ConvTranspose2d(128, 3, 4, 2, 1),
                nn.Tanh(),
            )

        def forward(self, x):
            e1 = self.e1(x)
            e2 = self.e2(e1)
            e3 = self.e3(e2)
            e4 = self.e4(e3)
            b  = self.bn(e4)
            d4 = self.d4(b)
            d3 = self.d3(torch.cat([d4, e4], 1))
            d2 = self.d2(torch.cat([d3, e3], 1))
            d1 = self.d1(torch.cat([d2, e2], 1))
            return self.out(torch.cat([d1, e1], 1))

    class Discriminator(nn.Module):
        """PatchGAN: 6ch (person‖result) → patch real/fake scores."""
        def __init__(self):
            super().__init__()
            self.net = nn.Sequential(
                nn.Conv2d(6, 64, 4, 2, 1),
                nn.LeakyReLU(0.2, inplace=True),
                _Enc(64,  128),
                _Enc(128, 256),
                nn.Conv2d(256, 1, 4, 1, 1),
            )
        def forward(self, x): return self.net(x)


# ── Numpy fallback (legacy checkpoint) ───────────────────────────────────────

class _NumpyGen:
    """Runs the old 2-layer einsum model when torch is unavailable."""
    def __init__(self, enc, dec):
        self.enc, self.dec = enc, dec

    def __call__(self, person_t: np.ndarray, garment_t: np.ndarray) -> np.ndarray:
        from numpy.lib.stride_tricks import sliding_window_view
        def _conv(x, W):
            xp = np.pad(x[None], ((0,0),(0,0),(1,1),(1,1)), mode='reflect')
            p  = sliding_window_view(xp, (3,3), axis=(2,3))
            return np.einsum('bihwkl,oikl->bohw', p, W, optimize=True)[0].astype('float32')
        x = np.concatenate([person_t, garment_t], axis=0)
        h = np.maximum(_conv(x, self.enc), 0)
        return _conv(h, self.dec).clip(0, 1)


# ── Unified checkpoint loader ─────────────────────────────────────────────────

def load_checkpoint(path: str):
    """Return (model, meta).  Handles GAN torch ckpt and legacy numpy ckpt."""
    with open(path, 'rb') as f:
        d = pickle.load(f)

    if d.get('type') == 'gan' and TORCH:
        G = Generator()
        G.load_state_dict(d['generator'])
        G.eval()
        meta = {k: v for k, v in d.items() if k != 'generator'}
        return G, meta

    # Legacy numpy checkpoint  (gen_enc / gen_dec)
    return _NumpyGen(d['gen_enc'], d['gen_dec']), d
