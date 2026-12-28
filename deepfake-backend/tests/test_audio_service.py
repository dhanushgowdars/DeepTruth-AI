"""The audio service has no neural network, so these run its real signal code."""
import io

import numpy as np
import pytest
import soundfile as sf

from conftest import load_service

audio = load_service("audio_app", "audio_service/app.py")


@pytest.fixture
def client(client_for, monkeypatch, tmp_path):
    monkeypatch.setattr(audio, "UPLOADS_DIR", tmp_path)
    return client_for(audio)


def wav_bytes():
    sr = 16000
    t = np.linspace(0, 1, sr, endpoint=False)
    tone = 0.3 * np.sin(2 * np.pi * 440 * t)
    tone[sr // 2:] += 0.3 * np.random.default_rng(0).standard_normal(sr // 2)
    buf = io.BytesIO()
    sf.write(buf, tone, sr, format="WAV")
    return buf.getvalue()


def post(client, data, name="a.wav"):
    return client.post("/api/analyze_audio_detailed", files={"file": (name, data, "audio/wav")})


def test_returns_measurements_and_no_verdict(client):
    body = post(client, wav_bytes()).json()
    analysis = body["analysis"]
    assert analysis["model_status"] == "unavailable"
    assert analysis["verdict_available"] is False
    for key in ("score_fused", "fused_prob_fake", "score_a", "score_b"):
        assert analysis[key] is None
    assert analysis["duration"] == pytest.approx(1.0)
    assert analysis["spectrogram_base64"]
    assert analysis["rms"] > 0
    assert set(analysis["band_energy"]) == {"low", "mid", "high"}
    assert client.get("/health").json()["model_loaded"] is False


@pytest.mark.parametrize("data,name,status", [
    (b"hello", "a.txt", 400),
    (b"", "a.wav", 400),
    (b"this is not audio", "a.wav", 422),
])
def test_invalid_upload(client, data, name, status, tmp_path):
    assert post(client, data, name).status_code == status
    assert list(tmp_path.iterdir()) == []


def test_oversized_upload_is_413(client, monkeypatch):
    monkeypatch.setattr(audio, "MAX_UPLOAD_BYTES", 10)
    assert post(client, wav_bytes()).status_code == 413


def test_analysis_crash_gives_no_result_and_no_internal_detail(client, monkeypatch):
    def crash(path):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(audio.analysis_helpers, "predict", crash)
    response = post(client, wav_bytes())
    assert response.status_code == 500
    assert "secret" not in response.text
