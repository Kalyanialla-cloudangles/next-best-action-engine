import { useState, useEffect, useMemo, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, ChevronRight, ChevronLeft, ChevronsLeft, ChevronsRight, ArrowUpDown, Loader2, AlertCircle, Filter } from 'lucide-react';
import * as nbaApi from '../services/nbaApi';
import type { CustomerRow, CustomersResponse } from '../types/workspace';

const SEGMENTS = ['', 'Mass', 'Mass Affluent', 'Affluent', 'Premium'];
const RISKS = ['', 'Low', 'Medium', 'High'];
const PAGE_SIZES = [10, 25, 50, 100];

const riskStyles: Record<string, string> = {
  Low: 'bg-emerald-50 text-emerald-700',
  Medium: 'bg-amber-50 text-amber-700',
  High: 'bg-red-50 text-red-700',
};

const valueStyles: Record<string, string> = {
  Premium: 'text-purple-700',
  High: 'text-nba-600',
  Medium: 'text-amber-700',
  Standard: 'text-slate-600',
  Low: 'text-slate-500',
};

const selectClass = 'px-3 py-2 bg-white border border-surface-border rounded-lg text-sm text-[#1a1d23] focus:outline-none focus:ring-2 focus:ring-nba-500/20 focus:border-nba-500 transition-colors';

const btnClass = 'inline-flex items-center justify-center w-9 h-9 rounded-lg border border-surface-border text-surface-muted hover:text-[#1a1d23] hover:bg-surface-hover transition-colors disabled:opacity-30 disabled:pointer-events-none';

