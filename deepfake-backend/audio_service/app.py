# app.py - Image + Audio detection backend (FastAPI)
# Run: uvicorn app:app --port 8001

import os
import io
import math
import base64
import re
import uuid
import traceback
import importlib
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from PIL import Image, ImageFile, ExifTags
ImageFile.LOAD_TRUNCATED_IMAGES = True

import numpy as np
import cv2
import joblib

# optional audio meta reader
try:
    import soundfile as sf
except Exception:
    sf = None

# optional TF preprocess fallback (kept for compatibility)
try:
    from tensorflow.keras.applications.xception import preprocess_input as xpreprocess
except Exception:
    def xpreprocess(x):
        return x

APP_DIR = Path(__file__).parent.resolve()

# ---------------- Globals & config ----------------
MODEL = None
PREDICT_FN = None
FUSION_PIPE = None

SAVED_MODEL_DIR = APP_DIR / "model" / "SavedModel"
FUSION_PATH = APP_DIR / "model" / "logistic_regression_model.joblib"
TARGET_SIZE = (299, 299)
THRESHOLD = 0.5
MODEL_PREPROCESS = os.getenv("MODEL_PREPROCESS", "xception").lower()
print("MODEL_PREPROCESS =", MODEL_PREPROCESS)

# ---------------- FastAPI app ----------------
app = FastAPI(title="Image + Audio service")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "*"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

