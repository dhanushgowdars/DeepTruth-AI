# analysis_helpers.py
# Audio forensic helpers + robust predict(file_path) wrapper.
# Drop into audio_service/ and restart backend.

import io
import time
import base64
import traceback
import math
import os

import numpy as np
import librosa
import librosa.display
import matplotlib.pyplot as plt
from PIL import Image
from scipy.signal import medfilt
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
        return {'low': 0.0, 'mid': 0.0, 'high': 0.0}


def simple_zcr_energy(y, sr):
    try:
        zcr = np.mean(librosa.feature.zero_crossing_rate(y, frame_length=2048, hop_length=512))
        rms = np.mean(librosa.feature.rms(y=y, frame_length=2048, hop_length=512))
        return float(rms), float(zcr)
    except Exception:
        return 0.0, 0.0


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
        if len(segments) == 0:
            try:
                rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=int(hop))[0]
                idx = int(np.argmax(rms)) if rms.size else 0
                t = float(librosa.frames_to_time(idx, sr=sr, hop_length=int(hop)))
                segments.append({'start': round(max(0, t-0.25),3), 'end': round(t+0.25,3), 'score': 0.1})
            except Exception:
                segments.append({'start': 0.0, 'end': min(0.25, len(y)/sr if sr else 0.25), 'score': 0.0})
        segments = sorted(segments, key=lambda x: x.get('score', 0.0), reverse=True)
        return segments
    except Exception:
        return [{'start': 0.0, 'end': min(0.25, len(y)/sr if sr else 0.25), 'score': 0.0}]


def explainability_short(band_energy, pitch_jump=None, zcr=None, score_fused=None):
    try:
        parts = []
        low = band_energy.get('low', 0.0)
        mid = band_energy.get('mid', 0.0)
        high = band_energy.get('high', 0.0)
        total = low + mid + high + 1e-12
        high_pct = high / total
        mid_pct = mid / total

        if high_pct > 0.6:
            parts.append("High-frequency energy dominates (possible synthesis artifacts)")
        elif mid_pct > 0.5:
            parts.append("Mid-frequency energy strong (natural speech range)")
        else:
            parts.append("Low-frequency energy strong")

        if pitch_jump is not None and pitch_jump > 300:
            parts.append("abrupt pitch transitions detected")

        if zcr is not None and zcr > 0.15:
            parts.append("high zero-crossing rate")

        if score_fused is not None:
            if score_fused >= 0.8:
                parts.insert(0, "Strong indicators of synthetic audio")
            elif score_fused >= 0.5:
                parts.insert(0, "Possible synthetic traces detected")

        short = "; ".join(parts)
        clauses = short.split(";")
        short_s = "; ".join(c.strip() for c in clauses[:2])
        return short_s.capitalize()
    except Exception:
        return ""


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


# ---- Utilities for predict ----
def _sigmoid(x):
    try:
        return 1.0 / (1.0 + math.exp(-float(x)))
    except Exception:
        try:
            return float(1.0 / (1.0 + np.exp(-np.array(x))))
        except Exception:
            return 0.0


