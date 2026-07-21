import React from 'react';
import { FiCpu, FiZap, FiShield, FiRefreshCw, FiFileText, FiCheckCircle } from 'react-icons/fi';

// ... inside src/components/Features.js

const featuresList = [
  {
    // --- UPDATED SIZE: size={32} and text-3xl ---
    icon: <FiCpu size={32} className="text-blue-400 text-3xl" />,
    title: 'Integrated AI Engine',
    description: 'Deploys a powerful, multi-layered detection core that combines advanced visual and spectral analysis for robust deepfake identification.',
  },
  {
    icon: <FiZap size={32} className="text-blue-400 text-3xl" />,
    title: 'Instant Verification',
    description: 'Our system architecture prioritizes low latency, delivering reliable verification results within seconds of file submission.',
  },
  {
    icon: <FiShield size={32} className="text-blue-400 text-3xl" />,
    title: 'Privacy First',
    description: 'All media is analyzed securely and deleted immediately after processing. Zero data retention.',
  },
  {
    icon: <FiRefreshCw size={32} className="text-blue-400 text-3xl" />,
    title: 'Continuously Improving',
    description: 'Our models are similarly retrained to detect the latest deepfake generation techniques.',
  },
  {
    icon: <FiFileText size={32} className="text-blue-400 text-3xl" />,
    title: 'Universal Format Support',
    description: 'Support for all major audio, image, and video formats with automatic conversion.',
  },
  {
    icon: <FiCheckCircle size={32} className="text-blue-400 text-3xl" />,
    title: 'Verified High Accuracy',
    description: 'Achieves consistently validated high performance, proven reliable across various synthesis methods like FaceSwap and voice cloning.',
  },
];

// ... rest of the component


const Features = () => {
  return (
    // This section stays on the default background for the A-B-A pattern
    <div className="container mx-auto max-w-7xl px-4 py-16 sm:py-24">
      
      {/* Section Header */}
      <div className="text-center max-w-3xl mx-auto">
        <h2 className="text-3xl md:text-4xl font-bold text-white">
          Why Choose Our Platform
        </h2>
        {/* NEW: Gradient accent line */}
        <div className="mt-4 h-1 w-24 mx-auto rounded-full bg-gradient-to-r from-blue-500 to-blue-700" />
        <p className="mt-6 text-lg text-gray-300"> {/* Added mt-6 for breathing room */}
         We provide accurate, fast, and private analysis of all digital media.
        </p>
      </div>

      {/* --- Features Grid (No changes below this line) --- */}
      <div className="mt-20 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-x-8 gap-y-12">
        
        {featuresList.map((feature, index) => (
          <div
            key={index}
            className="bg-gray-800/30 p-8 rounded-2xl border border-gray-700/50
                       transition duration-300 ease-in-out hover:border-blue-500/50 hover:shadow-xl hover:shadow-blue-500/10"
          >
            {/* Icon */}
            {feature.icon}
            
            {/* Title */}
            <h3 className="mt-4 text-xl font-bold text-white">{feature.title}</h3>
            
            {/* Description */}
            <p className="mt-2 text-gray-300">{feature.description}</p>
          </div>
        ))}

      </div>
    </div>
  );
};

export default Features;