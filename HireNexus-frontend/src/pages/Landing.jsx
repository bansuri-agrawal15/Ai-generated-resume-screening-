import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Play,
  X,
  FileSearch,
  SlidersHorizontal,
  CheckCircle2,
} from 'lucide-react';
import Navbar from '../components/Navbar';

const WORKFLOW_STEPS = [
  {
    number: '01.',
    title: 'Structured Resume Parsing',
    description:
      'Upload PDF or DOCX applicant batches and extract verified work history, technical skills, education, and project scope into a single structured schema.',
    icon: FileSearch,
  },
  {
    number: '02.',
    title: 'Role-Weighted Skill Matching',
    description:
      'Score every applicant against must-have competencies, seniority thresholds, and domain context rather than brittle keyword counting.',
    icon: SlidersHorizontal,
  },
  {
    number: '03.',
    title: 'Ranked Shortlist Recommendations',
    description:
      'Present hiring managers with calibrated match scores, clear strength summaries, and one-click shortlist exports ready for interview scheduling.',
    icon: CheckCircle2,
  },
];

export default function Landing() {
  const [demoOpen, setDemoOpen] = useState(false);
  const [activeDemoStep, setActiveDemoStep] = useState(0);
  const [heroImgFailed, setHeroImgFailed] = useState(false);

  const demoSteps = [
    {
      title: 'Upload Job Criteria & Applicant Batch',
      summary:
        'Attach a role description and drop up to 250 PDF or DOCX resumes in one screening session.',
      metric: '250 files · ~42s parse window',
    },
    {
      title: 'Semantic Alignment & Score Calibration',
      summary:
        'Each resume is evaluated across core skills, years of relevant scope, and education requirements.',
      metric: '95% alignment accuracy across benchmark roles',
    },
    {
      title: 'Export Ranked Shortlist',
      summary:
        'Filter candidates above your match threshold, inspect evidence highlights, and share CSV shortlists.',
      metric: '10x faster review cycle for hiring teams',
    },
  ];

  return (
    <div className="min-h-screen HireNexus-gradient-bg text-[#102019]">
      <Navbar variant="landing" />

      <main>
        {/* Hero Section */}
        <section
          id="platform"
          className="mx-auto max-w-7xl px-6 pt-12 pb-16 lg:pt-20 lg:pb-20"
        >
          <div className="grid items-stretch gap-10 lg:grid-cols-12 lg:gap-12">
            <div className="flex flex-col justify-center lg:col-span-6">
              <p className="text-sm font-medium text-[#1D6F52]">
                AI-Powered Talent Intelligence
              </p>

              <h1
                className="mt-4 font-display font-bold tracking-tight text-[#0B3B2C] [text-wrap:balance]"
                style={{ fontSize: 'clamp(2.35rem, 4.2vw, 3.75rem)', lineHeight: 1.08 }}
              >
                Smarter Hiring with AI
              </h1>

              <p className="mt-4 font-display text-xl font-semibold text-[#114B38]">
                Screen. Analyze. Recommend.
              </p>

              <p className="mt-4 max-w-xl text-base leading-relaxed text-[#43574D]">
                Evaluate high-volume applicant pipelines in minutes. HireNexus reads
                every CV against your role requirements, surfaces ranked match
                evidence, and frees your recruiting team for human interviews.
              </p>

              <div className="mt-8 flex flex-wrap items-center gap-4">
                <Link
                  to="/dashboard"
                  className="inline-flex items-center gap-2 rounded-xl px-6 py-3 text-sm font-medium HireNexus-btn-primary whitespace-nowrap"
                >
                  <span>Start Free Trial</span>
                  <ArrowRight size={16} />
                </Link>

                <button
                  type="button"
                  onClick={() => setDemoOpen(true)}
                  className="inline-flex items-center gap-2 rounded-xl px-5 py-3 text-sm font-medium HireNexus-btn-secondary whitespace-nowrap"
                >
                  <Play size={15} className="fill-current" />
                  <span>Watch Demo</span>
                </button>
              </div>

              <div className="mt-8 flex flex-wrap items-center gap-3 text-xs text-[#6C7F75]">
                <span>PDF & DOCX Parsing</span>
                <span aria-hidden="true">·</span>
                <span>Role-Weighted Scoring</span>
                <span aria-hidden="true">·</span>
                <span>FastAPI Ready Architecture</span>
              </div>
            </div>

            <div className="lg:col-span-6">
              <div className="HireNexus-card h-full overflow-hidden p-3 bg-white">
                {!heroImgFailed ? (
                  <img
                    src="/src/assets/images/hero_resume_screening_1796135186895.jpg"
                    alt="HireNexus workspace illustration showing structured candidate screening cards and resume evaluation"
                    referrerPolicy="no-referrer"
                    onError={() => setHeroImgFailed(true)}
                    className="h-full min-h-[280px] w-full rounded-xl object-cover"
                  />
                ) : (
                  <div className="flex h-full min-h-[320px] flex-col justify-between rounded-xl bg-gradient-to-br from-[#EFF5F1] to-[#D8F3DC] p-8">
                    <div className="flex items-center justify-between">
                      <span className="font-display text-sm font-semibold text-[#0B3B2C]">
                        Candidate Screening
                      </span>
                    </div>
                    <div className="space-y-3 my-6">
                      <div className="h-3 w-3/4 rounded bg-[#0B3B2C]/15" />
                      <div className="h-3 w-1/2 rounded bg-[#0B3B2C]/10" />
                    </div>
                    <p className="text-xs text-[#43574D]">
                      Automated skill extraction and ranked candidate comparison
                    </p>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Highlight Statistics Row */}
          <div
            id="metrics"
            className="mt-12 grid grid-cols-1 divide-y divide-[rgba(16,32,25,0.08)] rounded-2xl border border-[rgba(16,32,25,0.09)] bg-white sm:grid-cols-3 sm:divide-x sm:divide-y-0"
          >
            <div className="px-7 py-6">
              <p className="font-display text-3xl font-bold text-[#0B3B2C] tabular-nums">
                10x Faster Screening
              </p>
              <p className="mt-1.5 text-sm text-[#43574D]">
                Screen hundreds of applicant resumes in a single automated pass.
              </p>
            </div>
            <div className="px-7 py-6">
              <p className="font-display text-3xl font-bold text-[#0B3B2C] tabular-nums">
                95% Accuracy
              </p>
              <p className="mt-1.5 text-sm text-[#43574D]">
                Structured alignment across technical skills, tenure, and role scope.
              </p>
            </div>
            <div className="px-7 py-6">
              <p className="font-display text-3xl font-bold text-[#0B3B2C] tabular-nums">
                Save 80% Time
              </p>
              <p className="mt-1.5 text-sm text-[#43574D]">
                Eliminate manual spreadsheet triage before hiring manager review.
              </p>
            </div>
          </div>
        </section>

        {/* Workflow Capabilities Section */}
        <section
          id="workflow"
          className="border-t border-[rgba(16,32,25,0.08)] bg-white py-16 lg:py-24"
        >
          <div className="mx-auto max-w-7xl px-6">
            <div className="max-w-2xl">
              <p className="text-sm font-medium text-[#1D6F52]">How HireNexus Works</p>
              <h2 className="mt-2 font-display text-3xl font-bold tracking-tight text-[#0B3B2C] [text-wrap:balance]">
                From raw resume stack to interview-ready shortlist
              </h2>
              <p className="mt-3 text-base text-[#43574D]">
                Every stage keeps recruiters in control with transparent scoring
                criteria and auditable candidate evidence.
              </p>
            </div>

            <div className="mt-12 grid gap-8 md:grid-cols-3">
              {WORKFLOW_STEPS.map(({ number, title, description, icon: Icon }) => (
                <article
                  key={number}
                  className="rounded-2xl border border-[rgba(16,32,25,0.09)] bg-[#F7F9F7] p-7 transition-colors hover:border-[#52B788]"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono-tabular text-sm font-medium text-[#1D6F52]">
                      {number}
                    </span>
                    <Icon size={20} className="text-[#0B3B2C]" />
                  </div>
                  <h3 className="mt-5 font-display text-xl font-semibold text-[#102019]">
                    {title}
                  </h3>
                  <p className="mt-2.5 text-sm leading-relaxed text-[#43574D]">
                    {description}
                  </p>
                </article>
              ))}
            </div>
          </div>
        </section>

        {/* Conversion CTA Band */}
        <section className="mx-auto max-w-7xl px-6 py-16 lg:py-20">
          <div className="flex flex-col items-start justify-between gap-8 rounded-2xl bg-[#0B3B2C] px-8 py-12 text-white lg:flex-row lg:items-center lg:px-12">
            <div className="max-w-2xl">
              <h2 className="font-display text-2xl sm:text-3xl font-bold tracking-tight [text-wrap:balance]">
                Bring clarity to every open requisition
              </h2>
              <p className="mt-2.5 text-sm sm:text-base text-[#D8F3DC]">
                Explore the recruiter dashboard with live interactive charts and
                candidate ranking workflows.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-3 shrink-0">
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 rounded-xl bg-white px-5 py-3 text-sm font-semibold text-[#0B3B2C] hover:bg-[#EFF5F1] transition-colors whitespace-nowrap"
              >
                <span>Open Dashboard</span>
                <ArrowRight size={16} />
              </Link>
              <Link
                to="/login"
                className="inline-flex items-center justify-center rounded-xl border border-[#52B788]/50 px-5 py-3 text-sm font-medium text-white hover:bg-[#114B38] transition-colors whitespace-nowrap"
              >
                Recruiter Sign In
              </Link>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-[rgba(16,32,25,0.08)] bg-white">
        <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-4 px-6 py-8 text-sm text-[#6C7F75] sm:flex-row sm:items-center">
          <p className="font-medium text-[#0B3B2C]">HireNexus</p>
          <div className="flex flex-wrap items-center gap-6">
            <a href="#platform" className="hover:text-[#0B3B2C]">
              Platform
            </a>
            <a href="#workflow" className="hover:text-[#0B3B2C]">
              Workflow
            </a>
            <Link to="/login" className="hover:text-[#0B3B2C]">
              Sign In
            </Link>
            <Link to="/dashboard" className="hover:text-[#0B3B2C]">
              Dashboard
            </Link>
          </div>
          <p>© {new Date().getFullYear()} HireNexus. All rights reserved.</p>
        </div>
      </footer>

      {/* Interactive Demo Walkthrough Modal */}
      {demoOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-[#0B3B2C]/45 p-4 backdrop-blur-[2px]"
          role="dialog"
          aria-modal="true"
          aria-labelledby="demo-modal-title"
        >
          <div className="w-full max-w-xl rounded-2xl border border-[rgba(16,32,25,0.1)] bg-white p-6 shadow-xl">
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-xs font-medium text-[#1D6F52]">
                  Interactive Workflow Walkthrough
                </p>
                <h2
                  id="demo-modal-title"
                  className="mt-1 font-display text-xl font-bold text-[#0B3B2C]"
                >
                  How HireNexus Screens Candidates
                </h2>
              </div>
              <button
                type="button"
                onClick={() => setDemoOpen(false)}
                aria-label="Close walkthrough"
                className="inline-flex h-9 w-9 items-center justify-center rounded-lg text-[#43574D] hover:bg-[#EFF5F1]"
              >
                <X size={18} />
              </button>
            </div>

            <div className="mt-5 flex gap-2">
              {demoSteps.map((step, index) => (
                <button
                  key={step.title}
                  type="button"
                  onClick={() => setActiveDemoStep(index)}
                  className={`flex-1 rounded-lg px-3 py-2 text-xs font-medium transition-colors ${
                    activeDemoStep === index
                      ? 'bg-[#0B3B2C] text-white'
                      : 'bg-[#EFF5F1] text-[#43574D] hover:text-[#0B3B2C]'
                  }`}
                >
                  Step {index + 1}
                </button>
              ))}
            </div>

            <div className="mt-5 rounded-xl border border-[rgba(16,32,25,0.08)] bg-[#F7F9F7] p-5">
              <p className="font-display text-base font-semibold text-[#102019]">
                {demoSteps[activeDemoStep].title}
              </p>
              <p className="mt-2 text-sm leading-relaxed text-[#43574D]">
                {demoSteps[activeDemoStep].summary}
              </p>
              <p className="mt-4 font-mono-tabular text-xs font-medium text-[#1D6F52]">
                {demoSteps[activeDemoStep].metric}
              </p>
            </div>

            <div className="mt-6 flex items-center justify-end gap-3">
              <button
                type="button"
                onClick={() => setDemoOpen(false)}
                className="rounded-xl px-4 py-2 text-sm font-medium HireNexus-btn-secondary"
              >
                Close
              </button>
              <Link
                to="/dashboard"
                onClick={() => setDemoOpen(false)}
                className="inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium HireNexus-btn-primary"
              >
                <span>Try Dashboard</span>
                <ArrowRight size={15} />
              </Link>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
