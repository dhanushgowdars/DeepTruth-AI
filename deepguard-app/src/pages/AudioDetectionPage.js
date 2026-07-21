// src/pages/AudioDetectionPage.js
import React, { useState, useRef } from "react";
import DetectionPageLayout from "../components/DetectionPageLayout";
import AudioResultDisplay from "../components/AudioResultDisplay";
import AudioForensicsDisplay from "../components/AudioForensicsDisplay";

// page metadata (kept from your original)
const audioPageData = {
  mediaType: "Audio",
  title: "Audio Deepfake Detection",
  description:
    "Detect AI-generated or manipulated speech using a dual-model fusion pipeline. We combine spectrogram-based CNN analysis and waveform-level Wav2Vec2 embeddings, then fuse outputs with a calibrated logistic model to deliver a single, high-confidence fake probability.",
  features: [
    { title: "Voice Cloning Detection", description: "Detects synthesized voice clones by comparing temporal voice embeddings and prosody patterns to natural speech statistics." },
    { title: "Editing & Splice Detection", description: "Finds cut/insert edits and phase/transition discontinuities that indicate manual splice or copy-paste manipulation." },
    { title: "Spectral Artifact Analysis", description: "Inspects Mel-spectrograms to reveal high-frequency artifacts, odd harmonic structure and synthesis fingerprints." }
  ],
  uploadTitle: "Upload audio for analysis",
  uploadFormats: "MP3, WAV, M4A, OGG — up to 50 MB.",
  howItWorksTitle: "How our audio detection works",
  howItWorksPoints: [
    { title: "Model A — CNN on Spectrograms", description: "Learns frequency-domain anomalies (harmonic breaks, unnatural spectral envelopes) using Mel-spectrogram inputs." },
    { title: "Model B — Wav2Vec2 Temporal Model", description: "Extracts waveform-level embeddings to detect temporal inconsistencies and voice-cloning signatures." },
    { title: "Ensemble Fusion", description: "Logistic fusion combines both model scores and is calibrated on held-out dev data to produce the final confidence." },
    { title: "User-facing result", description: "We show a single fused confidence bar (Real / Unclear / Fake) plus a short reason string and ‘More details’." }
  ]
};

// Use env var if supplied; fallback to 8001 (your audio backend)
const API_URL = process.env.REACT_APP_API_URL_AUDIO || "http://127.0.0.1:8001";

