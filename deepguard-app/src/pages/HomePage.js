// Replace your HomePage.js with this:
import React from 'react';
import Hero from '../components/Hero';
import DetectionTypes from '../components/DetectionTypes';
import Features from '../components/Features';

const HomePage = ({ openModal }) => { // Accept prop
  return (
    <main>
      <Hero onStartDetection={openModal} /> {/* Pass prop to Hero */}
      <DetectionTypes />
      <Features />
    </main>
  );
}

export default HomePage;