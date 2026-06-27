"""
Matsya Mirror — Optimised HuggingFace IDM-VTON Integration
• Auto-resizes images to 768×1024 (optimal for IDM-VTON)
• Higher denoise steps = sharper fabric detail
• Smart fallback chain: IDM-VTON → OOTDiffusion → error
"""
import base64, tempfile, os, io

# ── Image pre-processing ──────────────────────────────────────────────
def _preprocess_image(b64: str, target_w: int = 768, target_h: int = 1024) -> str:
    """
    Decode base64 image, resize to target resolution, return base64.
    IDM-VTON produces best results at 768×1024.
    """
    try:
        from PIL import Image, ImageOps

        if ',' in b64:
            b64 = b64.split(',')[1]
        b64 += '=' * (-len(b64) % 4)
        img_bytes = base64.b64decode(b64)

        img = Image.open(io.BytesIO(img_bytes)).convert('RGB')

        # Resize preserving aspect ratio, then pad to exact target size
        img.thumbnail((target_w, target_h), Image.LANCZOS)
        padded = Image.new('RGB', (target_w, target_h), (255, 255, 255))
        offset = ((target_w - img.width) // 2, (target_h - img.height) // 2)
        padded.paste(img, offset)

        buf = io.BytesIO()
        padded.save(buf, format='JPEG', quality=95)
        return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()

    except Exception as e:
        print(f"[preprocess] Pillow not available or error: {e} — using original image")
        return b64 if b64.startswith('data:') else f'data:image/jpeg;base64,{b64}'


def _decode_to_file(b64: str, suffix: str = '.jpg') -> str:
    """Decode base64 string to a temp file. Returns temp file path."""
    if ',' in b64:
        b64 = b64.split(',')[1]
    b64 += '=' * (-len(b64) % 4)
    data = base64.b64decode(b64)
    tmp = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
    tmp.write(data)
    tmp.close()
    return tmp.name


def _read_as_b64(path: str) -> str:
    with open(path, 'rb') as f:
        return 'data:image/png;base64,' + base64.b64encode(f.read()).decode()


# ── IDM-VTON (primary — best quality) ────────────────────────────────
def run_idm_vton(user_image_b64: str, garment_image_b64: str,
                 garment_desc: str = "Indian ethnic outfit") -> str:
    """
    Calls HuggingFace yisol/IDM-VTON.
    Best model for photorealistic garment fitting.
    Free, no API key. Takes 60–180s depending on queue.
    """
    from gradio_client import Client, handle_file

    print("[IDM-VTON] Pre-processing images to 768×1024...")
    user_b64    = _preprocess_image(user_image_b64,    768, 1024)
    garment_b64 = _preprocess_image(garment_image_b64, 768, 1024)

    user_path    = _decode_to_file(user_b64)
    garment_path = _decode_to_file(garment_b64)

    try:
        print("[IDM-VTON] Connecting to HuggingFace space...")
        client = Client("yisol/IDM-VTON")

        print("[IDM-VTON] Submitting job — this takes 1–3 minutes...")
        result = client.predict(
            dict={
                "background": handle_file(user_path),
                "layers":     [],
                "composite":  None,
            },
            garm_img      = handle_file(garment_path),
            garment_des   = garment_desc,
            is_checked     = True,   # auto body-region masking
            is_checked_crop= False,  # keep full image
            denoise_steps  = 40,     # ↑ from 30 → sharper fabric, embroidery detail
            seed           = 42,
            api_name       = "/tryon"
        )

        # result = (output_image_path, masked_image_path)
        output_path = result[0]
        print(f"[IDM-VTON] ✓ Done — result at {output_path}")
        return _read_as_b64(output_path)

    finally:
        for p in [user_path, garment_path]:
            try: os.unlink(p)
            except: pass


# ── OOTDiffusion (fallback) ───────────────────────────────────────────
def run_ootdiffusion(user_image_b64: str, garment_image_b64: str,
                     garment_desc: str = "Indian ethnic outfit") -> str:
    """
    Fallback: levihsu/OOTDiffusion on HuggingFace.
    Faster than IDM-VTON but slightly lower realism.
    """
    from gradio_client import Client, handle_file

    print("[OOTDiff] Pre-processing images...")
    user_b64    = _preprocess_image(user_image_b64,    768, 1024)
    garment_b64 = _preprocess_image(garment_image_b64, 768, 1024)

    user_path    = _decode_to_file(user_b64)
    garment_path = _decode_to_file(garment_b64)

    try:
        print("[OOTDiff] Connecting...")
        client = Client("levihsu/OOTDiffusion")
        result = client.predict(
            vton_img    = handle_file(user_path),
            garm_img    = handle_file(garment_path),
            n_samples   = 1,
            n_steps     = 20,
            image_scale = 2,
            seed        = 42,
            api_name    = "/process_hd"
        )
        output_path = result[0][0]['image'] if isinstance(result[0], list) else result[0]
        print(f"[OOTDiff] ✓ Done")
        return _read_as_b64(output_path)

    finally:
        for p in [user_path, garment_path]:
            try: os.unlink(p)
            except: pass
