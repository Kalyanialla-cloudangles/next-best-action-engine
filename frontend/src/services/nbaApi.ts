import axios from 'axios';
import type {
  ConversionMetrics,
  OutcomeEntry,
  WorkspaceResponse,
  DashboardStats,
  RecentRecommendation,
  CustomersResponse,
  ActionLogEntry,
} from '../types/workspace';

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 360000,
  headers: { 'Content-Type': 'application/json' },
});

// ── Request interceptor: attach Authorization header ────────────────────────
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('nba_access_token');
  if (token) {
    config.headers['Authorization'] = `Bearer ${token}`;
  }
  return config;
});

// ── Response interceptor: handle 401 → try refresh → retry once ────────────
let _isRefreshing = false;
let _failedQueue: Array<{ resolve: (v: string) => void; reject: (e: unknown) => void }> = [];

function processQueue(error: unknown, token: string | null) {
  _failedQueue.forEach((p) => {
    if (error) p.reject(error);
    else p.resolve(token as string);
  });
  _failedQueue = [];
}

api.interceptors.response.use(
  (res) => res,
  async (err) => {
    const originalRequest = err.config;

    if (err.response?.status === 401 && !originalRequest._retry) {
      const refreshToken = localStorage.getItem('nba_refresh_token');

      if (!refreshToken) {
        // No refresh token — redirect to login
        localStorage.removeItem('nba_access_token');
        localStorage.removeItem('nba_refresh_token');
        window.location.href = '/login';
        return Promise.reject(err);
      }

      if (_isRefreshing) {
        return new Promise((resolve, reject) => {
          _failedQueue.push({ resolve, reject });
        }).then((token) => {
          originalRequest.headers['Authorization'] = `Bearer ${token}`;
          return api(originalRequest);
        });
      }

      originalRequest._retry = true;
      _isRefreshing = true;

      try {
        const { data } = await axios.post('/api/v1/auth/refresh', {
          refresh_token: refreshToken,
        });
        const newToken = data.access_token;
        localStorage.setItem('nba_access_token', newToken);
        api.defaults.headers.common['Authorization'] = `Bearer ${newToken}`;
        processQueue(null, newToken);
        originalRequest.headers['Authorization'] = `Bearer ${newToken}`;
        return api(originalRequest);
      } catch (refreshErr) {
        processQueue(refreshErr, null);
        localStorage.removeItem('nba_access_token');
        localStorage.removeItem('nba_refresh_token');
        window.location.href = '/login';
        return Promise.reject(refreshErr);
      } finally {
        _isRefreshing = false;
      }
    }

    const message =
      err.response?.data?.detail ||
      err.response?.data?.message ||
      err.message ||
      'An unexpected error occurred';
    return Promise.reject(new Error(message));
  }
);

export async function fetchWorkspace(customerId: string): Promise<WorkspaceResponse> {
  const { data } = await api.get<WorkspaceResponse>(`/nba/workspace/${customerId}`);
  return data;
}

export async function fetchCustomerFeatures(customerId: string): Promise<Record<string, unknown>> {
  const { data } = await api.get(`/features/${customerId}`);
  return data;
}

export async function fetchCustomerScores(customerId: string): Promise<Record<string, number>> {
  const { data } = await api.get(`/score/${customerId}`);
  return data.model_scores ?? data;
}

export async function fetchNbaRecommendation(customerId: string) {
  const { data } = await api.get(`/nba/recommendation/${customerId}`);
  return data;
}

export async function fetchDashboardStats(): Promise<DashboardStats> {
  const { data } = await api.get<DashboardStats>('/dashboard/stats');
  return data;
}

export async function fetchRecentRecommendations(): Promise<RecentRecommendation[]> {
  const { data } = await api.get<RecentRecommendation[]>('/dashboard/recent');
  return data;
}

export async function fetchCustomers(params?: {
  search?: string;
  segment?: string;
  risk?: string;
  limit?: number;
  offset?: number;
}): Promise<CustomersResponse> {
  const query: Record<string, string | number> = {};
  if (params?.search) query.search = params.search;
  if (params?.segment) query.segment = params.segment;
  if (params?.risk) query.risk = params.risk;
  if (params?.limit !== undefined) query.limit = params.limit;
  if (params?.offset !== undefined) query.offset = params.offset;
  const { data } = await api.get<CustomersResponse>('/customers', { params: query });
  return data;
}

export async function createAction(customerId: string, actionType: string, notes?: string): Promise<ActionLogEntry> {
  const { data } = await api.post<ActionLogEntry>('/actions', {
    customer_id: customerId,
    action_type: actionType,
    notes: notes ?? '',
  });
  return data;
}

export async function fetchActions(customerId: string): Promise<ActionLogEntry[]> {
  const { data } = await api.get<ActionLogEntry[]>(`/actions/${customerId}`);
  return data;
}

export async function invalidateCache(customerId: string): Promise<void> {
  await api.post(`/cache/invalidate/${customerId}`);
}

export async function fetchCustomerOutcomes(customerId: string): Promise<OutcomeEntry[]> {
  const { data } = await api.get<OutcomeEntry[]>(`/outcomes/customer/${customerId}`);
  return data;
}

export async function updateOutcome(
  outcomeId: string,
  status: string,
  revenue?: number,
): Promise<OutcomeEntry> {
  const payload: Record<string, unknown> = { status };
  if (revenue !== undefined) payload.revenue_generated = revenue;
  const { data } = await api.put<OutcomeEntry>(`/outcomes/${outcomeId}`, payload);
  return data;
}

export async function fetchAgentAnalysis(customerId: string): Promise<Record<string, any>> {
  const { data } = await api.post(`/agent-analysis/${customerId}`);
  return data;
}

export async function fetchConversionMetrics(): Promise<ConversionMetrics> {
  const { data } = await api.get<ConversionMetrics>('/dashboard/conversions');
  return data;
}

export default api;
