# app.py - Image detection backend (FastAPI)
# Run: uvicorn app:app --reload --port 8010

import os
import io
import math
import time
import base64
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware

from PIL import Image, ImageFile, ExifTags
# Handle truncated images (useful for uploads that might be slightly corrupted)
ImageFile.LOAD_TRUNCATED_IMAGES = True

import numpy as np
import cv2
import joblib

# Try import tensorflow but allow app to still start if missing
try:
    import tensorflow as tf
    # Explicitly import the preprocessing function
    from tensorflow.keras.applications.xception import preprocess_input as xception_preprocess
    print("TensorFlow version:", getattr(tf, "__version__", "unknown"))
except Exception as e:
    print("TensorFlow not available on startup:", e)
    tf = None
    xception_preprocess = None

APP_DIR = Path(__file__).parent
MODEL = None
PREDICT_FN = None
FUSION_PIPE = None

# Config
SAVED_MODEL_DIR = APP_DIR / "model" / "SavedModel"
FUSION_PATH = APP_DIR / "model" / "logistic_regression_model.joblib"
TARGET_SIZE = (299, 299)
THRESHOLD = 0.5
MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # matches the limit shown in the UI
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
OVERLAYS_DIR = APP_DIR / "overlays"
UPLOADS_DIR = APP_DIR / "uploads"
HISTORY_PATH = APP_DIR / "history.json"

# Create directories if they don't exist
OVERLAYS_DIR.mkdir(parents=True, exist_ok=True)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
if not HISTORY_PATH.exists():
    HISTORY_PATH.write_text("[]", encoding="utf-8")

app = FastAPI(title="Image Deepfake Detection Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"], allow_headers=["*"]
)

# ======================================================
# ---------------- Helper Functions --------------------
# ======================================================

class InferenceError(RuntimeError):
    """The classifier did not produce a usable output, so there is no verdict."""


def _to_probability(val) -> float:
    try:
        a = val.numpy() if hasattr(val, "numpy") else np.array(val)
        f = float(np.array(a).ravel()[0])
    except Exception as e:
        raise InferenceError(f"Unreadable model output: {e}") from e
    if not math.isfinite(f):
        raise InferenceError(f"Non-finite model output: {f}")
    if 0.0 <= f <= 1.0:
        return f
    if f > 700:
        return 1.0
    if f < -700:
        return 0.0
    return 1.0 / (1.0 + math.exp(-f))


def estimate_blur_score(pil_img: Image.Image) -> float:
    try:
        arr = np.array(pil_img.convert("RGB"))
        gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        val = cv2.Laplacian(gray, cv2.CV_64F).var()
        return float(min(1.0, val / 2000.0))
    except Exception:
        return 0.0


def jpeg_blockiness_score(img_bytes: bytes) -> float:
    try:
        orig = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        buf = io.BytesIO()
        orig.save(buf, format="JPEG", quality=50)
        rec = Image.open(io.BytesIO(buf.getvalue())).convert("RGB")
        orig_a = np.array(orig).astype(np.float32) / 255.0
        rec_a = np.array(rec).astype(np.float32) / 255.0
        mse = float(np.mean((orig_a - rec_a) ** 2))
        return float(np.tanh(mse * 50.0))
    except Exception:
        return 0.0


def edge_inconsistency_score(pil_img: Image.Image) -> float:
    try:
        arr = np.array(pil_img.convert("RGB"))
        gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        sx = cv2.Sobel(gray, cv2.CV_64F, 1, 0)
        sy = cv2.Sobel(gray, cv2.CV_64F, 0, 1)
        mag = np.sqrt(sx ** 2 + sy ** 2)
        val = np.std(mag) / (np.mean(mag) + 1e-8)
        return float(max(0.0, min(1.0, val / 3.0)))
    except Exception:
        return 0.0


def quick_metadata_flags(img_bytes: bytes) -> list:
    try:
        img = Image.open(io.BytesIO(img_bytes))
        exif = img._getexif() or {}
        keys = [ExifTags.TAGS.get(k, k) for k in exif.keys()] if exif else []
        flags = []
        if not keys:
            flags.append("No EXIF found")
        else:
            if "DateTime" not in keys:
                flags.append("Missing DateTime EXIF")
            if "Software" in keys:
                flags.append("Software tag present")
        return flags
    except Exception:
        return ["EXIF read error"]


def human_size(n: Optional[int]) -> Optional[str]:
    if n is None:
        return None
    try:
        n = float(n)
    except Exception:
        return None
    for unit in ['B','KB','MB','GB','TB']:
        if n < 1024.0:
            return f"{n:0.2f} {unit}"
        n /= 1024.0
    return f"{n:0.2f} PB"


# ======================================================
# ---------------- Heatmap Generation ------------------
# ======================================================

