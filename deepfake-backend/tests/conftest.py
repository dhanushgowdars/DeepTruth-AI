"""Every test here uses test doubles for the neural networks.

They check how the services behave around a model. They do not verify that
any real model loads or predicts correctly.
"""
import importlib.util
import io
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND / "audio_service"))


def load_service(name, relative):
    spec = importlib.util.spec_from_file_location(name, BACKEND / relative)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def png_bytes():
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), (120, 90, 60)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def client_for():
    # Not used as a context manager, so startup model loading never runs.
    return lambda module: TestClient(module.app, raise_server_exceptions=False)
