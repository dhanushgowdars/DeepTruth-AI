import io
import os
import cv2
import joblib
import numpy as np
import tensorflow as tf
from fastapi import APIRouter, UploadFile, File
from fastapi.responses import JSONResponse
from PIL import Image, ExifTags
import matplotlib.pyplot as plt
from skimage import filters, util, color
from tensorflow.keras.preprocessing import image as keras_image
import threading
import base64
from io import BytesIO

router = APIRouter()

# ========== GLOBALS ==========
MODEL = None
SIG = None
INPUT_NAME = None
OUTPUT_KEY = None
FUSION = None
_MODEL_LOCK = threading.Lock()

# ========== MODEL LOADING ==========
def init_models_if_needed():
    """Lazy, thread-safe model initialization."""
    global MODEL, SIG, INPUT_NAME, OUTPUT_KEY, FUSION
    if MODEL is not None:
        return

    with _MODEL_LOCK:
        if MODEL is not None:
            return

        MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "image_model", "SavedModel")
        FUSION_MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "image_model", "logistic_regression_model.joblib")

        MODEL = tf.saved_model.load(MODEL_DIR)
        SIG = MODEL.signatures.get("serving_default") or list(MODEL.signatures.values())[0]
        INPUT_NAME = list(SIG.structured_input_signature[1].keys())[0]
        OUTPUT_KEY = list(SIG.structured_outputs.keys())[0]
        FUSION = joblib.load(FUSION_MODEL_PATH)

        print("✅ Image model loaded successfully:")
        print("   Input:", INPUT_NAME, "| Output:", OUTPUT_KEY)

# ========== IMAGE HELPERS ==========
def preprocess_image(pil_img):
    pil_img = pil_img.convert("RGB").resize((299, 299))
    img_array = keras_image.img_to_array(pil_img) / 255.0
    return np.expand_dims(img_array, axis=0)

def extract_artifacts(pil_img):
    np_img = np.array(pil_img.convert("L"))
    edges = filters.sobel(np_img)
    blur_metric = cv2.Laplacian(np_img, cv2.CV_64F).var()
    jpeg_artifacts = np.std(util.img_as_ubyte(np_img)) / 255.0
    edge_intensity = np.mean(edges)
    return np.array([[blur_metric, jpeg_artifacts, edge_intensity]])

def generate_heatmap(pil_img, model_output):
    gray = np.array(pil_img.convert("L"))
    heatmap = cv2.applyColorMap((gray * 0.4).astype(np.uint8), cv2.COLORMAP_JET)
    overlay = cv2.addWeighted(np.array(pil_img), 0.6, heatmap, 0.4, 0)
    return overlay

def encode_image_to_base64(np_img):
    img = Image.fromarray(np_img.astype(np.uint8))
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode("utf-8")

# ========== ANALYZE ENDPOINT ==========
@router.post("/api/analyze_image")
async def analyze_image(file: UploadFile = File(...)):
    try:
        init_models_if_needed()

        # Load the image
        contents = await file.read()
        pil_img = Image.open(io.BytesIO(contents))

        # Preprocess + model inference
        arr = preprocess_image(pil_img)
        t = tf.convert_to_tensor(arr, dtype=tf.float32)
        out = SIG(**{INPUT_NAME: t})
        raw_prob_real = float(out[OUTPUT_KEY].numpy().squeeze())
        prob_fake = 1.0 - raw_prob_real

        # Extract artifacts
        artifact_features = extract_artifacts(pil_img)
        fusion_input = np.hstack([artifact_features, [[prob_fake]]])
        fused_score = FUSION.predict_proba(fusion_input)[0][1]

        # Generate visualization
        heatmap_overlay = generate_heatmap(pil_img, fused_score)
        encoded_heatmap = encode_image_to_base64(heatmap_overlay)

        # Threshold decision
        threshold = 0.5
        result_label = "Deepfake Detected" if fused_score > threshold else "Likely Real"

        # Metadata check
        try:
            exif_data = pil_img.getexif()
            metadata_present = bool(exif_data)
        except Exception:
            metadata_present = False

        return JSONResponse({
            "status": "success",
            "filename": file.filename,
            "result": result_label,
            "confidence": round(float(fused_score) * 100, 2),
            "raw_prob_real": round(raw_prob_real, 4),
            "metadata_detected": metadata_present,
            "artifact_features": artifact_features.tolist(),
            "heatmap_image": encoded_heatmap
        })

    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

# ========== HEALTH CHECK ==========
@router.get("/api/health")
async def health():
    return {"status": "Image model backend running ✅"}
