import pytest

from conftest import load_service

image = load_service("image_app", "image_service/app.py")


class FakeTF:
    float32 = None

    @staticmethod
    def convert_to_tensor(value, dtype=None):
        return value


def model_returning(value):
    return lambda tensor: {"output_0": [[value]]}


def raising_model(tensor):
    raise RuntimeError("boom: internal detail")


@pytest.fixture
def client(client_for, monkeypatch, tmp_path):
    monkeypatch.setattr(image, "tf", FakeTF)
    monkeypatch.setattr(image, "xception_preprocess", lambda a: a)
    monkeypatch.setattr(image, "MODEL", object())
    monkeypatch.setattr(image, "PREDICT_FN", model_returning(0.9))
    monkeypatch.setattr(image, "FUSION_PIPE", None)
    for name in ("OVERLAYS_DIR", "UPLOADS_DIR"):
        monkeypatch.setattr(image, name, tmp_path)
    monkeypatch.setattr(image, "HISTORY_PATH", tmp_path / "history.json")
    (tmp_path / "history.json").write_text("[]")
    return client_for(image)


def post(client, data, content_type="image/png"):
    return client.post("/api/image/analyze", files={"file": ("a.png", data, content_type)})


def test_successful_inference_maps_prob_real_to_prob_fake(client, png_bytes):
    body = post(client, png_bytes).json()
    assert body["fused_prob_fake"] == pytest.approx(0.1)
    assert body["manipulation_type"] == "Likely Real"
    assert body["overlay_base64"] is None
    assert body["fusion_applied"] is False


def test_manipulated_verdict_has_an_overlay_labelled_edge_map(client, monkeypatch, png_bytes):
    monkeypatch.setattr(image, "PREDICT_FN", model_returning(0.05))
    body = post(client, png_bytes).json()
    assert body["manipulation_type"] == "Photo Manipulation"
    assert body["overlay_type"] == "edge_map"


@pytest.mark.parametrize("model", [
    raising_model,
    model_returning(float("nan")),
    lambda tensor: {},
])
def test_failed_inference_gives_no_verdict(client, monkeypatch, png_bytes, model, tmp_path):
    monkeypatch.setattr(image, "PREDICT_FN", model)
    response = post(client, png_bytes)
    assert response.status_code == 500
    assert response.json() == {"detail": {
        "code": "inference_failed",
        "message": "Analysis failed. No verdict was produced.",
    }}
    assert (tmp_path / "history.json").read_text() == "[]"


def test_missing_model_is_503(client, monkeypatch, png_bytes):
    monkeypatch.setattr(image, "MODEL", None)
    response = post(client, png_bytes)
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "model_unavailable"
    assert client.get("/health").json()["model_loaded"] is False


@pytest.mark.parametrize("data,content_type", [
    (b"not an image", "image/png"),
    (b"", "image/png"),
    (b"hello", "text/plain"),
])
def test_invalid_upload_is_400(client, data, content_type):
    response = post(client, data, content_type)
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "invalid_file"


def test_oversized_upload_is_413(client, monkeypatch, png_bytes):
    monkeypatch.setattr(image, "MAX_UPLOAD_BYTES", 10)
    assert post(client, png_bytes).status_code == 413
