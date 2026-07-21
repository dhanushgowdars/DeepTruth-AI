// src/components/DetectionPageLayout.js
import React from "react";
import { Link, useLocation } from "react-router-dom"; // Import useLocation
import { FiMusic, FiImage, FiVideo } from "react-icons/fi";

const mediaTypes = [
  { name: "Audio", icon: FiMusic, path: "/audio-detection" },
  { name: "Image", icon: FiImage, path: "/image-detection" },
  { name: "Video", icon: FiVideo, path: "/video-detection" },
];

const getIcon = (type) => {
  if (!type) return null;
  switch (type.toLowerCase()) {
    case "audio": return <FiMusic className="text-blue-400 text-3xl" />;
    case "image": return <FiImage className="text-blue-400 text-3xl" />;
    case "video": return <FiVideo className="text-blue-400 text-3xl" />;
    default: return null;
  }
};

const DetectionPageLayout = ({
  mediaType,
  title,
  description,
  features,
  howItWorksTitle,
  howItWorksPoints,
  children // This prop will render the specific page content (upload box + results)
}) => {
  
  // Use location to determine the active tab
  const location = useLocation(); 

  return (
    <main className="container mx-auto max-w-5xl px-4 py-12">
      
      {/* 1. Page Header & Description */}
      <div className="text-center mt-12 mb-10">
        <div className="flex justify-center mb-6">
          <div className="p-4 rounded-full bg-blue-600/30">{getIcon(mediaType)}</div>
        </div>
        <h1 className="text-4xl md:text-5xl font-bold text-white">{title}</h1>
        <p className="mt-6 text-lg max-w-3xl mx-auto text-gray-300">{description}</p>
      </div>

      {/* 2. Media Type Tabs */}
      <div className="flex justify-center mb-16">
        <div className="flex space-x-2 p-2 bg-gray-800/50 rounded-2xl border border-gray-700/50">
          {mediaTypes.map((type) => {
            // Check if the current page path matches the tab's path
            const isActive = location.pathname === type.path;
            const Icon = type.icon;
            return (
              <Link key={type.name} to={type.path}
                className={`flex items-center gap-x-2 px-6 py-3 rounded-xl text-base font-semibold transition-colors
                ${isActive ? "bg-blue-600 text-white shadow-lg" : "text-gray-400 hover:bg-gray-700/50 hover:text-white"}`}>
                <Icon className="h-5 w-5" />
                <span>{type.name}</span>
              </Link>
            );
          })}
        </div>
      </div>

      {/* 3. Features Section */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-16">
        {features.map((feature, index) => (
          <div key={index} className="bg-gray-800/30 p-6 rounded-xl border border-gray-700/50">
            <h3 className="text-lg font-bold text-white">{feature.title}</h3>
            <p className="mt-2 text-sm text-gray-300">{feature.description}</p>
          </div>
        ))}
      </div>

      {/* 4. Child Content (This is where the upload box & results will appear) */}
      {/* This renders whatever you put inside <DetectionPageLayout> in the other file */}
      <div className="mt-16 bg-gray-800/30 p-8 rounded-2xl border border-gray-700/50">
        {children}
      </div>

      {/* 5. How It Works Section */}
      <div className="mt-16 bg-gray-800/30 p-8 rounded-2xl border border-gray-700/50">
        <h2 className="text-2xl font-bold text-white">{howItWorksTitle}</h2>
        <ul className="mt-6 space-y-3 list-disc list-inside text-gray-300">
          {howItWorksPoints.map((point, index) => (
            <li key={index} key={point.title}>
              <strong className="text-white">{point.title}:</strong> {point.description}
            </li>
          ))}
        </ul>
      </div>
      
    </main>
  );
};

export default DetectionPageLayout;