# uploads dir + static mount
UPLOADS_DIR = APP_DIR / "uploads"
UPLOADS_DIR.mkdir(exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

# ---------------- small helpers ----------------
_filename_sanitize_re = re.compile(r"[^A-Za-z0-9_.-]")
def sanitize_filename(fn: str) -> str:
    name = Path(fn).name
    safe = _filename_sanitize_re.sub("_", name)
    if len(safe) > 200:
        base, ext = os.path.splitext(safe)
        safe = base[:190] + ext
    return safe

ALLOWED_AUDIO_EXT = {".wav", ".mp3", ".m4a", ".ogg", ".flac", ".aac"}
def allowed_audio_filename(filename: str) -> bool:
    _, ext = os.path.splitext(filename.lower())
    return ext in ALLOWED_AUDIO_EXT

# ---------------- Image forensic utils (kept minimal) ----------------
def estimate_blur_score(pil_img: Image.Image) -> float:
    try:
        arr = np.array(pil_img.convert("RGB"))
        gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        val = cv2.Laplacian(gray, cv2.CV_64F).var()
        v = max(0.0, min(2000.0, val))
        return float(v / 2000.0)
    except Exception:
        return 0.0

def jpeg_blockiness_score(img_bytes: bytes) -> float:
    try:
        orig = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        buf = io.BytesIO()
        orig.save(buf, format="JPEG", quality=50)
        rec = Image.open(io.BytesIO(buf.getvalue())).convert("RGB")
        orig_a = np.array(orig).astype(np.float32)/255.0
        rec_a = np.array(rec).astype(np.float32)/255.0
        mse = float(np.mean((orig_a - rec_a)**2))
        return float(np.tanh(mse*50.0))
    except Exception:
        return 0.0

def edge_inconsistency_score(pil_img: Image.Image) -> float:
    try:
        arr = np.array(pil_img.convert("RGB"))
        gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        sx = cv2.Sobel(gray, cv2.CV_64F, 1, 0)
        sy = cv2.Sobel(gray, cv2.CV_64F, 0, 1)
        mag = np.sqrt(sx**2 + sy**2)
        val = np.std(mag) / (np.mean(mag) + 1e-8)
        return float(max(0.0, min(1.0, val/3.0)))
    except Exception:
        return 0.0

def quick_metadata_flags(img_bytes: bytes) -> list:
    try:
        img = Image.open(io.BytesIO(img_bytes))
        exif = img._getexif() or {}
        keys = [ExifTags.TAGS.get(k, k) for k in exif.keys()] if exif else []
        flags = []
        if not keys: flags.append("No EXIF found")
        else:
            if "DateTime" not in keys: flags.append("Missing DateTime EXIF")
            if "Software" in keys: flags.append("Software tag present")
        return flags
    except Exception:
        return ["EXIF read error"]

# ---------------- Startup loader: try TF SavedModel then analysis_helpers ----------------
@app.on_event("startup")
async def load_model_on_startup():
    global MODEL, PREDICT_FN, FUSION_PIPE
    # try TF SavedModel
    try:
        import tensorflow as tf
    except Exception as e:
        print("TF import failed or absent:", e)
        tf = None

    if tf is not None and SAVED_MODEL_DIR.exists():
        try:
            print("Loading TF SavedModel from:", SAVED_MODEL_DIR)
            MODEL = tf.saved_model.load(str(SAVED_MODEL_DIR))
            try:
                sig = None
                if hasattr(MODEL, "signatures"):
                    sig = MODEL.signatures.get("serving_default") or MODEL.signatures.get("serve")
                PREDICT_FN = sig if sig is not None else None
            except Exception:
                PREDICT_FN = None
            print("TF SavedModel loaded. Signature:", PREDICT_FN is not None)
        except Exception as e:
            print("TF SavedModel load failed:", e)
            MODEL = None
    else:
        print("SavedModel not found at:", SAVED_MODEL_DIR)

    # try python-side analysis_helpers
    try:
        ah = importlib.import_module("analysis_helpers")
        print("Imported analysis_helpers:", getattr(ah, "__file__", "unknown"))
        if hasattr(ah, "predict") and callable(getattr(ah, "predict")):
            PREDICT_FN = getattr(ah, "predict")
            # Optionally, if analysis_helpers exposes a model object, set MODEL too:
            if hasattr(ah, "MODEL"):
                MODEL = getattr(ah, "MODEL")
            print("Attached analysis_helpers.predict as PREDICT_FN")
        else:
            print("analysis_helpers imported but no predict() found; backend will still accept uploads (use wrapper)")
    except ModuleNotFoundError:
        print("analysis_helpers not found; skipping.")
    except Exception as e:
        print("Failed to import analysis_helpers:", e)

    # try fusion joblib
    try:
        if FUSION_PATH.exists():
            raw = joblib.load(str(FUSION_PATH))
            FUSION_PIPE = raw["pipeline"] if (isinstance(raw, dict) and "pipeline" in raw) else raw
            print("Fusion model loaded.")
        else:
            print("Fusion model not found.")
    except Exception as e:
        print("Fusion load failed:", e)
        FUSION_PIPE = None

    print("Startup model state: MODEL is not None ->", MODEL is not None, "PREDICT_FN is not None ->", PREDICT_FN is not None)

# ---------------- Helper that calls analysis_helpers.predict (robust) ----------------
def analyze_audio_file_path(save_path: str) -> dict:
    """
    Call analysis_helpers.predict(save_path) and normalize the result into a structured dict
    that definitely contains fields the frontend expects (preserving raw/debug data).
    """
    debug = {"called": None, "raw_output": None, "exception": None, "sr": None, "duration": None}

    # optional read sr/duration
    try:
        if sf is not None:
            data, sr = sf.read(str(save_path))
            debug["sr"] = int(sr)
            debug["duration"] = float(len(data)/sr) if sr and len(data) else None
    except Exception as e:
        debug["sr_read_error"] = str(e)

    # call analysis_helpers.predict in a safe way
    out = None
    try:
        ah = importlib.import_module("analysis_helpers")
        if hasattr(ah, "predict") and callable(getattr(ah, "predict")):
            debug["called"] = "analysis_helpers.predict"
            try:
                out = ah.predict(str(save_path))
            except TypeError:
                # try passing bytes if signature differs
                with open(str(save_path), "rb") as f:
                    out = ah.predict(f.read())
            debug["raw_output"] = out
        else:
            return {"error": "no_predict_in_analysis_helpers", "debug": {"info": "add predict(file_path) to analysis_helpers"}}
    except Exception as e:
        tb = traceback.format_exc()
        return {"error": "import_or_call_failed", "detail": str(e), "traceback": tb, "debug": debug}

    # Now normalize diverse possible shapes of out into a consistent 'analysis' dict
    # Cases we'll handle:
    # 1) out is { "analysis": {...}, "raw":..., "debug":... }  (preferred)
    # 2) out is { "segments": [...], "top_suspicious_segment": ..., ... } (older)
    # 3) out is list of segments
    # 4) out is something else -> put into raw

    analysis = {}
    try:
        if isinstance(out, dict) and "analysis" in out and isinstance(out["analysis"], dict):
            # analysis_helpers.predict sometimes returns a wrapper -> use it directly
            analysis = out["analysis"].copy()
            # also preserve raw/debug if present
            raw = out.get("raw", {}) if isinstance(out.get("raw", {}), dict) else out.get("raw", out)
            debug_out = out.get("debug", None)
        else:
            # attempt to map common keys into analysis
            raw = out
            debug_out = None
            if isinstance(out, dict):
                # prefer explicit 'segments' if present
                if "segments" in out and isinstance(out["segments"], list):
                    analysis["segments"] = out["segments"]
                if "top_suspicious_segment" in out:
                    analysis["top_suspicious_segment"] = out["top_suspicious_segment"]
                if "explainability" in out:
                    analysis["explainability"] = out["explainability"]
                # if analysis_helpers returned score_fused at top level, copy it
                if "score_fused" in out:
                    analysis["score_fused"] = out["score_fused"]
                if "fused_prob_fake" in out:
                    analysis["fused_prob_fake"] = out["fused_prob_fake"]
                if "spectrogram_base64" in out:
                    analysis["spectrogram_base64"] = out["spectrogram_base64"]
                # if the helper returned 'analysis' as nested but not typed above
                if "analysis" in out and isinstance(out["analysis"], dict):
                    # merge shallowly
                    for k,v in out["analysis"].items():
                        if k not in analysis:
                            analysis[k] = v
            elif isinstance(out, list):
                # list of segments
                analysis["segments"] = out
            else:
                # unknown shape -> put in raw
                analysis = {}
    except Exception as e:
        # normalization failed; return raw for debugging
        return {"raw": out, "debug": debug}

    # Ensure segments list normalized
    segments = []
    try:
        if "segments" in analysis and isinstance(analysis["segments"], list):
            for seg in analysis["segments"]:
                try:
                    if isinstance(seg, dict) and "start" in seg and "end" in seg:
                        s = float(seg.get("start", 0.0))
                        e = float(seg.get("end", s + 0.5))
                        score = float(seg.get("score", 0.0))
                    elif isinstance(seg, (list, tuple)) and len(seg) >= 2:
                        s = float(seg[0]); e = float(seg[1]); score = float(seg[2]) if len(seg) > 2 else 0.0
                    else:
                        continue
                    segments.append({"start": round(s,3), "end": round(e,3), "score": round(float(score),6)})
                except Exception:
                    continue
    except Exception:
        segments = []

    # If analysis didn't already contain segments, try extract from raw
    if not segments:
        try:
            if isinstance(raw, dict) and "segments" in raw and isinstance(raw["segments"], list):
                for seg in raw["segments"]:
                    try:
                        if isinstance(seg, dict) and "start" in seg and "end" in seg:
                            s = float(seg.get("start", 0.0)); e = float(seg.get("end", s+0.5))
                            score = float(seg.get("score", 0.0))
                            segments.append({"start": round(s,3), "end": round(e,3), "score": round(float(score),6)})
                    except Exception:
                        continue
        except Exception:
            pass

    # determine top_suspicious_segment
    top_segment = None
    if "top_suspicious_segment" in analysis and analysis["top_suspicious_segment"]:
        try:
            ts = analysis["top_suspicious_segment"]
            top_segment = {"start": float(ts.get("start",0.0)), "end": float(ts.get("end", ts.get("start",0.0)+0.5)), "score": float(ts.get("score",0.0))}
        except Exception:
            top_segment = None
    elif segments:
        top_segment = segments[0]

    # ensure fused score exists (maybe analysis_helpers already provided it)
    fused = None
    try:
        # check multiple possible places
        if "score_fused" in analysis:
            fused = float(analysis.get("score_fused"))
        elif "fused_prob_fake" in analysis:
            fused = float(analysis.get("fused_prob_fake"))
        else:
            # maybe raw contains it
            if isinstance(raw, dict):
                if "analysis" in raw and isinstance(raw["analysis"], dict) and "score_fused" in raw["analysis"]:
                    fused = float(raw["analysis"]["score_fused"])
                elif "score_fused" in raw:
                    fused = float(raw["score_fused"])
            # fallback to top segment score
            if fused is None and top_segment:
                fused = float(top_segment.get("score", 0.0))
    except Exception:
        fused = None

    # construct final normalized analysis dict (keep existing fields and add missing ones)
    final_analysis = {}
    # keep through spectrogram / band_energy / rms / zcr if present in raw.analysis or raw
    if isinstance(raw, dict):
        # if raw contains analysis sub-dict, take its known fields
        candidate_sources = []
        if "analysis" in raw and isinstance(raw["analysis"], dict):
            candidate_sources.append(raw["analysis"])
        candidate_sources.append(raw)
        for src in candidate_sources:
            for k in ("spectrogram_base64","band_energy","rms","zcr","score_a","score_b","explainability_short","explainability","processing_time"):
                if k in src and k not in final_analysis:
                    final_analysis[k] = src[k]

    # include segments & top segment
    final_analysis["segments"] = segments
    final_analysis["top_suspicious_segment"] = top_segment

    # include explainability if present
    if "explainability" in analysis and analysis["explainability"]:
        final_analysis["explainability"] = analysis["explainability"]
    elif "explainability_short" in final_analysis and final_analysis["explainability_short"]:
        final_analysis["explainability"] = final_analysis["explainability_short"]

    # fused scores
    if fused is not None:
        final_analysis["score_fused"] = round(float(fused), 6)
        final_analysis["fused_prob_fake"] = final_analysis["score_fused"]
    else:
        final_analysis["score_fused"] = None
        final_analysis["fused_prob_fake"] = None

    # keep model-level scores if present
    if isinstance(raw, dict):
        # try multiple locations for model_a/b
        def _get_key_any(d, keys):
            for kk in keys:
                if kk in d:
                    return d[kk]
            return None
        # search raw.analysis first then raw top-level
        ra = raw.get("analysis") if isinstance(raw.get("analysis"), dict) else raw
        val_a = _get_key_any(ra, ["score_a","model_a_score","scoreA","model_A_score"])
        val_b = _get_key_any(ra, ["score_b","model_b_score","scoreB","model_B_score"])
        final_analysis["score_a"] = float(val_a) if val_a is not None else None
        final_analysis["score_b"] = float(val_b) if val_b is not None else None

    # attach band_energy/rms/zcr if found earlier in analysis or raw
    if "band_energy" in analysis:
        final_analysis["band_energy"] = analysis["band_energy"]
    if "band_energy" in final_analysis and not isinstance(final_analysis["band_energy"], dict):
        # ensure dict
        pass
    # also copy if raw.analysis had it
    if isinstance(raw, dict):
        if "band_energy" in raw:
            final_analysis.setdefault("band_energy", raw["band_energy"])
        if "rms" in raw:
            final_analysis.setdefault("rms", raw["rms"])
        if "zcr" in raw:
            final_analysis.setdefault("zcr", raw["zcr"])

    # ensure spectrogram field exists if present in analysis or raw
    if "spectrogram_base64" in analysis:
        final_analysis["spectrogram_base64"] = analysis["spectrogram_base64"]
    elif isinstance(raw, dict) and "spectrogram_base64" in raw:
        final_analysis["spectrogram_base64"] = raw["spectrogram_base64"]

    # attach debug/raw for developer use
    final_debug = {
        "called": debug.get("called"),
        "raw_output": debug.get("raw_output") if debug.get("raw_output") is not None else raw,
        "sr": debug.get("sr"),
        "duration": debug.get("duration")
    }

    normalized = {
        "segments": final_analysis.get("segments", []),
        "top_suspicious_segment": final_analysis.get("top_suspicious_segment"),
        "explainability": final_analysis.get("explainability"),
        "spectrogram_base64": final_analysis.get("spectrogram_base64"),
        "band_energy": final_analysis.get("band_energy"),
        "rms": final_analysis.get("rms"),
        "zcr": final_analysis.get("zcr"),
        "score_a": final_analysis.get("score_a"),
        "score_b": final_analysis.get("score_b"),
        "score_fused": final_analysis.get("score_fused"),
        "fused_prob_fake": final_analysis.get("fused_prob_fake"),
        "raw": raw,
        "debug": final_debug
    }

    return normalized

# ---------------- API routes ----------------
@app.post("/api/analyze_audio_detailed")
async def analyze_audio_detailed(file: UploadFile = File(...), request: Request = None):
    # validate filename
    orig_name = sanitize_filename(file.filename or "uploaded_audio")
    if not allowed_audio_filename(orig_name):
        _, ext = os.path.splitext(orig_name)
        return JSONResponse({"error": "File type not allowed", "ext": ext}, status_code=400)

    unique_id = uuid.uuid4().hex
    save_name = f"{unique_id}__{orig_name}"
    save_path = UPLOADS_DIR / save_name

    try:
        with save_path.open("wb") as out_f:
            while True:
                chunk = await file.read(1024 * 64)
                if not chunk:
                    break
                out_f.write(chunk)
    except Exception as e:
        return JSONResponse({"error": "Failed to save file", "detail": str(e)}, status_code=500)

    # call the audio analyzer
    try:
        analysis_result = analyze_audio_file_path(str(save_path))
    except Exception as e:
        analysis_result = {"error": "analyze_call_failed", "detail": str(e), "traceback": traceback.format_exc()}

    # build public file URL
    base = ""
    try:
        base = str(request.base_url).rstrip("/")
    except Exception:
        base = "http://127.0.0.1:8001"
    file_url = f"{base}/uploads/{save_name}"

    # prepare response merging file info with analysis
    resp = {
        "file_name": orig_name,
        "saved_file": save_name,
        "file_url": file_url,
        "analysis": analysis_result
    }

    # -----------------------
    # Promote common fields from analysis_result to top-level for frontend convenience
    # (avoids requiring frontend changes immediately)
    # -----------------------
    try:
        # analysis_result may already be normalized (the helper returns normalized dict),
        # or it may be a wrapper with 'analysis' inside.
        analysis_block = None
        if isinstance(analysis_result, dict) and "analysis" in analysis_result and isinstance(analysis_result["analysis"], dict):
            analysis_block = analysis_result["analysis"]
        elif isinstance(analysis_result, dict):
            analysis_block = analysis_result
        else:
            analysis_block = None

        if isinstance(analysis_block, dict):
            promote_fields = [
                "score_fused", "fused_prob_fake", "score_a", "score_b",
                "segments", "top_suspicious_segment", "explainability",
                "spectrogram_base64", "band_energy", "rms", "zcr",
                "duration", "sr", "processing_time", "raw", "debug"
            ]
            for k in promote_fields:
                if k not in resp and k in analysis_block:
                    resp[k] = analysis_block[k]
            # ensure if score_fused exists but only named fused_prob_fake, set both
            if "fused_prob_fake" in analysis_block and "score_fused" not in resp:
                resp["score_fused"] = analysis_block.get("fused_prob_fake")
            if "score_fused" in analysis_block and "fused_prob_fake" not in resp:
                resp["fused_prob_fake"] = analysis_block.get("score_fused")
    except Exception:
        # don't let promotion errors break response
        pass

    return JSONResponse(resp)

@app.post("/api/analyze_audio_debug_minimal")
async def analyze_audio_debug_minimal(file: UploadFile = File(...)):
    unique_id = uuid.uuid4().hex
    orig = sanitize_filename(file.filename or "upload")
    save_name = f"{unique_id}__{orig}"
    save_path = UPLOADS_DIR / save_name
    with save_path.open("wb") as out:
        while True:
            chunk = await file.read(1024 * 64)
            if not chunk:
                break
            out.write(chunk)
    base = "http://127.0.0.1:8001"
    return JSONResponse({"saved_file": save_name, "file_url": f"{base}/uploads/{save_name}"})

# existing image analyze route (kept minimal; your original code is larger — keep as needed)
@app.post("/api/image/analyze")
async def analyze_image(file: UploadFile = File(...)):
    if not file.content_type.startswith("image"):
        raise HTTPException(400, "File is not an image")
    content = await file.read()
    # If MODEL is None we return an error (image model not loaded)
    if MODEL is None:
        raise HTTPException(500, "Model not ready")
    # Your existing image analysis pipeline should run here. For brevity,
    # we return a simple message. Replace with your original analyze_bytes_and_features.
    return JSONResponse({"error": "image endpoint placeholder - implement your image inference here"})

@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": (MODEL is not None or PREDICT_FN is not None)}

# ---------------- run if invoked directly ----------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8001, reload=False)
