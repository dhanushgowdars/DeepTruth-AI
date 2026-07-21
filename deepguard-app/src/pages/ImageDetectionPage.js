// src/pages/ImageDetectionPage.js
import React, { useState, useRef, useEffect } from "react";
import DetectionPageLayout from "../components/DetectionPageLayout";
import { FiUploadCloud } from "react-icons/fi";
import ImageForensicDisplay from "../components/ImageForensicDisplay";

const imageData = {
  mediaType: "Image",
  title: "Image Deepfake Detection",
  description:
    "Detect AI-generated and manipulated images using a pretrained Xception CNN combined with forensic analysis and a calibrated fusion model. The system provides a confidence score, metadata checks, and a visual heatmap to explain suspicious regions.",
  features: [
    {
      title: "Xception Model",
      description:
        "Robust CNN (Xception) pretrained on large deepfake datasets to capture texture and blending artifacts.",
    },
    {
      title: "Forensic & Metadata Analysis",
      description:
        "Blur, blockiness, and edge-inconsistency checks plus EXIF metadata inspection to support the model verdict.",
    },
    {
      title: "Fusion Calibration",
      description:
        "Logistic-regression fusion combines neural output and forensic signals for stable, calibrated probability scores.",
    },
  ],
  uploadTitle: "Upload Image for Analysis",
  uploadFormats: "Supported formats: JPG, PNG, WEBP, GIF. Max file size: 20MB.",
  howItWorksTitle: "How Image Detection Works",
  howItWorksPoints: [
    {
      title: "Convolutional Neural Networks:",
      description:
        "Xception (pretrained) extracts subtle visual features indicative of AI-generation.",
    },
    {
      title: "Facial Landmark & Saliency:",
      description:
        "Heatmaps highlight regions (eyes, hairline, mouth) where manipulation is likely.",
    },
    {
      title: "Metadata Forensics:",
      description:
        "EXIF/metadata checks flag missing or tampered camera data, common with generated images.",
    },
    {
      title: "Fusion & Calibration:",
      description:
        "Neural + forensic scores are fused to give a calibrated fake probability and reduce false positives.",
    },
  ],
};

const API_URL = process.env.REACT_APP_API_URL_IMAGE || "http://127.0.0.1:8010";
const percent = (v) => Math.max(0, Math.min(100, +(Number(v || 0) * 100).toFixed(1)));

