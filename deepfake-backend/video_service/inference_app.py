# inference_app.py
import os
import io
import json
import math
import tempfile
import shutil
import time
from pathlib import Path

import uvicorn
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import numpy as np
from PIL import Image
import cv2

# torch, timm, torchvision and facenet_pytorch are imported in load_models()
# so the service can start, and report why, when they or the weights are missing.

# ---------------- CONFIG ----------------
BASE = Path(__file__).resolve().parent
DEPLOY_DIR = BASE / "video_models" / "deployment_package"   # adjust if your files are elsewhere

SCRIPTED_TEMPORAL = DEPLOY_DIR / "temporal_model_script.pt"
DEPLOY_THRESHOLD = DEPLOY_DIR / "deploy_threshold.json"
BACKBONE_NAME = "efficientnet_b0"
IMG_SIZE = 224
NUM_FRAMES = 8         # must match how you trained Phase-2 (8)
MARGIN = 10
VIDEO_EXTENSIONS = (".mp4", ".mov", ".avi", ".mkv", ".webm")
MAX_UPLOAD_BYTES = 100 * 1024 * 1024  # matches the limit shown in the UI
MAX_NPY_BYTES = 5 * 1024 * 1024
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
# ----------------------------------------

app = FastAPI(title="Deepfake Video Detector (temporal)")

# allow your frontend origin(s)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

# small Pydantic response model
class PredictResp(BaseModel):
    prob_fake: float
    is_fake: bool
    threshold: float
    time_s: float

# --------- helper functions & model loading ----------
# Load threshold
if DEPLOY_THRESHOLD.exists():
    _t = json.loads(DEPLOY_THRESHOLD.read_text())
    DEPLOY_THRESH = float(_t.get("threshold", list(_t.values())[0]) if isinstance(_t, dict) else _t)
else:
    DEPLOY_THRESH = 0.5

torch = None
device = "cpu"
mtcnn = backbone = eff_transform = temporal = to_pil = None


class NoFaceError(ValueError):
    pass


def load_models():
    """Load every model. On any failure `temporal` stays None and /predict answers 503."""
    global torch, device, mtcnn, backbone, eff_transform, temporal, to_pil
    if not SCRIPTED_TEMPORAL.exists():
        print("Temporal model not found at:", SCRIPTED_TEMPORAL)
        return
    try:
        import torch as _torch
        import timm
        from facenet_pytorch import MTCNN
        from torchvision import transforms

        torch = _torch
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        mtcnn = MTCNN(image_size=IMG_SIZE, margin=MARGIN, post_process=False, device=device)
        # EfficientNet-B0 with ImageNet weights as the frame feature extractor
        # (downloaded by timm on first use).
        backbone = timm.create_model(BACKBONE_NAME, pretrained=True, num_classes=0).to(device)
        backbone.eval()
        data_cfg = timm.data.resolve_model_data_config(backbone)
        eff_transform = timm.data.create_transform(**data_cfg, is_training=False)
        to_pil = transforms.ToPILImage()
        scripted = torch.jit.load(str(SCRIPTED_TEMPORAL), map_location=device)
        scripted.eval()
        temporal = scripted
    except Exception as e:
        print("Video model load failed:", e)
        temporal = None


@app.on_event("startup")
def load_models_on_startup():
    load_models()


def api_error(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status, detail={"code": code, "message": message})


def require_model():
    if temporal is None:
        raise api_error(503, "model_unavailable",
                        "The video model is not installed, so no verdict can be produced.")

# Utility: extract evenly spaced frames (PIL) from video_path
def extract_frames(video_path: str, num_frames: int = NUM_FRAMES):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return []
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if total <= 0:
        cap.release()
        return []
    idxs = np.linspace(0, max(0, total - 1), num_frames, dtype=int)
    frames = []
    for i in idxs:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ret, fr = cap.read()
        if not ret:
            continue
        pil = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
        frames.append(pil)
    cap.release()
    # pad if needed
    if len(frames) == 0:
        return []
    while len(frames) < num_frames:
        frames.append(frames[-1])
    return frames[:num_frames]

