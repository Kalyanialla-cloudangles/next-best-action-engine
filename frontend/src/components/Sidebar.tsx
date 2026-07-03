/**
 * Sidebar.tsx — VISUAL LAYER UPGRADED
 * All routes, nav items, and link handlers unchanged.
 * Visual: gradient bg, wider with labels, active state highlight, customer ID chip support.
 */
import { Link, useLocation, useParams } from 'react-router-dom';
import {
  LayoutDashboard,
  Users,
  Sparkles,
  X,
  LogOut,
} from 'lucide-react';
import { toast } from 'react-toastify';
import { useAuth } from '../context/AuthContext';

// Removed: Calendar, Alerts, Reports, Settings
const navItems = [
  { path: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/customers', label: 'Customers',       icon: Users           },
];

interface Props {
  rmName?: string;
  rmInitials?: string;
  onClose?: () => void;
}

export default function Sidebar({ rmName = 'RM User', rmInitials = 'RU', onClose }: Props) {
  const location = useLocation();
  // Pull customerId from URL if on a workspace route — display as chip (visual only)
  const params = useParams<{ customerId?: string }>();
  const customerId = params.customerId ?? null;
  const { logout } = useAuth();

  return (
    <aside
      className="w-[240px] min-w-[240px] h-full min-h-screen flex flex-col text-white select-none"
      style={{
        background: 'linear-gradient(180deg, #0F1B2D 0%, #0A1628 60%, #061020 100%)',
        borderRight: '1px solid rgba(37,99,235,0.12)',
      }}
    >
      {/* ── Logo ─────────────────────────────────────────────────────── */}
      <div className="px-4 pt-6 pb-5 flex items-center justify-between"
           style={{ borderBottom: '1px solid rgba(255,255,255,0.07)' }}>
        <Link to="/dashboard" className="flex items-center gap-3" onClick={onClose}>
          <div
            className="w-9 h-9 rounded-xl flex items-center justify-center shrink-0"
            style={{ background: 'linear-gradient(135deg,#2563EB,#1E40AF)' }}
          >
            <Sparkles size={17} className="text-white" />
          </div>
          <span className="font-bold text-[15px] tracking-tight text-white">NBA Banking</span>
        </Link>
        {onClose && (
          <button onClick={onClose} className="lg:hidden text-white/40 hover:text-white ml-1 p-1">
            <X size={17} />
          </button>
        )}
      </div>

      {/* ── Customer ID chip — shown when on a workspace route ────────── */}
      {customerId && (
        <div className="mx-4 mt-3 mb-1 px-3 py-1.5 rounded-lg flex items-center gap-2"
             style={{ background: 'rgba(37,99,235,0.12)', border: '1px solid rgba(37,99,235,0.2)' }}>
          <span className="text-[10px] text-blue-400 font-semibold uppercase tracking-widest">Customer</span>
          <span className="text-[11px] font-bold text-blue-200 font-mono ml-auto">{customerId}</span>
        </div>
      )}

      {/* ── Nav items ────────────────────────────────────────────────── */}
      <nav className="flex-1 px-4 py-4 overflow-y-auto" style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
        {navItems.map((item) => {
          const Icon     = item.icon;
          const isActive = location.pathname === item.path || location.pathname.startsWith(item.path + '/');
          return (
            <Link
              key={item.path}
              to={item.path}
              onClick={onClose}
              className="flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium transition-all duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
              style={
                isActive
                  ? {
                      background: 'linear-gradient(90deg, rgba(37,99,235,0.25), rgba(37,99,235,0.12))',
                      color: '#93C5FD',
                      borderLeft: '2px solid #2563EB',
                    }
                  : { color: 'rgba(255,255,255,0.5)', borderLeft: '2px solid transparent' }
              }
              onMouseEnter={(e) => {
                if (!isActive) (e.currentTarget as HTMLElement).style.color = 'rgba(255,255,255,0.85)';
              }}
              onMouseLeave={(e) => {
                if (!isActive) (e.currentTarget as HTMLElement).style.color = 'rgba(255,255,255,0.5)';
              }}
            >
              <Icon size={16} className="shrink-0" aria-hidden="true" />
              {item.label}
            </Link>
          );
        })}
      </nav>

      {/* ── User card ────────────────────────────────────────────────── */}
      <div className="px-4 mt-auto" style={{ borderTop: '1px solid rgba(255,255,255,0.07)', padding: '12px 16px 12px 16px' }}>
        <div
          className="flex items-center gap-3 p-2.5 rounded-xl transition-colors cursor-default"
          style={{ background: 'rgba(255,255,255,0.04)' }}
        >
          <div
            className="w-9 h-9 rounded-full flex items-center justify-center text-xs font-bold shrink-0"
            style={{ background: 'linear-gradient(135deg,#2563EB,#7C3AED)' }}
          >
            {rmInitials}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-semibold truncate text-white">{rmName}</p>
            <p className="text-[10px] truncate" style={{ color: 'rgba(255,255,255,0.4)' }}>
              Relationship Manager
            </p>
          </div>
          {/* AI Ready badge */}
          <span
            className="text-[9px] font-bold px-1.5 py-0.5 rounded-full shrink-0"
            style={{ background: 'rgba(74,222,128,0.15)', color: '#4ADE80', border: '1px solid rgba(74,222,128,0.25)' }}
          >
            AI
          </span>
        </div>
        {/* Logout button */}
        <button
          onClick={() => {
            logout();
            toast.info('You have been signed out.', {
              position: 'top-center',
              autoClose: 2500,
              theme: 'dark',
            });
          }}
          className="mt-2 w-full flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-medium transition-all duration-150"
          style={{ color: 'rgba(255,255,255,0.4)', background: 'transparent' }}
          onMouseEnter={(e) => {
            (e.currentTarget as HTMLElement).style.background = 'rgba(239,68,68,0.1)';
            (e.currentTarget as HTMLElement).style.color = '#FCA5A5';
          }}
          onMouseLeave={(e) => {
            (e.currentTarget as HTMLElement).style.background = 'transparent';
            (e.currentTarget as HTMLElement).style.color = 'rgba(255,255,255,0.4)';
          }}
        >
          <LogOut size={13} className="shrink-0" />
          Sign Out
        </button>
      </div>
    </aside>
  );
}
