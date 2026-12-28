# Audio analysis backend (FastAPI)
# Run: uvicorn app:app --port 8001
#
# Returns a Wav2Vec2 real/fake prediction, when the model is installed, and
# signal measurements. See docs/MODEL_ARTIFACTS.md for the model files.

import os
import re
import uuid
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

import analysis_helpers
import model_inference

APP_DIR = Path(__file__).parent.resolve()
MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # matches the limit shown in the UI
ALLOWED_AUDIO_EXT = {".wav", ".mp3", ".m4a", ".ogg", ".flac", ".aac"}
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")

app = FastAPI(title="Audio analysis service")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOADS_DIR = APP_DIR / "uploads"
UPLOADS_DIR.mkdir(exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

_filename_sanitize_re = re.compile(r"[^A-Za-z0-9_.-]")


def sanitize_filename(fn: str) -> str:
    safe = _filename_sanitize_re.sub("_", Path(fn).name)
    if len(safe) > 200:
        base, ext = os.path.splitext(safe)
        safe = base[:190] + ext
    return safe


def api_error(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status, detail={"code": code, "message": message})


@app.on_event("startup")
def load_model_on_startup():
    model_inference.load_model()


@app.post("/api/analyze_audio_detailed")
async def analyze_audio_detailed(request: Request, file: UploadFile = File(...)):
    orig_name = sanitize_filename(file.filename or "uploaded_audio")
    if os.path.splitext(orig_name)[1].lower() not in ALLOWED_AUDIO_EXT:
        raise api_error(400, "invalid_file", "File type not allowed.")

    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise api_error(413, "file_too_large", "Audio files must be 50 MB or smaller.")
    if not content:
        raise api_error(400, "invalid_file", "The file is empty.")

    save_name = f"{uuid.uuid4().hex}__{orig_name}"
    save_path = UPLOADS_DIR / save_name
    save_path.write_bytes(content)

    try:
        analysis = analysis_helpers.predict(str(save_path))
    except analysis_helpers.AudioLoadError:
        save_path.unlink(missing_ok=True)
        raise api_error(422, "unreadable_audio", "The file could not be decoded as audio.")
    except analysis_helpers.AudioTooLongError:
        save_path.unlink(missing_ok=True)
        raise api_error(422, "audio_too_long",
                        f"Recordings must be {analysis_helpers.MAX_SECONDS} seconds or shorter.")
    except Exception as e:
        save_path.unlink(missing_ok=True)
        print(f"Audio analysis failed: {e}")
        raise api_error(500, "analysis_failed", "Analysis failed. No result was produced.")

    return {
        "file_name": orig_name,
        "saved_file": save_name,
        "file_url": f"{str(request.base_url).rstrip('/')}/uploads/{save_name}",
        "file_size": len(content),
        "analysis": analysis,
    }


@app.get("/health")
def health():
    loaded = model_inference.is_loaded()
    return {"status": "ok", "model_loaded": loaded,
            "mode": "model_and_signal_analysis" if loaded else "signal_analysis_only"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8001, reload=False)
