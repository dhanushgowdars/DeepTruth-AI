// FusedBarComponent.jsx
import React, { useState } from "react";

function SmallBar({ value }) {
  const pct = Math.round((value || 0) * 100);
  const color = (value < 0.4) ? "bg-green-500" : (value < 0.65) ? "bg-amber-500" : "bg-red-500";
  return (
    <div className="w-full bg-slate-800 rounded-full h-3 overflow-hidden">
      <div style={{ width: `${pct}%` }} className={`h-3 ${color}`}></div>
    </div>
  );
}

export default function FusedBar({ data, moreDetailsUrl }) {
  // expects `data` from /api/analyze_audio
  const [expanded, setExpanded] = useState(false);
  const [details, setDetails] = useState(null);
  const [loadingDetails, setLoadingDetails] = useState(false);

  if (!data) return null;
  const fused = data.score_fused;
  const label = (fused >= 0.5) ? "FAKE" : "Real";
  const pct = Math.round(fused * 100);
  const agreement = Math.abs((data.score_a||0) - (data.score_b||0)) < 0.15;

  const colorStyle = fused < 0.4 ? "bg-green-500" : fused < 0.65 ? "bg-amber-500" : "bg-red-500";

  async function loadDetails() {
    if (details || loadingDetails) {
      setExpanded(!expanded);
      return;
    }
    setLoadingDetails(true);
    try {
      // moreDetailsUrl expects to be full path or relative to API base
      const resp = await fetch(moreDetailsUrl, {
        method: "POST",
        // you can optionally send file or id; here we assumed full re-upload in details endpoint
        // if you have different backend logic, adjust accordingly
      });
      const json = await resp.json();
      setDetails(json);
      setExpanded(true);
    } catch (e) {
      console.error(e);
    } finally {
      setLoadingDetails(false);
    }
  }

  return (
    <div className="bg-slate-900/60 p-6 rounded-xl border border-slate-800 max-w-2xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <div className="text-sm text-gray-300">Result</div>
          <div className="text-2xl font-bold text-white">{label} — {pct}%</div>
          <div className="text-xs text-gray-400 mt-1">{data.explainability_short}</div>
        </div>
        <div className="w-64">
          <div className="w-full bg-slate-800 rounded-full h-5 overflow-hidden mb-2">
            <div style={{ width: `${pct}%` }} className={`h-5 ${colorStyle}`}></div>
          </div>
          <div className="text-right text-xs text-gray-400">{agreement ? "✓ Models agree" : "⚠ Models disagree"}</div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 mt-4">
        <div>
          <div className="text-xs text-gray-400">Model A (CNN)</div>
          <div className="text-sm text-white">{Math.round((data.score_a||0)*100)/1}</div>
          <SmallBar value={data.score_a} />
        </div>
        <div>
          <div className="text-xs text-gray-400">Model B (Wav2Vec)</div>
          <div className="text-sm text-white">{Math.round((data.score_b||0)*100)/1}</div>
          <SmallBar value={data.score_b} />
        </div>
      </div>

      <div className="mt-4 flex gap-2">
        <button onClick={loadDetails} className="px-3 py-2 bg-slate-800 rounded text-sm text-white border border-slate-700">
          {expanded ? "Hide details" : (loadingDetails ? "Loading..." : "More details")}
        </button>

        {data.top_suspicious_segment && (
          <button
            onClick={() => {
              // play button: dispatch a custom event to parent to seek audio
              const ev = new CustomEvent("seekSegment", { detail: { start: data.top_suspicious_segment.start }});
              window.dispatchEvent(ev);
            }}
            className="px-3 py-2 bg-blue-600 rounded text-sm text-white"
          >
            Play suspicious segment
          </button>
        )}
      </div>

      {expanded && details && (
        <div className="mt-4 text-sm text-gray-300">
          <pre className="whitespace-pre-wrap text-xs">{JSON.stringify(details, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}
