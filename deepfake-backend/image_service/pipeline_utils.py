# pipeline_utils.py
import io
import numpy as np
from PIL import Image, ImageFile, ExifTags
import cv2

ImageFile.LOAD_TRUNCATED_IMAGES = True

# ---- helpers: normalize to 0..1 safely ----
def _norm01(x, minv=0.0, maxv=1.0):
    if np.isnan(x) or np.isinf(x):
        return 0.0
    if maxv == minv:
        return 0.0
    v = (x - minv) / (maxv - minv)
    return float(np.clip(v, 0.0, 1.0))

# 1) blur score: higher -> more sharp; convert to 0..1 where 1 = very blurry (we invert)
def estimate_blur_score(pil_img):
    """
    Returns float in [0,1] where 0 = sharp, 1 = blurry.
    Uses Laplacian variance (higher variance => sharper).
    We map variance -> 0..1 with a safe clamp.
    """
    try:
        img = np.array(pil_img.convert("RGB"))
        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
        var = cv2.Laplacian(gray, cv2.CV_64F).var()
        # Empirical map: var ~ [0, 1000+] -> we invert so bigger var = sharper -> lower blurry score
        # map var 0..1000 to 1..0
        clipped = np.clip(var, 0, 1000)
        sharpness_norm = clipped / 1000.0  # 0..1
        blur_score = 1.0 - sharpness_norm
        return float(np.clip(blur_score, 0.0, 1.0))
    except Exception:
        return 0.0

# 2) jpeg blockiness: compare original to low-quality re-encode -> MSE -> map to 0..1
def jpeg_blockiness_score(img_bytes):
    try:
        pil = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        # re-encode at low quality to emphasize blockiness
        buf = io.BytesIO()
        pil.save(buf, format="JPEG", quality=40)
        rec = Image.open(io.BytesIO(buf.getvalue())).convert("RGB")
        orig = np.array(pil).astype(np.float32) / 255.0
        rec_np = np.array(rec).astype(np.float32) / 255.0
        mse = np.mean((orig - rec_np) ** 2)
        # MSE usually small (0..0.1) -> scale up and tanh
        scaled = np.tanh(mse * 50.0)
        return float(np.clip(scaled, 0.0, 1.0))
    except Exception:
        return 0.0

# 3) edge inconsistency: sobel magnitude std/mean -> normalized
def edge_inconsistency_score(pil_img):
    try:
        img = np.array(pil_img.convert("RGB"))
        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32)
        sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0)
        sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1)
        mag = np.sqrt(sobelx ** 2 + sobely ** 2)
        mean_mag = np.mean(mag) + 1e-8
        std_mag = np.std(mag)
        ratio = std_mag / mean_mag
        # ratio typically small; map reasonable range 0..1.5 to 0..1
        clipped = np.clip(ratio, 0.0, 1.5)
        return float(_norm01(clipped, 0.0, 1.5))
    except Exception:
        return 0.0

# 4) metadata flags: EXIF checks
def quick_metadata_flags(img_bytes):
    flags = []
    try:
        img = Image.open(io.BytesIO(img_bytes))
        exif = {}
        try:
            raw = img._getexif() or {}
            for k, v in raw.items():
                tag = ExifTags.TAGS.get(k, k)
                exif[tag] = v
        except Exception:
            raw = {}
        keys = list(exif.keys())
        if not keys:
            flags.append("No EXIF found")
            return flags
        if "DateTime" not in keys and "DateTimeOriginal" not in keys:
            flags.append("Missing DateTime EXIF")
        if "Software" in keys:
            flags.append("Software tag present")
    except Exception:
        flags.append("EXIF read error")
    return flags
