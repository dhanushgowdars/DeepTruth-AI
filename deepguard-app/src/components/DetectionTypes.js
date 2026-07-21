import React from 'react';
import { Link } from 'react-router-dom';
import { FiMusic, FiImage, FiVideo, FiArrowRight } from 'react-icons/fi';

const DetectionTypes = () => {
  return (
    // NEW: Full-width wrapper for background color and padding
    <div className="bg-gray-900/60 py-16 sm:py-24">
      {/* Container is now inside the wrapper, and no longer has vertical padding */}
      <div className="container mx-auto max-w-6xl px-4">
        
        {/* Section Header */}
        <div className="text-center max-w-3xl mx-auto">
  <h2 className="text-3xl md:text-4xl font-bold text-white">
    Multi-Model Deepfake Detection
  </h2>
  {/* Add a subtle accent line here */}
  <div className="mt-4 h-1 w-24 mx-auto rounded-full bg-gradient-to-r from-blue-500 to-blue-700" />
  <p className="mt-6 text-lg text-gray-300">
    Select the media type you want to analyze. Each detection system is
    specifically optimized for its format.
  </p>
</div>

        {/* --- Card Grid (No changes below this line) --- */}
        <div className="mt-16 grid grid-cols-1 md:grid-cols-3 gap-8">
          
          {/* Card 1: Audio Detection */}
          <div
            className="bg-gray-800/30 p-8 rounded-2xl border border-gray-700/50
                       transition duration-300 ease-in-out transform hover:scale-105
                       hover:border-blue-500 hover:shadow-2xl hover:shadow-blue-500/30"
          >
            <div className="p-3 bg-gray-700/50 rounded-lg w-max">
              <FiMusic className="text-blue-400 text-3xl" />
            </div>
            <h3 className="mt-6 text-2xl font-bold text-white">Audio Detection</h3>
            <p className="mt-2 text-gray-300">
              Detect AI-generated voices and manipulated audio recordings with
              our specialized audio analyzer.
            </p>
            <p className="mt-6 text-sm text-gray-400">
              Supported Formats:
              <span className="font-medium text-gray-200"> MP3, WAV, M4A, OGG</span>
            </p>
            {/* --- This is the new Link component --- */}
<Link
  to="/audio-detection"
  className="mt-8 flex items-center justify-center gap-x-2 w-full
             bg-gray-700/50 hover:bg-blue-600 text-white font-medium py-3 px-4 rounded-lg
             transition-colors duration-300 ease-in-out group"
>
  Start Analysis
  <FiArrowRight className="transition-transform duration-300 group-hover:translate-x-1" />
</Link>
          </div>

          {/* Card 2: Image Detection */}
          <div
            className="bg-gray-800/30 p-8 rounded-2xl border border-gray-700/50
                       transition duration-300 ease-in-out transform hover:scale-105
                       hover:border-blue-500 hover:shadow-2xl hover:shadow-blue-500/30"
          >
            <div className="p-3 bg-gray-700/50 rounded-lg w-max">
              <FiImage className="text-blue-400 text-3xl" />
            </div>
            <h3 className="mt-6 text-2xl font-bold text-white">Image Detection</h3>
            <p className="mt-2 text-gray-300">
              Identify AI-generated images and face-swaps using state-of-the-art
              computer vision models.
            </p>
            <p className="mt-6 text-sm text-gray-400">
              Supported Formats:
              <span className="font-medium text-gray-200"> JPG, PNG, WEBP, GIF</span>
            </p>
            {/* --- This is the new Link component for IMAGE --- */}
<Link
  to="/image-detection"
  className="mt-8 flex items-center justify-center gap-x-2 w-full
             bg-gray-700/50 hover:bg-blue-600 text-white font-medium py-3 px-4 rounded-lg
             transition-colors duration-300 ease-in-out group"
>
  Start Analysis
  <FiArrowRight className="transition-transform duration-300 group-hover:translate-x-1" />
</Link>     
          </div>

          {/* Card 3: Video Detection */}
          <div
            className="bg-gray-800/30 p-8 rounded-2xl border border-gray-700/50
                       transition duration-300 ease-in-out transform hover:scale-105
                       hover:border-blue-500 hover:shadow-2xl hover:shadow-blue-500/30"
          >
            <div className="p-3 bg-gray-700/50 rounded-lg w-max">
              <FiVideo className="text-blue-400 text-3xl" />
            </div>
            <h3 className="mt-6 text-2xl font-bold text-white">Video Detection</h3>
            <p className="mt-2 text-gray-300">
              Analyze videos for deepfake manipulation, facial reenactment,
              and synthetic content generation.
            </p>
            <p className="mt-6 text-sm text-gray-400">
              Supported Formats:
              <span className="font-medium text-gray-200"> MP4, MOV, AVI, WEBM</span>
            </p>
            {/* --- This is the new Link component for VIDEO --- */}
<Link
  to="/video-detection"
  className="mt-8 flex items-center justify-center gap-x-2 w-full
             bg-gray-700/50 hover:bg-blue-600 text-white font-medium py-3 px-4 rounded-lg
             transition-colors duration-300 ease-in-out group"
>
  Start Analysis
  <FiArrowRight className="transition-transform duration-300 group-hover:translate-x-1" />
</Link>
          </div>

        </div>
      </div>
    </div>
  );
};

export default DetectionTypes;