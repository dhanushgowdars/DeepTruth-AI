#!/usr/bin/env python3
"""
local_infer.py
Place in: video_service/local_infer.py

Usage examples (from project root):
  python video_service/local_infer.py --video original_video.mp4
  python video_service/local_infer.py --video video_service/video_models/deployment_package/deepfake_sample.mp4
  python video_service/local_infer.py --folder video_service/video_models/deployment_package
"""

import os, sys, time, json, argparse
import numpy as np
from PIL import Image
import torch
import timm
from facenet_pytorch import MTCNN
from torchvision import transforms
import cv2

BASE = os.path.dirname(__file__)  # video_service/
DEPLOY_DIR = os.path.join(BASE, "video_models", "deployment_package")
MODEL_SCRIPT = os.path.join(DEPLOY_DIR, "temporal_model_script.pt")
THRESH_PATH = os.path.join(DEPLOY_DIR, "deploy_threshold.json")
BACKBONE_NAME = "efficientnet_b0"
NUM_FRAMES = 8
IMG_SIZE = 224

# Resolve device
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

def find_video_path(video_arg):
    """Given user arg (basename or path), try to resolve an existing path."""
    # if absolute or relative file exists -> use it
    if os.path.exists(video_arg):
        return os.path.abspath(video_arg)

    # if just a basename, try deployment folder first
    cand = os.path.join(DEPLOY_DIR, video_arg)
    if os.path.exists(cand):
        return os.path.abspath(cand)

    # try test_videos folder inside video_service
    cand2 = os.path.join(BASE, "test_videos", video_arg)
    if os.path.exists(cand2):
        return os.path.abspath(cand2)

    # try as relative to current working dir
    if os.path.exists(os.path.join(os.getcwd(), video_arg)):
        return os.path.abspath(os.path.join(os.getcwd(), video_arg))

    return None

def load_threshold():
    if not os.path.exists(THRESH_PATH):
        raise FileNotFoundError(f"Threshold file not found: {THRESH_PATH}")
    with open(THRESH_PATH, "r") as f:
        data = json.load(f)
    # threshold may be stored as {"threshold": 0.347...} or plain value
    if isinstance(data, dict):
        # try to find a numeric value
        for v in data.values():
            if isinstance(v, (int, float)):
                return float(v)
        # fallback: first numeric-like
        for v in data.values():
            try:
                return float(v)
            except:
                continue
    return float(data)

def setup_models():
    # MTCNN to crop faces (keeps output 0-255)
    mtcnn = MTCNN(image_size=IMG_SIZE, margin=0, post_process=False, device=DEVICE)

    # EfficientNet-B0 backbone (num_classes=0 to return pooled features)
    backbone = timm.create_model(BACKBONE_NAME, pretrained=True, num_classes=0).to(DEVICE)
    data_cfg = timm.data.resolve_model_data_config(backbone)
    eff_transform = timm.data.create_transform(**data_cfg, is_training=False)

    # Load TorchScript temporal model
    if not os.path.exists(MODEL_SCRIPT):
        raise FileNotFoundError(f"Temporal model not found: {MODEL_SCRIPT}")
    temporal = torch.jit.load(MODEL_SCRIPT, map_location=DEVICE)
    temporal.eval()

    return mtcnn, backbone, eff_transform, temporal