const ImageDetectionPage = () => {
  const [selectedFile, setSelectedFile] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [recentAnalyses, setRecentAnalyses] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [showRaw, setShowRaw] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef(null);

  // --- Load Recent Analyses from backend ---
  const loadRecentAnalyses = async () => {
    try {
      const res = await fetch(`${API_URL}/api/image/history`);
      if (res.ok) {
        const json = await res.json();
        setRecentAnalyses(json.recent || []);
      } else {
        setRecentAnalyses([]);
      }
    } catch (e) {
      console.warn("Recent analyses fetch failed:", e);
      setRecentAnalyses([]);
    }
  };

  useEffect(() => {
    loadRecentAnalyses();
  }, []);

  // --- File Handling ---
  const handleFile = (file) => {
    if (!file) return;
    setSelectedFile(file);
    setAnalysisResult(null);
    setError(null);
    setShowRaw(false);
  };

  const onFileChange = (e) => e.target.files && handleFile(e.target.files[0]);
  const onDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };
  const onDragLeave = () => setIsDragging(false);
  const onDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
  };
  const onZoneClick = () => fileInputRef.current?.click();

  const clearSelection = () => {
    setSelectedFile(null);
    setAnalysisResult(null);
    setError(null);
    setShowRaw(false);
  };

  // --- Clear History ---
  const clearAllHistory = async () => {
    try {
      const res = await fetch(`${API_URL}/api/image/history`, { method: "DELETE" });
      if (res.ok) {
        setRecentAnalyses([]);
      } else {
        console.warn("Server did not clear history; clearing locally.");
        setRecentAnalyses([]);
      }
    } catch (e) {
      console.warn("Clear all failed:", e);
      setRecentAnalyses([]);
    }
  };

  // --- Analyze Image ---
  const handleAnalyze = async () => {
    if (!selectedFile) {
      setError("Please select a file first.");
      return;
    }
    setIsLoading(true);
    setError(null);
    setAnalysisResult(null);

    const fd = new FormData();
    fd.append("file", selectedFile);

    try {
      const res = await fetch(`${API_URL}/api/image/analyze`, { method: "POST", body: fd });
      const contentType = res.headers.get("content-type") || "";
      if (!res.ok) throw new Error(`Server returned ${res.status}`);
      if (!contentType.includes("application/json"))
        throw new Error(`Unexpected response type: ${contentType}`);

      const json = await res.json();
      const safeNum = (v) =>
        typeof v === "number" ? v : typeof v === "string" ? parseFloat(v) || 0 : 0;
      const prob_real = safeNum(json.neural_network_prob_real ?? json.neural_real ?? json.neural);
      const prob_fake = json.neural_network_prob_fake ?? (prob_real ? 1.0 - prob_real : 0);
      const fused_prob_fake = json.fused_prob_fake ?? json.overall_confidence_fake ?? prob_fake;

      const normalized = {
        fused_prob_fake,
        label:
          json.manipulation_type ?? (fused_prob_fake >= 0.5 ? "Fake" : "Real"),
        artifact_detection: {
          blur_score: json.artifact_detection?.blur_score ?? json.blur_score,
          blockiness_score:
            json.artifact_detection?.blockiness_score ?? json.blockiness,
          edge_inconsistency:
            json.artifact_detection?.edge_inconsistency ?? json.edge_inconsistency,
        },
        metadata_flags: json.metadata_flags ?? json.meta_flags ?? [],
        overlay_base64: json.overlay_base64 ?? json.overlay ?? null,
        overlay_mime: json.overlay_mime ?? null,
        original_base64: json.original_base64 ?? null,
        raw: json,
      };

      setAnalysisResult(normalized);
      await loadRecentAnalyses(); // refresh history
    } catch (err) {
      console.error("Analyze error:", err);
      setError(err.message || "Server error");
    } finally {
      setIsLoading(false);
    }
  };

  // --- Render ---
  return (
    <DetectionPageLayout
      mediaType={imageData.mediaType}
      title={imageData.title}
      description={imageData.description}
      features={imageData.features}
      howItWorksTitle={imageData.howItWorksTitle}
      howItWorksPoints={imageData.howItWorksPoints}
    >
      <h2 className="text-2xl font-bold text-white mb-2">
        {imageData.uploadTitle}
      </h2>
      <p className="text-gray-400 mb-6">{imageData.uploadFormats}</p>

      {/* Upload Section */}
      <input
        ref={fileInputRef}
        type="file"
        accept="image/png, image/jpeg, image/webp, image/gif"
        onChange={onFileChange}
        className="hidden"
      />

      <div
        onClick={onZoneClick}
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onDrop={onDrop}
        className={`flex flex-col items-center justify-center p-12 border-2 border-dashed rounded-xl transition-all cursor-pointer mb-6 ${
          isDragging
            ? "border-blue-500 bg-blue-500/10 scale-[0.99]"
            : "border-slate-700 hover:border-blue-500/50 hover:bg-slate-800/50"
        } ${selectedFile ? "bg-slate-800/50 border-blue-500/50" : ""}`}
      >
        <FiUploadCloud
          className={`h-12 w-12 mb-4 ${
            selectedFile ? "text-blue-400" : "text-slate-500"
          }`}
        />
        <div className="text-center">
          {selectedFile ? (
            <>
              <p className="text-lg font-medium text-slate-200">
                {selectedFile.name}
              </p>
              <p className="text-sm text-slate-400 mt-1">
                Click or drag to change file
              </p>
            </>
          ) : (
            <>
              <p className="text-lg font-medium text-slate-200">
                Click to upload or drag and drop
              </p>
              <p className="text-sm text-slate-500 mt-1">
                PNG, JPG, WEBP, GIF (Max 20MB)
              </p>
            </>
          )}
        </div>
      </div>

      {/* Action Buttons */}
      <div className="flex justify-center gap-4 mb-6">
        <button
          onClick={handleAnalyze}
          disabled={!selectedFile || isLoading}
          className="px-8 py-3 bg-blue-600 hover:bg-blue-500 text-white rounded-lg font-semibold shadow-lg disabled:opacity-50"
        >
          {isLoading ? "Analyzing..." : "Analyze Image"}
        </button>
        <button
          onClick={clearSelection}
          className="px-4 py-3 border border-gray-600 rounded-lg text-gray-300 hover:bg-gray-700/40"
        >
          Clear
        </button>
      </div>

      {/* Error */}
      {error && (
        <div className="p-4 bg-red-900/20 border border-red-500/50 rounded text-red-200 text-center mb-6">
          ⚠️ {error}
        </div>
      )}

      {/* Analysis Result */}
      {analysisResult && (
        <div className="mt-8 space-y-4">
          <ImageForensicDisplay rawResult={analysisResult} />

          <div className="mt-4">
            <button
              onClick={() => setShowRaw((s) => !s)}
              className="px-3 py-1 bg-gray-800 border border-gray-700 rounded text-sm text-gray-300"
            >
              {showRaw ? "Hide raw result" : "Show raw result"}
            </button>
            {showRaw && (
              <div className="mt-3 bg-gray-900/40 p-4 rounded-lg border border-gray-700 text-sm text-gray-300 overflow-auto max-h-72">
                <pre className="whitespace-pre-wrap">
                  {JSON.stringify(
                    analysisResult.raw || analysisResult,
                    null,
                    2
                  )}
                </pre>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Recent Analyses */}
      <div className="mt-10 bg-gray-900/40 p-4 rounded border border-gray-700">
        <div className="flex justify-between items-center mb-3">
          <h3 className="text-gray-300 font-semibold text-sm">
            Recent Analyses
          </h3>
          <button
            onClick={clearAllHistory}
            className="px-3 py-1 bg-gray-800 border border-gray-600 text-gray-300 text-sm rounded"
          >
            Clear All
          </button>
        </div>
        {recentAnalyses.length === 0 ? (
          <p className="text-sm text-gray-400">No recent analyses yet.</p>
        ) : (
          <div className="space-y-3 max-h-[400px] overflow-y-auto">
            {recentAnalyses.map((r, i) => (
              <div
                key={i}
                className="flex justify-between items-center bg-gray-800/30 p-3 rounded border border-gray-700"
              >
                <div>
                  <p className="text-sm text-gray-200 font-medium">
                    {r.manipulation_type || "Photo Manipulation"}
                  </p>
                  <p className="text-xs text-gray-400">
                    {new Date(r.timestamp).toLocaleString()}
                  </p>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() =>
                      r.overlay &&
                      window.open(`${API_URL}/overlays/${r.overlay}`, "_blank")
                    }
                    className="px-3 py-1 bg-blue-600 text-white text-xs rounded"
                  >
                    Open
                  </button>
                  <button
                    onClick={() =>
                      r.file &&
                      window.open(`${API_URL}/uploads/${r.file}`, "_blank")
                    }
                    className="px-3 py-1 border border-gray-600 text-gray-300 text-xs rounded"
                  >
                    Download
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </DetectionPageLayout>
  );
};

export default ImageDetectionPage;
