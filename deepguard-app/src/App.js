import React, { useState } from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';

// Import shared layout components
import Header from './components/Header';
import Footer from './components/Footer';
import UploadModal from './components/UploadModal';

// Import our pages
import HomePage from './pages/HomePage';
import AudioDetectionPage from './pages/AudioDetectionPage';
import ImageDetectionPage from './pages/ImageDetectionPage';
import VideoDetectionPage from './pages/VideoDetectionPage';
import ContactPage from './pages/ContactPage';
import AboutPage from './pages/AboutPage';
// Placeholder Components for new navigation links
const PlaceholderPage = () => <div className="min-h-screen text-white flex items-center justify-center text-3xl">Coming Soon!</div>;

function App() {
  const [isModalOpen, setIsModalOpen] = useState(false);
  const openModal = () => setIsModalOpen(true);
  const closeModal = () => setIsModalOpen(false);

  return (
    <BrowserRouter>
      <div className="min-h-screen">
        <Header />
        
        <Routes>
          <Route path="/" element={<HomePage openModal={openModal} />} />
          <Route path="/audio-detection" element={<AudioDetectionPage />} />
          <Route path="/image-detection" element={<ImageDetectionPage />} />
          <Route path="/video-detection" element={<VideoDetectionPage />} />
          {/* New Routes for Header Navigation */}
          <Route path="/about" element={<AboutPage />} /> 
          <Route path="/contact" element={<ContactPage />} />
        </Routes>
        
        <Footer />
        
        <UploadModal isOpen={isModalOpen} onClose={closeModal} />
      </div>
    </BrowserRouter>
  );
}

export default App;