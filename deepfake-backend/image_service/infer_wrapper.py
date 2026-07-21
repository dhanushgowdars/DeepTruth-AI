# image_model/infer_wrapper.py
import os
import io
import numpy as np
from PIL import Image
import tensorflow as tf

MODEL_DIR = os.path.join(os.path.dirname(__file__), "SavedModel")

# ---- load model once ----
MODEL = tf.saved_model.load(MODEL_DIR)
# choose serving_default
SIG = MODEL.signatures.get("serving_default") or list(MODEL.signatures.values())[0]
INPUT_NAME = list(SIG.structured_input_signature[1].keys())[0]
OUTPUT_KEY = list(SIG.structured_outputs.keys())[0]

print("Using model signature. input:", INPUT_NAME, " output:", OUTPUT_KEY)

def preprocess_pil(pil: Image.Image, size=(299,299)):
    pil = pil.convert("RGB")
    w,h = pil.size
    side = min(w,h)
    left = (w-side)//2
    top = (h-side)//2
    pil = pil.crop((left, top, left+side, top+side)).resize(size, Image.BICUBIC)
    arr = np.asarray(pil).astype("float32") / 255.0
    return arr

def predict_prob_fake_from_pil(pil: Image.Image):
    """Returns a float in [0,1] representing the model scalar output.
       We assume output_0 is prob_fake; if this mapping is inverse we will detect it in test."""
    arr = preprocess_pil(pil)
    t = tf.convert_to_tensor(arr[None, ...], dtype=tf.float32)
    out = SIG(**{INPUT_NAME: t})
    raw = out[OUTPUT_KEY].numpy().squeeze()  # scalar
    prob = float(raw)
    return prob

# quick test helper: pass two local image paths (one known fake, one known real)
def test_on_paths(fake_path, real_path):
    from PIL import Image
    pf = predict_prob_fake_from_pil(Image.open(fake_path))
    pr = predict_prob_fake_from_pil(Image.open(real_path))
    print(f"Fake sample -> model output: {pf:.6f}")
    print(f"Real sample -> model output: {pr:.6f}")
    if pf > pr:
        print("Interpretation: higher = MORE LIKELY FAKE (model outputs prob_fake).")
    else:
        print("Interpretation: higher = MORE LIKELY REAL (model outputs prob_real).")
    return {"fake": pf, "real": pr}

# only run test when executed directly
if __name__ == "__main__":
    # Replace these two with your sample images
    fake_path = "samples/fake1.jpg"
    real_path = "samples/real1.jpg"
    if not os.path.exists(fake_path) or not os.path.exists(real_path):
        print("Put two test images at:", fake_path, "and", real_path, "or edit this file to point to your images.")
    else:
        test_on_paths(fake_path, real_path)