export default function Customers() {
  const navigate = useNavigate();
  const [customers, setCustomers] = useState<CustomerRow[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [segmentFilter, setSegmentFilter] = useState('');
  const [riskFilter, setRiskFilter] = useState('');
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [sortField, setSortField] = useState<keyof CustomerRow | null>(null);
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc');

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  const loadPage = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const offset = (page - 1) * pageSize;
      const data: CustomersResponse = await nbaApi.fetchCustomers({
        search: search || undefined,
        segment: segmentFilter || undefined,
        risk: riskFilter || undefined,
        limit: pageSize,
        offset,
      });
      setCustomers(data.customers ?? []);
      setTotal(data.total ?? 0);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load customers');
      setCustomers([]);
    } finally {
      setLoading(false);
    }
  }, [page, pageSize, search, segmentFilter, riskFilter]);

  useEffect(() => {
    const debounce = setTimeout(loadPage, search ? 300 : 150);
    return () => clearTimeout(debounce);
  }, [loadPage]);

  useEffect(() => {
    setPage(1);
  }, [search, segmentFilter, riskFilter, pageSize]);

  const filtered = useMemo(() => {
    let list = customers;
    if (sortField) {
      list = [...list].sort((a, b) => {
        const aVal = String(a[sortField] ?? '');
        const bVal = String(b[sortField] ?? '');
        const cmp = aVal.localeCompare(bVal, undefined, { numeric: true });
        return sortDir === 'asc' ? cmp : -cmp;
      });
    }
    return list;
  }, [customers, sortField, sortDir]);

  const toggleSort = (field: keyof CustomerRow) => {
    if (sortField === field) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortField(field);
      setSortDir('asc');
    }
  };

  const goToPage = (p: number) => {
    setPage(Math.max(1, Math.min(p, totalPages)));
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-[#1a1d23]">Customers</h1>
          <p className="text-sm text-surface-muted mt-1">
            {total > 0 ? `${total} customers found` : 'Select a customer to open the RM Workspace'}
          </p>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px] max-w-sm">
          <Search size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-surface-muted" />
          <input
            type="text"
            placeholder="Search by name, ID, or segment..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-10 pr-4 py-2.5 bg-white border border-surface-border rounded-lg text-sm text-[#1a1d23] placeholder-surface-muted focus:outline-none focus:ring-2 focus:ring-nba-500/20 focus:border-nba-500 transition-colors"
          />
        </div>
        <div className="flex items-center gap-2">
          <Filter size={14} className="text-surface-muted" />
          <select
            value={segmentFilter}
            onChange={(e) => setSegmentFilter(e.target.value)}
            className={selectClass}
          >
            <option value="">All Segments</option>
            {SEGMENTS.filter(Boolean).map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <select
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className={selectClass}
          >
            <option value="">All Risk Levels</option>
            {RISKS.filter(Boolean).map((r) => (
              <option key={r} value={r}>{r}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-surface-muted uppercase tracking-wider bg-surface-hover">
                <th className="px-5 py-3.5 font-medium cursor-pointer select-none" onClick={() => toggleSort('customer_id')}>
                  <span className="inline-flex items-center gap-1">ID <ArrowUpDown size={12} /></span>
                </th>
                <th className="px-5 py-3.5 font-medium cursor-pointer select-none" onClick={() => toggleSort('name')}>
                  <span className="inline-flex items-center gap-1">Name <ArrowUpDown size={12} /></span>
                </th>
                <th className="px-5 py-3.5 font-medium cursor-pointer select-none" onClick={() => toggleSort('segment')}>
                  <span className="inline-flex items-center gap-1">Segment <ArrowUpDown size={12} /></span>
                </th>
                <th className="px-5 py-3.5 font-medium">Value</th>
                <th className="px-5 py-3.5 font-medium cursor-pointer select-none" onClick={() => toggleSort('risk')}>
                  <span className="inline-flex items-center gap-1">Risk <ArrowUpDown size={12} /></span>
                </th>
                <th className="px-5 py-3.5 font-medium">Products</th>
                <th className="px-5 py-3.5"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-border">
              {loading && (
                <tr>
                  <td colSpan={7} className="px-5 py-8 text-center text-sm text-surface-muted">
                    <div className="flex items-center justify-center gap-2">
                      <Loader2 size={16} className="animate-spin" />
                      Loading customers...
                    </div>
                  </td>
                </tr>
              )}
              {error && (
                <tr>
                  <td colSpan={7} className="px-5 py-8 text-center text-sm text-red-500">
                    <div className="flex items-center justify-center gap-2">
                      <AlertCircle size={16} />
                      {error}
                    </div>
                  </td>
                </tr>
              )}
              {!loading && !error && filtered.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-5 py-8 text-center text-sm text-surface-muted">
                    <div className="flex flex-col items-center gap-2">
                      <Search size={20} className="text-surface-muted/50" />
                      <span>{search || segmentFilter || riskFilter ? 'No customers match your filters' : 'No customers found.'}</span>
                    </div>
                  </td>
                </tr>
              )}
              {!loading && filtered.map((customer) => (
                <tr
                  key={customer.customer_id}
                  className="hover:bg-surface-hover transition-colors cursor-pointer"
                  onClick={() => navigate(`/workspace/${customer.customer_id}`)}
                >
                  <td className="px-5 py-3.5 font-mono text-xs text-surface-muted">{customer.customer_id}</td>
                  <td className="px-5 py-3.5 font-semibold text-[#1a1d23]">
                    {customer.name}
                  </td>
                  <td className="px-5 py-3.5">{customer.segment}</td>
                  <td className={`px-5 py-3.5 font-medium ${valueStyles[customer.relationship_value] || ''}`}>
                    {customer.relationship_value}
                  </td>
                  <td className="px-5 py-3.5">
                    <span className={`inline-flex px-2 py-0.5 rounded text-xs font-semibold ${riskStyles[customer.risk] || 'bg-slate-50 text-slate-600'}`}>
                      {customer.risk}
                    </span>
                  </td>
                  <td className="px-5 py-3.5 font-medium text-[#1a1d23]">{customer.product_count}</td>
                  <td className="px-5 py-3.5">
                    <ChevronRight size={16} className="text-surface-muted" />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {total > 0 && (
          <div className="flex flex-wrap items-center justify-between gap-4 px-5 py-3.5 border-t border-surface-border">
            <div className="flex items-center gap-2 text-sm text-surface-muted">
              <span>Rows per page:</span>
              <select
                value={pageSize}
                onChange={(e) => setPageSize(Number(e.target.value))}
                className="px-2 py-1 bg-white border border-surface-border rounded text-sm text-[#1a1d23] focus:outline-none focus:ring-2 focus:ring-nba-500/20"
              >
                {PAGE_SIZES.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
              <span className="ml-2">
                {(page - 1) * pageSize + 1}&ndash;{Math.min(page * pageSize, total)} of {total}
              </span>
            </div>
            <div className="flex items-center gap-1">
              <button className={btnClass} onClick={() => goToPage(1)} disabled={page === 1} title="First page">
                <ChevronsLeft size={16} />
              </button>
              <button className={btnClass} onClick={() => goToPage(page - 1)} disabled={page === 1} title="Previous page">
                <ChevronLeft size={16} />
              </button>
              {(() => {
                // Build windowed page list: always show 1, always show totalPages,
                // show current ± 2, with '...' gaps for skipped ranges.
                const delta = 2;
                const range: (number | '...')[] = [];
                let prev = 0;
                for (let p = 1; p <= totalPages; p++) {
                  if (
                    p === 1 ||
                    p === totalPages ||
                    (p >= page - delta && p <= page + delta)
                  ) {
                    if (prev && p - prev > 1) range.push('...');
                    range.push(p);
                    prev = p;
                  }
                }
                return range.map((p, idx) =>
                  p === '...' ? (
                    <span key={`ellipsis-${idx}`} className="px-1 text-surface-muted text-sm select-none">&hellip;</span>
                  ) : (
                    <button
                      key={p}
                      onClick={() => goToPage(p as number)}
                      className={`inline-flex items-center justify-center min-w-[36px] h-9 px-2 rounded-lg text-sm font-semibold transition-colors ${
                        p === page
                          ? 'bg-nba-500 text-white'
                          : 'text-surface-muted hover:text-[#1a1d23] hover:bg-surface-hover'
                      }`}
                    >
                      {p}
                    </button>
                  )
                );
              })()}
              <button className={btnClass} onClick={() => goToPage(page + 1)} disabled={page === totalPages} title="Next page">
                <ChevronRight size={16} />
              </button>
              <button className={btnClass} onClick={() => goToPage(totalPages)} disabled={page === totalPages} title="Last page">
                <ChevronsRight size={16} />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
