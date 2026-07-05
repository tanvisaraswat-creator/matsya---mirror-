"""GAN v2 training: two-branch Generator + PatchGAN Discriminator.
Usage: python matsya_ai/train.py --epochs 30 --batch 4 --out matsya_ai/checkpoints/matsya_v2_final.pkl
"""
import sys, time, pickle, argparse, csv
from pathlib import Path

import numpy as np
from PIL import Image, ImageFile
ImageFile.LOAD_TRUNCATED_IMAGES = True

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:
    import torch
    from torch.utils.data import Dataset, DataLoader
    from torch.optim import Adam
except ImportError:
    sys.exit("Run: pip install torch --index-url https://download.pytorch.org/whl/cpu")

from matsya_ai.model import Generator, Discriminator
from matsya_ai.losses import TryOnLoss

TRAIN_RES = 128          # 256 needs GPU; 128 is feasible on CPU


def _parse():
    p = argparse.ArgumentParser()
    dataset_root = str(ROOT.parent / "dataset")
    p.add_argument("--data",   nargs="+",
                   default=[f"{dataset_root}/pairs.csv",
                             f"{dataset_root}/indian_pairs.csv"])
    p.add_argument("--epochs", type=int,   default=50)
    p.add_argument("--batch",  type=int,   default=4)
    p.add_argument("--lr",         type=float, default=2e-4)
    p.add_argument("--out",        default="matsya_ai/checkpoints/matsya_v2_final.pkl")
    p.add_argument("--checkpoint", default=None,
                   help="Resume/fine-tune from existing .pkl checkpoint")
    return p.parse_args()


class PairDataset(Dataset):
    def __init__(self, csv_paths: list[str], res: int = TRAIN_RES):
        self.pairs, self.res = [], res
        for cp in csv_paths:
            if not Path(cp).exists():
                print(f"[data] skipping missing: {cp}"); continue
            with open(cp, newline='', encoding='utf-8') as f:
                for row in csv.DictReader(f):
                    p, g = row.get('model',''), row.get('garment','')
                    if p and g and Path(p).exists() and Path(g).exists():
                        self.pairs.append((p, g))
        print(f"[data] {len(self.pairs)} valid pairs")

    def __len__(self): return len(self.pairs)

    def __getitem__(self, idx):
        p_path, g_path = self.pairs[idx]
        def load(path):
            img = Image.open(path).convert("RGB").resize(
                      (self.res, self.res), Image.BILINEAR)
            arr = np.array(img, dtype='float32').transpose(2, 0, 1) / 127.5 - 1.0
            return torch.from_numpy(arr)   # (3,H,W) in [-1,1]
        return load(p_path), load(g_path)


def _save(G, D, path, meta):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'wb') as f:
        pickle.dump({"type": "gan",
                     "generator":     G.state_dict(),
                     "discriminator": D.state_dict(),
                     **meta}, f)


def main():
    args   = _parse()
    device = torch.device("cpu")
    print(f"[train] device={device}  res={TRAIN_RES}  lr={args.lr}")

    G = Generator().to(device)
    D = Discriminator().to(device)

    # Load pretrained weights for fine-tuning if checkpoint provided
    if args.checkpoint and Path(args.checkpoint).exists():
        with open(args.checkpoint, 'rb') as f:
            d = pickle.load(f)
        if d.get('type') in ('gan', 'ganv2') and 'generator' in d:
            G.load_state_dict(d['generator'], strict=False)
            print(f"[train] fine-tuning from {Path(args.checkpoint).name}")

    crit  = TryOnLoss().to(device)
    opt_G = Adam(G.parameters(), lr=args.lr, betas=(0.5, 0.999))
    opt_D = Adam(D.parameters(), lr=args.lr, betas=(0.5, 0.999))

    ds     = PairDataset(args.data)
    loader = DataLoader(ds, batch_size=args.batch, shuffle=True,
                        num_workers=0, drop_last=True)
    n_steps = len(loader)
    best    = float('inf')

    for ep in range(1, args.epochs + 1):
        G.train(); D.train()
        sum_g = sum_d = 0.0
        t0 = time.time()

        for step, (person, garment) in enumerate(loader, 1):
            person, garment = person.to(device), garment.to(device)
            inp  = torch.cat([person, garment], 1)   # (B,6,H,W)
            real = person                              # GT = model wearing garment

            # Discriminator step
            with torch.no_grad():
                fake = G(inp)
            loss_D = crit.discriminator_loss(
                D(torch.cat([person, real ], 1)),
                D(torch.cat([person, fake.detach()], 1)),
            )
            opt_D.zero_grad(); loss_D.backward(); opt_D.step()

            # Generator step
            fake   = G(inp)
            D_fake = D(torch.cat([person, fake], 1))
            loss_G, parts = crit.generator_loss(fake, real, D_fake)
            opt_G.zero_grad(); loss_G.backward(); opt_G.step()

            sum_g += loss_G.item(); sum_d += loss_D.item()
            if step % 50 == 0:
                print(f"  ep{ep:02d} {step:03d}/{n_steps} | "
                      f"G={sum_g/step:.3f} D={sum_d/step:.3f} "
                      f"l1={parts['l1']:.1f} perc={parts['perc']:.2f}")

        avg_g = sum_g / n_steps
        print(f"Epoch {ep:02d}/{args.epochs} | G={avg_g:.4f} "
              f"D={sum_d/n_steps:.4f} | {time.time()-t0:.0f}s")

        meta = {"epoch": ep, "g_loss": avg_g, "train_res": TRAIN_RES, "type": "ganv2"}
        if ep % 5 == 0:
            ep_out = args.out.replace(".pkl", f"_ep{ep:02d}.pkl")
            _save(G, D, ep_out, meta)
            print(f"  [saved] {Path(ep_out).name}")
        if avg_g < best:
            best = avg_g
            _save(G, D, args.out, meta)

    print(f"[train] done  best_G={best:.4f}  → {args.out}")


if __name__ == "__main__":
    main()
