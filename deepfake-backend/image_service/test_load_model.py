# test_load_model.py
import traceback
from pathlib import Path

MODEL_PATH = Path("model") / "SavedModel"

print("Model path:", MODEL_PATH.resolve())

try:
    import tensorflow as tf
    print("tensorflow version:", tf.__version__)
    print("has saved_model:", hasattr(tf, "saved_model"))
except Exception as e:
    print("Failed importing tensorflow:", e)
    traceback.print_exc()
    raise SystemExit(1)

if not MODEL_PATH.exists():
    print("SavedModel directory does not exist:", MODEL_PATH)
    raise SystemExit(2)

try:
    m = tf.saved_model.load(str(MODEL_PATH))
    print("Loaded SavedModel object type:", type(m))
    # If it's a SavedModel with signatures, show them
    try:
        sigs = getattr(m, "signatures", None)
        if sigs:
            print("Signatures:", list(sigs.keys()))
        else:
            print("No signatures attribute on loaded model (may be a raw callable).")
    except Exception as e:
        print("Error while inspecting signatures:", e)
    print("DONE: SavedModel loaded successfully.")
except Exception as e:
    print("Error loading SavedModel:", e)
    traceback.print_exc()
    raise SystemExit(3)
