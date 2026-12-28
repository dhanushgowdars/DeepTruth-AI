# 🛡️ DeepTruth AI

<p align="center">
  <b>Full-stack deepfake analysis for images and speech</b><br/>
  A React app backed by FastAPI services that pair neural-network predictions with forensic signal measurements.
</p>

<p align="center">
  <a href="https://github.com/dhanushgowdars/DeepTruth-AI/actions/workflows/ci.yml"><img src="https://github.com/dhanushgowdars/DeepTruth-AI/actions/workflows/ci.yml/badge.svg" alt="CI status"/></a>
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=flat&logo=react&logoColor=black" alt="React 18"/>
  <img src="https://img.shields.io/badge/FastAPI-REST_API-009688?style=flat&logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/TensorFlow-Xception-FF6F00?style=flat&logo=tensorflow&logoColor=white" alt="TensorFlow"/>
  <img src="https://img.shields.io/badge/PyTorch-Wav2Vec2-EE4C2C?style=flat&logo=pytorch&logoColor=white" alt="PyTorch"/>
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License"/>
</p>

<p align="center">
  <img src="docs/screenshots/home.png" alt="DeepTruth AI home page" width="850">
</p>

## Overview

Synthetic faces and cloned voices are increasingly hard to judge by eye or ear.
DeepTruth AI lets you upload a file and see what a trained model predicts about it,
next to measurements you can inspect yourself. The two are kept separate, and when a
model cannot run, the app says so instead of inventing a score.

DeepTruth AI began at the 24-hour **Symbiot Hackathon** at **Vidyavardhaka College of
Engineering (VVCE), Mysuru**. This repository is the version I have continued to
develop as part of my software engineering and AI portfolio.

## Features

| Media | What you get | Status |
|---|---|---|
| **Image** | Xception classifier score; blur, JPEG blockiness, edge and EXIF checks; edge map; analysis history API | Available |
| **Audio** | Wav2Vec2 real/synthetic speech prediction; Mel-spectrogram, band energy, RMS, zero-crossing rate and spectral-change playback | Available |
| **Video** | Upload flow and service for face-crop sequence analysis | Experimental, currently unsupported |

Engineering highlights:

- **Independent services** for each media type, with their own dependencies and health checks.
- **Explicit failure handling:** structured error codes, upload validation, size and duration limits.
- **Local model loading** with SHA-256 checksums for the weight files.
- **Automated tests** for backend and frontend, run by GitHub Actions on every pull request.

## Screenshots

<table>
  <tr>
    <th width="50%">Image analysis</th>
    <th width="50%">Audio analysis</th>
  </tr>
  <tr>
    <td valign="top"><img src="docs/screenshots/image-analysis.png" alt="Image result with model score, forensic measurements and edge map"></td>
    <td valign="top"><img src="docs/screenshots/audio-analysis.png" alt="Audio result with model prediction, spectral change and spectrogram"></td>
  </tr>
</table>

Captured from the running application with the trained models, on a StyleGAN2 face
and a FlashSpeech synthetic speech clip. They are examples, not accuracy figures.

## Architecture

```mermaid
flowchart LR
    FE["React frontend"] -->|":8010"| IMG["Image service<br/>FastAPI"]
    FE -->|":8001"| AUD["Audio service<br/>FastAPI"]
    FE -.->|":8000"| VID["Video service<br/>FastAPI (experimental)"]
    IMG --> IM["Xception classifier<br/>+ forensic checks"]
    AUD --> AM["Wav2Vec2 classifier<br/>+ signal measurements"]
    VID -.-> VM["MTCNN + EfficientNet-B0<br/>+ temporal model"]
```

### How inference works

**Image.** The centre crop is resized to 299×299 and scored by an Xception network
saved as a TensorFlow SavedModel. Forensic measurements are computed alongside it. For
images scored as manipulated, an edge-strength map is shown to help visual review; it
is not a model explanation.

**Audio.** Speech is converted to mono 16 kHz, normalised with the model's saved
feature extractor and classified by a Wav2Vec2 sequence classifier (up to 30 seconds).
Signal measurements are reported separately and do not affect the prediction.

