"""GAN v2: two-branch U-Net + cross-attention + PatchGAN (PyTorch; numpy fallback)."""
import pickle
import numpy as np
from pathlib import Path

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    TORCH = True
except ImportError:
    TORCH = False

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
        """Two-branch U-Net: person(3ch) + garment(3ch) → try-on(3ch).
        Cross-attention at bottleneck fuses garment texture onto person."""
        def __init__(self):
            super().__init__()
            # Person encoder
            self.pe1 = _Enc(3,   64,  norm=False)
            self.pe2 = _Enc(64,  128)
            self.pe3 = _Enc(128, 256)
            self.pe4 = _Enc(256, 512)
            self.pbn = _Enc(512, 512, norm=False)
            # Garment encoder (3 levels + projection to 512)
            self.ge1 = _Enc(3,   64,  norm=False)
            self.ge2 = _Enc(64,  128)
            self.ge3 = _Enc(128, 256)
            self.gproj = nn.Conv2d(256, 512, 1)
            # Cross-attention at bottleneck
            from .attention import CrossAttention
            self.attn = CrossAttention(512, heads=8)
            # Decoder (skip connections from person encoder)
            self.d4 = _Dec(512,  512, drop=True)
            self.d3 = _Dec(1024, 256)
            self.d2 = _Dec(512,  128)
            self.d1 = _Dec(256,  64)
            self.out = nn.Sequential(
                nn.ConvTranspose2d(128, 3, 4, 2, 1),
                nn.Tanh(),
            )

        def forward(self, person_or_6ch, garment=None):
            if garment is None:               # legacy 6ch interface
                person  = person_or_6ch[:, :3]
                garment = person_or_6ch[:, 3:]
            else:
                person = person_or_6ch
            # Person branch
            pe1 = self.pe1(person)
            pe2 = self.pe2(pe1)
            pe3 = self.pe3(pe2)
            pe4 = self.pe4(pe3)
            pb  = self.pbn(pe4)               # (B,512,H/16,W/16)
            # Garment branch
            gb = self.gproj(self.ge3(self.ge2(self.ge1(garment))))  # (B,512,H/8,W/8)
            # Cross-attention: person queries garment texture
            fused = self.attn(pb, gb)         # (B,512,H/16,W/16)
            # Decoder
            d4 = self.d4(fused)
            d3 = self.d3(torch.cat([d4, pe4], 1))
            d2 = self.d2(torch.cat([d3, pe3], 1))
            d1 = self.d1(torch.cat([d2, pe2], 1))
            return self.out(torch.cat([d1, pe1], 1))

    class Discriminator(nn.Module):
        """PatchGAN: 6ch (person‖result) → patch real/fake scores."""
        def __init__(self):
            super().__init__()
            self.net = nn.Sequential(
                nn.Conv2d(6, 64, 4, 2, 1),
                nn.LeakyReLU(0.2, inplace=True),
                _Enc(64, 128), _Enc(128, 256),
                nn.Conv2d(256, 1, 4, 1, 1),
            )
        def forward(self, x): return self.net(x)


class _NumpyGen:
    """Legacy 2-layer einsum model."""
    def __init__(self, enc, dec):
        self.enc, self.dec = enc, dec
    def __call__(self, person_t, garment_t):
        from numpy.lib.stride_tricks import sliding_window_view
        def _c(x, W):
            xp = np.pad(x[None], ((0,0),(0,0),(1,1),(1,1)), mode='reflect')
            p  = sliding_window_view(xp, (3,3), axis=(2,3))
            return np.einsum('bihwkl,oikl->bohw', p, W, optimize=True)[0].astype('float32')
        x = np.concatenate([person_t, garment_t], 0)
        return _c(np.maximum(_c(x, self.enc), 0), self.dec).clip(0, 1)


def load_checkpoint(path: str):
    """Return (model, meta). Handles ganv2, gan, and legacy numpy checkpoints."""
    with open(path, 'rb') as f:
        d = pickle.load(f)
    if TORCH and d.get('type') in ('gan', 'ganv2'):
        G = Generator()
        G.load_state_dict(d['generator'], strict=False)
        G.eval()
        return G, {k: v for k, v in d.items() if k != 'generator'}
    return _NumpyGen(d['gen_enc'], d['gen_dec']), d
