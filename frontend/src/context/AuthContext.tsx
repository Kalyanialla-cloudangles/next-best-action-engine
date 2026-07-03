/**
 * AuthContext.tsx — JWT authentication context.
 * Add-on layer only. Does not modify any existing component or page.
 */
import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { loginUser, logoutUser, getCurrentUser, refreshAccessToken, signupUser } from '../services/authApi';
import type { UserInfo, SignupPayload } from '../services/authApi';

const ACCESS_TOKEN_KEY = 'nba_access_token';
const REFRESH_TOKEN_KEY = 'nba_refresh_token';

interface AuthContextType {
  user: UserInfo | null;
  token: string | null;
  login: (email: string, password: string) => Promise<void>;
  signup: (payload: SignupPayload) => Promise<void>;
  logout: () => void;
  isAuthenticated: boolean;
  isLoading: boolean;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserInfo | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // On mount: restore session from localStorage
  useEffect(() => {
    const storedToken = localStorage.getItem(ACCESS_TOKEN_KEY);
    const storedRefresh = localStorage.getItem(REFRESH_TOKEN_KEY);

    if (!storedToken && !storedRefresh) {
      setIsLoading(false);
      return;
    }

    const restoreSession = async () => {
      try {
        if (storedToken) {
          const userInfo = await getCurrentUser(storedToken);
          setToken(storedToken);
          setUser(userInfo);
        } else if (storedRefresh) {
          // Access token gone but refresh exists — get a new one
          const { access_token } = await refreshAccessToken(storedRefresh);
          localStorage.setItem(ACCESS_TOKEN_KEY, access_token);
          const userInfo = await getCurrentUser(access_token);
          setToken(access_token);
          setUser(userInfo);
        }
      } catch {
        // Token invalid — clear everything, user will see login
        localStorage.removeItem(ACCESS_TOKEN_KEY);
        localStorage.removeItem(REFRESH_TOKEN_KEY);
      } finally {
        setIsLoading(false);
      }
    };

    restoreSession();
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const response = await loginUser(email, password);
    localStorage.setItem(ACCESS_TOKEN_KEY, response.access_token);
    localStorage.setItem(REFRESH_TOKEN_KEY, response.refresh_token);
    setToken(response.access_token);
    setUser(response.user);
  }, []);

  const signup = useCallback(async (payload: SignupPayload) => {
    const response = await signupUser(payload);
    localStorage.setItem(ACCESS_TOKEN_KEY, response.access_token);
    localStorage.setItem(REFRESH_TOKEN_KEY, response.refresh_token);
    setToken(response.access_token);
    setUser(response.user);
  }, []);

  const logout = useCallback(() => {
    const refreshToken = localStorage.getItem(REFRESH_TOKEN_KEY);
    if (refreshToken) {
      logoutUser(refreshToken).catch(() => {});
    }
    localStorage.removeItem(ACCESS_TOKEN_KEY);
    localStorage.removeItem(REFRESH_TOKEN_KEY);
    setToken(null);
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        login,
        signup,
        logout,
        isAuthenticated: !!token && !!user,
        isLoading,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextType {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within <AuthProvider>');
  return ctx;
}
