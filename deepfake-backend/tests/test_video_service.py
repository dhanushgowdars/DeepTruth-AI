import io
import os

import numpy as np
import pytest

from conftest import load_service

video = load_service("video_app", "video_service/inference_app.py")


@pytest.fixture
def client(client_for, monkeypatch):
    monkeypatch.setattr(video, "temporal", object())
    return client_for(video)


def post(client, name="clip.mp4", data=b"fake video bytes"):
    return client.post("/predict", files={"file": (name, data, "video/mp4")})


def npy_bytes(arr):
    buf = io.BytesIO()
    np.save(buf, arr)
    return buf.getvalue()


def test_missing_weights_leave_the_service_up_but_unavailable(client_for, monkeypatch, tmp_path):
    monkeypatch.setattr(video, "temporal", None)
    monkeypatch.setattr(video, "SCRIPTED_TEMPORAL", tmp_path / "missing.pt")
    video.load_models()
    client = client_for(video)
    assert client.get("/health").json()["model_loaded"] is False
    response = post(client)
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "model_unavailable"


@pytest.mark.parametrize("prob,is_fake", [(0.40, True), (0.30, False)])
def test_verdict_uses_the_deployment_threshold(client, monkeypatch, prob, is_fake):
    monkeypatch.setattr(video, "run_video", lambda path: prob)
    body = post(client).json()
    assert body["is_fake"] is is_fake
    assert body["threshold"] == pytest.approx(0.347, abs=1e-3)


@pytest.mark.parametrize("error,status,code", [
    (RuntimeError("secret internal detail"), 500, "inference_failed"),
    (video.NoFaceError("none"), 422, "no_face"),
])
def test_failed_inference_gives_no_verdict(client, monkeypatch, error, status, code):
    def fail(path):
        raise error

    monkeypatch.setattr(video, "run_video", fail)
    response = post(client)
    assert response.status_code == status
    assert response.json()["detail"]["code"] == code
    assert "prob_fake" not in response.json()
    assert "secret" not in response.text


def test_undecodable_video_is_400(client):
    assert post(client).status_code == 400


def test_client_file_name_is_not_used_in_the_path(client, monkeypatch):
    seen = []
    monkeypatch.setattr(video, "run_video", lambda path: seen.append(path) or 0.1)
    assert post(client, name="../../escape.webm").status_code == 200
    assert os.path.basename(seen[0]) == "upload.webm"


def test_unsupported_type_and_size(client, monkeypatch):
    assert post(client, name="a.txt").status_code == 400
    monkeypatch.setattr(video, "MAX_UPLOAD_BYTES", 4)
    assert post(client).status_code == 413


@pytest.mark.parametrize("data", [
    b"not numpy",
    npy_bytes(np.zeros(3)),
    npy_bytes(np.full((8, 4), np.nan)),
])
def test_invalid_embeddings_are_400(client, data):
    response = client.post("/predict_npy", files={"file": ("e.npy", data)})
    assert response.status_code == 400