# Convert frames -> embedding tensor [T, D]
def frames_to_embeddings(frames):
    # detect faces for each frame via MTCNN (returns tensor or None)
    face_tensors = []
    for pil in frames:
        t = mtcnn(pil)
        face_tensors.append(t)
    # if all None -> fail
    if all(x is None for x in face_tensors):
        raise NoFaceError("no face in any sampled frame")

    # replace None with last valid crop
    last = next((x for x in face_tensors if x is not None), None)
    face_tensors = [x if x is not None else last for x in face_tensors]

    # Convert to backbone input using eff_transform
    imgs = []
    for t in face_tensors:
        # t is [C,H,W] tensor in 0-255
        pil_img = to_pil(t / 255.0)
        imgs.append(eff_transform(pil_img))
    batch = torch.stack(imgs).to(device)  # [T,3,H,W]

    with torch.no_grad():
        emb = backbone(batch)  # [T, D]
    return emb.cpu()  # return CPU tensor

# Predict from embeddings (torch tensor [T, D] on CPU)
def predict_from_emb_np(emb_np):
    # convert to model input format expected by temporal
    # temporal is scripted: expect tensor shape [1, T, D] or [T, D] depending on your export
    with torch.no_grad():
        t_in = torch.from_numpy(emb_np).to(device).unsqueeze(0)  # [1,T,D]
        logits = temporal(t_in)  # assume scalar logit or [1,1]
        # If temporal returns tensor shape [1] or [1,1], handle appropriately
        if logits.dim() == 2 and logits.size(1) == 1:
            logits = logits.view(-1)
        prob = torch.sigmoid(logits).cpu().numpy().item()
    prob = float(prob)
    if not (math.isfinite(prob) and 0.0 <= prob <= 1.0):
        raise RuntimeError(f"invalid model output: {prob}")
    return prob

def run_video(video_path: str) -> float:
    frames = extract_frames(video_path, NUM_FRAMES)
    if not frames:
        raise api_error(400, "invalid_file", "Could not extract frames from the video.")
    return predict_from_emb_np(frames_to_embeddings(frames).numpy())

def result(prob: float, start: float) -> PredictResp:
    return PredictResp(prob_fake=prob, is_fake=bool(prob >= DEPLOY_THRESH),
                       threshold=float(DEPLOY_THRESH), time_s=time.time() - start)

# ---------- Endpoints ----------
@app.get("/health")
def health():
    return {"ok": True, "model_loaded": temporal is not None, "device": str(device),
            "threshold": DEPLOY_THRESH}

@app.post("/predict", response_model=PredictResp)
async def predict_video(file: UploadFile = File(...)):
    """
    Accepts an uploaded video file. Returns probability and label.
    """
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in VIDEO_EXTENSIONS:
        raise api_error(400, "invalid_file", "Unsupported file type.")
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise api_error(413, "file_too_large", "Videos must be 100 MB or smaller.")
    require_model()

    start = time.time()
    tmpdir = tempfile.mkdtemp(prefix="infer_")
    try:
        # never build a path from the client's file name
        local_path = os.path.join(tmpdir, "upload" + ext)
        with open(local_path, "wb") as f:
            f.write(content)
        return result(run_video(local_path), start)
    except HTTPException:
        raise
    except NoFaceError:
        raise api_error(422, "no_face", "No face was found in the sampled frames, so no verdict was produced.")
    except Exception as e:
        print("Video inference failed:", e)
        raise api_error(500, "inference_failed", "Analysis failed. No verdict was produced.")
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

@app.post("/predict_npy", response_model=PredictResp)
async def predict_npy(file: UploadFile = File(...)):
    """
    Accepts an uploaded .npy file containing shape [T, D] (embeddings).
    """
    if not (file.filename or "").lower().endswith(".npy"):
        raise api_error(400, "invalid_file", "Please upload a .npy file.")
    data = await file.read(MAX_NPY_BYTES + 1)
    if len(data) > MAX_NPY_BYTES:
        raise api_error(413, "file_too_large", "The embedding file is too large.")
    try:
        arr = np.load(io.BytesIO(data), allow_pickle=False).astype("float32")
        if arr.ndim != 2 or arr.size == 0 or not np.isfinite(arr).all():
            raise ValueError("expected a finite [T, D] array")
    except Exception:
        raise api_error(400, "invalid_file", "Invalid .npy file, expected a [T, D] array.")
    require_model()

    start = time.time()
    try:
        prob = predict_from_emb_np(arr)
    except Exception as e:
        print("Embedding inference failed:", e)
        raise api_error(500, "inference_failed", "Analysis failed. No verdict was produced.")
    return result(prob, start)

# ---------- run ----------
if __name__ == "__main__":
    uvicorn.run("inference_app:app", host="0.0.0.0", port=8000, reload=False)
