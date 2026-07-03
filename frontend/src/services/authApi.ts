/**
 * authApi.ts — Authentication API calls (new file, does not modify nbaApi.ts)
 */
import axios from 'axios';

const authApi = axios.create({
  baseURL: '/api/v1/auth',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
});

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: {
    id: number;
    email: string;
    full_name: string;
    role: string;
  };
}

export interface UserInfo {
  id: number;
  email: string;
  full_name: string;
  role: string;
}

export async function loginUser(email: string, password: string): Promise<LoginResponse> {
  const { data } = await authApi.post<LoginResponse>('/login', { email, password });
  return data;
}

export async function logoutUser(refreshToken: string): Promise<void> {
  await authApi.post('/logout', { refresh_token: refreshToken });
}

export async function refreshAccessToken(refreshToken: string): Promise<{ access_token: string }> {
  const { data } = await authApi.post<{ access_token: string }>('/refresh', {
    refresh_token: refreshToken,
  });
  return data;
}

export async function getCurrentUser(token: string): Promise<UserInfo> {
  const { data } = await authApi.get<UserInfo>('/me', {
    headers: { Authorization: `Bearer ${token}` },
  });
  return data;
}

export interface SignupPayload {
  full_name: string;
  email: string;
  password: string;
  role?: string;
  department?: string;
}

export async function signupUser(payload: SignupPayload): Promise<LoginResponse> {
  const { data } = await authApi.post<LoginResponse>('/signup', payload);
  return data;
}
