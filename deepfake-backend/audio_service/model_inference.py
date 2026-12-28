# Wav2Vec2 real/fake speech classifier.
#
# The weights are not in the repository (see docs/MODEL_ARTIFACTS.md). Without
# them, or if they fail to load, no prediction is produced.

from pathlib import Path

import numpy as np

MODEL_DIR = Path(__file__).parent.resolve() / "models" / "model_B_wav2vec_FINAL"
REQUIRED_FILES = ("config.json", "preprocessor_config.json", "model.safetensors")

SAMPLE_RATE = 16000
# Output order. config.json stores no label names; this was established by
# scoring recordings of known origin with the recovered weights.
FAKE_INDEX = 0
REAL_INDEX = 1
THRESHOLD = 0.5

torch = None
extractor = None
model = None


def is_loaded() -> bool:
    return model is not None


def load_model():
    """Load from local files only. On any failure `model` stays None."""
    global torch, extractor, model
    extractor = model = None
    missing = [name for name in REQUIRED_FILES if not (MODEL_DIR / name).is_file()]
    if missing:
        print(f"Audio model not installed. Missing in {MODEL_DIR}: {', '.join(missing)}")
        return
    try:
        import torch as _torch
        from transformers import Wav2Vec2FeatureExtractor, Wav2Vec2ForSequenceClassification

        loaded_extractor = Wav2Vec2FeatureExtractor.from_pretrained(MODEL_DIR, local_files_only=True)
        if loaded_extractor.sampling_rate != SAMPLE_RATE:
            raise ValueError(f"unexpected sampling rate {loaded_extractor.sampling_rate}")
        loaded, info = Wav2Vec2ForSequenceClassification.from_pretrained(
            MODEL_DIR, local_files_only=True, use_safetensors=True, output_loading_info=True)
        # transformers only warns about absent weights and fills them randomly
        if info["missing_keys"] or info["mismatched_keys"]:
            raise ValueError("the weight file does not match config.json")
        if loaded.config.num_labels != 2:
            raise ValueError("expected a two-class model")
        loaded.eval()
        torch, extractor, model = _torch, loaded_extractor, loaded
        print("Audio model loaded.")
    except Exception as e:
        print(f"Audio model load failed: {e}")


def _logits(samples) -> np.ndarray:
    inputs = extractor(samples, sampling_rate=SAMPLE_RATE, return_tensors="pt")
    with torch.no_grad():
        return model(**inputs).logits[0].cpu().numpy()


def prob_fake(samples) -> float:
    """Probability of the "fake" class for mono float audio at SAMPLE_RATE."""
    logits = np.asarray(_logits(samples), dtype=np.float64)
    if logits.shape != (2,) or not np.all(np.isfinite(logits)):
        raise RuntimeError(f"invalid model output: {logits}")
    exp = np.exp(logits - logits.max())
    return float(exp[FAKE_INDEX] / exp.sum())
