"""Real inference with the recovered SavedModel. Skipped without it.

A smoke test of loading and wiring on one sample, not a measure of accuracy.
"""
import pytest
from fastapi.testclient import TestClient

from conftest import BACKEND, load_service

SERVICE = BACKEND / "image_service"
if not (SERVICE / "model" / "SavedModel" / "variables" / "variables.data-00000-of-00001").is_file():
    pytest.skip("image model weights are not installed", allow_module_level=True)
pytest.importorskip("tensorflow")

image = load_service("image_app_real", "image_service/app.py")


def test_real_model_classifies_the_stylegan_sample(monkeypatch, tmp_path):
    monkeypatch.setattr(image, "UPLOADS_DIR", tmp_path)
    monkeypatch.setattr(image, "OVERLAYS_DIR", tmp_path)
    monkeypatch.setattr(image, "HISTORY_PATH", tmp_path / "history.json")
    with TestClient(image.app) as client:
        assert client.get("/health").json()["model_loaded"] is True
        sample = (SERVICE / "samples" / "test.jpg").read_bytes()
        response = client.post("/api/image/analyze", files={"file": ("test.jpg", sample, "image/jpeg")})
    assert response.status_code == 200
    score = response.json()["fused_prob_fake"]
    print(f"\ntest.jpg (StyleGAN2 face): prob_fake={score}")
    assert score >= 0.5
