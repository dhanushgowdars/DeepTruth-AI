"""Real inference with the recovered Wav2Vec2 model. Skipped without it.

Set AUDIO_SMOKE_DIR to a folder with `real/` and `fake/` recordings of known
origin to check the label order as well. A smoke test, not a measure of accuracy.
"""
import io
import os
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

from conftest import BACKEND, load_service

if not (BACKEND / "audio_service" / "models" / "model_B_wav2vec_FINAL" / "model.safetensors").is_file():
    pytest.skip("audio model weights are not installed", allow_module_level=True)
pytest.importorskip("torch")
pytest.importorskip("transformers")

audio = load_service("audio_app_real", "audio_service/app.py")


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(audio, "UPLOADS_DIR", tmp_path)
    with TestClient(audio.app) as test_client:
        yield test_client


def predict(client, name, data):
    response = client.post("/api/analyze_audio_detailed", files={"file": (name, data, "audio/wav")})
    assert response.status_code == 200, response.text
    return response.json()["analysis"]["model"]


def test_real_model_loads_and_returns_a_probability(client):
    assert client.get("/health").json()["model_loaded"] is True
    buf = io.BytesIO()
    tone = 0.3 * np.sin(2 * np.pi * 440 * np.arange(16000) / 16000)
    sf.write(buf, tone, 16000, format="WAV")
    result = predict(client, "tone.wav", buf.getvalue())
    assert result["status"] == "ok"
    assert 0.0 <= result["prob_fake"] <= 1.0


def test_label_order_on_known_recordings(client):
    folder = os.getenv("AUDIO_SMOKE_DIR")
    if not folder:
        pytest.skip("AUDIO_SMOKE_DIR is not set")
    scores = {}
    for label in ("real", "fake"):
        files = sorted((Path(folder) / label).glob("*.wav"))
        assert files, f"no .wav files in {label}/"
        scores[label] = []
        for path in files:
            result = predict(client, path.name, path.read_bytes())
            print(f"\n{label}/{path.name}: verdict={result['verdict']} prob_fake={result['prob_fake']:.3f}")
            scores[label].append(result["prob_fake"])
    assert np.mean(scores["fake"]) > np.mean(scores["real"])
