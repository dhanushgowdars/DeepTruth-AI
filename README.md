# 🛡️ DeepTruth AI

<p align="center">
  <b>A Full-Stack Multimodal Deepfake Detection Platform</b><br/>
  Analyze <b>Images</b>, <b>Audio</b>, and <b>Video</b> for signs of AI manipulation using deep learning and digital forensics — through a single web application.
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

## 📖 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Tech Stack](#-tech-stack)
- [System Architecture](#-system-architecture)
- [How It Works](#-how-it-works)
- [AI Detection Pipelines](#-ai-detection-pipelines)
- [Project Structure](#-project-structure)
- [Screenshots](#-screenshots)
- [Getting Started](#-getting-started)
- [API Overview](#-api-overview)
- [AI Models](#-ai-models)
- [Future Enhancements](#-future-enhancements)
- [Contributing](#-contributing)
- [License](#-license)
- [Maintainer](#-maintainer)
- [Acknowledgements](#-acknowledgements)

---

## 📌 Overview

**DeepTruth AI** is a full-stack platform for detecting manipulated digital media across three formats — **images, audio, and video**. Rather than relying on a single classifier, each media type is routed to its own dedicated FastAPI service running a model built specifically for that format, combined with forensic signal analysis to make the results more interpretable than a plain "real/fake" label.

The platform is composed of a React frontend and three independent FastAPI backend services (image, audio, video), each of which can be run, tested, and deployed on its own.

**Objectives:**
- Detect AI-generated and manipulated media across image, audio, and video formats
- Produce explainable results (confidence scores, heatmaps, spectrograms) instead of a black-box label
- Keep each detection service modular and independently runnable
- Serve as a practical demonstration of applied deep learning + digital forensics

> **Project Origin**
>
> DeepTruth AI originated from a **24-hour Symbiot Hackathon** conducted at **Vidyavardhaka College of Engineering (VVCE), Mysuru**. This repository contains the version that I have continued to develop, maintain, and document as part of my software engineering and AI portfolio.
---

## ✨ Key Features

### 🖼️ Image Deepfake Detection
- Xception CNN-based image classification
- Forensic analysis: blur detection, JPEG blockiness, edge inconsistency, metadata inspection
- Visual heatmap generation (original vs. heatmap comparison)
- Confidence score visualization
- JSON result export

### 🎙️ Audio Deepfake Detection
- Voice cloning / synthetic speech detection
- CNN spectrogram analysis
- Wav2Vec2 temporal feature extraction
- Dual-model fusion for a combined prediction
- Spectrogram visualization and suspicious-segment highlighting
- Risk-level classification

### 🎬 Video Deepfake Detection
- Face replacement detection
- Lip-sync inconsistency analysis
- Temporal (frame-to-frame) consistency analysis
- Frame-level prediction with confidence scoring

### ⚙️ Platform Features
- Modern React frontend with drag-and-drop uploads
- Three independent FastAPI REST services
- Responsive UI with explainable AI visualizations
- Docker support per service
- Modular, service-oriented architecture

---

## 🧰 Tech Stack

**Frontend**

| Technology | Purpose |
|---|---|
| React.js | User interface |
| JavaScript (ES6+) | Frontend logic |
| CSS3 | Styling |
| React Icons | UI components |

**Backend**

| Technology | Purpose |
|---|---|
| FastAPI | REST API framework |
| Python | Backend language |
| Uvicorn | ASGI server |
| Pydantic | Request/response validation |

**AI / Machine Learning**

| Module | Stack |
|---|---|
| Image Detection | TensorFlow, Keras, Xception CNN, OpenCV, NumPy, Pillow |
| Audio Detection | TensorFlow, CNN Spectrogram Model, Wav2Vec2 (Transformers), Librosa, NumPy |
| Video Detection | PyTorch, DeepGuard V2 (temporal model), OpenCV, NumPy |

**Deployment & Tools**

Docker · Git · GitHub

> **Note:** *DeepGuard V2* is the internal name of the video temporal model — not a separate project. The platform as a whole is branded **DeepTruth AI** across the UI, repository, and documentation.

---

## 🏗️ System Architecture

DeepTruth AI follows a modular, service-oriented architecture. The React frontend never talks to the AI models directly — it calls one of three independent FastAPI services, each responsible for one media type and its own model.

```mermaid
flowchart TD
    U(("User")) -->|"Uploads Image / Audio / Video"| FE["React Frontend<br/>(DeepTruth AI)"]
    FE -->|"REST API :8010"| IMG["Image Service<br/>FastAPI"]
    FE -->|"REST API :8001"| AUD["Audio Service<br/>FastAPI"]
    FE -->|"REST API :8000"| VID["Video Service<br/>FastAPI"]

    IMG --> IMGM["Xception CNN +<br/>Forensic Analysis"]
    AUD --> AUDM["CNN Spectrogram +<br/>Wav2Vec2 Fusion"]
    VID --> VIDM["DeepGuard V2<br/>Temporal Model"]

    IMGM --> RES["Prediction, Confidence Score &<br/>Explainable Evidence"]
    AUDM --> RES
    VIDM --> RES

    RES --> FE
```

---

## ⚙️ How It Works

1. The user uploads an image, audio clip, or video through the React web application.
2. The file is sent to the corresponding FastAPI backend service (image, audio, or video).
3. The backend preprocesses the uploaded media.
4. A dedicated deep learning model analyzes the media.
5. Media-specific forensic analysis is performed where applicable (image forensics, spectrogram analysis, temporal analysis).
6. The backend returns a prediction along with a confidence score and supporting evidence.
7. Results are rendered in the React UI (heatmaps, spectrograms, confidence bars, risk labels).

---

## 🔍 AI Detection Pipelines

### Image Detection Pipeline

```mermaid
flowchart TD
    A["Image Upload"] --> B["Image FastAPI Service (:8010)"]
    B --> C["Image Preprocessing"]
    C --> D["Xception CNN Classification"]
    D --> E["Forensic Analysis"]
    E --> E1["Blur Detection"]
    E --> E2["JPEG Blockiness"]
    E --> E3["Edge Inconsistency"]
    E --> E4["Metadata Inspection"]
    E1 --> F["Confidence Score"]
    E2 --> F
    E3 --> F
    E4 --> F
    F --> G["Heatmap Generation"]
    G --> H["Results Displayed in React UI"]
```

### Audio Detection Pipeline

```mermaid
flowchart TD
    A["Audio Upload"] --> B["Audio FastAPI Service (:8001)"]
    B --> C["Audio Preprocessing"]
    C --> D["Feature Extraction"]
    D --> E["Mel Spectrogram"]
    D --> F["Wav2Vec2 Temporal Features"]
    E --> G["CNN Spectrogram Model"]
    F --> H["Wav2Vec2 Model"]
    G --> I["Dual-Model Fusion"]
    H --> I
    I --> J["Confidence Score & Risk Level"]
    J --> K["Spectrogram + Results in React UI"]
```

### Video Detection Pipeline

```mermaid
flowchart TD
    A["Video Upload"] --> B["Video FastAPI Service (:8000)"]
    B --> C["Frame Extraction"]
    C --> D["DeepGuard V2 Model"]
    D --> E["Face Replacement Detection"]
    D --> F["Lip-Sync Inconsistency Analysis"]
    D --> G["Temporal Consistency Analysis"]
    E --> H["Confidence Score"]
    F --> H
    G --> H
    H --> I["Results Displayed in React UI"]
```

---

## 📁 Project Structure

```text
DeepTruth-AI/
│
├── deepguard-app/                 # React frontend
│
├── deepfake-backend/
│   ├── image_service/              # Image detection API (port 8010)
│   ├── audio_service/              # Audio detection API (port 8001)
│   └── video_service/              # Video detection API (port 8000)
│
├── docs/
│   ├── screenshots/                 # App screenshots used in this README
│   └── architecture/                # Additional diagrams (optional)
│
├── .gitignore
├── README.md
└── LICENSE
```

> **Note:** Folder names (`deepguard-app`, `deepfake-backend`) are retained from development. The platform is branded **DeepTruth AI** in the UI and documentation.

---

## 🖥️ Screenshots

> Place your screenshots inside `docs/screenshots/` using the filenames below (or update the paths to match your own filenames).

## 🏠 Homepage

<p align="center">
  <img src="docs/screenshots/home.png" alt="DeepTruth AI Homepage" width="850">
</p>

**About Page**

<p align="center">
  <img src="docs/screenshots/about.png" alt="About DeepTruth AI" width="850">
</p>

**Image Detection — Real vs. Fake**

<p align="center">
  <img src="docs/screenshots/image-real.png" alt="Real Image Detection" width="420">
  <img src="docs/screenshots/image-fake.png" alt="Fake Image Detection" width="420">
</p>

**Audio Detection**

<p align="center">
  <img src="docs/screenshots/audio-fake.png" alt="Audio Deepfake Detection" width="850">
</p>

**Video Detection**

<p align="center">
  <img src="docs/screenshots/video-fake.png" alt="Video Deepfake Detection" width="850">
</p>

---

## ⚙️ Getting Started

### Prerequisites

**Frontend:** Node.js v18+, npm
**Backend:** Python 3.10+, pip, virtual environment (recommended)
**Optional:** Docker Desktop, Git

### 1. Clone the Repository

```bash
git clone https://github.com/dhanushgowdars/DeepTruth-AI.git
cd DeepTruth-AI
```

### 2. Frontend Setup

```bash
cd deepguard-app
npm install
npm start
```

Frontend runs at: `http://localhost:3000`

### 3. Backend Setup

Each backend service runs independently with its own virtual environment and dependencies.

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

> Install dependencies separately inside each service folder if they maintain independent `requirements.txt` files.

### Running the Backend Services

| Service | Command | URL |
|---|---|---|
| Image Detection | `cd deepfake-backend/image_service && uvicorn app:app --reload --host 127.0.0.1 --port 8010` | `http://127.0.0.1:8010` |
| Audio Detection | `cd deepfake-backend/audio_service && uvicorn app:app --reload --port 8001` | `http://127.0.0.1:8001` |
| Video Detection | `cd deepfake-backend/video_service && uvicorn inference_app:app --reload --port 8000` | `http://127.0.0.1:8000` |

**Start order:** Image → Audio → Video → React frontend. Once all four are running, open `http://localhost:3000` to access all three detection modules.

---

## 🔌 API Overview

| Service | Description |
|---|---|
| Image API | Image deepfake classification + forensic analysis |
| Audio API | Audio deepfake classification + spectrogram analysis |
| Video API | Video deepfake classification + temporal analysis |

Each service accepts an uploaded media file and returns a prediction with a confidence score and supporting analysis data. Since every service runs on FastAPI, each one also exposes interactive Swagger docs at its own `/docs` endpoint (e.g. `http://127.0.0.1:8010/docs`) for exploring and testing requests directly.

---

## 🧠 AI Models

**Image Detection** — A CNN based on the **Xception** architecture classifies images as authentic or manipulated, supported by forensic checks (blur, JPEG blockiness, edge inconsistency, metadata) and heatmap visualization for interpretability.

**Audio Detection** — Combines a **CNN spectrogram model** with **Wav2Vec2** temporal features. Predictions from both are fused to produce a single confidence score and risk classification, with suspicious segments highlighted on the spectrogram.

**Video Detection** — **DeepGuard V2**, a PyTorch temporal model, processes extracted frames to flag face replacement, lip-sync inconsistency, and temporal irregularities associated with manipulated facial video.

---

## 🚀 Future Enhancements

- Live webcam deepfake detection
- Real-time video stream analysis
- Batch media processing
- User authentication and detection history dashboard
- Cloud deployment
- Model performance optimization and benchmarking
- Support for additional media formats
- Mobile application support

---

## 🤝 Contributing

Contributions, feature suggestions, and bug reports are welcome.

1. Fork the repository
2. Create a new feature branch
3. Commit your changes
4. Push the branch
5. Open a Pull Request

Please keep new features documented and consistent with the existing project structure.

---

## 📄 License

This project is licensed under the **MIT License** — you are free to use, modify, and distribute this software in accordance with the license terms.

---

## 👨‍💻 Maintainer

**Dhanush R S**
Computer Science & Engineering (Data Science)
Backend & AI Developer — interested in backend development, applied AI/ML, and deep learning.

- GitHub: [@dhanushgowdars](https://github.com/dhanushgowdars)
- LinkedIn: (www.linkedin.com/in/dhanush-r-s-207105382)

---

## 🙏 Acknowledgements

Built as an academic and portfolio project exploring practical applications of AI in multimedia forensic analysis. Thanks to the open-source community behind React, FastAPI, TensorFlow, PyTorch, OpenCV, Wav2Vec2, Librosa, and Docker.

---

## ⭐ Support

If you found this project useful, consider giving it a star on GitHub — it helps and is genuinely appreciated.

<p align="center">
  <b>DeepTruth AI</b> — A Multimodal Deepfake Detection Platform for Image, Audio, and Video Analysis.
</p>
