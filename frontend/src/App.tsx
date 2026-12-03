import React, { useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AppProvider, useApp } from './context/AppContext';
import Navbar from './components/Navbar';
import DisclaimerBanner from './components/DisclaimerBanner';
import LandingPage from './pages/LandingPage';
import PatientPage from './pages/PatientPage';
import HistoryPage from './pages/HistoryPage';
import ProvidersPage from './pages/ProvidersPage';
import AdminDashboard from './pages/AdminDashboard';
import ImageAnalysisPage from './pages/ImageAnalysisPage';

function ProtectedRoute({ children, role }: { children: React.ReactNode; role?: string }) {
  const { user } = useApp();
  if (!user) return <Navigate to="/" replace />;
  if (role && user.role !== role) {
    return <Navigate to={user.role === 'admin' ? '/admin' : '/patient'} replace />;
  }
  return <>{children}</>;
}

function AppShell() {
  const { lang } = useApp();
  const isRtl = lang === 'ar';

  useEffect(() => {
    document.documentElement.dir = isRtl ? 'rtl' : 'ltr';
    document.documentElement.lang = lang;
  }, [isRtl, lang]);
  return (
    <div className="app-root" dir={isRtl ? 'rtl' : 'ltr'} lang={lang}>
      <Navbar />
      <main className="main-content">
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/patient" element={<ProtectedRoute><PatientPage /></ProtectedRoute>} />
          <Route path="/patient/history" element={<ProtectedRoute><HistoryPage /></ProtectedRoute>} />
          <Route path="/providers" element={<ProtectedRoute><ProvidersPage /></ProtectedRoute>} />
          <Route path="/images" element={<ProtectedRoute><ImageAnalysisPage /></ProtectedRoute>} />
          <Route path="/admin" element={<ProtectedRoute role="admin"><AdminDashboard /></ProtectedRoute>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      <DisclaimerBanner />
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppProvider>
        <AppShell />
      </AppProvider>
    </BrowserRouter>
  );
}
