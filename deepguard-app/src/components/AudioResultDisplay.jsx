// src/components/AudioResultDisplay.jsx
import React, { useRef, useState, useEffect } from "react";
import { AlertTriangle, Mic, Search, Siren, Lightbulb } from "lucide-react";
import { isProbability } from "../utils/api";

function LabeledProgressBar({ label, percent = 0, accent = "bg-blue-500" }) {
  const pct = Math.max(0, Math.min(100, Math.round(percent)));
  return (
    <div className="w-full">
      <div className="flex justify-between items-center mb-1 text-sm">
        <span className="text-gray-300">{label}</span>
        <span className="font-medium text-white">{pct}%</span>
      </div>
      <div className="w-full bg-gray-900 rounded-full h-2 overflow-hidden">
        <div className={`${accent} h-2 rounded-full transition-all duration-700`} style={{ width: `${pct}%` }}></div>
      </div>
    </div>
  );
}

export default function AudioResultDisplay({ result }) {
  const audioRef = useRef();
  const [copied, setCopied] = useState(false);
  const [audioReady, setAudioReady] = useState(false);
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    // Reset ready flag when result/file changes
    setAudioReady(false);
    // if audioRef has a src already, attempt to load
    if (audioRef.current) {
      try {
        audioRef.current.load();
      } catch (e) {
        // ignore
      }
    }
  }, [result?.file_url, result?.saved_file, result?.file_name]);

  if (!result) return null;

  // A prediction is shown only when the backend made one. Never default to "Real".
  const model = result.model || {};
  const hasVerdict =
    model.status === "ok" && ["fake", "real"].includes(model.verdict) && isProbability(model.prob_fake);
  const isFake = hasVerdict && model.verdict === "fake";
  const fakePct = hasVerdict ? Math.round(model.prob_fake * 100) : null;
  const noVerdictTitle =
    {
      not_run: "No verdict: not classified",
      failed: "No verdict: inference failed",
    }[model.status] || "No verdict: model unavailable";

  const fileUrl = result.file_url || "";

  const playFrom = (t) => {
    if (!audioRef.current || isNaN(t)) return;

    const el = audioRef.current;
    const tryPlay = () => {
      try {
        // ensure seekable region
        el.currentTime = Math.max(0, Number(t));
        el.play().catch(() => {
          // autoplay might be blocked; user can press play on page's audio controls in that case.
        });
      } catch (e) {
        // fallback: set on canplay and then set time+play
        const once = () => {
          try {
            el.currentTime = Math.max(0, Number(t));
            el.play().catch(() => {});
          } catch (err) {}
          el.removeEventListener("canplay", once);
        };
        el.addEventListener("canplay", once);
      }
    };

    if (audioReady) {
      tryPlay();
    } else {
      // wait for canplay event once, then play
      const onCan = () => {
        setAudioReady(true);
        tryPlay();
        el.removeEventListener("canplay", onCan);
      };
      el.addEventListener("canplay", onCan);
      // ensure browser begins loading to eventually fire canplay
      try {
        el.load();
      } catch (e) {}
    }
  };

  const processingTime = result.processing_time ? `${result.processing_time}s` : "N/A";

  // Copy/Download JSON
  const copyJSON = async () => {
    try {
      await navigator.clipboard.writeText(JSON.stringify(result, null, 2));
      setCopied(true);
      setTimeout(() => setCopied(false), 1400);
    } catch {
      // fallback: select a hidden textarea?
      setCopied(false);
    }
  };

  const downloadJSON = () => {
    try {
      setDownloading(true);
      const filenameBase = (result.file_name || "audio_analysis").replace(/\s+/g, "_").replace(/[^A-Za-z0-9_.-]/g, "");
      const fname = `${filenameBase}_${new Date().toISOString().replace(/[:.]/g, "-")}.json`;
      const blob = new Blob([JSON.stringify(result, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = fname;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } finally {
      // small delay to show click effect
      setTimeout(() => setDownloading(false), 300);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-gray-900/40 p-6 rounded-lg border border-gray-700">
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between">
          <div className="flex items-center gap-4">
            <div
              className={`flex-shrink-0 w-12 h-12 rounded-full flex items-center justify-center ${
                !hasVerdict ? "bg-gray-700/40 text-gray-300" : isFake ? "bg-red-500/20 text-red-400" : "bg-green-500/20 text-green-400"
              }`}
            >
              {isFake ? <AlertTriangle className="w-6 h-6" /> : <Mic className="w-6 h-6" />}
            </div>

            <div>
              <h2 className={`text-2xl font-semibold ${!hasVerdict ? "text-gray-200" : isFake ? "text-red-400" : "text-green-400"}`}>
                {!hasVerdict ? noVerdictTitle : isFake ? "Model prediction: Fake" : "Model prediction: Real"}
              </h2>
              <div className="text-sm text-gray-400 mt-1">{model.message || "This recording was not classified."}</div>
              {hasVerdict && !isFake && (
                <div className="text-sm text-yellow-300 mt-1">A "real" prediction does not mean the recording is authentic.</div>
              )}
            </div>
          </div>
        </div>

        <div className="mt-6 pt-4 border-t border-gray-700 grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
          <div>
            <div className="text-gray-400">Model</div>
            <div className="text-white font-medium truncate">{hasVerdict ? "Wav2Vec2" : "Not run"}</div>
          </div>
          <div>
            <div className="text-gray-400">Processing Time</div>
            <div className="text-white font-medium">{processingTime}</div>
          </div>
          <div>
            <div className="text-gray-400">File Size</div>
            <div className="text-white font-medium">
              {result.file_size ? (result.file_size / (1024 * 1024)).toFixed(2) + " MB" : "N/A"}
            </div>
          </div>
          <div>
            <div className="text-gray-400">Format</div>
            <div className="text-white font-medium truncate">{result.file_name ? result.file_name.split(".").pop() : "N/A"}</div>
          </div>
        </div>
      </div>

      {/* Model score */}
      {hasVerdict && (
        <div className="bg-gray-900/40 p-6 rounded-lg border border-gray-700">
          <h3 className="text-lg font-semibold text-white mb-5">Model Score</h3>
          <LabeledProgressBar label="Fake probability (uncalibrated)" percent={fakePct} accent="bg-indigo-500" />
        </div>
      )}

      {/* Signal measurement, independent of the model */}
      {result.top_suspicious_segment && (
        <div className="bg-gray-900/40 p-6 rounded-lg border border-gray-700">
          <h3 className="text-lg font-semibold text-white mb-1">Largest Spectral Change</h3>
          <p className="text-xs text-gray-500 mb-3">A signal measurement. It is not part of the model prediction.</p>
          <div className="flex items-center justify-between">
            <div className="text-lg text-white">
              {result.top_suspicious_segment.start}s — {result.top_suspicious_segment.end}s
            </div>
            <button
              onClick={() => playFrom(result.top_suspicious_segment.start)}
              disabled={!fileUrl}
              aria-label={`Play audio from ${result.top_suspicious_segment.start} seconds`}
              className="px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-lg disabled:bg-gray-600"
            >
              Play from {result.top_suspicious_segment.start}s
            </button>
          </div>
          {/* hidden audio element used for seeking and playback */}
          <audio
            ref={audioRef}
            src={fileUrl || ""}
            className="hidden"
            preload="auto"
            onCanPlay={() => setAudioReady(true)}
            onLoadedMetadata={() => setAudioReady(true)}
          />
        </div>
      )}

      {/* Spectrogram */}
      {result.spectrogram_base64 && (
        <div className="bg-gray-900/40 p-6 rounded-lg border border-gray-700">
          <h3 className="text-lg font-semibold text-white mb-3">Spectrogram</h3>

          <div className="relative rounded-2xl overflow-hidden border border-gray-800 shadow-md shadow-indigo-800/40">
            <img
              alt="Spectrogram"
              src={`data:image/png;base64,${result.spectrogram_base64}`}
              className="w-full h-auto block transition-all duration-300 transform-gpu hover:scale-[1.01]"
            />
          </div>

          <div className="text-center text-gray-400 text-xs mt-1">X-axis → Time | Y-axis → Frequency | Color → Energy</div>
          <div className="text-center italic text-gray-500 text-xs mt-1">For visual inspection only.</div>
        </div>
      )}

      
      {/* Recommendations */}
      <div className="bg-gray-900/40 p-6 rounded-lg border border-red-900/40">
        <h3 className="text-lg font-semibold text-red-300 mb-3">Recommendations</h3>
        <ul className="space-y-2 text-gray-300 text-sm">
          <li className="flex items-start gap-2">
            <AlertTriangle className="w-5 h-5 text-yellow-400 mt-0.5" />
            ⚠️ Be cautious before believing or sharing voice messages online.
          </li>
          <li className="flex items-start gap-2">
            <Mic className="w-5 h-5 text-blue-400 mt-0.5" />
            🗣️ Deepfake audio can mimic real speakers — verify before reacting.
          </li>
          <li className="flex items-start gap-2">
            <Search className="w-5 h-5 text-purple-400 mt-0.5" />
            🔍 Use multiple fact-check sources when authenticity seems doubtful.
          </li>
          <li className="flex items-start gap-2">
            <Siren className="w-5 h-5 text-red-500 mt-0.5" />
            🚨 Report deepfake misuse to digital safety authorities or platforms.
          </li>
          <li className="flex items-start gap-2">
            <Lightbulb className="w-5 h-5 text-yellow-300 mt-0.5" />
            💡 Stay informed about generative AI and media literacy.
          </li>
        </ul>
      </div>
    </div>
  );
}