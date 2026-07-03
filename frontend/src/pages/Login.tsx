/**
 * Login.tsx — Combined Login + Sign Up page.
 * - Toast notifications for login / signup / errors
 * - Removed: security badge, default-credentials hint, Role field
 * - Signup → Login → Dashboard flow
 */
import { useState, FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'react-toastify';
import {
  Eye, EyeOff, Sparkles, AlertCircle, Loader2, UserPlus, LogIn,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

type Mode = 'login' | 'signup';

const baseInput =
  'w-full px-4 py-3 rounded-xl text-sm text-white placeholder-white/25 outline-none transition-all';
const borderNormal = '1px solid rgba(255,255,255,0.1)';
const borderFocus  = '1px solid rgba(37,99,235,0.7)';
const borderError  = '1px solid rgba(239,68,68,0.6)';
const inputBg      = 'rgba(255,255,255,0.06)';

export default function Login() {
  const navigate = useNavigate();
  const { login, signup } = useAuth();

  const [mode, setMode] = useState<Mode>('login');

  const [email,      setEmail]      = useState('');
  const [password,   setPassword]   = useState('');
  const [showPwd,    setShowPwd]    = useState(false);
  const [fullName,   setFullName]   = useState('');
  const [confirmPwd, setConfirmPwd] = useState('');
  const [showCPwd,   setShowCPwd]   = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const [isLoading,  setIsLoading]  = useState(false);
  const [globalError, setGlobalError] = useState('');
  const [errs, setErrs] = useState<Record<string, string>>({});

  const clearAll = () => { setGlobalError(''); setErrs({}); };

  const switchMode = (next: Mode) => {
    clearAll();
    setEmail(''); setPassword(''); setFullName(''); setConfirmPwd('');
    setShowPwd(false); setShowCPwd(false);
    setMode(next);
  };

  const setFieldErr = (field: string, msg: string) =>
    setErrs((prev) => ({ ...prev, [field]: msg }));

  /* ── validation ── */
  const validateLogin = (): boolean => {
    const e: Record<string, string> = {};
    if (!email.trim())                                       e.email    = 'Email is required';
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email))    e.email    = 'Enter a valid email';
    if (!password)                                           e.password = 'Password is required';
    setErrs(e);
    return Object.keys(e).length === 0;
  };

  const validateSignup = (): boolean => {
    const e: Record<string, string> = {};
    if (!fullName.trim())                                    e.fullName   = 'Full name is required';
    else if (fullName.trim().length < 3)                     e.fullName   = 'Name must be at least 3 characters';
    if (!email.trim())                                       e.email      = 'Email is required';
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email))    e.email      = 'Enter a valid email';
    if (!password)                                           e.password   = 'Password is required';
    else if (password.length < 8)                            e.password   = 'Minimum 8 characters required';
    if (!confirmPwd)                                         e.confirmPwd = 'Please confirm your password';
    else if (password !== confirmPwd)                        e.confirmPwd = 'Passwords do not match';
    setErrs(e);
    return Object.keys(e).length === 0;
  };

  /* ── submit ── */
  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    clearAll();

    if (mode === 'login') {
      if (!validateLogin()) return;
      setIsLoading(true);
      try {
        await login(email.trim(), password);
        toast.success('Welcome back! Redirecting to Dashboard…', {
          position: 'top-center',
          autoClose: 2000,
          theme: 'dark',
        });
        setTimeout(() => navigate('/dashboard', { replace: true }), 800);
      } catch (err: any) {
        const msg =
          err?.response?.data?.detail ||
          err?.message ||
          'Invalid email or password. Please try again.';
        setGlobalError(msg);
        toast.error(msg, { position: 'top-center', theme: 'dark' });
      } finally {
        setIsLoading(false);
      }
    } else {
      if (!validateSignup()) return;
      setIsLoading(true);
      try {
        await signup({ full_name: fullName.trim(), email: email.trim(), password, role: 'RM' });
        toast.success('Account created! Please sign in with your new credentials.', {
          position: 'top-center',
          autoClose: 4000,
          theme: 'dark',
        });
        setPassword(''); setConfirmPwd(''); setFullName('');
        setMode('login');
      } catch (err: any) {
        const detail = err?.response?.data?.detail || err?.message || '';
        const isConflict =
          detail.toLowerCase().includes('already exists') ||
          detail.toLowerCase().includes('conflict') ||
          err?.response?.status === 409;
        const msg = isConflict
          ? 'This email is already registered. Please log in instead.'
          : detail || 'Sign up failed. Please try again.';
        setGlobalError(msg);
        toast.error(msg, { position: 'top-center', theme: 'dark' });
      } finally {
        setIsLoading(false);
      }
    }
  };

  /* ── render ── */
  return (
    <div
      className="min-h-screen flex items-center justify-center px-4 py-10"
      style={{ background: 'linear-gradient(135deg, #0F1B2D 0%, #0A1628 50%, #061020 100%)' }}
    >
      {/* Blobs */}
      <div className="fixed top-0 right-0 w-96 h-96 rounded-full opacity-10 pointer-events-none"
        style={{ background: 'radial-gradient(circle,#2563EB 0%,transparent 70%)', transform: 'translate(30%,-30%)' }} />
      <div className="fixed bottom-0 left-0 w-80 h-80 rounded-full opacity-10 pointer-events-none"
        style={{ background: 'radial-gradient(circle,#7C3AED 0%,transparent 70%)', transform: 'translate(-30%,30%)' }} />

      <div className="w-full max-w-md relative">
        <div
          className="rounded-2xl p-8 sm:p-10"
          style={{
            background: 'rgba(255,255,255,0.04)',
            border: '1px solid rgba(255,255,255,0.08)',
            backdropFilter: 'blur(20px)',
            boxShadow: '0 25px 50px rgba(0,0,0,0.5)',
          }}
        >
          {/* Logo */}
          <div className="flex flex-col items-center mb-6">
            <div className="w-14 h-14 rounded-2xl flex items-center justify-center mb-3"
              style={{ background: 'linear-gradient(135deg,#2563EB,#1E40AF)' }}>
              <Sparkles size={26} className="text-white" />
            </div>
            <h1 className="text-2xl font-bold text-white tracking-tight">NBA Banking Workspace</h1>
            <p className="text-xs mt-1" style={{ color: 'rgba(255,255,255,0.4)' }}>
              Employee Portal — Secure Access
            </p>
          </div>

          {/* Tabs */}
          <div className="flex rounded-xl mb-6 p-1"
            style={{ background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.07)' }}>
            {(['login', 'signup'] as Mode[]).map((m) => (
              <button
                key={m} type="button" onClick={() => switchMode(m)}
                className="flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg text-sm font-medium transition-all duration-200"
                style={mode === m
                  ? { background: 'linear-gradient(135deg,#2563EB,#1E40AF)', color: '#fff', boxShadow: '0 2px 8px rgba(37,99,235,0.4)' }
                  : { color: 'rgba(255,255,255,0.4)', background: 'transparent' }}
              >
                {m === 'login' ? <LogIn size={14} /> : <UserPlus size={14} />}
                {m === 'login' ? 'Sign In' : 'Sign Up'}
              </button>
            ))}
          </div>

          {/* Global error banner */}
          {globalError && (
            <div className="flex items-start gap-2 px-3 py-3 rounded-lg mb-5"
              style={{ background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.25)' }}>
              <AlertCircle size={14} className="text-red-400 shrink-0 mt-0.5" />
              <div className="flex-1">
                <p className="text-sm text-red-300">{globalError}</p>
                {globalError.toLowerCase().includes('already registered') && (
                  <button type="button" onClick={() => switchMode('login')}
                    className="text-xs text-blue-400 hover:text-blue-300 mt-1 underline">
                    Go to Sign In →
                  </button>
                )}
              </div>
            </div>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} noValidate className="space-y-4">

            {/* Full name — signup only */}
            {mode === 'signup' && (
              <Field label="Full Name" error={errs.fullName}>
                <input type="text" autoComplete="name" value={fullName}
                  placeholder="e.g. Priya Mehta"
                  onChange={(e) => { setFullName(e.target.value); setFieldErr('fullName', ''); clearAll(); }}
                  className={baseInput}
                  style={{ background: inputBg, border: errs.fullName ? borderError : borderNormal, color: '#fff' }}
                  onFocus={(e) => (e.target.style.border = borderFocus)}
                  onBlur={(e) => (e.target.style.border = errs.fullName ? borderError : borderNormal)}
                  disabled={isLoading} />
              </Field>
            )}

            {/* Email */}
            <Field label="Employee Email" error={errs.email}>
              <input type="email" autoComplete="email" value={email}
                placeholder="you@nba-banking.com"
                onChange={(e) => { setEmail(e.target.value); setFieldErr('email', ''); clearAll(); }}
                className={baseInput}
                style={{ background: inputBg, border: errs.email ? borderError : borderNormal, color: '#fff' }}
                onFocus={(e) => (e.target.style.border = borderFocus)}
                onBlur={(e) => (e.target.style.border = errs.email ? borderError : borderNormal)}
                disabled={isLoading} />
            </Field>

            {/* Password */}
            <Field label="Password" error={errs.password}>
              <div className="relative">
                <input
                  type={showPwd ? 'text' : 'password'}
                  autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                  value={password} placeholder="••••••••"
                  onChange={(e) => { setPassword(e.target.value); setFieldErr('password', ''); clearAll(); }}
                  className={`${baseInput} pr-11`}
                  style={{ background: inputBg, border: errs.password ? borderError : borderNormal, color: '#fff' }}
                  onFocus={(e) => (e.target.style.border = borderFocus)}
                  onBlur={(e) => (e.target.style.border = errs.password ? borderError : borderNormal)}
                  disabled={isLoading} />
                <ToggleEye show={showPwd} onToggle={() => setShowPwd((v) => !v)} />
              </div>
              {mode === 'signup' && !errs.password && (
                <p className="text-[10px] mt-1" style={{ color: 'rgba(255,255,255,0.3)' }}>Minimum 8 characters</p>
              )}
            </Field>

            {/* Confirm password — signup only */}
            {mode === 'signup' && (
              <Field label="Confirm Password" error={errs.confirmPwd}>
                <div className="relative">
                  <input
                    type={showCPwd ? 'text' : 'password'}
                    autoComplete="new-password" value={confirmPwd} placeholder="••••••••"
                    onChange={(e) => { setConfirmPwd(e.target.value); setFieldErr('confirmPwd', ''); clearAll(); }}
                    className={`${baseInput} pr-11`}
                    style={{ background: inputBg, border: errs.confirmPwd ? borderError : borderNormal, color: '#fff' }}
                    onFocus={(e) => (e.target.style.border = borderFocus)}
                    onBlur={(e) => (e.target.style.border = errs.confirmPwd ? borderError : borderNormal)}
                    disabled={isLoading} />
                  <ToggleEye show={showCPwd} onToggle={() => setShowCPwd((v) => !v)} />
                </div>
              </Field>
            )}

            {/* Remember me + Forgot — login only */}
            {mode === 'login' && (
              <div className="flex items-center justify-between pt-1">
                <label className="flex items-center gap-2 cursor-pointer select-none">
                  <div onClick={() => setRememberMe((v) => !v)}
                    className="w-4 h-4 rounded flex items-center justify-center transition-all cursor-pointer shrink-0"
                    style={{
                      background: rememberMe ? '#2563EB' : 'rgba(255,255,255,0.08)',
                      border: rememberMe ? '1px solid #2563EB' : '1px solid rgba(255,255,255,0.2)',
                    }}>
                    {rememberMe && (
                      <svg width="10" height="8" viewBox="0 0 10 8" fill="none">
                        <path d="M1 4L3.5 6.5L9 1" stroke="white" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
                      </svg>
                    )}
                  </div>
                  <span className="text-xs text-white/50">Remember me</span>
                </label>
                <button type="button" className="text-xs text-blue-400 hover:text-blue-300 transition-colors">
                  Forgot Password?
                </button>
              </div>
            )}

            {/* Submit */}
            <button type="submit" disabled={isLoading}
              className="w-full py-3 rounded-xl text-sm font-semibold text-white transition-all duration-150 flex items-center justify-center gap-2 mt-1"
              style={{
                background: isLoading ? 'rgba(37,99,235,0.45)' : 'linear-gradient(135deg,#2563EB,#1E40AF)',
                cursor: isLoading ? 'not-allowed' : 'pointer',
                boxShadow: isLoading ? 'none' : '0 4px 15px rgba(37,99,235,0.35)',
              }}>
              {isLoading ? (
                <><Loader2 size={16} className="animate-spin" />{mode === 'login' ? 'Signing in…' : 'Creating account…'}</>
              ) : (
                <>{mode === 'login' ? <LogIn size={15} /> : <UserPlus size={15} />}{mode === 'login' ? 'Sign In' : 'Create Account'}</>
              )}
            </button>
          </form>

          {/* Footer toggle */}
          <p className="text-center text-xs mt-6" style={{ color: 'rgba(255,255,255,0.35)' }}>
            {mode === 'login' ? (
              <>New employee?{' '}
                <button type="button" onClick={() => switchMode('signup')}
                  className="text-blue-400 hover:text-blue-300 font-medium transition-colors">
                  Create an account →
                </button>
              </>
            ) : (
              <>Already have an account?{' '}
                <button type="button" onClick={() => switchMode('login')}
                  className="text-blue-400 hover:text-blue-300 font-medium transition-colors">
                  Sign in →
                </button>
              </>
            )}
          </p>

          <p className="text-center text-xs mt-3" style={{ color: 'rgba(255,255,255,0.15)' }}>
            © 2024 NBA Banking Workspace · Employee Portal
          </p>
        </div>
      </div>
    </div>
  );
}

/* ── reusable sub-components ── */
function Field({ label, error, children }: { label: string; error?: string; children: React.ReactNode }) {
  return (
    <div>
      <label className="block text-sm font-medium mb-1.5" style={{ color: 'rgba(255,255,255,0.65)' }}>
        {label}
      </label>
      {children}
      {error && <p className="text-xs text-red-400 mt-1">{error}</p>}
    </div>
  );
}

function ToggleEye({ show, onToggle }: { show: boolean; onToggle: () => void }) {
  return (
    <button type="button" onClick={onToggle} tabIndex={-1}
      className="absolute right-3 top-1/2 -translate-y-1/2 transition-colors"
      style={{ color: 'rgba(255,255,255,0.35)' }}
      onMouseEnter={(e) => ((e.currentTarget as HTMLElement).style.color = 'rgba(255,255,255,0.7)')}
      onMouseLeave={(e) => ((e.currentTarget as HTMLElement).style.color = 'rgba(255,255,255,0.35)')}>
      {show ? <EyeOff size={16} /> : <Eye size={16} />}
    </button>
  );
}
