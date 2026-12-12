import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  Check,
  Loader2,
  ArrowRight,
  RotateCcw,
  AlertCircle,
  Sparkles,
} from 'lucide-react';
import Sidebar from '../components/Sidebar';
import Navbar from '../components/Navbar';
import ResumeUpload from '../components/ResumeUpload';
import { jobsService, resumeService } from '../services/api';

const STEPS = [
  { id: 1, label: 'Upload' },
  { id: 2, label: 'Analyze' },
  { id: 3, label: 'Results' },
];

export default function UploadResume() {
  const [searchParams] = useSearchParams();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [jobs, setJobs] = useState([]);
  const [loadingJobs, setLoadingJobs] = useState(true);
  const [selectedJobId, setSelectedJobId] = useState('');
  const [files, setFiles] = useState([]);
  const [currentStep, setCurrentStep] = useState(1);
  const [progressStatus, setProgressStatus] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function loadJobs() {
      setLoadingJobs(true);
      let list;
      try {
        list = await jobsService.getJobs();
      } catch (err) {
        if (active) {
          setError(err.message || 'Unable to load jobs.');
          setLoadingJobs(false);
        }
        return;
      }
      if (!active) return;
      setJobs(list);
      setLoadingJobs(false);
      const paramId = searchParams.get('jobId');
      if (paramId && list.some((j) => j.id === paramId)) {
        setSelectedJobId(paramId);
      } else if (list.length > 0) {
        setSelectedJobId(list[0].id);
      }
    }
    loadJobs();
    return () => {
      active = false;
    };
  }, [searchParams]);

  const selectedJob = jobs.find((j) => j.id === selectedJobId) || null;

  const handleAnalyze = async () => {
    setError('');
    setProgressStatus(null);
    if (!selectedJob) {
      setError('Create a job description first, then choose it before analyzing resumes.');
      return;
    }
    if (files.length === 0) {
      setError('Please add at least one PDF or DOCX resume before analyzing.');
      return;
    }

    setCurrentStep(2);
    try {
      const result = await resumeService.analyzeBatch({
        files,
        job: selectedJob,
        onProgress: (statusData) => setProgressStatus(statusData),
      });
      setAnalysisResult(result);
      setCurrentStep(3);
    } catch (err) {
      setError(err.message || 'Analysis failed. Please try again.');
      setCurrentStep(1);
    }
  };

  const handleReset = () => {
    setFiles([]);
    setAnalysisResult(null);
    setProgressStatus(null);
    setError('');
    setCurrentStep(1);
  };

  return (
    <div className="flex min-h-screen bg-[#F7F9F7] text-[#102019]">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Navbar
          variant="dashboard"
          pageTitle="Upload Resumes"
          onToggleSidebar={() => setSidebarOpen(true)}
        />

        <main className="mx-auto w-full max-w-5xl flex-1 space-y-6 px-4 py-6 sm:px-6 lg:px-8">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="font-display text-2xl font-bold text-[#0B3B2C]">
                Resume Screening Pipeline
              </h2>
              <p className="mt-1 text-sm text-[#43574D]">
                Select a target job description, upload candidate resumes, and
                preview ranked match scores.
              </p>
            </div>
            <Link
              to="/jobs"
              className="text-sm font-medium text-[#0B3B2C] hover:underline whitespace-nowrap"
            >
              + Create New Job
            </Link>
          </div>

          <nav
            aria-label="Screening progress"
            className="HireNexus-card px-6 py-5"
          >
            <ol className="grid grid-cols-3 gap-4">
              {STEPS.map((step, index) => {
                const isDone = currentStep > step.id;
                const isActive = currentStep === step.id;
                return (
                  <li key={step.id} className="flex items-center gap-3">
                    <span
                      className={`inline-flex h-8 w-8 items-center justify-center rounded-full text-xs font-semibold shrink-0 transition-colors ${
                        isDone
                          ? 'bg-[#1D6F52] text-white'
                          : isActive
                            ? 'bg-[#0B3B2C] text-white'
                            : 'bg-[#EFF5F1] text-[#6C7F75]'
                      }`}
                    >
                      {isDone ? <Check size={15} /> : step.id}
                    </span>
                    <div className="min-w-0">
                      <p
                        className={`text-sm font-semibold truncate ${
                          isActive || isDone
                            ? 'text-[#0B3B2C]'
                            : 'text-[#6C7F75]'
                        }`}
                      >
                        {step.label}
                      </p>
                      <p className="hidden sm:block text-xs text-[#6C7F75] truncate">
                        {index === 0 && 'PDF / DOCX batch'}
                        {index === 1 && 'Extraction & AI matching'}
                        {index === 2 && 'Ranked candidate list'}
                      </p>
                    </div>
                  </li>
                );
              })}
            </ol>
          </nav>

          {error && (
            <div
              role="alert"
              className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
            >
              <AlertCircle size={17} className="mt-0.5 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {currentStep === 1 && (
            <section className="HireNexus-card p-6 sm:p-8 space-y-6">
              <div>
                <label
                  htmlFor="target-job"
                  className="block text-sm font-medium text-[#102019]"
                >
                  Target Job Description
                </label>
                {!loadingJobs && jobs.length === 0 ? (
                  <div className="mt-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                    <span>No job descriptions found. Create a job requisition before uploading resumes.</span>
                    <Link
                      to="/jobs"
                      className="font-semibold text-[#0B3B2C] underline whitespace-nowrap"
                    >
                      Create Job Description →
                    </Link>
                  </div>
                ) : (
                  <select
                    id="target-job"
                    value={selectedJobId}
                    onChange={(e) => setSelectedJobId(e.target.value)}
                    className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                  >
                    {jobs.map((job) => (
                      <option key={job.id} value={job.id}>
                        {job.title} — {job.company} ({job.experience})
                      </option>
                    ))}
                  </select>
                )}
                {selectedJob && (
                  <p className="mt-2 text-xs text-[#6C7F75]">
                    Required: {selectedJob.skills.join(' · ') || 'None specified'}
                    {selectedJob.preferredSkills?.length
                      ? ` | Preferred: ${selectedJob.preferredSkills.join(' · ')}`
                      : ''}
                  </p>
                )}
              </div>

              <ResumeUpload files={files} onFilesChange={setFiles} />

              <div className="flex flex-col-reverse gap-3 border-t border-[rgba(16,32,25,0.08)] pt-5 sm:flex-row sm:items-center sm:justify-between">
                <p className="text-xs text-[#6C7F75]">
                  Supported formats: PDF and DOCX (max 5 MB each).
                </p>
                <button
                  type="button"
                  onClick={handleAnalyze}
                  disabled={files.length === 0 || !selectedJob}
                  className="inline-flex items-center justify-center gap-2 rounded-xl px-6 py-2.5 text-sm font-medium HireNexus-btn-primary disabled:opacity-50 whitespace-nowrap"
                >
                  <Sparkles size={16} />
                  <span>Analyze Resumes</span>
                </button>
              </div>
            </section>
          )}

          {currentStep === 2 && (
            <section className="HireNexus-card px-6 py-12 space-y-6">
              <div className="text-center">
                <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-[#EFF5F1] text-[#0B3B2C]">
                  <Loader2 size={26} className="animate-spin" />
                </div>
                <h3 className="mt-5 font-display text-xl font-bold text-[#0B3B2C]">
                  Analyzing {files.length} resume{files.length > 1 ? 's' : ''}...
                </h3>
                <p className="mx-auto mt-2 max-w-md text-sm text-[#43574D]">
                  Extracting candidate profiles, semantic alignment, and insights against{' '}
                  <span className="font-medium text-[#102019]">
                    {selectedJob?.title || 'the selected role'}
                  </span>
                  .
                </p>
              </div>

              {progressStatus?.resumes?.length > 0 && (
                <div className="mx-auto max-w-xl rounded-xl border border-[rgba(16,32,25,0.09)] bg-[#F7F9F7] p-4 space-y-2">
                  <div className="flex items-center justify-between text-xs text-[#6C7F75]">
                    <span>Batch Progress</span>
                    <span className="font-mono-tabular font-semibold text-[#0B3B2C]">
                      {progressStatus.completed_count}/{progressStatus.total_resumes} completed
                    </span>
                  </div>
                  <ul className="divide-y divide-[rgba(16,32,25,0.07)] text-xs">
                    {progressStatus.resumes.map((r) => (
                      <li key={r.resume_id} className="flex items-center justify-between py-1.5">
                        <span className="truncate text-[#102019] pr-4">{r.original_filename}</span>
                        <span className="font-mono-tabular capitalize text-[#1D6F52] shrink-0">
                          {r.screening_status}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </section>
          )}

          {currentStep === 3 && analysisResult && (
            <section className="HireNexus-card overflow-hidden">
              <div className="flex flex-col gap-4 border-b border-[rgba(16,32,25,0.08)] px-6 py-5 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <p className="text-xs font-medium text-[#1D6F52]">
                    Analysis Complete · {analysisResult.analyzedAt}
                  </p>
                  <h3 className="mt-1 font-display text-lg font-bold text-[#0B3B2C]">
                    Ranked Matches for {analysisResult.jobTitle}
                  </h3>
                </div>

                <div className="flex flex-wrap items-center gap-3">
                  <button
                    type="button"
                    onClick={handleReset}
                    className="inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-sm font-medium HireNexus-btn-secondary"
                  >
                    <RotateCcw size={15} />
                    <span>Upload Another Batch</span>
                  </button>
                  <Link
                    to="/candidates"
                    className="inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-sm font-medium HireNexus-btn-primary"
                  >
                    <span>View Full Results</span>
                    <ArrowRight size={15} />
                  </Link>
                </div>
              </div>

              {analysisResult.overview && (
                <div className="grid grid-cols-2 gap-4 border-b border-[rgba(16,32,25,0.08)] bg-[#F7F9F7] px-6 py-4 sm:grid-cols-4">
                  <div>
                    <p className="text-xs text-[#6C7F75]">Total Resumes</p>
                    <p className="mt-0.5 font-mono-tabular text-lg font-bold text-[#0B3B2C]">
                      {analysisResult.overview.totalResumes}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-[#6C7F75]">Processed</p>
                    <p className="mt-0.5 font-mono-tabular text-lg font-bold text-[#1D6F52]">
                      {analysisResult.overview.processedResumes}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-[#6C7F75]">Failed</p>
                    <p className="mt-0.5 font-mono-tabular text-lg font-bold text-[#102019]">
                      {analysisResult.overview.failedResumes}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-[#6C7F75]">Average Match</p>
                    <p className="mt-0.5 font-mono-tabular text-lg font-bold text-[#0B3B2C]">
                      {analysisResult.overview.averageScore !== null &&
                      analysisResult.overview.averageScore !== undefined
                        ? `${analysisResult.overview.averageScore}%`
                        : '—'}
                    </p>
                  </div>
                </div>
              )}

              {analysisResult.notices?.length > 0 && (
                <div className="border-b border-[rgba(16,32,25,0.08)] bg-[#EFF5F1] px-6 py-3 text-xs text-[#0B3B2C]">
                  <p className="font-medium">Extraction Notes:</p>
                  <ul className="mt-1 list-disc space-y-0.5 pl-5">
                    {analysisResult.notices.map((note, i) => (
                      <li key={i}>{note}</li>
                    ))}
                  </ul>
                </div>
              )}

              {analysisResult.skipped?.length > 0 && (
                <div
                  role="alert"
                  className="border-b border-amber-200 bg-amber-50 px-6 py-3 text-xs text-amber-900"
                >
                  <p className="font-medium">
                    {analysisResult.skipped.length} file
                    {analysisResult.skipped.length > 1 ? 's were' : ' was'} not screened:
                  </p>
                  <ul className="mt-1 list-disc space-y-0.5 pl-5">
                    {analysisResult.skipped.map((item) => (
                      <li key={item.fileName}>
                        {item.fileName} — {item.reason}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="overflow-x-auto">
                {analysisResult.candidates.length === 0 ? (
                  <div className="px-6 py-10 text-center">
                    <p className="font-display text-sm font-semibold text-[#102019]">
                      No resumes in this batch produced a ranked match
                    </p>
                    <p className="mt-1 text-xs text-[#6C7F75]">
                      Review the skipped or failed items above, then upload another batch.
                    </p>
                  </div>
                ) : (
                  <table className="w-full border-collapse text-left text-sm">
                    <thead>
                      <tr className="border-b border-[rgba(16,32,25,0.08)] bg-[#F7F9F7] text-xs font-medium text-[#6C7F75]">
                        <th className="px-6 py-3">Rank</th>
                        <th className="px-4 py-3">Candidate / File</th>
                        <th className="px-4 py-3">Matched & Missing Skills</th>
                        <th className="px-4 py-3 text-right">Match Score</th>
                        <th className="px-6 py-3 text-right">Profile</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[rgba(16,32,25,0.07)]">
                      {analysisResult.candidates.map((cand) => (
                        <tr key={cand.id} className="hover:bg-[#F7F9F7]/75">
                          <td className="px-6 py-3.5 font-mono-tabular font-semibold text-[#0B3B2C]">
                            #{cand.rank ?? '—'}
                          </td>
                          <td className="px-4 py-3.5">
                            <p className="font-medium text-[#102019]">
                              {cand.name}
                            </p>
                            <p className="text-xs text-[#6C7F75]">
                              {cand.fileName}
                            </p>
                          </td>
                          <td className="px-4 py-3.5 text-xs text-[#43574D] space-y-0.5">
                            <p>
                              <span className="font-medium text-[#1D6F52]">Matched:</span>{' '}
                              {cand.matchedSkills.join(' · ') || 'None'}
                            </p>
                            {cand.missingSkills.length > 0 && (
                              <p>
                                <span className="font-medium text-amber-800">Missing:</span>{' '}
                                {cand.missingSkills.join(' · ')}
                              </p>
                            )}
                          </td>
                          <td className="px-4 py-3.5 text-right font-mono-tabular font-semibold text-[#0B3B2C]">
                            {cand.matchScore}%
                          </td>
                          <td className="px-6 py-3.5 text-right text-xs font-semibold text-[#0B3B2C]">
                            <Link to={`/candidates/${cand.id}`} className="hover:underline">
                              Open →
                            </Link>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </section>
          )}
        </main>
      </div>
    </div>
  );
}
