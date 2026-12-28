"""Real signal code and request handling. The Wav2Vec2 network is a test double,
so nothing here says anything about real predictions."""
import io

import numpy as np
import pytest
import soundfile as sf

from conftest import load_service

audio = load_service("audio_app", "audio_service/app.py")
model = audio.model_inference
helpers = audio.analysis_helpers


@pytest.fixture
def client(client_for, monkeypatch, tmp_path):
    monkeypatch.setattr(audio, "UPLOADS_DIR", tmp_path)
    monkeypatch.setattr(model, "model", None)
    return client_for(audio)


def wav_bytes(seconds=1.0, sr=16000, amplitude=0.3):
    n = int(sr * seconds)
    t = np.linspace(0, seconds, n, endpoint=False)
    tone = amplitude * np.sin(2 * np.pi * 440 * t)
    tone[n // 2:] += amplitude * np.random.default_rng(0).standard_normal(n - n // 2)
    buf = io.BytesIO()
    sf.write(buf, tone, sr, format="WAV")
    return buf.getvalue()


def post(client, data, name="a.wav"):
    return client.post("/api/analyze_audio_detailed", files={"file": (name, data, "audio/wav")})


def install_model(monkeypatch, logits):
    seen = []

    def fake_logits(samples):
        seen.append(len(samples))
        if isinstance(logits, Exception):
            raise logits
        return np.array(logits)

    monkeypatch.setattr(model, "model", object())
    monkeypatch.setattr(model, "_logits", fake_logits)
    return seen


def test_without_model_returns_measurements_and_no_prediction(client):
    analysis = post(client, wav_bytes()).json()["analysis"]
    assert analysis["model"]["status"] == "unavailable"
    assert analysis["model"]["verdict"] is None
    assert analysis["model"]["prob_fake"] is None
    signal = analysis["signal"]
    assert signal["duration"] == pytest.approx(1.0)
    assert signal["spectrogram_base64"]
    assert signal["rms"] > 0
    assert set(signal["band_energy"]) == {"low", "mid", "high"}
    assert client.get("/health").json()["model_loaded"] is False


@pytest.mark.parametrize("logits,verdict", [([3.0, -3.0], "fake"), ([-3.0, 3.0], "real")])
def test_index_0_is_fake_and_index_1_is_real(client, monkeypatch, logits, verdict):
    install_model(monkeypatch, logits)
    prediction = post(client, wav_bytes()).json()["analysis"]["model"]
    assert prediction["status"] == "ok"
    assert prediction["verdict"] == verdict
    assert (prediction["prob_fake"] > 0.5) == (verdict == "fake")
    assert client.get("/health").json()["model_loaded"] is True


def test_model_receives_16khz_samples(client, monkeypatch):
    seen = install_model(monkeypatch, [0.0, 1.0])
    analysis = post(client, wav_bytes(seconds=2, sr=44100)).json()["analysis"]
    assert seen == [32000]
    assert analysis["signal"]["sr"] == 44100


@pytest.mark.parametrize("logits", [RuntimeError("secret internal detail"),
                                    [float("nan"), 0.0], [1.0, 2.0, 3.0]])
def test_inference_failure_gives_no_verdict(client, monkeypatch, logits):
    install_model(monkeypatch, logits)
    response = post(client, wav_bytes())
    prediction = response.json()["analysis"]["model"]
    assert prediction["status"] == "failed"
    assert prediction["verdict"] is None and prediction["prob_fake"] is None
    assert "secret" not in response.text


@pytest.mark.parametrize("kwargs", [{"seconds": 0.2}, {"amplitude": 0.0}])
def test_short_or_silent_audio_is_not_classified(client, monkeypatch, kwargs):
    seen = install_model(monkeypatch, [3.0, -3.0])
    prediction = post(client, wav_bytes(**kwargs)).json()["analysis"]["model"]
    assert prediction["status"] == "not_run"
    assert prediction["verdict"] is None
    assert seen == []


def test_too_long_audio_is_rejected(client, monkeypatch, tmp_path):
    monkeypatch.setattr(helpers, "MAX_SECONDS", 1)
    response = post(client, wav_bytes(seconds=1.5))
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "audio_too_long"
    assert list(tmp_path.iterdir()) == []


def test_missing_model_files_leave_the_model_unloaded(monkeypatch, tmp_path):
    (tmp_path / "config.json").write_text("{}")
    monkeypatch.setattr(model, "MODEL_DIR", tmp_path)
    monkeypatch.setattr(model, "model", None)
    model.load_model()
    assert model.is_loaded() is False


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
