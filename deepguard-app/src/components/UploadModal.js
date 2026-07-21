import React, { Fragment } from 'react';
import { Dialog, Transition } from '@headlessui/react';
import { FiUploadCloud, FiX } from 'react-icons/fi';

// 'isOpen' and 'onClose' will be passed in as props from App.js
const UploadModal = ({ isOpen, onClose }) => {
  return (
    // 'Transition' handles the fade-in/out animations
    <Transition appear show={isOpen} as={Fragment}>
      <Dialog as="div" className="relative z-50" onClose={onClose}>
        {/* The backdrop (the dark, semi-transparent background) */}
        <Transition.Child
          as={Fragment}
          enter="ease-out duration-300"
          enterFrom="opacity-0"
          enterTo="opacity-100"
          leave="ease-in duration-200"
          leaveFrom="opacity-100"
          leaveTo="opacity-0"
        >
          <div className="fixed inset-0 bg-black/60" /> 
        </Transition.Child>

        {/* Full-screen container to center the modal */}
        <div className="fixed inset-0 overflow-y-auto">
          <div className="flex min-h-full items-center justify-center p-4 text-center">
            
            {/* The modal panel itself */}
            <Transition.Child
              as={Fragment}
              enter="ease-out duration-300"
              enterFrom="opacity-0 scale-95"
              enterTo="opacity-100 scale-100"
              leave="ease-in duration-200"
              leaveFrom="opacity-100 scale-100"
              leaveTo="opacity-0 scale-95"
            >
              <Dialog.Panel 
                className="w-full max-w-2xl transform overflow-hidden rounded-2xl 
                           bg-gray-800 border border-gray-700 p-8 text-left 
                           align-middle shadow-xl transition-all"
              >
                {/* Modal Header */}
                <div className="flex justify-between items-center">
                  <Dialog.Title
                    as="h3"
                    className="text-2xl font-bold leading-6 text-white"
                  >
                    Upload Your Media
                  </Dialog.Title>
                  <button
                    type="button"
                    className="p-2 rounded-full text-gray-400 hover:bg-gray-700 hover:text-white"
                    onClick={onClose}
                  >
                    <FiX className="h-6 w-6" />
                  </button>
                </div>
                
                {/* File Dropzone */}
                <div className="mt-6">
                  <div 
                    className="flex justify-center items-center w-full h-64
                               border-2 border-dashed border-gray-600 rounded-xl
                               bg-gray-800/50 hover:border-gray-500 hover:bg-gray-700/50
                               transition-colors duration-300 cursor-pointer"
                  >
                    <div className="text-center">
                      <FiUploadCloud className="mx-auto h-16 w-16 text-gray-500" />
                      <p className="mt-4 text-lg font-medium text-white">
                        Drag & drop your file here
                      </p>
                      <p className="mt-1 text-sm text-gray-400">
                        or <span className="font-medium text-blue-400">browse to upload</span>
                      </p>
                      <p className="mt-4 text-xs text-gray-500">
                        Supports MP4, MOV, AVI, MP3, WAV, JPG, PNG, etc.
                      </p>
                    </div>
                    {/* We'll add the <input type="file"> later for functionality */}
                  </div>
                </div>

                {/* Action Buttons */}
                <div className="mt-8 flex justify-end space-x-4">
                  <button
                    type="button"
                    className="px-6 py-2.5 rounded-lg text-sm font-medium text-gray-300
                               hover:bg-gray-700"
                    onClick={onClose}
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    className="px-6 py-2.5 rounded-lg text-sm font-medium text-white 
                               bg-blue-600 hover:bg-blue-700
                               shadow-lg shadow-blue-500/30"
                  >
                    Analyze File
                  </button>
                </div>
              </Dialog.Panel>
            </Transition.Child>
          </div>
        </div>
      </Dialog>
    </Transition>
  );
};

export default UploadModal;