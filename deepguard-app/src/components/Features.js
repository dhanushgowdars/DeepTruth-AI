import React from 'react';
import { FiCpu, FiZap, FiShield, FiRefreshCw, FiFileText, FiCheckCircle } from 'react-icons/fi';

// ... inside src/components/Features.js

const featuresList = [
  {
    // --- UPDATED SIZE: size={32} and text-3xl ---
    icon: <FiCpu size={32} className="text-blue-400 text-3xl" />,
    title: 'Three Analysis Services',
    description: 'Separate services handle images, audio and video, each with its own pipeline.',
  },
  {
    icon: <FiZap size={32} className="text-blue-400 text-3xl" />,
    title: 'Clear Failure States',
    description: 'If a model is missing or fails, you are told. No verdict is made up.',
  },
  {
    icon: <FiShield size={32} className="text-blue-400 text-3xl" />,
    title: 'Self-Hosted',
    description: 'Files go to the backend you run. Image and audio uploads stay on that server until you delete them.',
  },
  {
    icon: <FiRefreshCw size={32} className="text-blue-400 text-3xl" />,
    title: 'Forensic Signals',
    description: 'Blur, blockiness, edge and metadata checks for images; spectrogram and energy measures for audio.',
  },
  {
    icon: <FiFileText size={32} className="text-blue-400 text-3xl" />,
    title: 'Common Formats',
    description: 'Accepts common image, audio and video formats.',
  },
  {
    icon: <FiCheckCircle size={32} className="text-blue-400 text-3xl" />,
    title: 'Know the Limits',
    description: 'Scores are model estimates, not proof. Accuracy on new kinds of manipulation has not been measured.',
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
         Explore image and speech analysis, with model predictions and signal measurements you can inspect on a backend you run.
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