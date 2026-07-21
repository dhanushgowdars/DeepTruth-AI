// ResultCard.jsx
import React, { useRef, useEffect, useState } from "react";

/*
 Props:
  - result: backend JSON (see checklist)
  - threshold (optional): numeric threshold for fake decision (0..1)
  - showRaw (optional): boolean, show raw JSON toggler
*/
export default function ResultCard({ result, threshold = 0.566, showRaw = false }) {
  const overlayRef = useRef(null);
  const [imgSize, setImgSize] = useState({ w: 0, h: 0 });


  useEffect(() => {
    if (!overlayRef.current) return;
    const img = overlayRef.current;
    const onLoad = () => setImgSize({ w: img.naturalWidth, h: img.naturalHeight });
    img.addEventListener("load", onLoad);
    if (img.complete) onLoad();
    return () => img.removeEventListener("load", onLoad);
  }, [result?.overlay_base64]);

  if (!result) return null;

  const fused = result.fused_prob_fake ?? result.fused_prob ?? result.overall_confidence_fake ?? 0;
  const probReal = result.neural_network_prob_real ?? result.neural_network_prob?? 0;
  const probFake = result.neural_network_prob_fake ?? (1 - probReal);
  const label = fused >= threshold ? "Photo Manipulation" : "Likely Real";
  const percent = Math.round(fused * 100);

  // boxes may be either relative (0..1) or pixel coords.
  // We attempt to detect: if any box width <=1 treat as relative.
  const boxes = Array.isArray(result.boxes) ? result.boxes : [];

  const isRelative = boxes.length > 0 && boxes[0].w <= 1;

  return (
    <div className="mt-6 bg-gray-900/40 p-5 rounded-lg border border-gray-700 text-gray-200">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-lg font-bold">Detection Result</h3>
          <p className="text-sm text-gray-400">Model confidence (fused): <strong>{percent}%</strong></p>
        </div>

        <div className="text-right">
          <div className={`inline-block px-3 py-1 rounded-full text-sm font-semibold ${fused >= threshold ? "bg-red-600 text-white" : "bg-green-600 text-white"}`}>
            {label}
          </div>
          <div className="text-xs text-gray-400 mt-1">
            Neural (real): {(probReal*100).toFixed(1)}% • Neural (fake): {(probFake*100).toFixed(1)}%
          </div>
        </div>
      </div>

      {/* overlay image + bounding boxes */}
      <div className="relative bg-black/60 p-4 rounded-lg border border-gray-800 mb-4">
        {result.overlay_base64 ? (
          <div className="relative inline-block">
            <img
              ref={overlayRef}
              alt="overlay"
              src={`data:image/png;base64,${result.overlay_base64}`}
              className="max-w-full rounded"
              style={{ display: "block", maxWidth: "640px", height: "auto" }}
            />

            {/* overlay boxes */}
            {boxes.map((b, i) => {
              const { x, y, w, h, score } = b;
              // convert to pixel coords if relative
              const left = isRelative ? x * imgSize.w : x;
              const top = isRelative ? y * imgSize.h : y;
              const width = isRelative ? w * imgSize.w : w;
              const height = isRelative ? h * imgSize.h : h;

              const style = {
                position: "absolute",
                left: left,
                top: top,
                width: width,
                height: height,
                border: "2px solid rgba(255,165,0,0.95)",
                boxSizing: "border-box",
                pointerEvents: "none",
              };
              return <div key={i} style={style} title={`score: ${score}`} />;
            })}
          </div>
        ) : (
          <div className="p-10 text-center text-sm text-gray-400">No overlay returned by backend</div>
        )}
      </div>

      {/* artifact scores & metadata */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-gray-800/40 p-3 rounded border border-gray-700">
          <div className="text-xs text-gray-400">Blur Score</div>
          <div className="text-lg font-semibold">{(result?.artifact_detection?.blur_score ?? 0).toFixed(3)}</div>
        </div>

        <div className="bg-gray-800/40 p-3 rounded border border-gray-700">
          <div className="text-xs text-gray-400">Blockiness</div>
          <div className="text-lg font-semibold">{(result?.artifact_detection?.blockiness_score ?? 0).toFixed(3)}</div>
        </div>

        <div className="bg-gray-800/40 p-3 rounded border border-gray-700">
          <div className="text-xs text-gray-400">Edge inconsistency</div>
          <div className="text-lg font-semibold">{(result?.artifact_detection?.edge_inconsistency ?? 0).toFixed(3)}</div>
        </div>
      </div>

      {/* metadata flags */}
      {Array.isArray(result.metadata_flags) && result.metadata_flags.length > 0 && (
        <div className="mt-4 text-sm text-gray-300">
          <strong>Metadata flags: </strong>{result.metadata_flags.join(" • ")}
        </div>
      )}

      {/* raw JSON toggle */}
      {showRaw && (
        <pre className="mt-4 text-xs bg-black/30 p-3 rounded">{JSON.stringify(result, null, 2)}</pre>
      )}
    </div>
  );
}