# --- Robust predict wrapper used by the backend ---
def predict(file_path):
    """
    Loads audio, computes features, attempts model-A/B (if available),
    computes fused_prob, and returns a structured dict:
    {
      "analysis": {...},
      "raw": {...},
      "debug": {...},
      "sr": ...,
      "duration": ...
    }
    """
    try:
        t0 = time.time()
        # load audio (prefer librosa)
        try:
            y, sr = librosa.load(str(file_path), sr=None, mono=False)
        except Exception:
            try:
                import soundfile as sf
                y, sr = sf.read(str(file_path))
            except Exception as e:
                return {"error": "audio_load_failed", "detail": str(e), "traceback": traceback.format_exc()}

        # stereo -> mono
        y = np.asarray(y, dtype=np.float32)
        if getattr(y, "ndim", 1) > 1:
            # handle shape orientation
            if y.shape[0] < y.shape[-1]:
                y = np.mean(y, axis=0)
            else:
                y = np.mean(y, axis=1)

        duration = float(len(y) / float(sr)) if sr else None

        # features
        band_energy = compute_band_energy(y, sr)
        rms_val, zcr_val = simple_zcr_energy(y, sr)

        # segments
        segments = []
        try:
            segments = find_suspicious_segments(y, sr)
            segments = [
                {"start": float(s.get("start", 0.0)), "end": float(s.get("end", 0.0)), "score": float(s.get("score", 0.0))}
                for s in segments
            ]
            segments = sorted(segments, key=lambda x: x.get("score", 0.0), reverse=True)
        except Exception:
            segments = []

        top_segment = segments[0] if segments else None

        # spectrogram
        spectrogram_b64 = None
        try:
            spectrogram_b64 = spectrogram_to_base64(y, sr)
        except Exception:
            spectrogram_b64 = None

        # ---------- model A/B inference + fusion ----------
        model_a_score = None
        model_b_score = None
        fused_prob = None

        # Try helper-level Model A functions if present
        try:
            for cand in ["predict_model_A", "analyze_model_A", "score_spectrogram"]:
                if cand in globals() and callable(globals()[cand]):
                    try:
                        out = globals()[cand](y, sr)
                        if isinstance(out, dict) and "score" in out:
                            model_a_score = float(out["score"])
                        elif isinstance(out, (list, tuple, np.ndarray)):
                            model_a_score = float(out[0])
                        else:
                            model_a_score = float(out)
                        break
                    except Exception:
                        continue
        except Exception:
            model_a_score = None

        # Try helper-level Model B functions if present
        try:
            for cand in ["predict_model_B", "analyze_model_B", "score_wav2vec"]:
                if cand in globals() and callable(globals()[cand]):
                    try:
                        out = globals()[cand](y, sr)
                        if isinstance(out, dict) and "score" in out:
                            model_b_score = float(out["score"])
                        elif isinstance(out, (list, tuple, np.ndarray)):
                            model_b_score = float(out[0])
                        else:
                            model_b_score = float(out)
                        break
                    except Exception:
                        continue
        except Exception:
            model_b_score = None

        # Try joblib fusion model if present (local file)
        try:
            FUSION_PATH = os.path.join(os.path.dirname(__file__), "model", "logistic_regression_model.joblib")
            if os.path.exists(FUSION_PATH):
                try:
                    import joblib
                    pipe = joblib.load(FUSION_PATH)
                    feat = [model_a_score if model_a_score is not None else 0.0,
                            model_b_score if model_b_score is not None else 0.0]
                    fused_prob = float(pipe.predict_proba([feat])[0,1])
                except Exception:
                    fused_prob = None
        except Exception:
            fused_prob = None

        # Fallback fusion logic
        if fused_prob is None:
            try:
                if model_a_score is not None and model_b_score is not None:
                    w0 = -0.0
                    w1 = 0.5
                    w2 = 0.5
                    linear = w0 + w1 * float(model_a_score) + w2 * float(model_b_score)
                    fused_prob = float(_sigmoid(linear))
                elif model_a_score is not None:
                    fused_prob = float(model_a_score)
                elif model_b_score is not None:
                    fused_prob = float(model_b_score)
                else:
                    if segments:
                        fused_prob = float(min(1.0, max([s.get("score", 0.0) for s in segments])))
                    else:
                        fused_prob = 0.0
            except Exception:
                fused_prob = 0.0

        try:
            fused_prob = float(fused_prob)
        except Exception:
            fused_prob = 0.0
        fused_prob = max(0.0, min(1.0, fused_prob))

        # explainability
        expl_short = explainability_short(band_energy, pitch_jump=None, zcr=zcr_val, score_fused=fused_prob)

        t1 = time.time()
        processing_time = float(t1 - t0)

        # build analysis dict (guarantee fused keys present)
        analysis = {
            "duration": duration,
            "sr": int(sr) if sr else None,
            "processing_time": round(processing_time, 3),

            "fused_prob_fake": round(float(fused_prob), 6),
            "score_fused": round(float(fused_prob), 6),

            "score_a": (float(model_a_score) if model_a_score is not None else None),
            "score_b": (float(model_b_score) if model_b_score is not None else None),

            "explainability_short": (expl_short or ("" if fused_prob < 0.2 else "Suspicious artifacts detected")),
            "spectrogram_base64": spectrogram_b64,

            "band_energy": band_energy,
            "rms": float(rms_val),
            "zcr": float(zcr_val),

            "segments": segments,
            "top_suspicious_segment": top_segment,
        }

        raw = {
            "model_a_score": model_a_score,
            "model_b_score": model_b_score,
            "fused_prob_raw": fused_prob,
            "segments": segments,
            "band_energy": band_energy,
            "rms": rms_val,
            "zcr": zcr_val,
        }

        debug = {"called": "analysis_helpers.predict", "sr": int(sr if sr else 0), "duration": duration, "processing_time": round(processing_time, 3)}

        return {
            "analysis": analysis,
            "raw": raw,
            "debug": debug,
            "sr": int(sr if sr else 0),
            "duration": duration
        }
    except Exception as e:
        return {"error": "predict_wrapper_failed", "detail": str(e), "traceback": traceback.format_exc()}
