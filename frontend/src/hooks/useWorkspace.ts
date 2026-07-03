import { useState, useEffect, useCallback } from 'react';
import type { WorkspaceResponse } from '../types/workspace';
import { fetchWorkspace } from '../services/nbaApi';

interface UseWorkspaceResult {
  data: WorkspaceResponse | null;
  loading: boolean;
  error: string | null;
  refetch: () => void;
}

export function useWorkspace(customerId: string | null): UseWorkspaceResult {
  const [data, setData] = useState<WorkspaceResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!customerId) return;
    setLoading(true);
    setError(null);
    try {
      const result = await fetchWorkspace(customerId);
      setData(result);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to load workspace';
      setError(message);
      setData(null);
    } finally {
      setLoading(false);
    }
  }, [customerId]);

  useEffect(() => {
    load();
  }, [load]);

  return { data, loading, error, refetch: load };
}
