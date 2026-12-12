import { useEffect, useState } from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { Download } from 'lucide-react';
import Sidebar from '../components/Sidebar';
import Navbar from '../components/Navbar';
import { analyticsService } from '../services/api';

function CustomChartTooltip({ active, payload, label }) {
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

export default function Analytics() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [range, setRange] = useState('90D');
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      try {
        const res = await analyticsService.getAnalytics(range);
        if (active) {
          setAnalytics(res);
          setError('');
        }
      } catch (err) {
        if (active) setError(err.message || 'Unable to load analytics.');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [range]);

  const handleExportAnalytics = () => {
    if (!analytics) return;
    const headers = ['Period', 'Applicants', 'Shortlisted', 'Hired'];
    const rows = analytics.trends.map((t) => [
      t.period,
      t.applicants,
      t.shortlisted,
      t.hired,
    ]);
    const csv = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `HireNexus-analytics-${range.toLowerCase()}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="flex min-h-screen bg-[#F7F9F7] text-[#102019]">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Navbar
          variant="dashboard"
          pageTitle="Hiring Analytics"
          onToggleSidebar={() => setSidebarOpen(true)}
        />

        <main className="mx-auto w-full max-w-[1440px] flex-1 space-y-6 px-4 py-6 sm:px-6 lg:px-8">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="font-display text-2xl font-bold text-[#0B3B2C]">
                Talent Pipeline Analytics
              </h2>
              <p className="mt-1 text-sm text-[#43574D]">
                Applicant volume trends, skill supply vs. demand, and geographic
                distribution.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-3 shrink-0">
              <div
                role="group"
                aria-label="Analytics date range"
                className="flex items-center gap-1 rounded-xl bg-[#EFF5F1] p-1"
              >
                {['30D', '90D', '12M'].map((opt) => (
                  <button
                    key={opt}
                    type="button"
                    onClick={() => setRange(opt)}
                    className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                      range === opt
                        ? 'bg-white text-[#0B3B2C] shadow-xs'
                        : 'text-[#43574D] hover:text-[#0B3B2C]'
                    }`}
                  >
                    {opt}
                  </button>
                ))}
              </div>

              <button
                type="button"
                onClick={handleExportAnalytics}
                disabled={!analytics}
                className="inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium HireNexus-btn-secondary whitespace-nowrap"
              >
                <Download size={16} />
                <span>Export CSV</span>
              </button>
            </div>
          </div>

          {error && (
            <div
              role="alert"
              className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
            >
              <span>{error}</span>
            </div>
          )}

          {/* Row 1: Candidate Trends & Match Score Distribution */}
          <div className="grid gap-6 lg:grid-cols-12">
            <section className="HireNexus-card p-6 lg:col-span-7">
              <h3 className="font-display text-base font-semibold text-[#102019]">
                Candidate Trends & Hiring Performance
              </h3>
              <p className="text-xs text-[#6C7F75]">
                Total screened applicants vs. shortlisted candidates ({range})
              </p>

              <div className="mt-5 h-72 w-full">
                {loading ? (
                  <div className="h-full w-full animate-pulse rounded-xl bg-[#EFF5F1]" />
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart
                      data={analytics?.trends || []}
                      margin={{ top: 10, right: 12, left: -12, bottom: 0 }}
                    >
                      <defs>
                        <linearGradient id="trendGreen" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%" stopColor="#1D6F52" stopOpacity={0.28} />
                          <stop offset="100%" stopColor="#52B788" stopOpacity={0.02} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid
                        strokeDasharray="3 3"
                        vertical={false}
                        stroke="rgba(16, 32, 25, 0.08)"
                      />
                      <XAxis
                        dataKey="period"
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: '#6C7F75', fontSize: 12 }}
                      />
                      <YAxis
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: '#6C7F75', fontSize: 12 }}
                      />
                      <Tooltip content={<CustomChartTooltip />} />
                      <Area
                        type="monotone"
                        dataKey="applicants"
                        name="Applicants"
                        stroke="#1D6F52"
                        strokeWidth={2.5}
                        fill="url(#trendGreen)"
                      />
                      <Area
                        type="monotone"
                        dataKey="shortlisted"
                        name="Shortlisted"
                        stroke="#0B3B2C"
                        strokeWidth={2}
                        fillOpacity={0}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                )}
              </div>
            </section>

            <section className="HireNexus-card flex flex-col justify-between p-6 lg:col-span-5">
              <div>
                <h3 className="font-display text-base font-semibold text-[#102019]">
                  Match Score Distribution
                </h3>
                <p className="text-xs text-[#6C7F75]">
                  Proportion of candidates by AI alignment band
                </p>
              </div>

              <div className="my-4 flex flex-col items-center sm:flex-row sm:justify-between gap-4">
                <div className="h-52 w-52 shrink-0">
                  {loading ? (
                    <div className="h-full w-full animate-pulse rounded-full bg-[#EFF5F1]" />
                  ) : (
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={analytics?.matchDistribution || []}
                          dataKey="value"
                          nameKey="name"
                          cx="50%"
                          cy="50%"
                          innerRadius={52}
                          outerRadius={80}
                          paddingAngle={3}
                          stroke="none"
                        >
                          {(analytics?.matchDistribution || []).map((entry) => (
                            <Cell key={entry.name} fill={entry.color} />
                          ))}
                        </Pie>
                        <Tooltip />
                      </PieChart>
                    </ResponsiveContainer>
                  )}
                </div>

                <div className="w-full space-y-3">
                  {(analytics?.matchDistribution || []).map((item) => (
                    <div
                      key={item.name}
                      className="flex items-center justify-between gap-2 text-xs"
                    >
                      <div className="flex items-center gap-2 min-w-0">
                        <span
                          className="h-2.5 w-2.5 rounded-sm shrink-0"
                          style={{ backgroundColor: item.color }}
                        />
                        <span className="truncate text-[#43574D]">{item.name}</span>
                      </div>
                      <span className="font-mono-tabular font-semibold text-[#102019]">
                        {item.percentage}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="border-t border-[rgba(16,32,25,0.08)] pt-3 text-xs text-[#6C7F75] flex justify-between">
                <span>Shortlisted rate</span>
                <span className="font-mono-tabular font-semibold text-[#0B3B2C]">
                  {analytics ? `${analytics.shortlistRate ?? 0}%` : '—'}
                </span>
              </div>
            </section>
          </div>

          {/* Row 2: Skill Demand & Top Candidate Locations */}
          <div className="grid gap-6 lg:grid-cols-12">
            <section className="HireNexus-card p-6 lg:col-span-7">
              <h3 className="font-display text-base font-semibold text-[#102019]">
                Skill Demand vs. Candidate Supply
              </h3>
              <p className="text-xs text-[#6C7F75]">
                Percentage of open requisitions requesting each skill vs. verified
                applicant match rate
              </p>

              <div className="mt-5 h-72 w-full">
                {loading ? (
                  <div className="h-full w-full animate-pulse rounded-xl bg-[#EFF5F1]" />
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={analytics?.skillDemand || []}
                      margin={{ top: 10, right: 12, left: -12, bottom: 0 }}
                    >
                      <CartesianGrid
                        strokeDasharray="3 3"
                        vertical={false}
                        stroke="rgba(16, 32, 25, 0.08)"
                      />
                      <XAxis
                        dataKey="skill"
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: '#6C7F75', fontSize: 12 }}
                      />
                      <YAxis
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: '#6C7F75', fontSize: 12 }}
                      />
                      <Tooltip content={<CustomChartTooltip />} />
                      <Bar
                        dataKey="demand"
                        name="Role Demand (%)"
                        fill="#0B3B2C"
                        radius={[6, 6, 0, 0]}
                      />
                      <Bar
                        dataKey="matched"
                        name="Candidate Match (%)"
                        fill="#52B788"
                        radius={[6, 6, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </div>
            </section>

            <section className="HireNexus-card p-6 lg:col-span-5">
              <h3 className="font-display text-base font-semibold text-[#102019]">
                Top Candidate Locations
              </h3>
              <p className="text-xs text-[#6C7F75]">
                Regional distribution across screened applicant pool
              </p>

              <div className="mt-5 space-y-4">
                {(analytics?.locations || []).map((loc) => (
                  <div key={loc.city}>
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-medium text-[#102019]">
                        {loc.city}
                      </span>
                      <span className="font-mono-tabular text-[#43574D]">
                        {loc.candidates} ({loc.share}%)
                      </span>
                    </div>
                    <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-[#EFF5F1]">
                      <div
                        className="h-full rounded-full bg-[#1D6F52]"
                        style={{ width: `${loc.share * 3}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </section>
          </div>
        </main>
      </div>
    </div>
  );
}
