import React from "react";
import { isProbability } from "../utils/api";

// The video model returns one probability per video. Nothing else is shown,
// because nothing else is measured.
const VideoResultDisplay = ({ result }) => {
  if (!result || !isProbability(result.fused_prob_fake)) return null;

  const { fused_prob_fake: prob, is_fake: isFake, threshold } = result;
  const pct = (v) => `${Math.round(v * 100)}%`;

  return (
    <div className="space-y-6">
      <div className="p-4 bg-gray-900/40 rounded-lg border border-gray-700">
        <div className="flex justify-between items-center">
          <div>
            <div className="text-sm text-gray-400">Analysis Verdict</div>
            <div className={`text-4xl font-black uppercase tracking-tighter ${isFake ? "text-red-500" : "text-green-500"}`}>
              {isFake ? "Fake" : "Real"}
            </div>
          </div>

          <div className="text-right">
            <div className="text-sm text-gray-400">Fake probability</div>
            <div className="text-4xl font-bold text-white">{pct(prob)}</div>
            {isProbability(threshold) && (
              <div className="text-xs text-gray-500">Threshold: {pct(threshold)}</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default VideoResultDisplay;
