import React from 'react';
import { FiMail, FiSend } from 'react-icons/fi';

const ContactPage = () => {
  return (
    // INCREASED MAX WIDTH: max-w-2xl 
    <main className="container mx-auto max-w-2xl px-4 py-16 min-h-[70vh] text-gray-200">
      
      {/* Centered Icon and Title */}
      <div className="text-center mb-12">
        <div className="flex justify-center mb-4">
          <div className="p-4 rounded-full bg-blue-600/30">
            <FiMail className="text-blue-400 text-3xl" />
          </div>
        </div>
        <h1 className="text-4xl font-bold text-white mb-2">
          Get in Touch
        </h1>
        <p className="text-lg text-gray-400 max-w-md mx-auto">
          We're here to answer your questions about verification, support, and partnerships.
        </p>
      </div>

      {/* --- Contact Form Section (WIDER Card) --- */}
      {/* Increased padding from p-8 to p-10 */}
      <div className="bg-gray-800/80 p-10 rounded-2xl border border-gray-700 shadow-xl shadow-black/30">
        
        <form className="space-y-6"> {/* Increased space-y-5 to space-y-6 */}
          
          <div className="space-y-1">
            <label htmlFor="name" className="text-sm font-medium text-gray-300">Full Name</label>
            <input 
              id="name"
              type="text" 
              placeholder="Your Name" 
              className="w-full p-3 rounded-lg bg-gray-900 border border-gray-700 text-white placeholder-gray-500 focus:ring-blue-500 focus:border-blue-500"
            />
          </div>
          
          <div className="space-y-1">
            <label htmlFor="email" className="text-sm font-medium text-gray-300">Email Address</label>
            <input 
              id="email"
              type="email" 
              placeholder="Your professional email" 
              className="w-full p-3 rounded-lg bg-gray-900 border border-gray-700 text-white placeholder-gray-500 focus:ring-blue-500 focus:border-blue-500"
            />
          </div>
          
          <div className="space-y-1">
            <label htmlFor="subject" className="text-sm font-medium text-gray-300">Subject</label>
            <input 
              id="subject"
              type="text" 
              placeholder="Subject of your message"
              className="w-full p-3 rounded-lg bg-gray-900 border border-gray-700 text-white placeholder-gray-500 focus:ring-blue-500 focus:border-blue-500"
            />
          </div>
          
          <div className="space-y-1">
            <label htmlFor="message" className="text-sm font-medium text-gray-300">Message</label>
            <textarea 
              id="message"
              rows="5"
              placeholder="Type your message here..."
              className="w-full p-3 rounded-lg bg-gray-900 border border-gray-700 text-white placeholder-gray-500 focus:ring-blue-500 focus:border-blue-500"
            ></textarea>
          </div>
          
          <button 
            type="submit" 
            className="w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 rounded-lg transition-colors shadow-lg shadow-blue-500/30 flex items-center justify-center space-x-2"
          >
            <FiSend className="text-lg" />
            <span>Send Message</span>
          </button>
        </form>
      </div>

      {/* Footer/Direct Contact Info */}
      <div className="mt-8 text-center border-t border-gray-700 pt-6">
        <p className="text-gray-400 text-sm">
          Prefer direct contact? Email us at:
          <br />
          <a href="mailto:support@deeptruth.ai" className="text-blue-400 hover:text-blue-300 font-medium transition-colors">
            support@deeptruth.ai
          </a>
        </p>
      </div>

    </main>
  );
};

export default ContactPage;