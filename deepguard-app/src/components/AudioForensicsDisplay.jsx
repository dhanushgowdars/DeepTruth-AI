// src/components/AudioForensicsDisplay.jsx
import React from 'react';

// A small helper component for a single metric
function MetricItem({ label, value }) {
  // Format the value if it's a number, keeping precision for small numbers
  const displayValue = typeof value === 'number' ? value.toFixed(4) : (value || 'N/A');
  
  return (
    <div className="bg-gray-800/50 p-4 rounded-lg border border-gray-700 h-full">
      <div className="text-sm text-gray-400">{label}</div>
      <div className="text-xl font-semibold text-white mt-1">{displayValue}</div>
    </div>
  );
}

// Helper function to format large numbers
// This will turn 887000 into "887.0k" and 3690000 into "3.69M"
function formatEnergy(num) {
  if (typeof num !== 'number' || num === null) return 'N/A';
  if (num === 0) return '0';
  if (num < 1000) return num.toFixed(0);
  if (num < 1000000) return (num / 1000).toFixed(1) + 'k';
  if (num < 1000000000) return (num / 1000000).toFixed(2) + 'M';
  return (num / 1000000000).toFixed(2) + 'B';
}

// Main component to display all forensic audio details
export default function AudioForensicsDisplay({ details }) {
  if (!details) {
    return (
      <div className="p-4 bg-gray-900/40 rounded-lg border border-gray-700 text-gray-400">
        No forensic details available.
      </div>
    );
  }

  // Extract values, providing defaults
  const rms = details.rms ?? null;
  const zcr = details.zcr ?? null;
  const bandEnergy = details.band_energy ?? {};  // bands match analysis_helpers.py

  return (
    <div className="p-6 bg-gray-900/40 rounded-lg border border-gray-700">
      <h3 className="text-lg font-semibold text-white mb-4">
        Forensic Audio Metrics
      </h3>
      
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Column 1: Core Metrics */}
        <MetricItem label="RMS Energy (Avg. Power)" value={rms} />
        <MetricItem label="Zero-Crossing Rate (ZCR)" value={zcr} />
        
        {/* Column 2: Band Energies (Formatted) */}
        <div className="bg-gray-800/50 p-4 rounded-lg border border-gray-700 space-y-2 h-full">
          <div className="text-sm text-gray-400">Band Energy</div>
          
          <div className="flex justify-between items-baseline">
            <span className="text-gray-300">Low (0-300Hz):</span>
            <span className="text-lg font-medium text-white">{formatEnergy(bandEnergy.low)}</span>
          </div>
          <div className="flex justify-between items-baseline">
            <span className="text-gray-300">Mid (300Hz-2kHz):</span>
            <span className="text-lg font-medium text-white">{formatEnergy(bandEnergy.mid)}</span>
          </div>
          <div className="flex justify-between items-baseline">
            <span className="text-gray-300">High (2-8kHz):</span>
            <span className="text-lg font-medium text-white">{formatEnergy(bandEnergy.high)}</span>
          </div>
        </div>
      </div>
    </div>
  );
}