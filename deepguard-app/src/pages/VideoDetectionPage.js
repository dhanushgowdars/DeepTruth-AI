// src/pages/VideoDetectionPage.js
import React, { useState, useRef, useEffect } from "react";
import DetectionPageLayout from "../components/DetectionPageLayout";
import { FiUploadCloud } from "react-icons/fi";
import VideoResultDisplay from "../components/VideoResultDisplay.jsx";
import { apiErrorMessage, isProbability } from "../utils/api";

// --- Static page data ---
const videoData = {
  mediaType: "Video",
  title: "Video Deepfake Detection",
  description:
    "Score faces from frames sampled across a video with a temporal model. The audio track is not analysed.",
  features: [
    { title: "Face Cropping", description: "Faces are detected and cropped from 8 evenly spaced frames." },
    { title: "Frame Features", description: "Each face crop is embedded with EfficientNet-B0." },
    { title: "Temporal Model", description: "A temporal model scores the sequence of 8 frame embeddings." }
  ],
  uploadTitle: "Upload Video for Analysis",
  uploadFormats: "Support for MP4, MOV, AVI, and WEBM formats. Maximum file size: 100MB.",
  howItWorksTitle: "How Video Detection Works",
  howItWorksPoints: [
    { title: "Frame sampling:", description: "8 frames are taken at even intervals." },
    { title: "Face detection:", description: "MTCNN crops the face in each frame." },
    { title: "Sequence scoring:", description: "The temporal model returns one probability for the whole video." },
    { title: "Limits:", description: "No lip-sync or audio analysis, and short edits between sampled frames can be missed." }
  ]
};

// --- API config via env ---
const API_URL = process.env.REACT_APP_API_URL_VIDEO || "http://127.0.0.1:8000";
const PREDICT_ROUTE = process.env.REACT_APP_VIDEO_PREDICT_ROUTE || "/predict"; // change to '/api/video/analyze' if needed
const ENDPOINT = `${API_URL.replace(/\/$/, "")}${PREDICT_ROUTE}`;