def generate_forensic_heatmap(pil_img: Image.Image):
    """Sobel + Laplacian edge magnitude. This is NOT derived from the classifier."""
    try:
        arr = np.array(pil_img.convert("RGB"))
        gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        lap = cv2.Laplacian(gray, cv2.CV_64F)
        sx = cv2.Sobel(gray, cv2.CV_64F, 1, 0)
        sy = cv2.Sobel(gray, cv2.CV_64F, 0, 1)
        mag = np.sqrt(sx ** 2 + sy ** 2) + np.abs(lap)
        a = (mag - mag.min()) / (mag.max() - mag.min() + 1e-8)
        heatmap = np.uint8(255 * a)
        heatmap_color = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)
        original_cv = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
        overlay = cv2.addWeighted(original_cv, 0.6, heatmap_color, 0.4, 0)
        overlay_rgb = cv2.cvtColor(overlay, cv2.COLOR_BGR2RGB)
        return Image.fromarray(overlay_rgb)
    except Exception as e:
        print("Fallback heatmap failed:", e)
        return None


def save_image_and_get_b64(img: Image.Image, folder: Path, prefix: str):
    fname = f"{prefix}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}.jpg"
    path = folder / fname
    try:
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85)
        data = buf.getvalue()
        path.write_bytes(data)
        b64 = base64.b64encode(data).decode("utf-8")
        return str(path.name), b64
    except Exception as e:
        print("save image error:", e)
        return None, None


def append_history(entry: dict):
    try:
        arr = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
        arr.insert(0, entry)
        arr = arr[:20]
        HISTORY_PATH.write_text(json.dumps(arr, indent=2), encoding="utf-8")
    except Exception as e:
        print("Failed to append history:", e)


# ======================================================
# ---------------- Model Loading -----------------------
# ======================================================

@app.on_event("startup")
async def load_model_on_startup():
    global MODEL, PREDICT_FN, FUSION_PIPE, xception_preprocess
    if tf is None:
        print("TensorFlow not available on startup.")
        return
    
    # Re-check and import preprocess_input here just in case it failed at the top
    if xception_preprocess is None:
        try:
            from tensorflow.keras.applications.xception import preprocess_input as xception_preprocess_fn
            xception_preprocess = xception_preprocess_fn
            print("Successfully imported xception_preprocess.")
        except Exception as e:
            print(f"Failed to import xception_preprocess on startup: {e}")
            return # Cannot proceed without it

    try:
        if SAVED_MODEL_DIR.exists():
            print("Loading model from:", SAVED_MODEL_DIR)
            MODEL = tf.saved_model.load(str(SAVED_MODEL_DIR))
            # try signature
            try:
                PREDICT_FN = MODEL.signatures.get("serving_default") or MODEL
            except Exception:
                PREDICT_FN = MODEL
            print("✅ Model loaded successfully.")
        else:
            print("⚠️ No SavedModel found.")
    except Exception as e:
        print("Model load failed:", e)
        MODEL = None
    if FUSION_PATH.exists():
        try:
            raw = joblib.load(str(FUSION_PATH))
            FUSION_PIPE = raw["pipeline"] if isinstance(raw, dict) and "pipeline" in raw else raw
            print("Fusion model loaded.")
        except Exception as e:
            print("Fusion load failed:", e)


# ======================================================
# ---------------- Inference Logic ---------------------
# ======================================================

