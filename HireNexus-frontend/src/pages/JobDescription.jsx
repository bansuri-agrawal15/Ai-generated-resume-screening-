import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Plus,
  X,
  CheckCircle2,
  AlertCircle,
  Briefcase,
  Trash2,
  ArrowRight,
} from 'lucide-react';
import Sidebar from '../components/Sidebar';
import Navbar from '../components/Navbar';
import { jobsService } from '../services/api';

const SUGGESTED_SKILLS = [
  'Python',
  'FastAPI',
  'React',
  'PostgreSQL',
  'Docker',
  'Product Strategy',
  'Figma',
  'PyTorch',
];

export default function JobDescription() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [jobs, setJobs] = useState([]);
  const [loadingJobs, setLoadingJobs] = useState(true);

  const [title, setTitle] = useState('');
  const [company, setCompany] = useState('');
  const [experience, setExperience] = useState('3–5 years');
  const [education, setEducation] = useState(
    "Bachelor's in Computer Science or equivalent experience"
  );
  const [description, setDescription] = useState('');
  const [skillInput, setSkillInput] = useState('');
  const [skills, setSkills] = useState([]);
  const [preferredSkillInput, setPreferredSkillInput] = useState('');
  const [preferredSkills, setPreferredSkills] = useState([]);

  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      setLoadingJobs(true);
      try {
        const list = await jobsService.getJobs();
        if (active) setJobs(list);
      } catch (err) {
        if (active) setError(err.message || 'Unable to load jobs.');
      } finally {
        if (active) setLoadingJobs(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const handleAddSkill = (value) => {
    const cleaned = value.trim();
    if (!cleaned) return;
    const duplicate = skills.some(
      (s) => s.toLowerCase() === cleaned.toLowerCase()
    );
    if (!duplicate) {
      setSkills((prev) => [...prev, cleaned]);
    }
    setSkillInput('');
  };

  const handleSkillKeyDown = (e) => {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault();
      handleAddSkill(skillInput);
    }
  };

  const handleRemoveSkill = (skillToRemove) => {
    setSkills((prev) => prev.filter((s) => s !== skillToRemove));
  };

  const handleAddPreferredSkill = (value) => {
    const cleaned = value.trim();
    if (!cleaned) return;
    const duplicate =
      preferredSkills.some((s) => s.toLowerCase() === cleaned.toLowerCase()) ||
      skills.some((s) => s.toLowerCase() === cleaned.toLowerCase());
    if (!duplicate) {
      setPreferredSkills((prev) => [...prev, cleaned]);
    }
    setPreferredSkillInput('');
  };

  const handlePreferredKeyDown = (e) => {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault();
      handleAddPreferredSkill(preferredSkillInput);
    }
  };

  const handleRemovePreferredSkill = (skillToRemove) => {
    setPreferredSkills((prev) => prev.filter((s) => s !== skillToRemove));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccessMsg('');

    if (!title.trim()) {
      setError('Job title is required.');
      return;
    }
    if (!company.trim()) {
      setError('Company name is required.');
      return;
    }
    if (!description.trim() || description.trim().length < 20) {
      setError('Please provide a job description of at least 20 characters.');
      return;
    }
    if (skills.length === 0) {
      setError('Add at least one required skill for AI matching.');
      return;
    }
    if (!education.trim()) {
      setError('Education requirements are required.');
      return;
    }

    setSaving(true);
    try {
      const created = await jobsService.createJob({
        title,
        company,
        experience,
        education,
        skills,
        preferredSkills,
        description,
      });
      setJobs((prev) => [created, ...prev]);
      setSuccessMsg(`Saved "${created.title}" to active requisitions.`);
      setTitle('');
      setDescription('');
      setPreferredSkills([]);
    } catch (err) {
      setError(err.message || 'Unable to save job description.');
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteJob = async (jobId) => {
    const job = jobs.find((j) => j.id === jobId);
    const confirmed = window.confirm(
      `Delete "${job?.title || 'this job'}" and all resumes and candidates screened under it? This cannot be undone.`
    );
    if (!confirmed) return;
    setError('');
    try {
      await jobsService.deleteJob(jobId);
      setJobs((prev) => prev.filter((j) => j.id !== jobId));
    } catch (err) {
      setError(err.message || 'Unable to delete job.');
    }
  };

  const handleApplySuggestions = async (job) => {
    const sug = job.extractedSuggestions;
    if (!sug) return;
    const nextSkills = [...job.skills];
    (sug.suggested_required_skills || []).forEach((s) => {
      if (!nextSkills.some((x) => x.toLowerCase() === s.toLowerCase())) nextSkills.push(s);
    });
    const nextPref = [...(job.preferredSkills || [])];
    (sug.suggested_preferred_skills || []).forEach((s) => {
      if (
        !nextPref.some((x) => x.toLowerCase() === s.toLowerCase()) &&
        !nextSkills.some((x) => x.toLowerCase() === s.toLowerCase())
      ) {
        nextPref.push(s);
      }
    });
    const nextExp =
      job.minExperience > 0 ? job.minExperience : sug.suggested_min_experience ?? 0;
    const nextEdu = job.education?.trim() ? job.education : sug.suggested_education || '';
    try {
      const updated = await jobsService.updateJob(job.id, {
        skills: nextSkills,
        preferredSkills: nextPref,
        minExperience: nextExp,
        education: nextEdu,
      });
      setJobs((prev) => prev.map((item) => (item.id === job.id ? updated : item)));
      setSuccessMsg(`Saved reviewed JD suggestions to "${updated.title}".`);
    } catch (err) {
      setError(err.message || 'Unable to apply extracted suggestions.');
    }
  };

  return (
    <div className="flex min-h-screen bg-[#F7F9F7] text-[#102019]">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Navbar
          variant="dashboard"
          pageTitle="Job Descriptions"
          onToggleSidebar={() => setSidebarOpen(true)}
        />

        <main className="mx-auto w-full max-w-[1440px] flex-1 space-y-6 px-4 py-6 sm:px-6 lg:px-8">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="font-display text-2xl font-bold text-[#0B3B2C]">
                Create Job Description
              </h2>
              <p className="mt-1 text-sm text-[#43574D]">
                Define structured role requirements so HireNexus can calibrate
                candidate match scores.
              </p>
            </div>
            <Link
              to="/upload"
              className="inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium HireNexus-btn-secondary self-start sm:self-auto whitespace-nowrap"
            >
              <span>Screen Resumes</span>
              <ArrowRight size={15} />
            </Link>
          </div>

          <div className="grid gap-6 lg:grid-cols-12 items-start">
            {/* Job Creation Form */}
            <form
              onSubmit={handleSubmit}
              className="HireNexus-card p-6 sm:p-8 space-y-5 lg:col-span-7"
            >
              {error && (
                <div
                  role="alert"
                  className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
                >
                  <AlertCircle size={17} className="mt-0.5 shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              {successMsg && (
                <div
                  role="status"
                  className="flex items-start gap-2.5 rounded-xl border border-[#52B788]/40 bg-[#EFF5F1] px-4 py-3 text-sm text-[#0B3B2C]"
                >
                  <CheckCircle2 size={17} className="mt-0.5 shrink-0 text-[#1D6F52]" />
                  <span>{successMsg}</span>
                </div>
              )}

              <div className="grid gap-5 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="job-title"
                    className="block text-sm font-medium text-[#102019]"
                  >
                    Job Title
                  </label>
                  <input
                    id="job-title"
                    type="text"
                    required
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="e.g. Senior Full-Stack Engineer"
                    className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                  />
                </div>

                <div>
                  <label
                    htmlFor="job-company"
                    className="block text-sm font-medium text-[#102019]"
                  >
                    Company Name
                  </label>
                  <input
                    id="job-company"
                    type="text"
                    required
                    value={company}
                    onChange={(e) => setCompany(e.target.value)}
                    placeholder="Company name"
                    className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label
                  htmlFor="job-description"
                  className="block text-sm font-medium text-[#102019]"
                >
                  Job Description
                </label>
                <textarea
                  id="job-description"
                  rows={5}
                  required
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Describe core responsibilities, technical architecture ownership, and collaboration expectations..."
                  className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                />
              </div>

              {/* Required Skills */}
              <div>
                <label
                  htmlFor="job-skills-input"
                  className="block text-sm font-medium text-[#102019]"
                >
                  Required Skills
                </label>
                <div className="mt-1.5 flex gap-2">
                  <input
                    id="job-skills-input"
                    type="text"
                    value={skillInput}
                    onChange={(e) => setSkillInput(e.target.value)}
                    onKeyDown={handleSkillKeyDown}
                    placeholder="Type a skill and press Enter"
                    className="flex-1 rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                  />
                  <button
                    type="button"
                    onClick={() => handleAddSkill(skillInput)}
                    className="inline-flex items-center gap-1.5 rounded-xl px-4 py-2.5 text-sm font-medium HireNexus-btn-secondary whitespace-nowrap"
                  >
                    <Plus size={15} />
                    <span>Add</span>
                  </button>
                </div>

                {skills.length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {skills.map((skill) => (
                      <span
                        key={skill}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-[rgba(16,32,25,0.12)] bg-[#EFF5F1] px-2.5 py-1 text-xs font-medium text-[#0B3B2C]"
                      >
                        <span>{skill}</span>
                        <button
                          type="button"
                          onClick={() => handleRemoveSkill(skill)}
                          aria-label={`Remove ${skill}`}
                          className="text-[#43574D] hover:text-red-700"
                        >
                          <X size={13} />
                        </button>
                      </span>
                    ))}
                  </div>
                )}

                <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-[#6C7F75]">
                  <span>Suggestions:</span>
                  {SUGGESTED_SKILLS.filter((s) => !skills.includes(s)).map(
                    (suggested) => (
                      <button
                        key={suggested}
                        type="button"
                        onClick={() => handleAddSkill(suggested)}
                        className="rounded-md border border-[rgba(16,32,25,0.1)] bg-white px-2 py-0.5 text-xs text-[#43574D] hover:border-[#52B788] hover:text-[#0B3B2C]"
                      >
                        + {suggested}
                      </button>
                    )
                  )}
                </div>
              </div>

              {/* Preferred Skills */}
              <div>
                <label
                  htmlFor="job-preferred-skills-input"
                  className="block text-sm font-medium text-[#102019]"
                >
                  Preferred Skills <span className="text-xs font-normal text-[#6C7F75]">(Optional)</span>
                </label>
                <div className="mt-1.5 flex gap-2">
                  <input
                    id="job-preferred-skills-input"
                    type="text"
                    value={preferredSkillInput}
                    onChange={(e) => setPreferredSkillInput(e.target.value)}
                    onKeyDown={handlePreferredKeyDown}
                    placeholder="Type a preferred skill and press Enter"
                    className="flex-1 rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                  />
                  <button
                    type="button"
                    onClick={() => handleAddPreferredSkill(preferredSkillInput)}
                    className="inline-flex items-center gap-1.5 rounded-xl px-4 py-2.5 text-sm font-medium HireNexus-btn-secondary whitespace-nowrap"
                  >
                    <Plus size={15} />
                    <span>Add</span>
                  </button>
                </div>

                {preferredSkills.length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {preferredSkills.map((skill) => (
                      <span
                        key={skill}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-[rgba(16,32,25,0.12)] bg-white px-2.5 py-1 text-xs font-medium text-[#43574D]"
                      >
                        <span>{skill}</span>
                        <button
                          type="button"
                          onClick={() => handleRemovePreferredSkill(skill)}
                          aria-label={`Remove preferred ${skill}`}
                          className="text-[#43574D] hover:text-red-700"
                        >
                          <X size={13} />
                        </button>
                      </span>
                    ))}
                  </div>
                )}
              </div>

              <div className="grid gap-5 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="job-experience"
                    className="block text-sm font-medium text-[#102019]"
                  >
                    Experience
                  </label>
                  <select
                    id="job-experience"
                    value={experience}
                    onChange={(e) => setExperience(e.target.value)}
                    className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                  >
                    <option value="0–2 years">0–2 years (Entry)</option>
                    <option value="3–5 years">3–5 years (Mid-Level)</option>
                    <option value="5–8 years">5–8 years (Senior)</option>
                    <option value="8+ years">8+ years (Staff / Lead)</option>
                  </select>
                </div>

                <div>
                  <label
                    htmlFor="job-education"
                    className="block text-sm font-medium text-[#102019]"
                  >
                    Education Requirements
                  </label>
                  <input
                    id="job-education"
                    type="text"
                    required
                    value={education}
                    onChange={(e) => setEducation(e.target.value)}
                    placeholder="Bachelor's in CS or equivalent"
                    className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                  />
                </div>
              </div>

              <div className="flex items-center justify-end gap-3 border-t border-[rgba(16,32,25,0.08)] pt-5">
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-xl px-6 py-2.5 text-sm font-medium HireNexus-btn-primary disabled:opacity-60"
                >
                  {saving ? 'Saving Job...' : 'Save Job'}
                </button>
              </div>
            </form>

            {/* Saved Requisitions Column */}
            <aside className="HireNexus-card overflow-hidden lg:col-span-5">
              <div className="flex items-center justify-between border-b border-[rgba(16,32,25,0.08)] px-6 py-4">
                <div>
                  <h3 className="font-display text-base font-semibold text-[#102019]">
                    Active Requisitions
                  </h3>
                  <p className="text-xs text-[#6C7F75]">
                    {jobs.length} roles ready for resume screening
                  </p>
                </div>
                <Briefcase size={18} className="text-[#1D6F52]" />
              </div>

              {loadingJobs ? (
                <div className="space-y-3 p-6">
                  {[0, 1, 2].map((i) => (
                    <div
                      key={i}
                      className="h-20 animate-pulse rounded-xl bg-[#EFF5F1]"
                    />
                  ))}
                </div>
              ) : jobs.length === 0 ? (
                <div className="px-6 py-10 text-center">
                  <p className="text-sm font-medium text-[#102019]">
                    No job descriptions saved yet
                  </p>
                  <p className="mt-1 text-xs text-[#6C7F75]">
                    Use the form on the left to add your first role.
                  </p>
                </div>
              ) : (
                <ul className="divide-y divide-[rgba(16,32,25,0.08)]">
                  {jobs.map((job) => (
                    <li key={job.id} className="p-5 hover:bg-[#F7F9F7]/70">
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <h4 className="font-display text-sm font-semibold text-[#0B3B2C] truncate">
                            {job.title}
                          </h4>
                          <p className="mt-0.5 text-xs text-[#6C7F75]">
                            {job.company} · {job.experience} · {job.createdAt}
                          </p>
                        </div>

                        <button
                          type="button"
                          onClick={() => handleDeleteJob(job.id)}
                          aria-label={`Delete ${job.title}`}
                          className="rounded-lg p-1.5 text-[#6C7F75] hover:bg-red-50 hover:text-red-700"
                        >
                          <Trash2 size={15} />
                        </button>
                      </div>

                      <p className="mt-2.5 text-xs text-[#43574D] line-clamp-2">
                        {job.description}
                      </p>

                      {job.extractedSuggestions &&
                        (job.extractedSuggestions.suggested_required_skills?.length > 0 ||
                          job.extractedSuggestions.suggested_preferred_skills?.length > 0 ||
                          job.extractedSuggestions.suggested_min_experience != null ||
                          job.extractedSuggestions.suggested_education) && (
                          <div className="mt-3 rounded-lg border border-[#52B788]/30 bg-[#EFF5F1]/60 p-3 text-xs text-[#102019]">
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-semibold text-[#0B3B2C]">
                                Extracted JD Suggestions (Not used in scoring until saved)
                              </span>
                              <button
                                type="button"
                                onClick={() => handleApplySuggestions(job)}
                                className="rounded-md bg-[#0B3B2C] px-2.5 py-1 text-[11px] font-medium text-white hover:bg-[#1D6F52]"
                              >
                                Apply & Save
                              </button>
                            </div>
                            {job.extractedSuggestions.suggested_required_skills?.length > 0 && (
                              <p className="mt-1 text-[#43574D]">
                                Required: {job.extractedSuggestions.suggested_required_skills.join(', ')}
                              </p>
                            )}
                            {job.extractedSuggestions.suggested_preferred_skills?.length > 0 && (
                              <p className="mt-0.5 text-[#43574D]">
                                Preferred: {job.extractedSuggestions.suggested_preferred_skills.join(', ')}
                              </p>
                            )}
                          </div>
                        )}

                      <div className="mt-3 flex items-center justify-between gap-3 text-xs">
                        <span className="truncate text-[#6C7F75]">
                          {job.skills.slice(0, 4).join(' · ')}
                        </span>
                        <Link
                          to={`/upload?jobId=${encodeURIComponent(job.id)}`}
                          className="font-semibold text-[#0B3B2C] hover:underline whitespace-nowrap shrink-0"
                        >
                          Screen Resumes →
                        </Link>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </aside>
          </div>
        </main>
      </div>
    </div>
  );
}
