import React from 'react';

function App() {
  return (
    <div className="min-h-screen bg-gray-50 flex flex-col items-center justify-center p-4">
      <div className="max-w-md w-full bg-white rounded-xl shadow-lg p-8 text-center space-y-6">
        <div className="space-y-2">
          <h1 className="text-4xl font-extrabold text-gray-900 tracking-tight">
            RISOLVE
          </h1>
          <p className="text-lg font-medium text-blue-600">
            Context-Aware Payment Risk Resolution Agent
          </p>
        </div>
        
        <div className="py-4 border-y border-gray-100">
          <p className="text-gray-600 italic">
            "From Risk Detection to Risk Resolution."
          </p>
        </div>
        
        <div className="inline-block bg-blue-50 rounded-full px-4 py-2">
          <span className="text-sm font-semibold text-blue-700">
            Phase 0 — Foundation
          </span>
        </div>
      </div>
    </div>
  );
}

export default App;
