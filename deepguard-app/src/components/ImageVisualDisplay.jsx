// src/components/ImageVisualDisplay.jsx
import React, { useState } from "react";

/**
 * ImageVisualDisplay
 * Props:
 *   - result: backend result object with keys:
 *       fused_prob_fake (0..1),
 *       overlay_base64 (string), overlay_mime (string),
 *       original_base64 (string),
 *       artifact_detection: { blur_score, blockiness_score, edge_inconsistency },
 *       metadata_flags (array),
 *       raw (original JSON)
 */
const pct = (v) => {
  const n = (typeof v === "number") ? v : parseFloat(v) || 0;
  return Math.max(0, Math.min(100, +(n * 100).toFixed(1)));
};

const StatCard = ({ title, value }) => (
  <div className="bg-gray-800/30 p-4 rounded-lg border border-gray-700">
    <div className="text-xs text-gray-400">{title}</div>
    <div className="mt-2 text-lg font-semibold text-white">{value}</div>
  </div>
);

export default function ImageVisualDisplay({ result }) {
  const [showRaw, setShowRaw] = useState(false);
  const fusedPercent = pct(result?.fused_prob_fake);
  const verdict = fusedPercent >= 50 ? "Fake" : "Real";

  const overlaySrc = result?.overlay_base64
    ? (result.overlay_mime ? `data:${result.overlay_mime};base64,${result.overlay_base64}` : `data:image/png;base64,${result.overlay_base64}`)
    : null;

  const originalSrc = result?.original_base64 ? `data:image/jpeg;base64,${result.original_base64}` : null;
  const art = result?.artifact_detection || {};

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Left / Main (2 columns) */}
      <div className="lg:col-span-2 space-y-4">
        <div className="p-4 bg-gray-900/40 rounded-lg border border-gray-700 flex items-center justify-between">
          <div>
            <div className="text-sm text-gray-400">Detection Result</div>
            <div className={`text-3xl font-bold ${verdict === "Fake" ? "text-red-400" : "text-green-400"}`}>{verdict}</div>
          </div>
          <div className="text-right">
            <div className="text-sm text-gray-400">Confidence</div>
            <div className="text-4xl font-extrabold text-white">{Math.round(fusedPercent)}%</div>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <StatCard title="Blur Score" value={art.blur_score != null ? Number(art.blur_score).toFixed(3) : "N/A"} />
          <StatCard title="Blockiness" value={art.blockiness_score != null ? Number(art.blockiness_score).toFixed(3) : "N/A"} />
          <StatCard title="Edge Inconsistency" value={art.edge_inconsistency != null ? Number(art.edge_inconsistency).toFixed(3) : "N/A"} />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {originalSrc && (
            <div>
              <div className="text-sm font-semibold text-gray-300 mb-2">Original Crop</div>
              <img src={originalSrc} alt="Original crop" className="rounded-lg border border-gray-700 w-full" />
            </div>
          )}
          {overlaySrc && (
            <div>
              <div className="text-sm font-semibold text-gray-300 mb-2">Heatmap Overlay</div>
              <img src={overlaySrc} alt="Heatmap overlay" className="rounded-lg border border-gray-700 w-full" />
            </div>
          )}
        </div>

        <div className="text-sm text-gray-300">
          <strong>Metadata Flags:</strong> {result?.metadata_flags?.length ? result.metadata_flags.join(", ") : "None"}
        </div>
      </div>

      {/* Right column: raw JSON + actions */}
      <div className="space-y-4">
        <div className="p-4 bg-gray-800/30 rounded-lg border border-gray-700">
          <div className="flex justify-between items-center">
            <div>
              <div className="text-sm text-gray-300">Response Details</div>
              <div className="text-xs text-gray-400">Quick access to raw JSON and downloads</div>
            </div>
            <div className="flex items-center gap-2">
              {result?.overlay_base64 && (
                <a
                  href={overlaySrc}
                  download="heatmap.png"
                  className="px-3 py-1 text-sm rounded bg-blue-600 hover:bg-blue-500 text-white"
                >
                  Download Heatmap
                </a>
              )}
              {result?.original_base64 && (
                <a
                  href={originalSrc}
                  download="original.jpg"
                  className="px-3 py-1 text-sm rounded border border-gray-700 text-gray-200"
                >
                  Download Original
                </a>
              )}
              <button onClick={() => setShowRaw(s => !s)} className="px-3 py-1 rounded border border-gray-700 text-sm text-gray-300">
                {showRaw ? "Hide" : "Show JSON"}
              </button>
            </div>
          </div>

          {showRaw && (
            <div className="mt-3 bg-gray-900/40 p-3 rounded border border-gray-700 text-xs text-gray-300 overflow-auto max-h-72">
              <pre className="whitespace-pre-wrap">{JSON.stringify(result?.raw ?? result, null, 2)}</pre>
            </div>
          )}
        </div>

        <div className="p-3 bg-gray-800/20 rounded border border-gray-700 text-sm text-gray-400">
          Tip: if the heatmap looks noisy, try uploading a higher resolution image or crop closer to the face/subject.
        </div>
      </div>
    </div>
  );
}
