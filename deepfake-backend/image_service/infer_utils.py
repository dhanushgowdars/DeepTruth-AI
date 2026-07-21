# image_service/infer_utils.py
from io import BytesIO
from PIL import Image
import numpy as np
import tensorflow as tf

IMG_SIZE = (299, 299)   # Xception input used earlier

def load_savedmodel(path):
    model = tf.saved_model.load(path)
    # use serving_default signature if present
    if "serving_default" in model.signatures:
        sig = model.signatures["serving_default"]
    else:
        # fallback: use first available callable
        sig = model.signatures[list(model.signatures.keys())[0]]
    return model, sig

def preprocess_pil(pil: Image.Image):
    pil = pil.convert("RGB")
    pil = pil.resize(IMG_SIZE, Image.BICUBIC)
    arr = np.array(pil).astype(np.float32) / 255.0
    arr = np.expand_dims(arr, axis=0)  # (1, H, W, 3)
    return arr