const AudioDetectionPage = () => {
  const [selectedFile, setSelectedFile] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const [showForensicDetails, setShowForensicDetails] = useState(false);
  const [showRawJson, setShowRawJson] = useState(false);
  const fileInputRef = useRef(null);

  const handleFile = (file) => {
    if (!file) return;
    setSelectedFile(file);
    setAnalysisResult(null);
    setError(null);
    setShowForensicDetails(false);
    setShowRawJson(false);
  };

  const onFileChange = (e) => {
    if (e.target.files && e.target.files[0]) handleFile(e.target.files[0]);
  };

  const onDragOver = (e) => { e.preventDefault(); setIsDragging(true); };
  const onDragLeave = (e) => { e.preventDefault(); setIsDragging(false); };
  const onDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
  };
  const onZoneClick = () => fileInputRef.current?.click();

  const handleAnalyze = async () => {
    if (!selectedFile) {
      setError("Please select a file first.");
      return;
    }
    setIsLoading(true);
    setError(null);

    const fd = new FormData();
    fd.append("file", selectedFile);

    try {
      const res = await fetch(`${API_URL}/api/analyze_audio_detailed`, {
        method: "POST",
        body: fd
      });

      if (!res.ok) {
        const txt = await res.text().catch(() => null);
        throw new Error(txt || `Server returned ${res.status}`);
      }

      const json = await res.json();

      // Backend returns a wrapper: { file_name, saved_file, file_url, analysis: {...} }
      const analysis = json.analysis || {};

      // Normalize to a flat object the rest of app expects
      const normalized = {
        file_name: json.file_name || selectedFile.name,
        file_url: json.file_url || analysis.file_url || null,
        score_fused: analysis.score_fused ?? analysis.fused_prob_fake ?? null,
        score_a: analysis.score_a ?? analysis.model_a_score ?? null,
        score_b: analysis.score_b ?? analysis.model_b_score ?? null,
        explainability_short: analysis.explainability ?? analysis.explainability_short ?? null,
        top_suspicious_segment: analysis.top_suspicious_segment ?? (analysis.segments && analysis.segments[0]) ?? null,
        spectrogram_base64: analysis.spectrogram_base64 ?? null,
        band_energy: analysis.band_energy ?? null,
        rms: analysis.rms ?? null,
        zcr: analysis.zcr ?? null,
        processing_time: analysis.processing_time ?? null,
        file_size: json.file_size ?? selectedFile.size,
        raw: json
      };

      setAnalysisResult(normalized);
    } catch (err) {
      console.error("Analyze error:", err);
      setError(err?.message ? err.message.slice(0, 2000) : "Server error or network issue");
    } finally {
      setIsLoading(false);
    }
  };

  const clearSelection = () => {
    setSelectedFile(null);
    setAnalysisResult(null);
    setError(null);
    setShowForensicDetails(false);
    setShowRawJson(false);
  };

  return (
    <DetectionPageLayout
      mediaType={audioPageData.mediaType}
      title={audioPageData.title}
      description={audioPageData.description}
      features={audioPageData.features}
      howItWorksTitle={audioPageData.howItWorksTitle}
      howItWorksPoints={audioPageData.howItWorksPoints}
    >
      <h2 className="text-2xl font-bold text-white">{audioPageData.uploadTitle}</h2>
      <p className="mt-2 text-gray-400 mb-6">{audioPageData.uploadFormats}</p>

      <input ref={fileInputRef} type="file" accept=".mp3,.wav,.m4a,.ogg" onChange={onFileChange} className="hidden" />

      <div
        onClick={onZoneClick}
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onDrop={onDrop}
        className={`flex flex-col items-center justify-center p-12 border-2 border-dashed rounded-xl transition-all cursor-pointer mb-6
          ${isDragging ? "border-blue-500 bg-blue-500/10 scale-[0.99]" : "border-slate-700 hover:border-blue-500/50 hover:bg-slate-800/50"}
          ${selectedFile ? "bg-slate-800/50 border-blue-500/50" : ""}`}
      >
        <svg xmlns="http://www.w3.org/2000/svg" className={`h-12 w-12 mb-4 ${selectedFile ? "text-blue-400" : "text-slate-500"}`} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
          {selectedFile ? (
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          ) : (
            <path strokeLinecap="round" strokeLinejoin="round" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
          )}
        </svg>

        <div className="text-center">
          {selectedFile ? (
            <>
              <p className="text-lg font-medium text-slate-200">{selectedFile.name}</p>
              <p className="text-sm text-slate-400 mt-1">Click or drag to change file</p>
            </>
          ) : (
            <>
              <p className="text-lg font-medium text-slate-200">Click to upload or drag and drop</p>
              <p className="text-sm text-slate-500 mt-1">MP3, WAV, M4A, OGG (Max 50 MB)</p>
            </>
          )}
        </div>
      </div>

      <div className="flex justify-center gap-4">
        <button onClick={handleAnalyze} disabled={!selectedFile || isLoading} className="w-full sm:w-auto px-8 py-3 bg-blue-600 hover:bg-blue-500 text-white font-semibold rounded-lg transition-all disabled:opacity-50 shadow-lg">
          {isLoading ? "Analyzing..." : "Analyze Audio"}
        </button>
        <button onClick={clearSelection} className="px-4 py-3 rounded-lg border border-gray-600 text-gray-300 hover:bg-gray-700/40">Clear</button>
      </div>

      {error && (
        <div className="mt-6 p-4 text-red-200 bg-red-900/20 border border-red-500/50 rounded-lg text-center break-words">
          ⚠️ {error}
        </div>
      )}

      {analysisResult && (
        <div className="mt-8 space-y-6">
          <AudioResultDisplay result={analysisResult} />
          <div>
            <button id="toggleForensicDetailsButton" onClick={() => setShowForensicDetails((s) => !s)} className="text-sm text-blue-400 hover:underline">
              {showForensicDetails ? "Hide forensic details" : "Show forensic details..."}
            </button>
            {showForensicDetails && <div className="mt-4"><AudioForensicsDisplay details={analysisResult?.raw?.analysis || analysisResult?.raw} /></div>}
          </div>

         
        </div>
      )}
    </DetectionPageLayout>
  );
};

export default AudioDetectionPage;