def extract_even_frames(video_path, num_frames=NUM_FRAMES):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return None
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if total <= 0:
        cap.release()
        return None
    idxs = np.linspace(0, total - 1, num_frames, dtype=int)
    frames = []
    for i in idxs:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ret, fr = cap.read()
        if not ret:
            continue
        # convert to RGB PIL
        frames.append(Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
    cap.release()
    if not frames:
        return None
    # pad if fewer frames
    while len(frames) < num_frames:
        frames.append(frames[-1])
    return frames[:num_frames]

def infer_on_video(video_path, mtcnn, backbone, eff_transform, temporal, threshold):
    start_t = time.time()
    frames = extract_even_frames(video_path, NUM_FRAMES)
    if frames is None:
        print("⚠️ No frames extracted (invalid video or codec issue):", video_path)
        return None

    # detect & crop face per frame
    face_tensors = []
    for pil in frames:
        try:
            t = mtcnn(pil)  # returns tensor [C,H,W] in 0-255 or None
        except Exception as e:
            print("MTCNN error:", e)
            t = None
        face_tensors.append(t)

    # if all none -> try fallback
    if all(x is None for x in face_tensors):
        print("⚠️ No faces found in any frame:", video_path)
        return None

    # replace None with last valid
    last = next((x for x in face_tensors if x is not None), None)
    face_tensors = [x if x is not None else last for x in face_tensors]

    # transform & backbone embeddings
    imgs = []
    for t in face_tensors:
        # t is [C,H,W] 0-255 tensor
        pil_img = transforms.ToPILImage()(t / 255.0)
        imgs.append(eff_transform(pil_img))
    batch = torch.stack(imgs).to(DEVICE)  # [T,3,H,W]
    with torch.no_grad():
        emb = backbone(batch)  # [T, embedding_dim]
    # ensure shape [1, T, D]
    emb_np = emb.cpu().numpy()
    x = torch.from_numpy(emb_np.astype("float32")).unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        logits = temporal(x)  # assume scalar output per video
        prob = float(torch.sigmoid(logits).item())

    elapsed = time.time()-start_t
    label = "FAKE" if prob >= threshold else "REAL"
    print(f"\n🎬 {os.path.basename(video_path)}")
    print(f"   → prob_fake: {prob:.6f}")
    print(f"   → prediction: {label} (threshold={threshold:.6f})")
    print(f"   → time: {elapsed:.2f}s")
    return prob, label

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", "-v", help="path or basename of video to analyze")
    parser.add_argument("--folder", "-f", help="process all .mp4 files in a folder")
    args = parser.parse_args()

    threshold = load_threshold()
    print("✅ Device:", DEVICE)
    print("✅ Threshold loaded:", threshold)
    mtcnn, backbone, eff_transform, temporal = setup_models()
    print("✅ Models ready (MTCNN, EfficientNet-B0, temporal)")

    if args.video:
        vp = find_video_path(args.video)
        if vp is None:
            print("⚠️ Could not find video:", args.video)
            print("Try giving full path or put file in deployment_package or test_videos.")
            sys.exit(1)
        infer_on_video(vp, mtcnn, backbone, eff_transform, temporal, threshold)
    elif args.folder:
        folder = args.folder
        # try to resolve common folders
        if not os.path.exists(folder):
            # maybe folder is a basename under DEPLOY_DIR or BASE
            cand = os.path.join(DEPLOY_DIR, folder)
            if os.path.exists(cand):
                folder = cand
            else:
                cand2 = os.path.join(BASE, folder)
                if os.path.exists(cand2):
                    folder = cand2
        if not os.path.exists(folder):
            print("Folder does not exist:", folder)
            sys.exit(1)
        mp4s = [os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.endswith(".mp4")]
        if not mp4s:
            print("No .mp4 files found in folder:", folder)
            sys.exit(0)
        for p in mp4s:
            infer_on_video(p, mtcnn, backbone, eff_transform, temporal, threshold)
    else:
        # default: try the two common sample filenames inside deployment package
        defaults = ["original_video.mp4", "deepfake_sample.mp4"]
        print("No --video/--folder provided. Will try default samples in deployment_package if present.")
        for name in defaults:
            candidate = os.path.join(DEPLOY_DIR, name)
            if os.path.exists(candidate):
                infer_on_video(candidate, mtcnn, backbone, eff_transform, temporal, threshold)
            else:
                print("Not found:", candidate)

if __name__ == "__main__":
    main()
