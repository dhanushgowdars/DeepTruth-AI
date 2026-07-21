import React from 'react';
import { Link, useLocation } from 'react-router-dom'; // <-- Import useLocation
import { FiShield, FiZap } from 'react-icons/fi';

const Header = () => {
  const location = useLocation(); // <-- Get the current URL path

  // Helper function to check if a path is active
  const isActive = (path) => {
    // Special check for the homepage, which is just "/"
    if (path === '/') {
      return location.pathname === '/';
    }
    // Check for other paths (Detection, About, Contact)
    return location.pathname.startsWith(path);
  };

  const linkStyle = (path) => 
    `px-4 py-2 rounded-xl font-semibold transition-all duration-300 ${
      isActive(path) 
        ? 'text-white bg-blue-600 shadow-md shadow-blue-500/50' // Active state: Blue button with glow
        : 'text-gray-300 bg-gray-800/80 hover:bg-gray-700/80' // Inactive state: Dark button with subtle hover
    }`;
    
  return (
    <header className="container mx-auto max-w-7xl px-4 py-5">
      <nav className="flex justify-between items-center relative">
        {/* Left Side: Logo and Title */}
        <div className="flex items-center space-x-3">
          <Link to="/" className="flex items-center space-x-3">
            <div className="p-2 bg-blue-500/20 rounded-lg">
              <FiShield className="text-blue-400 text-2xl" /> 
            </div>
            <span className="font-bold text-xl text-white">DeepTruth AI</span> 
          </Link>
        </div>

        {/* Center: Advanced AI Detection Technology Tagline (No Change) */}
        <div className="absolute left-1/2 transform -translate-x-1/2 translate-y-4 hidden lg:flex items-center justify-center">
          <span className="flex items-center space-x-2 bg-gray-800/60 border border-gray-700 text-blue-300 text-sm font-medium px-4 py-2 rounded-full shadow-lg shadow-black/20">
            <FiZap className="text-blue-400 text-lg" />
            <span>Advanced AI Detection Technology</span>
          </span>
        </div>

        {/* Right Side: Navigation Links with Active Highlighting */}
        <div className="hidden md:flex items-center space-x-2">
          {/* Home Link */}
          <Link to="/" className={linkStyle('/')}>
            Home
          </Link>
          {/* Detection Link - Highlights if on any detection page */}
          <Link to="/audio-detection" className={linkStyle('/detection')}>
            Detection
          </Link>
          {/* About Link */}
          <Link to="/about" className={linkStyle('/about')}>
            About
          </Link>
          {/* Contact Link */}
          <Link to="/contact" className={linkStyle('/contact')}>
            Contact
          </Link>
        </div>
      </nav>
    </header>
  );
}

export default Header;