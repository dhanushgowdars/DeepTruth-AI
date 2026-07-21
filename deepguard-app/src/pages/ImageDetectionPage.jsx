// src/pages/ImageDetectionPage.jsx
import React, { useRef, useState } from "react";
import ImageForensicDisplay from "../components/ImageForensicDisplay";
import { FiUploadCloud } from "react-icons/fi";

const API_URL = process.env.REACT_APP_API_URL_IMAGE || "http://127.0.0.1:8001";

export default function ImageDetectionPage() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [result, setResult] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const fileRef = useRef();

  const onFileChange = (e) => {
    const f = e.target.files?.[0];
    if (f) handleSelect(f);
  };

  const handleSelect = (file) => {
    setSelectedFile(file);
    setResult(null);
    setError(null);
  };

  const onDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const f = e.dataTransfer?.files?.[0];
    if (f) handleSelect(f);
  };

  const clearAll = () => {
    setSelectedFile(null);
    setResult(null);
    setError(null);
  };

  const normalizeResponse = (json) => {
    // robust normalization for different backend naming
    const prob_real = Number(json.neural_network_prob_real ?? json.neural_real ?? json.neural ?? 0);
    const prob_fake = Number(json.neural_network_prob_fake ?? (1 - prob_real));
    const fused = Number(json.fused_prob_fake ?? json.overall_confidence_fake ?? prob_fake);

    return {
      fused_prob_fake: fused,
      neural_network_prob_real: prob_real,
      neural_network_prob_fake: prob_fake,
      manipulation_type: json.manipulation_type ?? (fused >= 0.5 ? "Photo Manipulation" : "Likely Real"),
      artifact_detection: json.artifact_detection ?? {
        blur_score: json.blur_score,
        blockiness_score: json.blockiness,
        edge_inconsistency: json.edge_inconsistency
      },
      metadata_flags: json.metadata_flags ?? json.meta_flags ?? [],
      overlay_base64: json.overlay_base64 ?? json.overlay ?? null,
      overlay_mime: json.overlay_mime ?? json.overlayMime ?? "image/png",
      original_base64: json.original_base64 ?? null,
      raw: json
    };
  };

  const handleAnalyze = async () => {
    if (!selectedFile) {
      setError("Select an image first");
      return;
    }
    setIsLoading(true);
    setError(null);
    setResult(null);

    const fd = new FormData();
    fd.append("file", selectedFile);

    try {
      const res = await fetch(`${API_URL}/api/image/analyze`, {
        method: "POST",
        body: fd
      });
      if (!res.ok) {
        const txt = await res.text().catch(() => null);
        throw new Error(txt || `Server error: ${res.status}`);
      }
      const json = await res.json();
      const normalized = normalizeResponse(json);
      setResult(normalized);
    } catch (err) {
      console.error(err);
      setError(err.message || "Unknown error");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <main className="container mx-auto max-w-5xl px-4 py-12">
      <h1 className="text-4xl font-bold text-white mb-4">Image Deepfake Detection</h1>
      <p className="text-gray-400 mb-8">Upload an image and get a fused confidence score, forensic metrics, and a visual heatmap.</p>

      <div className="bg-[#071025] p-8 rounded-2xl border border-gray-800 mb-8">
        <h2 className="text-xl text-white font-semibold mb-2">Upload Image for Analysis</h2>
        <p className="text-sm text-gray-400 mb-6">Supported: JPG, PNG, WEBP, GIF. Max 20MB</p>

        <input ref={fileRef} type="file" accept="image/*" className="hidden" onChange={onFileChange} />

        <div
          onClick={() => fileRef.current?.click()}
          onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={onDrop}
          className={`flex items-center justify-center p-12 border-2 border-dashed rounded-lg mb-6 transition ${isDragging ? "border-blue-500 bg-blue-500/5" : "border-gray-700 bg-[#091124]"}`}
          style={{ cursor: "pointer" }}
        >
          <div className="text-center">
            <FiUploadCloud className="text-blue-400 text-4xl mb-3 mx-auto" />
            {selectedFile ? (
              <>
                <div className="text-lg text-white font-medium">{selectedFile.name}</div>
                <div className="text-xs text-gray-400 mt-1">Click or drag to change file</div>
              </>
            ) : (
              <>
                <div className="text-lg text-white font-medium">Click to upload or drag and drop</div>
                <div className="text-sm text-gray-400 mt-1">PNG, JPG, WEBP, GIF (Max 20MB)</div>
              </>
            )}
          </div>
        </div>

        <div className="flex gap-4">
          <button
            onClick={handleAnalyze}
            disabled={!selectedFile || isLoading}
            className="px-6 py-3 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white rounded-lg shadow"
          >
            {isLoading ? "Analyzing..." : "Analyze Image"}
          </button>
          <button onClick={clearAll} className="px-4 py-3 rounded-lg border border-gray-700 text-gray-300">Clear</button>
        </div>

        {error && (
          <div className="mt-6 p-3 bg-red-900/20 border border-red-600 text-red-200 rounded">
            ⚠️ {error}
          </div>
        )}

        {/* result */}
        {result && (
          <div className="mt-8">
            <ImageForensicDisplay rawResult={result} />
          </div>
        )}
      </div>

      {/* How it works (small) */}
      <div className="bg-[#071025] p-6 rounded-lg border border-gray-800 text-gray-300">
        <h3 className="text-lg font-semibold text-white mb-2">How Image Detection Works</h3>
        <ul className="list-disc list-inside space-y-2">
          <li><strong>Neural model:</strong> Xception-based model predicts real vs fake.</li>
          <li><strong>Forensic checks:</strong> blur, blockiness, edge inconsistency and EXIF checks.</li>
          <li><strong>Fusion:</strong> neural + forensic features produce a calibrated fused fake probability.</li>
        </ul>
      </div>
    </main>
  );
}
