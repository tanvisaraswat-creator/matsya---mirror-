"""Cross-attention for garment texture preservation in the GAN Generator.
Garment features (key/value) attend to person body regions (query),
transferring embroidery, patterns, and border details spatially.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


class CrossAttention(nn.Module):
    """Multi-head cross-attention on spatial feature maps.

    Query  = person features  (B, C, Hq, Wq)
    Key/V  = garment features (B, C, Hk, Wk)
    Output = garment texture placed on person body regions (B, C, Hq, Wq)
    """
    def __init__(self, dim: int, heads: int = 8):
        super().__init__()
        assert dim % heads == 0, f"dim={dim} must be divisible by heads={heads}"
        self.attn  = nn.MultiheadAttention(dim, heads, batch_first=True,
                                           dropout=0.0)
        self.norm  = nn.LayerNorm(dim)
        self.proj  = nn.Conv2d(dim, dim, 1)   # post-attention spatial refinement

    def forward(self, person_feat: torch.Tensor,
                garment_feat: torch.Tensor) -> torch.Tensor:
        """
        person_feat:  (B, C, Hq, Wq)
        garment_feat: (B, C, Hk, Wk) — may differ spatially, is interpolated
        Returns: (B, C, Hq, Wq)
        """
        B, C, Hq, Wq = person_feat.shape

        # Align garment spatial size to person if needed
        if garment_feat.shape[-2:] != (Hq, Wq):
            garment_feat = F.interpolate(garment_feat, (Hq, Wq),
                                         mode='bilinear', align_corners=False)

        # Flatten spatial → sequence dimension
        q  = person_feat.flatten(2).transpose(1, 2)    # (B, Hq*Wq, C)
        kv = garment_feat.flatten(2).transpose(1, 2)   # (B, Hk*Wk, C)

        # Cross-attention: person queries garment texture
        out, _ = self.attn(q, kv, kv)                  # (B, Hq*Wq, C)

        # Residual + norm + reshape back to spatial
        out = self.norm(out + q)
        out = out.transpose(1, 2).reshape(B, C, Hq, Wq)

        # Spatial projection (1×1 conv) for local texture refinement
        return self.proj(out)


class SpatialAttentionGate(nn.Module):
    """Lightweight spatial gate: learns where garment pixels should dominate.
    Used to blend garment onto person before final output.
    """
    def __init__(self, channels: int):
        super().__init__()
        self.gate = nn.Sequential(
            nn.Conv2d(channels * 2, channels, 1),
            nn.ReLU(inplace=True),
            nn.Conv2d(channels, 1, 1),
            nn.Sigmoid(),
        )

    def forward(self, person_feat: torch.Tensor,
                garment_feat: torch.Tensor) -> torch.Tensor:
        """Returns spatial weight map (B, 1, H, W) in [0,1].
        1 = garment dominates, 0 = person dominates."""
        return self.gate(torch.cat([person_feat, garment_feat], dim=1))
