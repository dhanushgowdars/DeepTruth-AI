import React from 'react';
// Import the necessary icons, including the new ones
import { FiShield, FiSearch, FiBookOpen } from 'react-icons/fi'; 

const Hero = ({ onStartDetection }) => { 
  return (
    // Changed py-16 sm:py-24 to py-12 sm:py-16 to reduce top/bottom padding
    <div className="container mx-auto max-w-7xl px-4 py-12 sm:py-16 text-center">
      
      {/* Central Shield Icon (No change) */}
      <div className="flex justify-center mb-6">
        <div className="p-5 rounded-full bg-blue-600/30"> 
          <FiShield className="text-blue-400 text-7xl" /> 
        </div>
      </div>
      
      {/* Main Heading (No change) */}
      <h1 className="text-4xl md:text-6xl font-bold text-white tracking-tight">
        Detect Deepfakes with <br />
        <span className="text-blue-400">DeepTruth AI</span>
      </h1>
      
      {/* Subheading (No change) */}
      <p className="mt-6 text-lg max-w-3xl mx-auto text-gray-300">
        Protect yourself from AI-generated deception. Upload audio, images, or videos 
        for instant, accurate deepfake detection powered by advanced neural networks.
      </p>

     {/* Call-to-Action Buttons */}
      <div className="mt-10 flex justify-center items-center gap-x-8"> 
        
        {/* 1. Start Detection Button (No Change) */}
        <button 
          onClick={onStartDetection} 
          className="flex items-center space-x-3 
                     bg-blue-600 hover:bg-blue-700 text-white font-semibold 
                     py-4 px-8 rounded-xl text-lg 
                     shadow-2xl shadow-blue-500/50 
                     transition duration-300 ease-in-out transform hover:scale-105"
        >
          <FiSearch className="text-xl" />
          <span>Start Detection</span>
        </button>
        
        {/* 2. Enhanced "How It Works" Button/Container */}
        <button 
          className="flex items-center space-x-2 
                     bg-gray-800/80 hover:bg-gray-700 
                     border border-gray-700 hover:border-blue-500 
                     text-gray-300 hover:text-white font-medium 
                     py-4 px-8 rounded-xl 
                     transition-all duration-300"
        >
          <FiBookOpen className="text-xl text-blue-400" /> 
          <span>How It Works</span>
        </button>
      </div>

      {/* Statistics Section (No change) */}
      <div className="mt-20 grid grid-cols-1 md:grid-cols-3 gap-8 max-w-5xl mx-auto">
        <div className="py-6 bg-gray-800/30 rounded-xl border border-gray-700/50">
          <p className="text-4xl font-bold text-blue-400">85%+</p>
          <p className="mt-2 text-sm text-gray-400 uppercase tracking-wider">Accuracy Rate</p>
        </div>
        <div className="py-6 bg-gray-800/30 rounded-xl border border-gray-700/50">
          <p className="text-4xl font-bold text-blue-400">&lt;3s</p>
          <p className="mt-2 text-sm text-gray-400 uppercase tracking-wider">Analysis Time</p>
        </div>
        <div className="py-6 bg-gray-800/30 rounded-xl border border-gray-700/50">
          <p className="text-4xl font-bold text-blue-400">3</p>
          <p className="mt-2 text-sm text-gray-400 uppercase tracking-wider">Media Types</p>
        </div>
      </div>
      
    </div>
  );
}

export default Hero;