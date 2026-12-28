// src/components/ImageForensicDisplay.jsx
import React, { useEffect, useMemo, useState } from "react";
import { HiDownload, HiClipboard } from "react-icons/hi";
import { FiAlertTriangle } from "react-icons/fi";

const HISTORY_KEY = "deeptruth_image_history_v2";
const MAX_HISTORY = 20;

const percent = (v) => {
  const n = typeof v === "number" ? parseFloat(v) : (typeof v === "string" ? parseFloat(v) : 0);
  if (!Number.isFinite(n)) return 0;
  return Math.max(0, Math.min(100, +(n * 100).toFixed(0)));
};

const StatCard = ({ label, value, hint }) => (
  <div className="bg-[#0f1724] p-3 rounded-lg border border-gray-800 shadow-sm">
    <div className="text-xs text-gray-400">{label}</div>
    <div className="mt-2 text-lg font-semibold text-white">{value}</div>
    {hint && <div className="text-xs text-gray-500 mt-1">{hint}</div>}
  </div>
);

export default function ImageForensicDisplay({ rawResult }) {
  const [showJson, setShowJson] = useState(false);
  const [overlayOpacity, setOverlayOpacity] = useState(0.65);
  const [overlayOn, setOverlayOn] = useState(false);

  // main values
  const fused = Number(rawResult?.fused_prob_fake ?? 0); // expecting 0..1
  const fusedPct = percent(fused); // 0..100 integer
  const artifacts = rawResult?.artifact_detection || {};
  const overlay_base64 = rawResult?.overlay_base64 ?? null;
  const overlay_mime = rawResult?.overlay_mime ?? rawResult?.overlayMime ?? "image/png";
  const original_b64 = rawResult?.original_base64 ?? null;

  const displayOriginal = original_b64 ? `data:image/jpeg;base64,${original_b64}` : null;
  const displayOverlay = overlay_base64 ? `data:${overlay_mime};base64,${overlay_base64}` : null;
  const displayRaw = rawResult?.raw ?? rawResult;

  const downloadBase64 = (b64, mime = "image/png", filename = "heatmap.png") => {
    if (!b64) return;
    const link = document.createElement("a");
    link.href = `data:${mime};base64,${b64}`;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  const copyJSON = async (obj) => {
    try {
      await navigator.clipboard.writeText(JSON.stringify(obj || {}, null, 2));
      // small unobtrusive feedback
      try { /* non-blocking UI could be used here */ } catch {}
      alert("JSON copied to clipboard");
    } catch (e) {
      alert("Copy failed: " + (e?.message || e));
    }
  };

  // Helpers for bottom stats (if present)
  const manipulationType = rawResult?.manipulation_type ?? "Unknown";
  const fileSizeHuman = rawResult?.file_size_human ?? rawResult?.file_size ?? "N/A";
  const fileFormat = rawResult?.format ?? rawResult?.file_type ?? "N/A";
  const processingTime = rawResult?.processing_time_seconds != null
    ? `${rawResult.processing_time_seconds}s`
    : (rawResult?.processing_time ?? "N/A");

  // Same threshold as the image service
  const isFake = fused >= 0.5;

  return (
    <div className="w-full space-y-8">
      {/* Detection Result */}
      <div className="p-6 bg-[#071025] rounded-lg border border-gray-800 relative">
        {/* RIGHT badge */}
        <div className="absolute top-4 right-4">
          {fusedPct >= 75 ? (
            <span className="inline-block bg-red-700 text-white text-xs font-semibold px-3 py-1 rounded-full">HIGH RISK</span>
          ) : null}
        </div>

        <div className="flex items-start gap-4">
          {/* Icon circle (color reflects verdict) */}
          <div
            className={`w-14 h-14 rounded-full flex items-center justify-center border ${
              isFake ? "bg-red-900/30 border-red-800" : "bg-green-900/10 border-green-700/40"
            }`}
          >
            <FiAlertTriangle className={isFake ? "text-red-300" : "text-green-300"} size={22} />
          </div>

          {/* Title + subtitle (conditional) */}
          <div className="flex-1">
            <div className={`text-2xl font-bold ${isFake ? "text-red-400" : "text-green-400"}`}>
              {isFake ? "Deepfake Detected" : "Likely Real"}
            </div>

            <div className="text-lg text-white mt-1">
              {isFake ? (
                <>Deepfake Confidence: <span className="font-semibold">{fusedPct}%</span></>
              ) : (
                <>Fake probability: <span className="font-semibold">{fusedPct}%</span></>
              )}
            </div>

            <div className="text-sm text-gray-400 mt-2">
              {isFake ? "The model scored this image as manipulated" : "The model did not score this image as manipulated"}
            </div>
            <div className="text-xs text-gray-500 mt-1">
              A low score does not mean the image is authentic. In initial checks the model missed frames from manipulated videos.
            </div>
          </div>

          {/* Confidence large on the right */}
          {/* leave room for the HIGH RISK badge in the corner */}
          <div className={`text-right ${fusedPct >= 75 ? "mt-6" : ""}`}>
            <div className="text-sm text-gray-400">Fake probability</div>
            <div className="text-3xl font-extrabold text-white">{fusedPct}%</div>
          </div>
        </div>

        {/* divider */}
        <div className="my-4 border-t border-gray-800"></div>

        {/* NOTE: removed bottom manipulation/time/size/format fields per request.
            If you later want to re-add, you can use the variables:
            manipulationType, processingTime, fileSizeHuman, fileFormat */}
      </div>

      {/* Forensic Feature Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <StatCard
          label="Sharpness (Blur)"
          value={typeof artifacts.blur_score === "number" ? artifacts.blur_score.toFixed(3) : (artifacts.blur_score ?? "N/A")}
          hint="Lower = blurry · Higher = sharp"
        />
        <StatCard
          label="Blocking (JPEG)"
          value={typeof artifacts.blockiness_score === "number" ? artifacts.blockiness_score.toFixed(3) : (artifacts.blockiness_score ?? "N/A")}
          hint="Higher = more recompression artifacts"
        />
        <StatCard
          label="Edge Inconsistency"
          value={typeof artifacts.edge_inconsistency === "number" ? artifacts.edge_inconsistency.toFixed(3) : (artifacts.edge_inconsistency ?? "N/A")}
          hint="Higher = possible blending or edits"
        />
      </div>

      {/* Image Display Section */}
      <div className="mt-4">
        <div className="flex flex-col lg:flex-row gap-6 items-start">
          {/* Original Crop */}
          <div className="flex-1">
            <div className="text-sm text-gray-300 mb-2">Original Crop</div>
            <div className="w-full rounded-md border border-gray-800 overflow-hidden flex items-center justify-center" style={{ minHeight: 360 }}>
              <div className="relative w-full h-full">
                {displayOriginal ? (
                  <img src={displayOriginal} alt="original" className="w-full h-full object-cover" />
                ) : (
                  <div className="w-full h-full bg-gray-900 flex items-center justify-center text-gray-500">No image</div>
                )}
                {displayOverlay && overlayOn && (
                  <img
                    src={displayOverlay}
                    alt="overlay"
                    className="absolute inset-0 w-full h-full object-cover"
                    style={{ opacity: overlayOpacity }}
                  />
                )}
              </div>
            </div>
          </div>

          {/* Standalone Heatmap */}
          <div className="flex-1">
            <div className="text-sm text-gray-300 mb-2">Edge Map</div>
            <div className="w-full rounded-md border border-gray-800 overflow-hidden flex items-center justify-center" style={{ minHeight: 360 }}>
              {displayOverlay ? (
                <img src={displayOverlay} alt="edge map" className="w-full h-full object-cover" />
              ) : (
                <div className="w-full h-full bg-gray-900 flex items-center justify-center text-gray-500">No edge map</div>
              )}
            </div>
          </div>
        </div>

        {/* Controls + Legend */}
        <div className="mt-4 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div className="flex items-center gap-3">
            <label className="text-sm text-gray-400">Opacity</label>
            <input
              type="range"
              min="0"
              max="1"
              step="0.05"
              value={overlayOpacity}
              onChange={(e) => setOverlayOpacity(parseFloat(e.target.value))}
              className="w-40 accent-blue-500"
            />
            <button
              onClick={() => setOverlayOn((s) => !s)}
              className={`px-3 py-1 rounded text-sm ${overlayOn ? "bg-blue-600 text-white" : "bg-gray-800 text-gray-300"}`}
            >
              {overlayOn ? "On" : "Off"}
            </button>
            {displayOverlay && (
              <button
                onClick={() => downloadBase64(overlay_base64, overlay_mime, "edge-map.jpg")}
                className="px-3 py-1 rounded bg-gray-900 border border-gray-700 text-sm text-gray-200"
                title="Download edge map"
              >
                <HiDownload />
              </button>
            )}
          </div>

          <div className="text-xs text-gray-500">
            The edge map shows edge strength in the picture. It is not a model explanation.
          </div>
        </div>
      </div>

      {/* JSON Output */}
      <div className="p-4 bg-[#071025] rounded-lg border border-gray-800">
        <div className="flex items-center justify-between">
          <div>
            <div className="text-sm text-gray-300">Analysis Data</div>
            <div className="text-xs text-gray-500">Raw JSON (click to copy or download)</div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => copyJSON(displayRaw)}
              className="px-3 py-1 rounded bg-blue-600 text-white text-xs hover:bg-blue-500 flex items-center gap-2"
            >
              <HiClipboard /> Copy JSON
            </button>
            <button
              onClick={() => {
                const blob = new Blob([JSON.stringify(displayRaw, null, 2)], { type: "application/json" });
                const url = URL.createObjectURL(blob);
                const link = document.createElement("a");
                link.href = url;
                link.download = `analysis_${Date.now()}.json`;
                link.click();
                URL.revokeObjectURL(url);
              }}
              className="px-3 py-1 rounded border border-gray-700 text-xs text-gray-200 hover:bg-gray-900/20"
            >
              Download JSON
            </button>
          </div>
        </div>

        <div className="mt-3">
          <button
            onClick={() => setShowJson((s) => !s)}
            className="px-3 py-1 rounded border border-gray-700 text-sm text-gray-300"
          >
            {showJson ? "Hide JSON" : "Show JSON"}
          </button>
        </div>
        {showJson && (
          <div className="mt-3 bg-[#071025] p-3 rounded border border-gray-800 text-xs text-gray-300 overflow-auto max-h-72">
            <pre className="whitespace-pre-wrap">{JSON.stringify(displayRaw, null, 2)}</pre>
          </div>
        )}
      </div>

      {/* Recommendations - image-specific */}
      <div className="p-4 rounded-lg border border-gray-800 bg-[#071025] text-sm text-gray-300">
        <div className="text-lg font-semibold text-red-400 mb-2">Recommendations</div>
        <ul className="space-y-2 list-none">
          <li className="flex items-start gap-3">
            <div className="mt-0.5 text-yellow-400">⚠️</div>
            <div>Be cautious before resharing or publishing images — manipulations can look realistic.</div>
          </li>
          <li className="flex items-start gap-3">
            <div className="mt-0.5 text-blue-300">🔍</div>
            <div>Inspect source, metadata, and reverse-image search for context before trusting the image.</div>
          </li>
          <li className="flex items-start gap-3">
            <div className="mt-0.5 text-purple-300">🧠</div>
            <div>Combine automated tools and manual checks (faces, shadows, reflections) — one method alone can be wrong.</div>
          </li>
          <li className="flex items-start gap-3">
            <div className="mt-0.5 text-red-300">🚨</div>
            <div>Report maliciously altered media to platform moderators or safety teams if it could cause harm.</div>
          </li>
          <li className="flex items-start gap-3">
            <div className="mt-0.5 text-green-300">💡</div>
            <div>Learn common artifact cues (blending edges, inconsistent lighting, repeated textures) — they help when checking an image by eye.</div>
          </li>
        </ul>
      </div>
    </div>
  );
}
