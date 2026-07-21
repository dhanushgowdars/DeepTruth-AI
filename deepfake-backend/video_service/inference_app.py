# inference_app.py
import os
import io
import json
import tempfile
import shutil
import time
from pathlib import Path
from typing import Optional

import uvicorn
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import torch
import timm
import numpy as np
from PIL import Image
import cv2
from facenet_pytorch import MTCNN
from torchvision import transforms

# ---------------- CONFIG ----------------
BASE = Path(__file__).resolve().parent
DEPLOY_DIR = BASE / "video_models" / "deployment_package"   # adjust if your files are elsewhere

SCRIPTED_TEMPORAL = DEPLOY_DIR / "temporal_model_script.pt"
DEPLOY_THRESHOLD = DEPLOY_DIR / "deploy_threshold.json"
BACKBONE_NAME = "efficientnet_b0"
IMG_SIZE = 224
NUM_FRAMES = 8         # must match how you trained Phase-2 (8)
MARGIN = 10
# ----------------------------------------

app = FastAPI(title="Deepfake Video Detector (temporal)")

# allow your frontend origin(s)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # change to explicit origins for prod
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
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# Load threshold
if DEPLOY_THRESHOLD.exists():
    _t = json.loads(DEPLOY_THRESHOLD.read_text())
    DEPLOY_THRESH = float(_t.get("threshold", list(_t.values())[0]) if isinstance(_t, dict) else _t)
else:
    DEPLOY_THRESH = 0.5

# Load MTCNN
mtcnn = MTCNN(image_size=IMG_SIZE, margin=MARGIN, post_process=False, device=device)

# Load backbone (EffNet B0) — we use it in eval and without classifier head (num_classes=0)
backbone = timm.create_model(BACKBONE_NAME, pretrained=True, num_classes=0).to(device)
backbone.eval()
data_cfg = timm.data.resolve_model_data_config(backbone)
eff_transform = timm.data.create_transform(**data_cfg, is_training=False)

# Load scripted temporal model (TorchScript) if available
temporal = None
if SCRIPTED_TEMPORAL.exists():
    try:
        temporal = torch.jit.load(str(SCRIPTED_TEMPORAL), map_location=device)
        temporal.eval()
    except Exception as e:
        print("Failed to load scripted temporal model:", e)
        temporal = None

if temporal is None:
    # if no scripted model, try to load state dict 'best_model.pt' as last resort
    fallback = DEPLOY_DIR / "best_model.pt"
    if fallback.exists():
        # You must implement a matching TemporalHead class if using this path.
        # For simplicity we recommend producing temporal_model_script.pt during training and using that.
        raise RuntimeError("No scripted temporal model found. Please use a scripted model (temporal_model_script.pt).")
    else:
        raise RuntimeError("No temporal model artifact found in deployment_package.")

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
        raise RuntimeError("MTCNN failed to detect faces in all sampled frames")

    # replace None with last valid crop
    last = next((x for x in face_tensors if x is not None), None)
    face_tensors = [x if x is not None else last for x in face_tensors]

    # Convert to backbone input using eff_transform
    imgs = []
    for t in face_tensors:
        # t is [C,H,W] tensor in 0-255
        pil_img = transforms.ToPILImage()(t / 255.0)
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
    return float(prob)

# ---------- Endpoints ----------
@app.get("/health")
def health():
    return {"ok": True, "device": str(device), "threshold": DEPLOY_THRESH}

@app.post("/predict", response_model=PredictResp)
async def predict_video(file: UploadFile = File(...)):
    """
    Accepts an uploaded video file (.mp4). Returns probability and label.
    """
    if not file.filename.lower().endswith((".mp4", ".mov", ".avi", ".mkv")):
        raise HTTPException(status_code=400, detail="Unsupported file type")

    start = time.time()
    tmpdir = tempfile.mkdtemp(prefix="infer_")
    try:
        local_path = os.path.join(tmpdir, file.filename)
        # save upload
        with open(local_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        # extract frames and compute emb
        frames = extract_frames(local_path, NUM_FRAMES)
        if not frames:
            raise HTTPException(status_code=400, detail="Could not extract frames from video")

        emb = frames_to_embeddings(frames)   # [T, D] CPU tensor
        emb_np = emb.numpy()
        prob = predict_from_emb_np(emb_np)
        is_fake = prob >= DEPLOY_THRESH
        elapsed = time.time() - start
        return PredictResp(prob_fake=prob, is_fake=bool(is_fake), threshold=float(DEPLOY_THRESH), time_s=elapsed)
    finally:
        try:
            shutil.rmtree(tmpdir)
        except Exception:
            pass

@app.post("/predict_npy", response_model=PredictResp)
async def predict_npy(file: UploadFile = File(...)):
    """
    Accepts an uploaded .npy file containing shape [T, D] (embeddings).
    This is much faster for demo: precompute embeddings on client/Kaggle and upload them.
    """
    if not file.filename.lower().endswith(".npy"):
        raise HTTPException(status_code=400, detail="Please upload a .npy file")
    data = await file.read()
    arr = np.load(io.BytesIO(data))
    if arr.ndim != 2:
        raise HTTPException(status_code=400, detail="Invalid .npy shape, expected [T, D]")
    start = time.time()
    prob = predict_from_emb_np(arr)
    is_fake = prob >= DEPLOY_THRESH
    elapsed = time.time() - start
    return PredictResp(prob_fake=prob, is_fake=bool(is_fake), threshold=float(DEPLOY_THRESH), time_s=elapsed)

# ---------- run ----------
if __name__ == "__main__":
    uvicorn.run("inference_app:app", host="0.0.0.0", port=8000, reload=False)
