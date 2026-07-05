"""GAN losses: LSGAN + L1 + Perceptual.  Combined weight: L1×100 + GAN×1 + Perc×10."""
import torch
import torch.nn as nn
import torch.nn.functional as F


class GANLoss(nn.Module):
    """Least-squares GAN (more stable than BCE; no vanishing gradients)."""
    def real(self, pred):  return F.mse_loss(pred, torch.ones_like(pred))
    def fake(self, pred):  return F.mse_loss(pred, torch.zeros_like(pred))
    def forward(self, pred, is_real: bool):
        return self.real(pred) if is_real else self.fake(pred)


class PerceptualLoss(nn.Module):
    """VGG-16 relu3_3 feature matching; falls back to multi-scale L1."""
    def __init__(self):
        super().__init__()
        self._vgg = None
        try:
            import torchvision.models as m
            vgg = m.vgg16(weights=m.VGG16_Weights.DEFAULT)
            self._vgg = nn.Sequential(*list(vgg.features[:16])).eval()
            for p in self._vgg.parameters():
                p.requires_grad_(False)
            print("[losses] PerceptualLoss: VGG-16 relu3_3")
        except Exception:
            print("[losses] PerceptualLoss: VGG unavailable → multi-scale L1")

    def _norm(self, x):
        mean = torch.tensor([0.485, 0.456, 0.406], device=x.device).view(1,3,1,1)
        std  = torch.tensor([0.229, 0.224, 0.225], device=x.device).view(1,3,1,1)
        return (x * 0.5 + 0.5 - mean) / std  # Tanh [-1,1] → VGG normalised

    def forward(self, fake, real):
        if self._vgg is not None:
            self._vgg = self._vgg.to(fake.device)
            return F.l1_loss(self._vgg(self._norm(fake)),
                             self._vgg(self._norm(real)))
        # Multi-scale L1 fallback (1× + 0.5× + 0.25×)
        loss = F.l1_loss(fake, real)
        for s in [0.5, 0.25]:
            sz = max(4, int(fake.shape[-1] * s))
            loss = loss + F.l1_loss(
                F.interpolate(fake, sz, mode='bilinear', align_corners=False),
                F.interpolate(real, sz, mode='bilinear', align_corners=False),
            )
        return loss / 3


class TryOnLoss(nn.Module):
    """Combined generator loss: L1 × 100 + GAN × 1 + Perceptual × 10."""
    def __init__(self):
        super().__init__()
        self.l1   = nn.L1Loss()
        self.gan  = GANLoss()
        self.perc = PerceptualLoss()

    def generator_loss(self, fake, real, D_fake):
        l1   = self.l1(fake, real)  * 100
        gan  = self.gan(D_fake, True)
        perc = self.perc(fake, real) * 10
        total = l1 + gan + perc
        return total, {"l1": l1.item(), "gan": gan.item(), "perc": perc.item()}

    def discriminator_loss(self, D_real, D_fake):
        return (self.gan(D_real, True) + self.gan(D_fake, False)) * 0.5
