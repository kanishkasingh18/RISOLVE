import React, { useState, useEffect } from 'react';
import Dashboard from './components/Dashboard';
import { Login } from './components/Login';
import { fetchCurrentUser, clearToken } from './api/auth';
import { setOnUnauthorizedCallback } from './api/api';
import { RealtimeProvider } from './realtime/RealtimeContext';

function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Handle 401 Unauthorized globally
    setOnUnauthorizedCallback(() => {
      setUser(null);
    });

    fetchCurrentUser()
      .then((u) => {
        setUser(u);
      })
      .catch(() => {
        setUser(null);
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);

  const handleLogout = () => {
    clearToken();
    setUser(null);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#F4F8F6] text-[#0F2922] flex flex-col items-center justify-center">
        <div className="w-8 h-8 border-2 border-[#0D5C43] border-t-transparent rounded-full animate-spin mb-3"></div>
        <p className="text-xs font-medium text-[#5A7168]">Verifying operator session...</p>
      </div>
    );
  }

  if (!user) {
    return <Login onLoginSuccess={(loggedInUser) => setUser(loggedInUser)} />;
  }

  return (
    <RealtimeProvider>
      <Dashboard currentUser={user} onLogout={handleLogout} />
    </RealtimeProvider>
  );
}

export default App;