def analyze_bytes_and_features(img_bytes: bytes, filename: Optional[str] = None, content_type: Optional[str] = None):
    """
    Analyze the image bytes and return a normalized result dict with:
      - fused_prob_fake, manipulation_type, artifact_detection, metadata_flags,
      - overlay, overlay_path, original_path, overlay_base64, original_base64,
      - file_size, file_size_human, format, processing_time_seconds
    """
    global MODEL, PREDICT_FN, FUSION_PIPE, xception_preprocess
    t0 = time.perf_counter()

    pil = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    w, h = pil.size
    s = min(w, h)
    pil_crop = pil.crop(((w - s)//2, (h - s)//2, (w + s)//2, (h + s)//2))
    pil_resized = pil_crop.resize(TARGET_SIZE)

    overlay_b64, overlay_fname, original_b64, original_fname = None, None, None, None

    # A failure here must never turn into a probability.
    try:
        if tf is None or xception_preprocess is None:
            raise InferenceError("TensorFlow is not available")
        arr = xception_preprocess(np.asarray(pil_resized).astype("float32"))
        img_tensor = tf.convert_to_tensor(np.expand_dims(arr, 0), dtype=tf.float32)
        raw_output = PREDICT_FN(img_tensor) if PREDICT_FN is not None else MODEL(img_tensor)
        val = list(raw_output.values())[0] if isinstance(raw_output, dict) else raw_output
        prob_real = _to_probability(val)
    except InferenceError:
        raise
    except Exception as e:
        raise InferenceError(f"Model inference failed: {e}") from e

    prob_fake = float(max(0.0, min(1.0, 1.0 - prob_real)))

    # Forensic features
    blur = estimate_blur_score(pil_crop)
    block = jpeg_blockiness_score(img_bytes)
    edge = edge_inconsistency_score(pil_crop)
    meta = quick_metadata_flags(img_bytes)
    feat = np.array([[prob_fake, blur, block, edge, float(len(meta))]], dtype=float)

    # Fusion / calibration
    fused_prob_fake = prob_fake
    fusion_applied = False
    if FUSION_PIPE is not None:
        try:
            fused = float(FUSION_PIPE.predict_proba(feat)[0, 1])
            if not math.isfinite(fused):
                raise ValueError("non-finite fusion output")
            fused_prob_fake, fusion_applied = fused, True
        except Exception as e:
            print("Fusion failed:", e)
            fused_prob_fake = prob_fake

    fused_prob_fake = float(max(0.0, min(1.0, fused_prob_fake)))
    manipulation_type = "Photo Manipulation" if fused_prob_fake >= THRESHOLD else "Likely Real"

    # Edge map shown alongside "manipulated" verdicts. It does not explain the model.
    overlay_img = None
    if fused_prob_fake >= THRESHOLD:
        overlay_img = generate_forensic_heatmap(pil_crop)

    if overlay_img:
        overlay_fname, overlay_b64 = save_image_and_get_b64(overlay_img, OVERLAYS_DIR, "overlay")
    
    # Original image is always saved/returned
    original_fname, original_b64 = save_image_and_get_b64(pil_crop, UPLOADS_DIR, "orig")

    # file info
    file_size_bytes = len(img_bytes) if img_bytes is not None else None
    file_size_human = human_size(file_size_bytes)
    file_format = None
    if filename:
        if "." in filename:
            file_format = filename.rsplit(".", 1)[1].lower()
    if not file_format and content_type:
        file_format = content_type.split("/")[-1] if "/" in content_type else content_type

    t1 = time.perf_counter()
    processing_time_seconds = round(t1 - t0, 4)

    # Build result
    result = {
        "fused_prob_fake": round(float(fused_prob_fake), 4),
        "manipulation_type": manipulation_type,
        "artifact_detection": {
            "blur_score": round(float(blur), 4),
            "blockiness_score": round(float(block), 4),
            "edge_inconsistency": round(float(edge), 4),
        },
        "metadata_flags": meta,
        "overlay_path": overlay_fname,
        "original_path": original_fname,
        "overlay_base64": overlay_b64,
        "overlay_type": "edge_map" if overlay_b64 else None,
        "overlay_mime": "image/jpeg",
        "fusion_applied": fusion_applied,
        "original_base64": original_b64,
        # file info for frontend display
        "file_size": file_size_bytes,
        "file_size_human": file_size_human,
        "format": file_format or "N/A",
        "processing_time_seconds": processing_time_seconds,
        # raw features for debugging
        "raw_features": {"feat_vector": feat.tolist()}
    }

    # Append history record
    try:
        entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "file": original_fname,
            "overlay": overlay_fname,
            "fused_prob_fake": round(float(fused_prob_fake), 4),
            "manipulation_type": manipulation_type,
            "file_size": file_size_bytes,
            "file_size_human": file_size_human,
            "format": file_format or "N/A",
        }
        append_history(entry)
    except Exception as e:
        print("history append error:", e)

    return result


# ======================================================
# ---------------- Routes ------------------------------
# ======================================================

def api_error(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status, detail={"code": code, "message": message})


@app.post("/api/image/analyze")
async def analyze_image(file: UploadFile = File(...)):
    if not (file.content_type or "").startswith("image/"):
        raise api_error(400, "invalid_file", "The upload is not an image.")
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise api_error(413, "file_too_large", "Images must be 20 MB or smaller.")
    try:
        Image.open(io.BytesIO(content)).convert("RGB")
    except Exception:
        raise api_error(400, "invalid_file", "The file could not be read as an image.")

    if MODEL is None:
        raise api_error(503, "model_unavailable",
                        "The image model is not installed, so no verdict can be produced.")

    try:
        res = analyze_bytes_and_features(content, filename=file.filename, content_type=file.content_type)
    except Exception as e:
        print(f"Image analysis failed: {e}")
        raise api_error(500, "inference_failed", "Analysis failed. No verdict was produced.")
    res["file_name"] = file.filename
    return JSONResponse(res)


@app.get("/api/history")
def get_history():
    try:
        arr = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
        return {"recent": arr}
    except Exception:
        return {"recent": []}


# ✅ ADDED NEW ROUTES FOR FRONTEND COMPATIBILITY
@app.get("/api/image/history")
def get_image_history():
    try:
        arr = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
        return {"recent": arr}
    except Exception as e:
        print("get_image_history error:", e)
        return {"recent": []}


@app.delete("/api/image/history")
def clear_image_history():
    try:
        HISTORY_PATH.write_text("[]", encoding="utf-8")
        return {"cleared": True}
    except Exception as e:
        print("clear_image_history error:", e)
        return JSONResponse(status_code=500, content={"error": str(e)})


@app.get("/overlays/{fname}")
def overlay_download(fname: str):
    p = OVERLAYS_DIR / fname
    if p.is_file():
        return FileResponse(p)
    raise HTTPException(404, "Overlay not found")


@app.get("/uploads/{fname}")
def upload_download(fname: str):
    p = UPLOADS_DIR / fname
    if p.is_file():
        return FileResponse(p)
    raise HTTPException(404, "Upload not found")


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": (MODEL is not None)}