**Video.** The pipeline samples frames, detects faces and embeds them for a temporal
model. A compatible trained model is not available, so the service reports that it is
unavailable and returns no verdict.

## Technology stack

| Layer | Tools |
|---|---|
| Frontend | React 18, React Router, Tailwind CSS |
| API | FastAPI, Uvicorn |
| Image | TensorFlow (Xception), OpenCV, Pillow |
| Audio | PyTorch, Hugging Face Transformers (Wav2Vec2), librosa |
| Video (experimental) | PyTorch, timm (EfficientNet-B0), facenet-pytorch (MTCNN) |
| Quality and delivery | pytest, React Testing Library, GitHub Actions, Docker (image and audio) |

## Getting started

Requires Node.js 20+ and Python 3.10+. Use one virtual environment per service.

```bash
git clone https://github.com/dhanushgowdars/DeepTruth-AI.git
cd DeepTruth-AI/deepfake-backend/image_service
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app:app --port 8010
```

Set up the other services the same way:

| Service | Folder | Start command |
|---|---|---|
| Image | `image_service` | `uvicorn app:app --port 8010` |
| Audio | `audio_service` | `uvicorn app:app --port 8001` |
| Video (optional) | `video_service` | `uvicorn inference_app:app --port 8000` |

Then start the frontend from the repository root:

```bash
cd deepguard-app
npm install
npm start
```

**Model weights** are not included in the repository and have no public download.
Without them the services still run: audio shows signal measurements, and no
verdict is given. See [Model setup](docs/MODEL_ARTIFACTS.md).

| Setting | Where | Default |
|---|---|---|
| `REACT_APP_API_URL_IMAGE`, `_AUDIO`, `_VIDEO` | frontend | `http://127.0.0.1:8010`, `:8001`, `:8000` |
| `ALLOWED_ORIGINS` (comma separated) | each service | `http://localhost:3000,http://127.0.0.1:3000` |

## API

| Service | Endpoints |
|---|---|
| Image | `POST /api/image/analyze`, `GET`/`DELETE /api/image/history`, `GET /health` |
| Audio | `POST /api/analyze_audio_detailed`, `GET /health` |
| Video | `POST /predict`, `POST /predict_npy`, `GET /health` |

Errors are returned as `{"detail": {"code", "message"}}`, for example
`model_unavailable` (503), `invalid_file` (400) or `file_too_large` (413).

## Testing

Backend:

```bash
cd deepfake-backend && pip install -r requirements-test.txt && pytest
```

Frontend:

```bash
cd deepguard-app && CI=true npm test -- --watchAll=false
```

CI runs both suites and a production build. Neural networks are replaced by test
doubles there, so it needs no weights. Separate
[smoke tests](docs/MODEL_ARTIFACTS.md#smoke-tests-with-the-real-models) run real
inference when the weights are installed.

## Limitations

- Predictions are model estimates, not proof of authenticity. The models have not been
  benchmarked and may not generalise to other generators or manipulation methods.
- Video detection is experimental and currently unsupported.
- Intended for local use: there is no authentication, and uploads stay on the server.

Test observations and known gaps are documented in [Evaluation notes](docs/EVALUATION.md).

## Documentation

| Document | Contents |
|---|---|
| [Model setup](docs/MODEL_ARTIFACTS.md) | Model files, installation, checksums, smoke tests |
| [Evaluation notes](docs/EVALUATION.md) | Test results, training records, limitations, video investigation |
| [Development history](docs/MAINTENANCE_ROADMAP.md) | Completed and deferred work |

## License

Released under the [MIT License](LICENSE).

## Maintainer

**Dhanush R S**, Computer Science & Engineering (Data Science). Interested in backend
development, applied AI/ML and deep learning.

[GitHub](https://github.com/dhanushgowdars) · [LinkedIn](https://www.linkedin.com/in/dhanush-r-s-207105382)

Thanks to the open-source communities behind React, FastAPI, TensorFlow, PyTorch,
Transformers, OpenCV and librosa.
