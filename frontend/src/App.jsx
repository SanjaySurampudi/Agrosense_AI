import { Navigate, Route, Routes } from 'react-router-dom';
import { useAuth } from './context/AuthContext';
import DashboardLayout from './layouts/DashboardLayout';
import Loading from './components/Loading';

import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import LiveMonitoring from './pages/LiveMonitoring';
import AIAnalysis from './pages/AIAnalysis';
import Recommendations from './pages/Recommendations';
import CropManagement from './pages/CropManagement';
import ManualAnalysis from './pages/ManualAnalysis';
import History from './pages/History';
import GovernmentSchemes from './pages/GovernmentSchemes';
import AuditSecurity from './pages/AuditSecurity';
import Settings from './pages/Settings';

function ProtectedRoute({ children }) {
  const { isAuthenticated, loading } = useAuth();
  if (loading) return <Loading message="Verifying AgroSense session..." />;
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login portalMode="farmer" />} />
      <Route path="/agrosense/preadmin" element={<Login portalMode="preadmin" />} />
      <Route path="/agrosense/admin" element={<Login portalMode="admin" />} />
      <Route path="/register" element={<Register />} />

      <Route
        element={
          <ProtectedRoute>
            <DashboardLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/live-monitoring" element={<LiveMonitoring />} />
        <Route path="/ai-analysis" element={<AIAnalysis />} />
        <Route path="/recommendations" element={<Recommendations />} />
        <Route path="/crops" element={<CropManagement />} />
        <Route path="/manual-analysis" element={<ManualAnalysis />} />
        <Route path="/history" element={<History />} />
        <Route path="/schemes" element={<GovernmentSchemes />} />
        <Route path="/audit-security" element={<AuditSecurity />} />
        <Route path="/settings" element={<Settings />} />
      </Route>

      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}
