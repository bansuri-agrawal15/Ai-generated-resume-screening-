import { useEffect, useState } from 'react';
import { Download, FileText } from 'lucide-react';
import Sidebar from '../components/Sidebar';
import Navbar from '../components/Navbar';
import { candidatesService, jobsService } from '../services/api';

export default function Reports() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [candidates, setCandidates] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      try {
        const [candList, jobList] = await Promise.all([
          candidatesService.getCandidates(),
          jobsService.getJobs(),
        ]);
        if (active) {
          setCandidates(candList);
          setJobs(jobList);
        }
      } catch (err) {
        if (active) setError(err.message || 'Unable to load report data.');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const downloadReportCsv = (title, subset) => {
    const headers = ['Rank', 'Name', 'Email', 'Role', 'Experience', 'Match Score', 'Status'];
    const rows = subset.map((c, idx) => [
      idx + 1,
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
    link.download = `${title.toLowerCase().replace(/\s+/g, '-')}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const shortlisted = candidates.filter((c) => c.status === 'Shortlisted');
  const strongMatches = candidates.filter((c) => c.matchScore >= 85);

  const reportTemplates = [
    {
      id: 'shortlist-summary',
      title: 'Shortlisted Candidates Report',
      description:
        'Interview-ready candidates marked Shortlisted across active requisitions.',
      count: shortlisted.length,
      subset: shortlisted,
    },
    {
      id: 'high-match',
      title: 'High-Match Candidates (85%+)',
      description:
        'All screened applicants scoring 85% or higher on weighted role alignment.',
      count: strongMatches.length,
      subset: strongMatches,
    },
    {
      id: 'full-pipeline',
      title: 'Complete Screening Export',
      description:
        'Full applicant roster including match scores, skills, and review statuses.',
      count: candidates.length,
      subset: candidates,
    },
  ];

  return (
    <div className="flex min-h-screen bg-[#F7F9F7] text-[#102019]">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Navbar
          variant="dashboard"
          pageTitle="Screening Reports"
          onToggleSidebar={() => setSidebarOpen(true)}
        />

        <main className="mx-auto w-full max-w-6xl flex-1 space-y-6 px-4 py-6 sm:px-6 lg:px-8">
          <div>
            <h2 className="font-display text-2xl font-bold text-[#0B3B2C]">
              Exportable Hiring Reports
            </h2>
            <p className="mt-1 text-sm text-[#43574D]">
              Download structured CSV screening summaries across {jobs.length} active
              job requisitions.
            </p>
          </div>

          {error && (
            <div
              role="alert"
              className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
            >
              <span>{error}</span>
            </div>
          )}

          {loading ? (
            <div className="grid gap-5 md:grid-cols-3">
              {[0, 1, 2].map((i) => (
                <div key={i} className="HireNexus-card h-44 animate-pulse p-6" />
              ))}
            </div>
          ) : (
            <section className="grid gap-5 md:grid-cols-3">
              {reportTemplates.map((report) => (
                <article
                  key={report.id}
                  className="HireNexus-card flex flex-col justify-between p-6"
                >
                  <div>
                    <div className="flex items-center justify-between">
                      <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-[#EFF5F1] text-[#0B3B2C]">
                        <FileText size={18} />
                      </span>
                      <span className="font-mono-tabular text-xs font-semibold text-[#1D6F52]">
                        {report.count} candidates
                      </span>
                    </div>
                    <h3 className="mt-4 font-display text-base font-semibold text-[#102019]">
                      {report.title}
                    </h3>
                    <p className="mt-1.5 text-sm text-[#43574D]">
                      {report.description}
                    </p>
                  </div>

                  <button
                    type="button"
                    disabled={!report.subset.length}
                    onClick={() => downloadReportCsv(report.title, report.subset)}
                    className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium HireNexus-btn-primary disabled:opacity-50"
                  >
                    <Download size={15} />
                    <span>Download CSV</span>
                  </button>
                </article>
              ))}
            </section>
          )}
        </main>
      </div>
    </div>
  );
}
