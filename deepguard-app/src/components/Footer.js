import React from 'react';
// Import the Shield icon we will use for the logo
import { FiShield } from 'react-icons/fi'; 

const Footer = () => {
  return (
    <footer className="container mx-auto max-w-7xl px-4 py-8 mt-24 border-t border-gray-700/50">
      <div className="flex flex-col md:flex-row justify-between items-center">
        
        {/* Left Side: Logo and Copyright */}
        <div className="flex flex-wrap justify-center items-center gap-x-4 gap-y-2 md:justify-start">
          <div className="flex items-center space-x-3">
            {/* Logo Icon (FiShield) */}
            <div className="p-2 bg-blue-500/20 rounded-lg">
              <FiShield className="text-blue-400 text-xl" /> 
            </div>
            {/* Brand Name */}
            <span className="font-bold text-lg text-white">DeepTruth AI</span> 
          </div>
          {/* Copyright Text */}
          <p className="text-gray-400 text-sm text-center md:text-left">
            &copy; {new Date().getFullYear()} DeepTruth AI. Protecting truth in the digital age.
          </p>
        </div>

        {/* Right Side: Links */}
        <div className="flex items-center space-x-6 mt-4 md:mt-0">
          <a href="#" className="text-sm text-gray-400 hover:text-white transition-colors">
            Privacy Policy
          </a>
          <a href="#" className="text-sm text-gray-400 hover:text-white transition-colors">
            Terms of Service
          </a>
        </div>
        
      </div>
    </footer>
  );
}

export default Footer;