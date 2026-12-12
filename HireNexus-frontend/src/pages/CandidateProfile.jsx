import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  Bookmark,
  Download,
  Mail,
  Phone,
  MapPin,
  GraduationCap,
  Briefcase,
  FolderGit2,
  CheckCircle2,
  Award,
  AlertTriangle,
  BookOpen,
} from 'lucide-react';
import Sidebar from '../components/Sidebar';
import Navbar from '../components/Navbar';
import ScoreBreakdown from '../components/ScoreBreakdown';
import { candidatesService } from '../services/api';

const TABS = [
  { id: 'overview', label: 'Overview' },
  { id: 'skills', label: 'Skills & Gaps' },
  { id: 'experience', label: 'Experience & Projects' },
  { id: 'recommendations', label: 'Recommendations' },
  { id: 'activity', label: 'Activity' },
];

export default function CandidateProfile() {
  const { id } = useParams();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [candidate, setCandidate] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState('overview');
  const [imgError, setImgError] = useState(false);
  const [noteInput, setNoteInput] = useState('');
  const [savingNote, setSavingNote] = useState(false);
  const [actionError, setActionError] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError('');
      try {
        const result = await candidatesService.getCandidateById(id);
        if (active) setCandidate(result);
      } catch (err) {
        if (active) setError(err.message || 'Candidate not found.');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [id]);

  const handleSetDecision = async (nextStatus) => {
    if (!candidate) return;
    setActionError('');
    try {
      await candidatesService.updateStatus(candidate.id, nextStatus);
      const updated = await candidatesService.getCandidateById(candidate.id);
      setCandidate(updated);
    } catch (err) {
      setActionError(err.message || 'Unable to update candidate status.');
    }
  };

  const handleDownloadResume = () => {
    if (!candidate) return;
    const content = [
      `HireNexus CANDIDATE DOSSIER`,
      `==========================`,
      `Name: ${candidate.name}`,
      `Target Role: ${candidate.role}`,
      `Rank: ${candidate.rank ? `#${candidate.rank}` : 'Unranked'}`,
      `Email: ${candidate.email || 'Not provided'}`,
      `Phone: ${candidate.phone || 'Not provided'}`,
      `Location: ${candidate.location || 'Not specified'}`,
      `Experience: ${candidate.experience}`,
      `AI Match Score: ${candidate.matchScore}%`,
      `Status: ${candidate.status}`,
      ``,
      `RECRUITER SUMMARY`,
      candidate.summary,
      ``,
      `MATCHED SKILLS`,
      candidate.matchedSkills.join(', ') || 'None',
      ``,
      `MISSING SKILLS`,
      candidate.missingSkills.join(', ') || 'None',
      ``,
      `EXTRACTED SKILLS`,
      candidate.skills.join(', ') || 'None',
      ``,
      `CERTIFICATIONS`,
      ...(candidate.certifications || []).map((c) => `- ${c}`),
      ``,
      `EDUCATION`,
      ...(candidate.education || []).map((ed) => `- ${ed.degree}`),
      ``,
      `WORK EXPERIENCE`,
      ...(candidate.workExperience || []).map((exp) => `- ${exp.title}`),
    ].join('\n');

    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${candidate.name.toLowerCase().replace(/\s+/g, '-')}-resume-summary.txt`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const handleAddNote = async (e) => {
    e.preventDefault();
    if (!noteInput.trim() || !candidate) return;
    setSavingNote(true);
    try {
      const entry = await candidatesService.addNote(
        candidate.id,
        noteInput.trim(),
        candidate.status
      );
      setCandidate((prev) => ({
        ...prev,
        activity: [entry, ...(prev.activity || [])],
      }));
      setNoteInput('');
    } catch (err) {
      setActionError(err.message || 'Unable to save note.');
    } finally {
      setSavingNote(false);
    }
  };

  const initials = (candidate?.name || 'C')
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  const strengths = candidate?.strengths || {};
  const skillGaps = candidate?.skillGaps || {};
  const recs = candidate?.recommendations || {};
  const recSummary = candidate?.screeningSummary || {};

  return (
    <div className="flex min-h-screen bg-[#F7F9F7] text-[#102019]">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Navbar
          variant="dashboard"
          pageTitle={candidate ? candidate.name : 'Candidate Profile'}
          onToggleSidebar={() => setSidebarOpen(true)}
        />

        <main className="mx-auto w-full max-w-6xl flex-1 space-y-6 px-4 py-6 sm:px-6 lg:px-8">
          <Link
            to="/candidates"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-[#43574D] hover:text-[#0B3B2C]"
          >
            <ArrowLeft size={16} />
            <span>Back to Screening Results</span>
          </Link>

          {loading ? (
            <div className="HireNexus-card h-64 animate-pulse p-6" />
          ) : error || !candidate ? (
            <div className="HireNexus-card p-8 text-center">
              <p className="font-display text-lg font-bold text-[#0B3B2C]">
                {error || 'Candidate not found'}
              </p>
              <Link
                to="/candidates"
                className="mt-4 inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium HireNexus-btn-primary"
              >
                Return to Results
              </Link>
            </div>
          ) : (
            <>
              {actionError && (
                <div
                  role="alert"
                  className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
                >
                  {actionError}
                </div>
              )}

              {candidate.extractionLimitations?.length > 0 && (
                <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
                  Extraction notice: {candidate.extractionLimitations.join(' ')}
                </div>
              )}

              {/* Profile Header Card */}
              <section className="HireNexus-card p-6 sm:p-8">
                <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
                  <div className="flex items-start gap-4 sm:gap-5">
                    {candidate.avatar && !imgError ? (
                      <img
                        src={candidate.avatar}
                        alt={candidate.name}
                        referrerPolicy="no-referrer"
                        onError={() => setImgError(true)}
                        className="h-16 w-16 sm:h-20 sm:w-20 rounded-2xl object-cover bg-[#D8F3DC] shrink-0"
                      />
                    ) : (
                      <span className="inline-flex h-16 w-16 sm:h-20 sm:w-20 items-center justify-center rounded-2xl bg-[#D8F3DC] text-xl font-bold text-[#0B3B2C] shrink-0">
                        {initials}
                      </span>
                    )}

                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2.5">
                        <h2 className="font-display text-2xl font-bold text-[#0B3B2C]">
                          {candidate.name}
                        </h2>
                        {candidate.rank && (
                          <span className="font-mono-tabular text-xs font-semibold text-[#0B3B2C]">
                            Rank #{candidate.rank}
                          </span>
                        )}
                        <span className="font-mono-tabular text-xs font-semibold text-[#1D6F52]">
                          {candidate.matchScore}% Match
                        </span>
                      </div>

                      <p className="mt-1 text-sm font-medium text-[#102019]">
                        {candidate.role} · {candidate.experience} experience ·{' '}
                        <span className="text-[#1D6F52]">{candidate.status}</span>
                      </p>

                      <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-[#43574D]">
                        {candidate.email && (
                          <span className="inline-flex items-center gap-1.5">
                            <Mail size={14} className="text-[#6C7F75]" />
                            {candidate.email}
                          </span>
                        )}
                        {candidate.phone && (
                          <span className="inline-flex items-center gap-1.5">
                            <Phone size={14} className="text-[#6C7F75]" />
                            {candidate.phone}
                          </span>
                        )}
                        {candidate.location && (
                          <span className="inline-flex items-center gap-1.5">
                            <MapPin size={14} className="text-[#6C7F75]" />
                            {candidate.location}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2.5 shrink-0">
                    <button
                      type="button"
                      onClick={handleDownloadResume}
                      className="inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium HireNexus-btn-secondary whitespace-nowrap"
                    >
                      <Download size={15} />
                      <span>Download Summary</span>
                    </button>

                    <button
                      type="button"
                      onClick={() => handleSetDecision('Shortlisted')}
                      className={`inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-sm font-medium transition-colors whitespace-nowrap ${
                        candidate.status === 'Shortlisted'
                          ? 'bg-[#0B3B2C] text-white'
                          : 'HireNexus-btn-secondary'
                      }`}
                    >
                      <Bookmark size={15} />
                      <span>Shortlist</span>
                    </button>

                    <button
                      type="button"
                      onClick={() => handleSetDecision('In Review')}
                      className={`rounded-xl px-4 py-2 text-sm font-medium transition-colors whitespace-nowrap ${
                        candidate.status === 'In Review'
                          ? 'bg-[#1D6F52] text-white'
                          : 'HireNexus-btn-secondary'
                      }`}
                    >
                      Under Review
                    </button>

                    <button
                      type="button"
                      onClick={() => handleSetDecision('Rejected')}
                      className={`rounded-xl px-4 py-2 text-sm font-medium transition-colors whitespace-nowrap ${
                        candidate.status === 'Rejected'
                          ? 'bg-red-700 text-white'
                          : 'border border-red-200 bg-white text-red-700 hover:bg-red-50'
                      }`}
                    >
                      Reject
                    </button>
                  </div>
                </div>

                {/* Navigation Tabs */}
                <div
                  role="tablist"
                  aria-label="Candidate profile sections"
                  className="mt-7 flex gap-2 border-t border-[rgba(16,32,25,0.08)] pt-4 overflow-x-auto"
                >
                  {TABS.map((tab) => (
                    <button
                      key={tab.id}
                      role="tab"
                      type="button"
                      aria-selected={activeTab === tab.id}
                      onClick={() => setActiveTab(tab.id)}
                      className={`rounded-xl px-4 py-2 text-sm font-medium transition-colors whitespace-nowrap ${
                        activeTab === tab.id
                          ? 'bg-[#0B3B2C] text-white'
                          : 'text-[#43574D] hover:bg-[#EFF5F1] hover:text-[#0B3B2C]'
                      }`}
                    >
                      {tab.label}
                    </button>
                  ))}
                </div>
              </section>

              {/* Overview Tab */}
              {activeTab === 'overview' && (
                <div className="grid gap-6 lg:grid-cols-12 items-start">
                  <div className="space-y-6 lg:col-span-7">
                    <section className="HireNexus-card p-6 space-y-5">
                      <div>
                        <h3 className="font-display text-base font-semibold text-[#102019]">
                          Recruiter Screening Summary
                        </h3>
                        <p className="mt-2 text-sm leading-relaxed text-[#43574D]">
                          {recSummary.candidate_profile || candidate.summary || 'No screening summary generated yet.'}
                        </p>
                      </div>

                      {recSummary.job_strengths?.length > 0 && (
                        <div>
                          <h4 className="font-display text-sm font-semibold text-[#0B3B2C]">
                            AI-Generated Strengths
                          </h4>
                          <ul className="mt-2.5 space-y-2">
                            {recSummary.job_strengths.map((item, idx) => (
                              <li key={idx} className="flex items-start gap-2.5 text-sm text-[#43574D]">
                                <CheckCircle2 size={16} className="mt-0.5 text-[#1D6F52] shrink-0" />
                                <span>{item}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {recSummary.missing_requirements?.length > 0 && (
                        <div>
                          <h4 className="font-display text-sm font-semibold text-[#102019]">
                            Missing Requirements
                          </h4>
                          <ul className="mt-2 space-y-1.5">
                            {recSummary.missing_requirements.map((item, idx) => (
                              <li key={idx} className="flex items-start gap-2 text-sm text-[#43574D]">
                                <AlertTriangle size={15} className="mt-0.5 text-amber-700 shrink-0" />
                                <span>{item}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {recSummary.areas_to_verify?.length > 0 && (
                        <div>
                          <h4 className="font-display text-sm font-semibold text-[#102019]">
                            Areas Requiring Recruiter Verification
                          </h4>
                          <ul className="mt-2 list-disc pl-5 space-y-1 text-sm text-[#43574D]">
                            {recSummary.areas_to_verify.map((item, idx) => (
                              <li key={idx}>{item}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </section>

                    <section className="HireNexus-card p-6">
                      <div className="flex items-center gap-2">
                        <GraduationCap size={18} className="text-[#0B3B2C]" />
                        <h3 className="font-display text-base font-semibold text-[#102019]">
                          Education & Certifications
                        </h3>
                      </div>
                      <div className="mt-4 space-y-3">
                        {(candidate.education || []).length > 0 ? (
                          candidate.education.map((ed, index) => (
                            <div key={`${ed.degree}-${index}`} className="text-sm font-medium text-[#102019]">
                              {ed.degree}
                            </div>
                          ))
                        ) : (
                          <p className="text-xs text-[#6C7F75]">No education entries detected.</p>
                        )}
                      </div>

                      {candidate.certifications?.length > 0 && (
                        <div className="mt-5 border-t border-[rgba(16,32,25,0.08)] pt-4">
                          <div className="flex items-center gap-2 text-xs font-semibold text-[#0B3B2C]">
                            <Award size={15} />
                            <span>Certifications</span>
                          </div>
                          <ul className="mt-2 list-disc pl-5 space-y-1 text-sm text-[#43574D]">
                            {candidate.certifications.map((cert, i) => (
                              <li key={i}>{cert}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </section>
                  </div>

                  <aside className="HireNexus-card p-6 lg:col-span-5">
                    <ScoreBreakdown
                      overallScore={candidate.matchScore}
                      breakdown={candidate.scoreBreakdown}
                      detailedBreakdown={candidate.detailedBreakdown}
                      unknownComponents={candidate.unknownComponents}
                    />
                  </aside>
                </div>
              )}

              {/* Skills & Gaps Tab */}
              {activeTab === 'skills' && (
                <div className="grid gap-6 lg:grid-cols-2">
                  <section className="HireNexus-card p-6 space-y-4">
                    <h3 className="font-display text-base font-semibold text-[#102019]">
                      Matched Skills
                    </h3>
                    <div className="space-y-3 text-sm">
                      <div>
                        <p className="text-xs font-semibold text-[#1D6F52]">Required Skills Matched</p>
                        <p className="mt-1 text-[#102019]">
                          {candidate.matchedRequiredSkills.length
                            ? candidate.matchedRequiredSkills.join(' · ')
                            : candidate.matchedSkills.join(' · ') || 'None'}
                        </p>
                      </div>
                      {candidate.matchedPreferredSkills.length > 0 && (
                        <div>
                          <p className="text-xs font-semibold text-[#1D6F52]">Preferred Skills Matched</p>
                          <p className="mt-1 text-[#102019]">
                            {candidate.matchedPreferredSkills.join(' · ')}
                          </p>
                        </div>
                      )}
                      <div>
                        <p className="text-xs font-semibold text-[#43574D]">All Extracted Technical Skills</p>
                        <p className="mt-1 text-[#43574D]">
                          {candidate.skills.join(' · ') || 'No technical skills extracted'}
                        </p>
                      </div>
                      {candidate.softSkills?.length > 0 && (
                        <div>
                          <p className="text-xs font-semibold text-[#43574D]">Soft Skills</p>
                          <p className="mt-1 text-[#43574D]">
                            {candidate.softSkills.join(' · ')}
                          </p>
                        </div>
                      )}
                    </div>
                  </section>

                  <section className="HireNexus-card p-6 space-y-4">
                    <h3 className="font-display text-base font-semibold text-[#102019]">
                      Missing Skills & Evidence Gaps
                    </h3>
                    <div className="space-y-3 text-sm">
                      <div>
                        <p className="text-xs font-semibold text-amber-800">Missing Required Skills</p>
                        <p className="mt-1 text-[#102019]">
                          {(skillGaps.missing_required || candidate.missingRequiredSkills).join(' · ') || 'None'}
                        </p>
                      </div>
                      <div>
                        <p className="text-xs font-semibold text-[#6C7F75]">Missing Preferred Skills</p>
                        <p className="mt-1 text-[#43574D]">
                          {(skillGaps.missing_preferred || candidate.missingPreferredSkills).join(' · ') || 'None'}
                        </p>
                      </div>
                      {skillGaps.needs_evidence?.length > 0 && (
                        <div>
                          <p className="text-xs font-semibold text-[#0B3B2C]">Needs Further Evidence in Projects/Work</p>
                          <p className="mt-1 text-[#43574D]">
                            {skillGaps.needs_evidence.join(' · ')}
                          </p>
                        </div>
                      )}
                    </div>
                  </section>
                </div>
              )}

              {/* Experience & Projects Tab */}
              {activeTab === 'experience' && (
                <div className="grid gap-6 lg:grid-cols-12 items-start">
                  <section className="HireNexus-card p-6 sm:p-8 lg:col-span-7 space-y-5">
                    <div className="flex items-center gap-2">
                      <Briefcase size={18} className="text-[#0B3B2C]" />
                      <h3 className="font-display text-base font-semibold text-[#102019]">
                        Work Experience & Internships
                      </h3>
                    </div>

                    <div className="space-y-4">
                      {(candidate.workExperience || []).length > 0 ? (
                        candidate.workExperience.map((job, index) => (
                          <div
                            key={`${job.title}-${index}`}
                            className="border-b border-[rgba(16,32,25,0.08)] pb-3 last:border-b-0 last:pb-0"
                          >
                            <p className="text-sm font-medium text-[#102019]">{job.title}</p>
                          </div>
                        ))
                      ) : (
                        <p className="text-xs text-[#6C7F75]">No structured work experience lines detected.</p>
                      )}
                    </div>

                    {candidate.internships?.length > 0 && (
                      <div className="border-t border-[rgba(16,32,25,0.08)] pt-4 space-y-2">
                        <h4 className="font-display text-sm font-semibold text-[#0B3B2C]">Internships</h4>
                        <ul className="list-disc pl-5 space-y-1 text-sm text-[#43574D]">
                          {candidate.internships.map((item, i) => (
                            <li key={i}>{item}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </section>

                  <section className="HireNexus-card p-6 sm:p-8 lg:col-span-5 space-y-4">
                    <div className="flex items-center gap-2">
                      <FolderGit2 size={18} className="text-[#0B3B2C]" />
                      <h3 className="font-display text-base font-semibold text-[#102019]">
                        Projects
                      </h3>
                    </div>

                    {(candidate.projects || []).length > 0 ? (
                      <div className="space-y-4">
                        {candidate.projects.map((proj, idx) => (
                          <div
                            key={`${proj.name}-${idx}`}
                            className="rounded-xl border border-[rgba(16,32,25,0.09)] bg-[#F7F9F7] p-4"
                          >
                            <h4 className="font-display text-sm font-semibold text-[#0B3B2C]">
                              {proj.name}
                            </h4>
                            {proj.summary && (
                              <p className="mt-1.5 text-xs leading-relaxed text-[#43574D]">
                                {proj.summary}
                              </p>
                            )}
                            {proj.tech?.length > 0 && (
                              <p className="mt-2.5 text-[11px] font-medium text-[#1D6F52]">
                                {proj.tech.join(' · ')}
                              </p>
                            )}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-[#6C7F75]">No project entries detected on resume.</p>
                    )}
                  </section>
                </div>
              )}

              {/* Recommendations Tab */}
              {activeTab === 'recommendations' && (
                <section className="HireNexus-card p-6 sm:p-8 space-y-6">
                  <div className="flex items-center justify-between gap-4 border-b border-[rgba(16,32,25,0.08)] pb-4">
                    <div className="flex items-center gap-2">
                      <BookOpen size={18} className="text-[#0B3B2C]" />
                      <h3 className="font-display text-base font-semibold text-[#102019]">
                        Learning Paths & Improvement Recommendations
                      </h3>
                    </div>
                    <span className="text-xs text-[#6C7F75]">
                      Source: {candidate.insightsSource === 'llm' ? 'AI Analyst' : 'Rule-Based Grounded'}
                    </span>
                  </div>

                  <div className="grid gap-6 md:grid-cols-2">
                    <div>
                      <h4 className="font-display text-sm font-semibold text-[#0B3B2C]">
                        Technologies to Learn
                      </h4>
                      <ul className="mt-2 list-disc pl-5 space-y-1 text-sm text-[#43574D]">
                        {(recs.technologies_to_learn || []).length > 0 ? (
                          recs.technologies_to_learn.map((item, i) => <li key={i}>{item}</li>)
                        ) : (
                          <li>No immediate technology gaps identified.</li>
                        )}
                      </ul>
                    </div>

                    <div>
                      <h4 className="font-display text-sm font-semibold text-[#0B3B2C]">
                        Suggested Project Ideas
                      </h4>
                      <ul className="mt-2 list-disc pl-5 space-y-1 text-sm text-[#43574D]">
                        {(recs.project_ideas || []).length > 0 ? (
                          recs.project_ideas.map((item, i) => <li key={i}>{item}</li>)
                        ) : (
                          <li>No additional project suggestions generated.</li>
                        )}
                      </ul>
                    </div>

                    <div>
                      <h4 className="font-display text-sm font-semibold text-[#0B3B2C]">
                        Concepts to Study
                      </h4>
                      <ul className="mt-2 list-disc pl-5 space-y-1 text-sm text-[#43574D]">
                        {(recs.concepts_to_study || []).length > 0 ? (
                          recs.concepts_to_study.map((item, i) => <li key={i}>{item}</li>)
                        ) : (
                          <li>Review system architecture and role-specific fundamentals.</li>
                        )}
                      </ul>
                    </div>

                    <div>
                      <h4 className="font-display text-sm font-semibold text-[#0B3B2C]">
                        Resume Improvement Suggestions
                      </h4>
                      <ul className="mt-2 list-disc pl-5 space-y-1 text-sm text-[#43574D]">
                        {(recs.resume_improvements || []).length > 0 ? (
                          recs.resume_improvements.map((item, i) => <li key={i}>{item}</li>)
                        ) : (
                          <li>Resume provides clear structure for evaluated criteria.</li>
                        )}
                      </ul>
                    </div>
                  </div>

                  {strengths.experience?.length > 0 && (
                    <div className="border-t border-[rgba(16,32,25,0.08)] pt-4">
                      <h4 className="font-display text-sm font-semibold text-[#102019]">
                        Verified Experience Evidence
                      </h4>
                      <ul className="mt-2 list-disc pl-5 space-y-1 text-sm text-[#43574D]">
                        {strengths.experience.map((item, i) => (
                          <li key={i}>{item}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </section>
              )}

              {/* Activity Tab */}
              {activeTab === 'activity' && (
                <section className="HireNexus-card p-6 sm:p-8 space-y-6">
                  <form onSubmit={handleAddNote} className="flex flex-col gap-3 sm:flex-row">
                    <input
                      type="text"
                      value={noteInput}
                      onChange={(e) => setNoteInput(e.target.value)}
                      placeholder="Add an interview or screening note..."
                      className="flex-1 rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-4 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                    />
                    <button
                      type="submit"
                      disabled={savingNote || !noteInput.trim()}
                      className="rounded-xl px-5 py-2.5 text-sm font-medium HireNexus-btn-primary disabled:opacity-50 whitespace-nowrap"
                    >
                      {savingNote ? 'Saving...' : 'Add Note'}
                    </button>
                  </form>

                  <ul className="divide-y divide-[rgba(16,32,25,0.08)]">
                    {(candidate.activity || []).map((item) => (
                      <li
                        key={item.id}
                        className="flex flex-col justify-between gap-1 py-3.5 sm:flex-row sm:items-center"
                      >
                        <div>
                          <p className="text-sm text-[#102019]">{item.action}</p>
                          <p className="text-xs text-[#6C7F75]">{item.actor}</p>
                        </div>
                        <span className="font-mono-tabular text-xs text-[#6C7F75]">
                          {item.time}
                        </span>
                      </li>
                    ))}
                  </ul>
                </section>
              )}
            </>
          )}
        </main>
      </div>
    </div>
  );
}