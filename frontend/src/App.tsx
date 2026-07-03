import { useState } from 'react';
import { Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { Menu } from 'lucide-react';
import Dashboard from './pages/Dashboard';
import Customers from './pages/Customers';
import RMWorkspace from './pages/RMWorkspace';
import WorkspaceAnalysis from './pages/WorkspaceAnalysis';
import Login from './pages/Login';
import Sidebar from './components/Sidebar';
import DashboardHeader from './components/DashboardHeader';
import ProtectedRoute from './components/ProtectedRoute';
import { useAuth } from './context/AuthContext';

export default function App() {
  const location = useLocation();
  const isDashboard = location.pathname === '/dashboard' || location.pathname === '/';
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { user } = useAuth();

  // Derive display name from authenticated user (falls back to hardcoded defaults)
  const rmName = user?.full_name ?? 'Priya Mehta';
  const rmInitials = user?.full_name
    ? user.full_name.split(' ').map((n) => n[0]).join('').slice(0, 2).toUpperCase()
    : 'PM';
  const rmFirstName = user?.full_name?.split(' ')[0] ?? 'Priya';

  return (
    <Routes>
      {/* Public routes — Login & Signup (same component, mode toggled internally) */}
      <Route path="/login" element={<Login />} />
      <Route path="/signup" element={<Login />} />

      {/* Protected routes — wrapped in ProtectedRoute */}
      <Route element={<ProtectedRoute />}>
        <Route
          path="/*"
          element={
            <div className="flex h-screen overflow-hidden bg-surface">
              {/* Mobile overlay */}
              {sidebarOpen && (
                <div
                  className="fixed inset-0 z-40 bg-black/40 lg:hidden"
                  onClick={() => setSidebarOpen(false)}
                />
              )}

              {/* Sidebar — fixed height, never scrolls */}
              <div
                className={`fixed inset-y-0 left-0 z-50 lg:relative lg:z-auto transition-transform duration-200 ${sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}`}
                style={{ height: '100vh', overflowY: 'hidden', flexShrink: 0 }}
              >
                <Sidebar rmName={rmName} rmInitials={rmInitials} onClose={() => setSidebarOpen(false)} />
              </div>

              {/* Main content — only this scrolls */}
              <div className="flex-1 flex flex-col min-w-0 h-screen overflow-y-auto">
                {/* Mobile top bar */}
                <div className="lg:hidden flex items-center gap-3 px-4 py-3 bg-brand-dark border-b border-white/10 sticky top-0 z-10">
                  <button
                    onClick={() => setSidebarOpen(true)}
                    className="text-white p-1"
                    aria-label="Open menu"
                  >
                    <Menu size={22} />
                  </button>
                  <span className="text-white font-semibold text-sm">NBA Banking</span>
                </div>

                {/* Dashboard header only on dashboard route — sticky within scroll area */}
                {isDashboard && (
                  <div className="sticky top-0 z-10">
                    <DashboardHeader rmFirstName={rmFirstName} />
                  </div>
                )}

                <main className="flex-1 p-6 overflow-visible">
                  <Routes>
                    <Route path="/" element={<Navigate to="/dashboard" replace />} />
                    <Route path="/dashboard" element={<Dashboard />} />
                    <Route path="/customers" element={<Customers />} />
                    <Route path="/workspace/:customerId" element={<RMWorkspace />} />
                    <Route path="/workspace/:customerId/analysis" element={<WorkspaceAnalysis />} />
                  </Routes>
                </main>
              </div>
            </div>
          }
        />
      </Route>
    </Routes>
  );
}
