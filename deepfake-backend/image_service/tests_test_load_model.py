# image_model/tests_test_load_model.py
import os, sys
import tensorflow as tf
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(__file__))  # deepfake-backend/image_model/..
MODEL_DIR = os.path.join(os.path.dirname(__file__), "model", "SavedModel")



print("Looking for SavedModel at:", MODEL_DIR)
if not os.path.exists(MODEL_DIR):
    raise SystemExit("ERROR: SavedModel folder NOT found. Put the extracted SavedModel at image_model/SavedModel")

print("Loading SavedModel (tf.saved_model.load)...")
model = tf.saved_model.load(MODEL_DIR)
print("Loaded. Signatures:", list(model.signatures.keys()))

# choose signature
sig = model.signatures.get("serving_default") or list(model.signatures.values())[0]
print("Signature structured_input_signature:", sig.structured_input_signature)
print("Signature structured_outputs:", sig.structured_outputs)

# Build a dummy input matching typical image size 299x299x3
dummy = np.zeros((1,299,299,3), dtype=np.float32)
# find input name
input_keys = list(sig.structured_input_signature[1].keys())
print("Input keys:", input_keys)
input_key = input_keys[0]

print("Calling model with a dummy input...")
out = sig(**{input_key: tf.convert_to_tensor(dummy)})
print("Raw output keys:", list(out.keys()))
val = list(out.values())[0].numpy()
print("Raw output shape:", np.shape(val))
print("Raw output sample (first element):", np.asarray(val).ravel()[:10])
print("DONE - model load & test OK")
