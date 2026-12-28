# 🛡️ DeepTruth AI

<p align="center">
  <b>A Full-Stack Multimodal Deepfake Detection Platform</b><br/>
  A React app and three FastAPI services for checking <b>images</b>, <b>video</b> and <b>audio</b> for signs of manipulation.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=flat&logo=react&logoColor=black" alt="React"/>
  <img src="https://img.shields.io/badge/FastAPI-REST_API-009688?style=flat&logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/TensorFlow-Deep_Learning-FF6F00?style=flat&logo=tensorflow&logoColor=white" alt="TensorFlow"/>
  <img src="https://img.shields.io/badge/PyTorch-Deep_Learning-EE4C2C?style=flat&logo=pytorch&logoColor=white" alt="PyTorch"/>
  <img src="https://img.shields.io/badge/Docker-Containerized-2496ED?style=flat&logo=docker&logoColor=white" alt="Docker"/>
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License"/>
</p>

---

## 📌 What works today

**The trained model files are not in this repository** and have no public download.
Without them no service produces a real/fake verdict; each one says so instead.

| Media | With the model files | Without them |
|---|---|---|
| Image | Xception classifier score, forensic measurements, edge map | "Model unavailable" |
| Audio | Wav2Vec2 real/fake prediction, plus signal measurements shown separately | Signal measurements, no verdict |
| Video | **No working model was recovered** | "Model unavailable" |

The restored image and audio models have only been smoke-tested. The image model
missed frames from manipulated videos, and the audio model labelled two OpenAI
text-to-speech clips as real. Details, install steps and checksums are in
[docs/MODEL_ARTIFACTS.md](docs/MODEL_ARTIFACTS.md).

> **Project Origin**
>
> DeepTruth AI originated from a **24-hour Symbiot Hackathon** conducted at **Vidyavardhaka College of Engineering (VVCE), Mysuru**. This repository contains the version that I have continued to develop, maintain, and document as part of my software engineering and AI portfolio.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    FE["React frontend"] -->|":8010"| IMG["Image service"]
    FE -->|":8001"| AUD["Audio service"]
    FE -->|":8000"| VID["Video service"]
    IMG --> IM["Xception SavedModel<br/>+ forensic checks"]
    VID --> VM["MTCNN, EfficientNet-B0,<br/>TorchScript temporal model"]
    AUD --> AM["Wav2Vec2 classifier<br/>+ signal measurements"]
```

**Image.** The centre crop is scored by the classifier. Blur, JPEG blockiness, edge
inconsistency and EXIF flags are reported, and combined with the score only if a fusion
file is installed. For manipulated verdicts an edge-strength map is shown. It is not
Grad-CAM and does not show what the model looked at.

**Video.** The code samples eight frames, crops faces (MTCNN), embeds them with
EfficientNet-B0 and expects a temporal model returning one probability. No model that
fits it was recovered, so the service reports itself unavailable.

**Audio.** The recording is resampled to 16 kHz and classified by Wav2Vec2 (up to
30 seconds). Spectrogram, band energy, RMS, zero-crossing rate and spectral change are
reported separately and do not affect the prediction. The planned spectrogram CNN and
fusion step are not included.

---

## ⚙️ Getting started

Needs Node.js 18+ and Python 3.10+. Use one virtual environment per service.

```bash
git clone https://github.com/dhanushgowdars/DeepTruth-AI.git
cd DeepTruth-AI/deepfake-backend/image_service
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app:app --port 8010
```

Repeat in the other two folders:

| Service | Folder | Start command |
|---|---|---|
| Image | `image_service` | `uvicorn app:app --port 8010` |
| Audio | `audio_service` | `uvicorn app:app --port 8001` |
| Video | `video_service` | `uvicorn inference_app:app --port 8000` |

Then the frontend:

```bash
cd deepguard-app
npm install
npm start
```

| Setting | Where | Default |
|---|---|---|
| `REACT_APP_API_URL_IMAGE`, `_AUDIO`, `_VIDEO` | frontend | `http://127.0.0.1:8010`, `:8001`, `:8000` |
| `ALLOWED_ORIGINS` (comma separated) | each service | `http://localhost:3000,http://127.0.0.1:3000` |

`image_service` and `audio_service` have Dockerfiles; `video_service` does not.

---

## 🔌 API

| Service | Endpoints |
|---|---|
| Image | `POST /api/image/analyze`, `GET`/`DELETE /api/image/history`, `GET /health` |
| Audio | `POST /api/analyze_audio_detailed`, `GET /health` |
| Video | `POST /predict`, `POST /predict_npy`, `GET /health` |

Errors are `{"detail": {"code", "message"}}`, for example `model_unavailable` (503),
`invalid_file` (400), `file_too_large` (413), `inference_failed` (500). No error
carries a score.

---

## 🧪 Tests

```bash
cd deepfake-backend && pip install -r requirements-test.txt && pytest
```

```bash
cd deepguard-app && CI=true npm test -- --watchAll=false
```

In these tests, which CI runs, the neural networks are replaced by test doubles: **they do
not verify any trained model**. Smoke tests with the real models are in
`deepfake-backend/model_tests/` and are described in
[docs/MODEL_ARTIFACTS.md](docs/MODEL_ARTIFACTS.md).

---

## ⚠️ Known limitations

- No measured accuracy is claimed. Training code, datasets and splits are not included.
- The image model missed manipulated video frames; the audio model missed OpenAI
  text-to-speech clips. A "real" result does not mean a file is authentic.
- Video detection does not work: no usable model was recovered.
- Image preprocessing has not been checked against training.
- No authentication. Image and audio uploads are stored on the server and served by
  their generated names until deleted by hand. Run it locally, not on the public internet.
- Upload size is checked after the request has been received, so use a proxy limit if exposed.
- The frontend is built with Create React App, which is no longer maintained.
- The home page's upload dialog and "How It Works" button are placeholders.

---

## 🖥️ Screenshots

Taken with an earlier UI version on the machine that had the model files.

<p align="center">
  <img src="docs/screenshots/image-real.png" alt="Image result: real" width="420">
  <img src="docs/screenshots/image-fake.png" alt="Image result: fake" width="420">
</p>

The "heatmap" in these is the edge map described above. The other images in
`docs/screenshots/` are kept as project history. They show claims and scores that the
code did not support, including audio and video figures that were not model outputs.

---

## 📄 License

This project is licensed under the **MIT License** — you are free to use, modify, and distribute this software in accordance with the license terms.

---

## 👨‍💻 Maintainer

**Dhanush R S**
Computer Science & Engineering (Data Science)
Backend & AI Developer — interested in backend development, applied AI/ML, and deep learning.

- GitHub: [@dhanushgowdars](https://github.com/dhanushgowdars)
- LinkedIn: [Dhanush R S](https://www.linkedin.com/in/dhanush-r-s-207105382)

---

## 🙏 Acknowledgements

Built as an academic and portfolio project exploring practical applications of AI in multimedia forensic analysis. Thanks to the open-source community behind React, FastAPI, TensorFlow, PyTorch, OpenCV, Wav2Vec2, Librosa, and Docker.

---

## ⭐ Support

If you found this project useful, consider giving it a star on GitHub — it helps and is genuinely appreciated.

<p align="center">
  <b>DeepTruth AI</b> — Image and audio deepfake checks, with their limits stated.
</p>
