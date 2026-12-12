import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, ArrowLeft, AlertCircle, CheckCircle2 } from 'lucide-react';
import { authService, session } from '../services/api';

export default function Register() {
  const navigate = useNavigate();
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [company, setCompany] = useState('');
  const [role, setRole] = useState('Talent Acquisition Lead');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [agreeTerms, setAgreeTerms] = useState(true);
  const [showPassword, setShowPassword] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [panelImgFailed, setPanelImgFailed] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setNotice('');

    if (!fullName.trim()) {
      setError('Please enter your full name.');
      return;
    }
    if (!email.trim() || !email.includes('@')) {
      setError('Please enter a valid work email address.');
      return;
    }
    if (!company.trim()) {
      setError('Please enter your company or team name.');
      return;
    }
    if (password.length < 8) {
      setError('Password must be at least 8 characters long.');
      return;
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }
    if (!agreeTerms) {
      setError('Please accept the workspace terms to continue.');
      return;
    }

    setIsSubmitting(true);
    try {
      const response = await authService.register({
        fullName: fullName.trim(),
        email: email.trim(),
        company: company.trim(),
        role,
        password,
      });
      session.save({ token: response.token, user: response.user, remember: true });
      navigate('/dashboard');
    } catch (err) {
      setError(err.message || 'Unable to create account.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleSocialPreview = (provider) => {
    setError('');
    setNotice(
      `${provider} sign-up is not available yet. Please complete the form below.`
    );
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-[#F7F9F7]">
      {/* Left Promotional Dark Emerald Panel */}
      <div className="relative hidden lg:flex flex-col justify-between bg-[#0B3B2C] p-12 text-white">
        <div>
          <Link
            to="/"
            className="inline-flex items-center gap-2.5 text-lg font-bold tracking-tight text-white font-display"
          >
            <span
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-[#1D6F52] text-white"
              aria-hidden="true"
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
                <path
                  d="M5 4.5C5 3.67157 5.67157 3 6.5 3H14.5L19 7.5V19.5C19 20.3284 18.3284 21 17.5 21H6.5C5.67157 21 5 20.3284 5 19.5V4.5Z"
                  stroke="currentColor"
                  strokeWidth="1.75"
                  strokeLinejoin="round"
                />
                <path
                  d="M9 12.5L11.2 14.7L15.5 10"
                  stroke="#95D5B2"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </span>
            <span>HireNexus</span>
          </Link>

          <div className="mt-12 max-w-md">
            <h1 className="font-display text-3xl font-bold leading-tight tracking-tight [text-wrap:balance]">
              Launch structured AI screening for your hiring team.
            </h1>
            <p className="mt-3 text-sm leading-relaxed text-[#D8F3DC]">
              Create a recruiter workspace to define job criteria, batch-screen
              PDF and DOCX resumes, and collaborate on shortlists.
            </p>
          </div>
        </div>

        <div className="my-8 overflow-hidden rounded-2xl border border-white/15 bg-[#114B38] p-2">
          {!panelImgFailed ? (
            <img
              src="/src/assets/images/login_recruitment_visual_1796135187459.jpg"
              alt="Abstract emerald talent matching diagram"
              referrerPolicy="no-referrer"
              onError={() => setPanelImgFailed(true)}
              className="h-64 w-full rounded-xl object-cover"
            />
          ) : (
            <div className="flex h-64 items-center justify-center rounded-xl bg-[#0D3A2B] p-6 text-center text-sm text-[#D8F3DC]">
              Structured Candidate Matching Engine
            </div>
          )}
        </div>

        <div className="flex items-center justify-between border-t border-white/15 pt-6 text-xs text-[#B7E4C7]">
          <span>10x Faster Screening</span>
          <span>95% Match Accuracy</span>
          <span>80% Time Saved</span>
        </div>
      </div>

      {/* Right Registration Form Panel */}
      <div className="flex flex-col justify-center px-6 py-10 sm:px-12 lg:px-16">
        <div className="mx-auto w-full max-w-md">
          <div className="mb-6 flex items-center justify-between">
            <Link
              to="/"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-[#43574D] hover:text-[#0B3B2C]"
            >
              <ArrowLeft size={16} />
              <span>Back to Home</span>
            </Link>
            <span className="font-display text-sm font-bold text-[#0B3B2C] lg:hidden">
              HireNexus
            </span>
          </div>

          <div className="HireNexus-card p-7 sm:p-8">
            <h2 className="font-display text-2xl font-bold text-[#0B3B2C]">
              Create your workspace
            </h2>
            <p className="mt-1.5 text-sm text-[#43574D]">
              Start your recruiting workspace in under a minute.
            </p>

            {error && (
              <div
                role="alert"
                className="mt-5 flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-3.5 py-3 text-sm text-red-800"
              >
                <AlertCircle size={17} className="mt-0.5 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {notice && (
              <div
                role="status"
                className="mt-5 flex items-start gap-2.5 rounded-xl border border-[#52B788]/40 bg-[#EFF5F1] px-3.5 py-3 text-sm text-[#0B3B2C]"
              >
                <CheckCircle2 size={17} className="mt-0.5 shrink-0 text-[#1D6F52]" />
                <span>{notice}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="mt-6 space-y-4">
              <div>
                <label
                  htmlFor="reg-name"
                  className="block text-sm font-medium text-[#102019]"
                >
                  Full Name
                </label>
                <input
                  id="reg-name"
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Your full name"
                  className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                />
              </div>

              <div>
                <label
                  htmlFor="reg-email"
                  className="block text-sm font-medium text-[#102019]"
                >
                  Work Email
                </label>
                <input
                  id="reg-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@company.com"
                  className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                />
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="reg-company"
                    className="block text-sm font-medium text-[#102019]"
                  >
                    Company
                  </label>
                  <input
                    id="reg-company"
                    type="text"
                    required
                    value={company}
                    onChange={(e) => setCompany(e.target.value)}
                    placeholder="Your company name"
                    className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                  />
                </div>

                <div>
                  <label
                    htmlFor="reg-role"
                    className="block text-sm font-medium text-[#102019]"
                  >
                    Role
                  </label>
                  <select
                    id="reg-role"
                    value={role}
                    onChange={(e) => setRole(e.target.value)}
                    className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                  >
                    <option value="Talent Acquisition Lead">Talent Lead</option>
                    <option value="Technical Recruiter">Technical Recruiter</option>
                    <option value="Hiring Manager">Hiring Manager</option>
                    <option value="HR Operations">HR Operations</option>
                  </select>
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="reg-password"
                    className="block text-sm font-medium text-[#102019]"
                  >
                    Password
                  </label>
                  <div className="relative mt-1.5">
                    <input
                      id="reg-password"
                      type={showPassword ? 'text' : 'password'}
                      required
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="Min 8 chars"
                      className="w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white py-2.5 pl-3.5 pr-9 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((prev) => !prev)}
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                      className="absolute right-2 top-1/2 -translate-y-1/2 rounded-md p-1 text-[#6C7F75] hover:text-[#102019]"
                    >
                      {showPassword ? <EyeOff size={15} /> : <Eye size={15} />}
                    </button>
                  </div>
                </div>

                <div>
                  <label
                    htmlFor="reg-confirm"
                    className="block text-sm font-medium text-[#102019]"
                  >
                    Confirm Password
                  </label>
                  <input
                    id="reg-confirm"
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="Repeat password"
                    className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                  />
                </div>
              </div>

              <label className="flex items-start gap-2.5 text-xs text-[#43574D] cursor-pointer pt-1">
                <input
                  type="checkbox"
                  checked={agreeTerms}
                  onChange={(e) => setAgreeTerms(e.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded border-[rgba(16,32,25,0.2)] accent-[#0B3B2C]"
                />
                <span>
                  I agree to the HireNexus workspace terms and data
                  handling guidelines.
                </span>
              </label>

              <button
                type="submit"
                disabled={isSubmitting}
                className="w-full rounded-xl px-4 py-2.5 text-sm font-medium HireNexus-btn-primary disabled:opacity-60"
              >
                {isSubmitting ? 'Creating workspace...' : 'Create Account'}
              </button>
            </form>

            <div className="my-5 flex items-center gap-3 text-xs text-[#6C7F75]">
              <div className="h-px flex-1 bg-[rgba(16,32,25,0.09)]" />
              <span>or continue with</span>
              <div className="h-px flex-1 bg-[rgba(16,32,25,0.09)]" />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => handleSocialPreview('Google')}
                className="flex items-center justify-center gap-2 rounded-xl px-3.5 py-2.5 text-sm font-medium HireNexus-btn-secondary"
              >
                <span>Google</span>
              </button>
              <button
                type="button"
                onClick={() => handleSocialPreview('GitHub')}
                className="flex items-center justify-center gap-2 rounded-xl px-3.5 py-2.5 text-sm font-medium HireNexus-btn-secondary"
              >
                <span>GitHub</span>
              </button>
            </div>

            <p className="mt-6 text-center text-sm text-[#43574D]">
              Already have an account?{' '}
              <Link
                to="/login"
                className="font-semibold text-[#0B3B2C] hover:underline"
              >
                Sign in
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
