# analysis_helpers.py
# Decoding, signal measurements and the model prediction. The two are reported
# separately: the measurements say nothing about whether a recording is real.

import io
import time
import base64
import math
import os

import numpy as np
import librosa
import librosa.display
import matplotlib.pyplot as plt
from PIL import Image
from scipy.signal import medfilt

import model_inference
# ---- Helpers ----

def compute_band_energy(y, sr, bands=((0,300),(300,2000),(2000,8000))):
    try:
        S = np.abs(librosa.stft(y, n_fft=2048, hop_length=512))
        freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
        band_vals = {}
        names = ['low','mid','high']
        for (i, band) in enumerate(bands):
            fmin, fmax = band
            idx = np.where((freqs >= fmin) & (freqs <= fmax))[0]
            if idx.size == 0:
                band_energy = 0.0
            else:
                band_energy = float(np.sum(S[idx, :]**2))
            band_vals[names[i]] = band_energy
        return band_vals
    except Exception:
        return None


def simple_zcr_energy(y, sr):
    try:
        zcr = np.mean(librosa.feature.zero_crossing_rate(y, frame_length=2048, hop_length=512))
        rms = np.mean(librosa.feature.rms(y=y, frame_length=2048, hop_length=512))
        return float(rms), float(zcr)
    except Exception:
        return None, None


def find_suspicious_segments(y, sr, min_segment_s=0.2, max_segment_s=4.0, threshold_factor=2.5):
    try:
        hop = 256
        S = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop))
        maxv = S.max() if S.size else 1.0
        S_norm = S / (maxv + 1e-12)
        flux = np.sqrt(np.sum(np.diff(S_norm, axis=1)**2, axis=0))
        kernel = 7 if len(flux) >= 7 else 3
        flux_smooth = medfilt(flux, kernel_size=kernel)
        flux_n = flux_smooth / (flux_smooth.max() + 1e-12) if flux_smooth.max() > 0 else flux_smooth

        mean = np.mean(flux_n) if flux_n.size else 0.0
        std = np.std(flux_n) if flux_n.size else 0.0
        thresh = mean + threshold_factor * std

        times = librosa.frames_to_time(np.arange(len(flux_n)), sr=sr, hop_length=int(hop))

        segments = []
        in_seg = False
        seg_start_idx = 0
        for i, val in enumerate(flux_n):
            if val >= thresh and not in_seg:
                in_seg = True
                seg_start_idx = i
            elif val < thresh and in_seg:
                in_seg = False
                seg_end_idx = i
                start_t = float(times[max(0, seg_start_idx - 1)]) if len(times) else 0.0
                end_t = float(times[min(len(times)-1, seg_end_idx + 1)]) if len(times) else start_t + min_segment_s
                dur = end_t - start_t
                if dur < min_segment_s:
                    end_t = start_t + min_segment_s
                    dur = min_segment_s
                if dur > max_segment_s:
                    end_t = start_t + max_segment_s
                    dur = max_segment_s
                seg_score = float(np.mean(flux_n[seg_start_idx:seg_end_idx]) if seg_end_idx>seg_start_idx else val)
                segments.append({'start': round(start_t, 3), 'end': round(end_t, 3), 'score': float(seg_score)})
        return sorted(segments, key=lambda x: x.get('score', 0.0), reverse=True)
    except Exception:
        return []


def spectrogram_to_base64(y, sr, n_mels=128, width=640, height=360):
    try:
        S = librosa.feature.melspectrogram(y=y, sr=sr, n_mels=n_mels)
        S_db = librosa.power_to_db(S, ref=np.max)
    except Exception:
        S = np.abs(librosa.stft(y, n_fft=1024, hop_length=256))
        S_db = librosa.amplitude_to_db(S, ref=np.max)
    try:
        plt.switch_backend('Agg')
        fig = plt.figure(figsize=(width/100, height/100), dpi=100)
        ax = fig.add_subplot(111)
        ax.set_facecolor('#0b1220')
        librosa.display.specshow(S_db, sr=sr, x_axis='time', y_axis='mel', cmap='magma', ax=ax)
        ax.axis('off')
        plt.tight_layout(pad=0)
        buf = io.BytesIO()
        plt.savefig(buf, format='png', bbox_inches='tight', pad_inches=0)
        plt.close(fig)
        buf.seek(0)
        img = Image.open(buf)
        out_buf = io.BytesIO()
        img.save(out_buf, format='PNG')
        out_buf.seek(0)
        b64 = base64.b64encode(out_buf.read()).decode('ascii')
        return b64
    except Exception:
        return None


# ---- Entry point used by the service ----
MAX_SECONDS = 30      # longer recordings are rejected
MIN_SECONDS = 0.5     # shorter ones are measured but not classified
SILENCE_PEAK = 1e-4


class AudioLoadError(ValueError):
    """The file could not be decoded into audio samples."""


class AudioTooLongError(ValueError):
    """The recording is longer than MAX_SECONDS."""


UNAVAILABLE_MESSAGE = "The audio model is not installed, so no prediction is given."
FAILED_MESSAGE = "The audio model failed on this recording. No prediction was produced."
CAVEAT = (
    "A model estimate, not proof. In an initial check it labelled both "
    "OpenAI text-to-speech samples as real."
)


def load_audio(file_path):
    """Mono float samples at the file's own rate, decoding at most MAX_SECONDS + 1."""
    try:
        y, sr = librosa.load(str(file_path), sr=None, mono=True, duration=MAX_SECONDS + 1)
    except Exception as e:
        raise AudioLoadError(str(e)) from e
    y = np.asarray(y, dtype=np.float32)
    if y.size == 0 or not sr or not np.all(np.isfinite(y)):
        raise AudioLoadError("no usable audio samples")
    if y.size > MAX_SECONDS * sr:
        raise AudioTooLongError()
    return y, sr


def measure_signal(y, sr):
    rms_val, zcr_val = simple_zcr_energy(y, sr)
    return {
        "duration": float(y.size / sr),
        "sr": int(sr),
        "spectrogram_base64": spectrogram_to_base64(y, sr),
        "band_energy": compute_band_energy(y, sr),
        "rms": rms_val,
        "zcr": zcr_val,
        "segments": find_suspicious_segments(y, sr),
    }


def _no_prediction(status, message):
    return {"status": status, "verdict": None, "prob_fake": None, "message": message}


def classify(y, sr):
    if not model_inference.is_loaded():
        return _no_prediction("unavailable", UNAVAILABLE_MESSAGE)
    if y.size < MIN_SECONDS * sr:
        return _no_prediction("not_run", f"Recordings under {MIN_SECONDS} s are not classified.")
    if np.max(np.abs(y)) < SILENCE_PEAK:
        return _no_prediction("not_run", "The recording is silent, so it was not classified.")
    try:
        rate = model_inference.SAMPLE_RATE
        samples = y if sr == rate else librosa.resample(y, orig_sr=sr, target_sr=rate)
        p = model_inference.prob_fake(samples)
    except Exception as e:
        print(f"Audio inference failed: {e}")
        return _no_prediction("failed", FAILED_MESSAGE)
    return {
        "status": "ok",
        "verdict": "fake" if p >= model_inference.THRESHOLD else "real",
        "prob_fake": p,
        "message": CAVEAT,
    }


def predict(file_path):
    """Return {"model": ..., "signal": ...} for an audio file."""
    t0 = time.time()
    y, sr = load_audio(file_path)
    return {
        "model": classify(y, sr),
        "signal": measure_signal(y, sr),
        "processing_time": round(time.time() - t0, 3),
    }