const VideoDetectionPage = () => {
  const [selectedFile, setSelectedFile] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [progress, setProgress] = useState(null); // 0..100
  const [error, setError] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const [showRaw, setShowRaw] = useState(false);
  const fileInputRef = useRef(null);
  const xhrRef = useRef(null);

  useEffect(() => {
    return () => {
      if (xhrRef.current) {
        try { xhrRef.current.abort(); } catch (e) {}
      }
    };
  }, []);

  const handleFile = (file) => {
    if (!file) return;
    setSelectedFile(file);
    setAnalysisResult(null);
    setError(null);
    setShowRaw(false);
    setProgress(null);
  };

  const onFileChange = (e) => {
    if (e.target.files && e.target.files[0]) handleFile(e.target.files[0]);
  };
  const onDragOver = (e) => { e.preventDefault(); setIsDragging(true); };
  const onDragLeave = () => { setIsDragging(false); };
  const onDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFile(e.dataTransfer.files[0]);
    }
  };
  const onZoneClick = () => fileInputRef.current?.click();

  const clearSelection = () => {
    if (xhrRef.current) {
      try { xhrRef.current.abort(); } catch (e) {}
      xhrRef.current = null;
    }
    setSelectedFile(null);
    setAnalysisResult(null);
    setError(null);
    setShowRaw(false);
    setProgress(null);
    setIsLoading(false);
  };

  const validateFile = (file) => {
    const maxBytes = 100 * 1024 * 1024; // 100 MB
    const allowed = /\.(mp4|mov|avi|webm)$/i;
    if (!allowed.test(file.name)) {
      return "Unsupported file type. Allowed: MP4, MOV, AVI, WEBM.";
    }
    if (file.size > maxBytes) {
      return "File too large. Max 100 MB allowed.";
    }
    return null;
  };

  // send using XMLHttpRequest for upload progress
  const handleAnalyze = async () => {
    setError(null);
    setAnalysisResult(null);

    if (!selectedFile) {
      setError("Please select a file first.");
      return;
    }

    const vErr = validateFile(selectedFile);
    if (vErr) {
      setError(vErr);
      return;
    }

    setIsLoading(true);
    setProgress(0);

    try {
      const form = new FormData();
      form.append("file", selectedFile, selectedFile.name);

      await new Promise((resolve, reject) => {
        const xhr = new XMLHttpRequest();
        xhrRef.current = xhr;
        xhr.open("POST", ENDPOINT, true);
        xhr.responseType = "json";

        xhr.upload.onprogress = (evt) => {
          if (evt.lengthComputable) {
            const pct = Math.round((evt.loaded / evt.total) * 100);
            setProgress(pct);
          }
        };

        xhr.onload = () => {
          xhrRef.current = null;
          setProgress(100);
          try {
            // With responseType "json", reading responseText throws.
            if (xhr.status < 200 || xhr.status >= 300) {
              throw new Error(apiErrorMessage(xhr.status, xhr.response));
            }
            handleServerJson(xhr.response);
            resolve();
          } catch (e) {
            reject(e);
          }
        };

        xhr.onerror = () => {
          xhrRef.current = null;
          reject(new Error(`Could not reach the analysis service at ${API_URL}. Is it running?`));
        };

        xhr.onabort = () => {
          xhrRef.current = null;
          reject(new Error("Upload aborted"));
        };

        xhr.send(form);
      });

    } catch (err) {
      console.error("Analyze error:", err);
      setError(err?.message ? String(err.message).slice(0, 2000) : "Unknown server/network error");
    } finally {
      setIsLoading(false);
      setProgress(null);
    }
  };

  const handleServerJson = (json) => {
    // A missing score or verdict is a failure, never a "real" result.
    if (!isProbability(json?.prob_fake) || typeof json.is_fake !== "boolean") {
      throw new Error("The server returned no score. No verdict was produced.");
    }
    setAnalysisResult({
      fused_prob_fake: json.prob_fake,
      is_fake: json.is_fake, // decided by the backend's deployment threshold
      threshold: json.threshold,
      raw: json
    });
  };

  return (
    <DetectionPageLayout
      mediaType={videoData.mediaType}
      title={videoData.title}
      description={videoData.description}
      features={videoData.features}
      howItWorksTitle={videoData.howItWorksTitle}
      howItWorksPoints={videoData.howItWorksPoints}
    >
      {/* Upload header */}
      <h2 className="text-2xl font-bold text-white">{videoData.uploadTitle}</h2>
      <p className="mt-2 text-gray-400 mb-6">{videoData.uploadFormats}</p>

      <input
        ref={fileInputRef}
        type="file"
        accept="video/mp4, video/mov, video/avi, video/webm"
        onChange={onFileChange}
        className="hidden"
      />

      <div
        onClick={onZoneClick}
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onDrop={onDrop}
        className={`flex flex-col items-center justify-center p-12 border-2 border-dashed rounded-xl transition-all cursor-pointer mb-6
          ${isDragging ? "border-blue-500 bg-blue-500/10 scale-[0.99]" : "border-slate-700 hover:border-blue-500/50 hover:bg-slate-800/50"}
          ${selectedFile ? "bg-slate-800/50 border-blue-500/50" : ""}`}
      >
        <FiUploadCloud className={`h-12 w-12 mb-4 ${selectedFile ? "text-blue-400" : "text-slate-500"}`} />
        <div className="text-center">
          {selectedFile ? (
            <>
              <p className="text-lg font-medium text-slate-200">{selectedFile.name}</p>
              <p className="text-sm text-slate-400 mt-1">Click or drag to change file</p>
            </>
          ) : (
            <>
              <p className="text-lg font-medium text-slate-200">Click to upload or drag and drop</p>
              <p className="text-sm text-slate-500 mt-1">MP4, MOV, AVI, WEBM (Max 100MB)</p>
            </>
          )}
        </div>
      </div>

      {/* controls */}
      <div className="flex justify-center gap-4">
        <button
          onClick={handleAnalyze}
          disabled={!selectedFile || isLoading}
          className="w-full sm:w-auto px-8 py-3 bg-blue-600 hover:bg-blue-500 text-white font-semibold rounded-lg transition-all disabled:opacity-50 shadow-lg"
        >
          {isLoading ? "Analyzing..." : "Analyze Video"}
        </button>
        <button
          onClick={clearSelection}
          className="px-4 py-3 rounded-lg border border-gray-600 text-gray-300 hover:bg-gray-700/40"
        >
          Clear
        </button>
      </div>

      {/* progress & errors */}
      {progress !== null && (
        <div className="mt-4 text-sm text-gray-300 text-center">
          Upload progress: {progress}% {isLoading && "(processing on server...)"}
        </div>
      )}

      {error && (
        <div className="mt-6 p-4 text-red-200 bg-red-900/20 border border-red-500/50 rounded-lg text-center break-words">
          ⚠️ {error}
        </div>
      )}

      {/* results */}
      {analysisResult && (
        <div className="mt-8 space-y-4">
          <VideoResultDisplay result={analysisResult} />

          <div className="mt-4">
            <button
              id="toggleRawButton"
              onClick={() => setShowRaw((s) => !s)}
              className="px-3 py-1 bg-gray-800 border border-gray-700 rounded text-sm text-gray-300"
            >
              {showRaw ? "Hide raw result" : "Show raw result"}
            </button>
            {showRaw && (
              <div className="mt-3 bg-gray-900/40 p-4 rounded-lg border border-gray-700 text-sm text-gray-300 overflow-auto max-h-72">
                <pre className="whitespace-pre-wrap">{JSON.stringify(analysisResult.raw || analysisResult, null, 2)}</pre>
              </div>
            )}
          </div>
        </div>
      )}
    </DetectionPageLayout>
  );
};

export default VideoDetectionPage;
