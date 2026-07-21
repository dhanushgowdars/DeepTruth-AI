import React from 'react';
import { FiShield, FiSpeaker, FiImage, FiVideo, FiZap, FiTarget, FiGlobe } from 'react-icons/fi'; 

// A simple utility class for all cards to have the same hover effect
const cardHoverEffect = "transform transition-all duration-300 hover:scale-[1.03] hover:border-blue-500/70 hover:shadow-blue-500/30";

const AboutPage = () => {
  return (
    <main className="container mx-auto max-w-6xl px-4 py-16 min-h-[70vh] text-gray-200">
      
      {/* Hero Section */}
      <div className="text-center mb-16">
        <div className="flex justify-center mb-4">
          <div className="p-4 rounded-full bg-blue-600/30">
            <FiShield className="text-blue-400 text-3xl" />
          </div>
        </div>
        <h1 className="text-5xl font-bold text-white mb-4">
          About DeepTruth AI
        </h1>
        {/* --- SIMPLER TEXT --- */}
        <p className="text-lg text-gray-400 max-w-2xl mx-auto">
          We're building a safer digital world by spotting AI-generated deepfakes
          in any audio, image, or video file.
        </p>
      </div>

      {/* Our Mission & Our Vision (2-Column Grid) */}
      <section className="mb-16 grid grid-cols-1 md:grid-cols-2 gap-8">
        {/* Our Mission Card */}
        <div className={`bg-gray-800/80 p-6 rounded-2xl border border-gray-700 shadow-xl shadow-black/30 flex flex-col ${cardHoverEffect}`}>
          <h2 className="text-3xl font-bold text-blue-400 mb-4 flex items-center space-x-3">
            <FiTarget className="text-3xl" />
            <span>Our Mission</span>
          </h2>
          {/* --- SIMPLER TEXT --- */}
          <p className="text-lg text-gray-300">
            To make powerful deepfake detection simple and accessible for everyone. 
            We believe you have the right to know if your media is real or AI-generated.
          </p>
        </div>
        
        {/* Our Vision Card */}
        <div className={`bg-gray-800/80 p-6 rounded-2xl border border-gray-700 shadow-xl shadow-black/30 flex flex-col ${cardHoverEffect}`}>
          <h2 className="text-3xl font-bold text-blue-400 mb-4 flex items-center space-x-3">
            <FiGlobe className="text-3xl" />
            <span>Our Vision</span>
          </h2>
          {/* --- SIMPLER TEXT --- */}
          <p className="text-lg text-gray-300">
            A future where digital content is trustworthy, and AI is used to protect 
            and verify the truth, not to spread misinformation.
          </p>
        </div>
      </section>

      {/* How Our AI Works - Overview */}
      <section className={`mb-16 bg-gray-800/80 p-6 rounded-2xl border border-gray-700 shadow-xl shadow-black/30 ${cardHoverEffect}`}>
        <h2 className="text-3xl font-bold text-blue-400 mb-4 flex items-center space-x-3">
          <FiZap className="text-3xl" />
          <span>How Our AI Works</span>
        </h2>
        {/* --- SIMPLER TEXT --- */}
        <p className="text-lg text-gray-300">
          Our platform utilizes a multi-model ensemble approach. Rather than a single AI, 
          we deploy a suite of specialized neural networks that analyze media in parallel, 
          correlating findings to detect subtle artifacts, generative patterns, 
          and inconsistencies invisible to human observers.
        </p>
      </section>

      {/* Specific Detection Models (3-Column Grid) */}
      <section>
        <h2 className="text-4xl font-bold text-white mb-10 text-center">
          Our Detection Models
        </h2>
        
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          
          {/* Audio Detection */}
          <div className={`bg-gray-800/80 p-6 rounded-2xl border border-gray-700 shadow-xl shadow-black/30 flex flex-col ${cardHoverEffect}`}>
            <h3 className="text-2xl font-bold text-blue-400 mb-4 flex items-center space-x-3">
              <FiSpeaker className="text-2xl" />
              <span>Audio Deepfake Detection</span>
            </h3>
            {/* --- SIMPLER TEXT --- */}
            <p className="text-lg text-gray-300 mb-4 flex-grow">
              Our audio AI listens for unnatural voice patterns, frequency gaps, and 
              background noise that AI voice cloners create.
            </p>
            <ul className="text-gray-400 pl-2 space-y-2 mt-auto">
              <li className="flex items-start"><span className="text-blue-400 mr-2 mt-1">•</span><span>Analyzes voice tones and patterns</span></li>
              <li className="flex items-start"><span className="text-blue-400 mr-2 mt-1">•</span><span>Detects synthetic speech (voice clones)</span></li>
              <li className="flex items-start"><span className="text-blue-400 mr-2 mt-1">•</span><span>Finds hidden audio splicing</span></li>
            </ul>
          </div>

          {/* Image Detection */}
          <div className={`bg-gray-800/80 p-6 rounded-2xl border border-gray-700 shadow-xl shadow-black/30 flex flex-col ${cardHoverEffect}`}>
            <h3 className="text-2xl font-bold text-blue-400 mb-4 flex items-center space-x-3">
              <FiImage className="text-2xl" />
              <span>Image Deepfake Detection</span>
            </h3>
            {/* --- SIMPLER TEXT --- */}
            <p className="text-lg text-gray-300 mb-4 flex-grow">
              Our image AI scans for pixel-level mistakes, odd lighting, and facial 
              feature inconsistencies that are common in AI-generated images.
            </p>
            <ul className="text-gray-400 pl-2 space-y-2 mt-auto">
              <li className="flex items-start"><span className="text-blue-400 mr-2 mt-1">•</span><span>Spots unnatural lighting and shadows</span></li>
              <li className="flex items-start"><span className="text-blue-400 mr-2 mt-1">•</span><span>Detects mismatched facial features</span></li>
              <li className="flex items-start"><span className="text-blue-400 mr-2 mt-1">•</span><span>Finds 'GAN' pixel patterns</span></li>
            </ul>
          </div>

          {/* Video Detection */}
          <div className={`bg-gray-800/80 p-6 rounded-2xl border border-gray-700 shadow-xl shadow-black/30 flex flex-col ${cardHoverEffect}`}>
            <h3 className="text-2xl font-bold text-blue-400 mb-4 flex items-center space-x-3">
              <FiVideo className="text-2xl" />
              <span>Video Deepfake Detection</span>
            </h3>
            {/* --- SIMPLER TEXT --- */}
            <p className="text-lg text-gray-300 mb-4 flex-grow">
              Our video AI watches for unnatural movements, weird eye blinks, and 
              inconsistencies between frames that give away a video deepfake.
            </p>
            <ul className="text-gray-400 pl-2 space-y-2 mt-auto">
              <li className="flex items-start"><span className="text-blue-400 mr-2 mt-1">•</span><span>Checks for unnatural facial motion</span></li>
              <li className="flex items-start"><span className="text-blue-400 mr-2 mt-1">•</span><span>Analyzes eye blinking patterns</span></li>
              <li className="flex items-start"><span className="text-blue-400 mr-2 mt-1">•</span><span>Catches 'frame-to-frame' errors</span></li>
            </ul>
          </div>

        </div>
      </section>
    </main>
  );
};

export default AboutPage;