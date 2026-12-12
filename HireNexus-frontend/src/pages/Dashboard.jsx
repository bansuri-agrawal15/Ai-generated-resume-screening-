import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Briefcase,
  Users,
  CheckCircle2,
  Download,
  UploadCloud,
  Bookmark,
  Search,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import Sidebar from '../components/Sidebar';
import Navbar from '../components/Navbar';
import { dashboardService } from '../services/api';

const KPI_ICONS = {
  'total-jobs': Briefcase,
  'total-candidates': Users,
  'shortlisted-candidates': CheckCircle2,
};

function PerformanceTooltip({ active, payload, label }) {
  if (!active || !payload || !payload.length) return null;
  return (
    <div className="rounded-xl border border-[rgba(16,32,25,0.12)] bg-white px-3.5 py-2.5 text-xs shadow-md">
      <p className="font-semibold text-[#0B3B2C]">{label}</p>
      <div className="mt-1.5 space-y-1">
        {payload.map((entry) => (
          <div key={entry.dataKey} className="flex items-center justify-between gap-4">
            <span className="text-[#43574D]">{entry.name}</span>
            <span className="font-mono-tabular font-semibold text-[#102019]">
              {entry.value}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

function CandidateAvatar({ candidate }) {
  const [imgError, setImgError] = useState(false);
  const initials = candidate.name
    .split(' ')
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  if (candidate.avatar && !imgError) {
    return (
      <img
        src={candidate.avatar}
        alt={candidate.name}
        referrerPolicy="no-referrer"
        onError={() => setImgError(true)}
        className="h-9 w-9 rounded-full object-cover bg-[#D8F3DC] shrink-0"
      />
    );
  }

  return (
    <span className="inline-flex h-9 w-9 items-center justify-center rounded-full bg-[#D8F3DC] text-xs font-semibold text-[#0B3B2C] shrink-0">
      {initials}
    </span>
  );
}

export default function Dashboard() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [timeframe, setTimeframe] = useState('30D');
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('All');

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError('');
      try {
        const result = await dashboardService.getOverview();
        if (active) setData(result);
      } catch (err) {
        if (active) setError(err.message || 'Failed to load dashboard overview.');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const filteredCandidates = useMemo(() => {
    if (!data?.recentCandidates) return [];
    const q = searchQuery.trim().toLowerCase();
    return data.recentCandidates.filter((cand) => {
      const matchesStatus =
        statusFilter === 'All' || cand.status === statusFilter;
      const matchesQuery =
        !q ||
        cand.name.toLowerCase().includes(q) ||
        cand.role.toLowerCase().includes(q) ||
        cand.skills.some((s) => s.toLowerCase().includes(q));
      return matchesStatus && matchesQuery;
    });
  }, [data, searchQuery, statusFilter]);

  const handleToggleShortlist = async (candidateId) => {
    if (!data) return;
    const current = data.recentCandidates.find((c) => c.id === candidateId);
    if (!current) return;
    const nextStatus =
      current.status === 'Shortlisted' ? 'In Review' : 'Shortlisted';

    setData((prev) => {
      const delta = nextStatus === 'Shortlisted' ? 1 : -1;
      return {
        ...prev,
        kpis: prev.kpis.map((kpi) =>
          kpi.id === 'shortlisted-candidates'
            ? { ...kpi, value: kpi.value + delta }
            : kpi
        ),
        recentCandidates: prev.recentCandidates.map((cand) =>
          cand.id === candidateId ? { ...cand, status: nextStatus } : cand
        ),
      };
    });

    try {
      await dashboardService.toggleShortlist(candidateId, nextStatus);
    } catch (err) {
      setError(err.message || 'Unable to update candidate status.');
      try {
        setData(await dashboardService.getOverview());
      } catch {
        /* keep the error message */
      }
    }
  };

  const handleExportCsv = () => {
    if (!filteredCandidates.length) return;
    const headers = ['Candidate', 'Email', 'Role', 'Experience', 'Match Score', 'Status'];
    const rows = filteredCandidates.map((c) => [
      `"${c.name}"`,
      `"${c.email}"`,
      `"${c.role}"`,
      `"${c.experience}"`,
      `${c.matchScore}%`,
      `"${c.status}"`,
    ]);
    const csv = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'HireNexus-recent-candidates.csv';
    link.click();
    URL.revokeObjectURL(url);
  };

  const performanceSeries = data?.hiringPerformance?.[timeframe] || [];

  return (
    <div className="flex min-h-screen bg-[#F7F9F7] text-[#102019]">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Navbar
          variant="dashboard"
          pageTitle="Recruiter Dashboard"
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          onToggleSidebar={() => setSidebarOpen(true)}
        />

        <main className="mx-auto w-full max-w-[1440px] flex-1 space-y-6 px-4 py-6 sm:px-6 lg:px-8">
          {/* Top Action & Preview Notice Row */}
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="font-display text-2xl font-bold text-[#0B3B2C]">
                Hiring Pipeline Overview
              </h2>
              <p className="mt-1 text-sm text-[#43574D]">
                Track screened applicants, score distribution, and shortlist momentum.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-3 shrink-0">
              <button
                type="button"
                onClick={handleExportCsv}
                disabled={!filteredCandidates.length}
                className="inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium HireNexus-btn-secondary disabled:opacity-50 whitespace-nowrap"
              >
                <Download size={16} />
                <span>Download Report</span>
              </button>
              <Link
                to="/upload"
                className="inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium HireNexus-btn-primary whitespace-nowrap"
              >
                <UploadCloud size={16} />
                <span>Upload Resumes</span>
              </Link>
            </div>
          </div>

          {error && (
            <div
              role="alert"
              className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
            >
              {error}
            </div>
          )}

          {/* KPI Cards */}
          {loading ? (
            <div className="grid gap-5 md:grid-cols-3">
              {[0, 1, 2].map((idx) => (
                <div
                  key={idx}
                  className="HireNexus-card h-32 animate-pulse bg-white/80 p-6"
                />
              ))}
            </div>
          ) : (
            <section
              aria-label="Key recruiting metrics"
              className="grid gap-5 md:grid-cols-3"
            >
              {data?.kpis.map((kpi) => {
                const Icon = KPI_ICONS[kpi.id] || Briefcase;
                return (
                  <div key={kpi.id} className="HireNexus-card p-6">
                    <div className="flex items-center justify-between">
                      <p className="text-sm font-medium text-[#43574D]">{kpi.label}</p>
                      <span className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-[#EFF5F1] text-[#0B3B2C]">
                        <Icon size={18} />
                      </span>
                    </div>
                    <p className="mt-3 font-display text-3xl font-bold text-[#0B3B2C] tabular-nums">
                      {kpi.value.toLocaleString()}
                    </p>
                    <div className="mt-2 flex items-center gap-2 text-xs text-[#6C7F75]">
                      <span className="font-medium text-[#1D6F52]">{kpi.change}</span>
                      <span aria-hidden="true">·</span>
                      <span>{kpi.detail}</span>
                    </div>
                  </div>
                );
              })}
            </section>
          )}

          {/* Charts Grid */}
          <section className="grid gap-6 lg:grid-cols-12">
            {/* Hiring Performance Area Chart */}
            <div className="HireNexus-card p-6 lg:col-span-7">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="font-display text-base font-semibold text-[#102019]">
                    Hiring Performance
                  </h3>
                  <p className="text-xs text-[#6C7F75]">
                    Resumes screened compared against candidates shortlisted
                  </p>
                </div>

                <div
                  role="group"
                  aria-label="Performance timeframe"
                  className="flex items-center gap-1 rounded-xl bg-[#EFF5F1] p-1"
                >
                  {['7D', '30D', '6M'].map((range) => (
                    <button
                      key={range}
                      type="button"
                      onClick={() => setTimeframe(range)}
                      className={`rounded-lg px-3 py-1 text-xs font-medium transition-colors ${
                        timeframe === range
                          ? 'bg-white text-[#0B3B2C] shadow-xs'
                          : 'text-[#43574D] hover:text-[#0B3B2C]'
                      }`}
                    >
                      {range}
                    </button>
                  ))}
                </div>
              </div>

              <div className="mt-5 h-72 w-full">
                {loading ? (
                  <div className="h-full w-full animate-pulse rounded-xl bg-[#EFF5F1]" />
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart
                      data={performanceSeries}
                      margin={{ top: 10, right: 12, left: -12, bottom: 0 }}
                    >
                      <defs>
                        <linearGradient id="emeraldScreened" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%" stopColor="#1D6F52" stopOpacity={0.3} />
                          <stop offset="100%" stopColor="#52B788" stopOpacity={0.02} />
                        </linearGradient>
                        <linearGradient id="mintShortlisted" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%" stopColor="#0B3B2C" stopOpacity={0.22} />
                          <stop offset="100%" stopColor="#0B3B2C" stopOpacity={0.02} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid
                        strokeDasharray="3 3"
                        vertical={false}
                        stroke="rgba(16, 32, 25, 0.08)"
                      />
                      <XAxis
                        dataKey="label"
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: '#6C7F75', fontSize: 12 }}
                      />
                      <YAxis
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: '#6C7F75', fontSize: 12 }}
                      />
                      <Tooltip content={<PerformanceTooltip />} />
                      <Area
                        type="monotone"
                        dataKey="screened"
                        name="Screened"
                        stroke="#1D6F52"
                        strokeWidth={2.5}
                        fill="url(#emeraldScreened)"
                      />
                      <Area
                        type="monotone"
                        dataKey="shortlisted"
                        name="Shortlisted"
                        stroke="#0B3B2C"
                        strokeWidth={2}
                        fill="url(#mintShortlisted)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>

            {/* Match Distribution Donut Chart */}
            <div className="HireNexus-card flex flex-col justify-between p-6 lg:col-span-5">
              <div>
                <h3 className="font-display text-base font-semibold text-[#102019]">
                  Match Distribution
                </h3>
                <p className="text-xs text-[#6C7F75]">
                  {data?.totalScreened
                    ? `Across ${data.totalScreened} screened candidate${data.totalScreened === 1 ? '' : 's'}`
                    : 'No candidates screened yet'}
                </p>
              </div>

              <div className="my-4 flex flex-col items-center sm:flex-row sm:items-center sm:justify-between gap-4">
                <div className="h-52 w-52 shrink-0">
                  {loading ? (
                    <div className="h-full w-full animate-pulse rounded-full bg-[#EFF5F1]" />
                  ) : (
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={data?.matchDistribution || []}
                          dataKey="value"
                          nameKey="name"
                          cx="50%"
                          cy="50%"
                          innerRadius={54}
                          outerRadius={82}
                          paddingAngle={3}
                          stroke="none"
                        >
                          {(data?.matchDistribution || []).map((entry) => (
                            <Cell key={entry.name} fill={entry.color} />
                          ))}
                        </Pie>
                        <Tooltip
                          formatter={(val) => [`${val} candidates`, 'Count']}
                          contentStyle={{
                            borderRadius: '12px',
                            borderColor: 'rgba(16,32,25,0.12)',
                            fontSize: '12px',
                          }}
                        />
                      </PieChart>
                    </ResponsiveContainer>
                  )}
                </div>

                <div className="w-full space-y-3">
                  {(data?.matchDistribution || []).map((item) => (
                    <div
                      key={item.name}
                      className="flex items-center justify-between gap-2 text-xs"
                    >
                      <div className="flex items-center gap-2 min-w-0">
                        <span
                          className="h-2.5 w-2.5 rounded-sm shrink-0"
                          style={{ backgroundColor: item.color }}
                          aria-hidden="true"
                        />
                        <span className="truncate text-[#43574D]">{item.name}</span>
                      </div>
                      <span className="font-mono-tabular font-semibold text-[#102019] shrink-0">
                        {item.percentage}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="border-t border-[rgba(16,32,25,0.08)] pt-3 text-xs text-[#6C7F75] flex items-center justify-between">
                <span>Threshold target: 70%+ match</span>
                <span className="font-mono-tabular font-medium text-[#0B3B2C]">
                  {data?.totalScreened ? `${data.qualifiedRate ?? 0}% qualified` : '0% qualified'}
                </span>
              </div>
            </div>
          </section>

          {/* Recent Candidate Activity */}
          <section className="HireNexus-card overflow-hidden">
            <div className="flex flex-col gap-4 border-b border-[rgba(16,32,25,0.08)] px-6 py-5 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <h3 className="font-display text-base font-semibold text-[#102019]">
                  Recent Candidate Activity
                </h3>
                <p className="text-xs text-[#6C7F75]">
                  Latest screened resumes ranked by AI match score
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-3">
                {/* Mobile search input */}
                <label className="relative md:hidden w-full sm:w-52">
                  <span className="sr-only">Search candidates</span>
                  <Search
                    size={15}
                    className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[#6C7F75]"
                  />
                  <input
                    type="search"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Filter by name or skill..."
                    className="w-full rounded-xl border border-[rgba(16,32,25,0.12)] bg-[#F7F9F7] py-2 pl-9 pr-3 text-xs text-[#102019]"
                  />
                </label>

                <div
                  role="group"
                  aria-label="Filter candidate status"
                  className="flex items-center gap-1 rounded-xl bg-[#EFF5F1] p-1"
                >
                  {['All', 'Shortlisted', 'In Review', 'Rejected'].map((tab) => (
                    <button
                      key={tab}
                      type="button"
                      onClick={() => setStatusFilter(tab)}
                      className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors whitespace-nowrap ${
                        statusFilter === tab
                          ? 'bg-white text-[#0B3B2C] shadow-xs'
                          : 'text-[#43574D] hover:text-[#0B3B2C]'
                      }`}
                    >
                      {tab}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {loading ? (
              <div className="space-y-3 p-6">
                {[0, 1, 2].map((idx) => (
                  <div
                    key={idx}
                    className="h-12 animate-pulse rounded-xl bg-[#EFF5F1]"
                  />
                ))}
              </div>
            ) : filteredCandidates.length === 0 ? (
              <div className="px-6 py-12 text-center">
                <p className="font-display text-sm font-semibold text-[#102019]">
                  No candidates match your current filter
                </p>
                <p className="mt-1 text-xs text-[#6C7F75]">
                  Try clearing your search query or switching status tabs.
                </p>
                <button
                  type="button"
                  onClick={() => {
                    setSearchQuery('');
                    setStatusFilter('All');
                  }}
                  className="mt-4 rounded-xl px-4 py-2 text-xs font-medium HireNexus-btn-secondary"
                >
                  Reset Filters
                </button>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-left text-sm">
                  <thead>
                    <tr className="border-b border-[rgba(16,32,25,0.08)] bg-[#F7F9F7] text-xs font-medium text-[#6C7F75]">
                      <th className="px-6 py-3">Candidate</th>
                      <th className="px-4 py-3">Target Role</th>
                      <th className="px-4 py-3">Core Skills</th>
                      <th className="px-4 py-3 text-right">Match Score</th>
                      <th className="px-4 py-3">Status</th>
                      <th className="px-6 py-3 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[rgba(16,32,25,0.07)]">
                    {filteredCandidates.map((candidate) => (
                      <tr
                        key={candidate.id}
                        className="hover:bg-[#F7F9F7]/75 transition-colors"
                      >
                        <td className="px-6 py-3.5">
                          <div className="flex items-center gap-3">
                            <CandidateAvatar candidate={candidate} />
                            <div className="min-w-0">
                              <Link
                                to={`/candidates/${candidate.id}`}
                                className="font-medium text-[#102019] hover:text-[#0B3B2C] hover:underline truncate block"
                              >
                                {candidate.name}
                              </Link>
                              <p className="text-xs text-[#6C7F75] truncate">
                                {candidate.email || 'Email not provided'} · {candidate.screenedAtLabel || 'Recently'}
                              </p>
                            </div>
                          </div>
                        </td>
                        <td className="px-4 py-3.5 text-[#43574D] whitespace-nowrap">
                          {candidate.role} ·{' '}
                          <span className="tabular-nums">{candidate.experience}</span>
                        </td>
                        <td className="px-4 py-3.5 text-xs text-[#43574D]">
                          {candidate.skills.join(' · ')}
                        </td>
                        <td className="px-4 py-3.5 text-right font-mono-tabular font-semibold text-[#0B3B2C]">
                          {candidate.matchScore}%
                        </td>
                        <td className="px-4 py-3.5 text-xs font-medium whitespace-nowrap">
                          <span
                            className={
                              candidate.status === 'Shortlisted'
                                ? 'text-[#0B3B2C]'
                                : 'text-[#43574D]'
                            }
                          >
                            {candidate.status}
                          </span>
                        </td>
                        <td className="px-6 py-3.5 text-right whitespace-nowrap">
                          <button
                            type="button"
                            onClick={() => handleToggleShortlist(candidate.id)}
                            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                              candidate.status === 'Shortlisted'
                                ? 'bg-[#0B3B2C] text-white hover:bg-[#0D3A2B]'
                                : 'border border-[rgba(16,32,25,0.14)] bg-white text-[#0B3B2C] hover:bg-[#EFF5F1]'
                            }`}
                          >
                            <Bookmark size={13} />
                            <span>
                              {candidate.status === 'Shortlisted'
                                ? 'Shortlisted'
                                : 'Shortlist'}
                            </span>
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </main>
      </div>
    </div>
  );
}
