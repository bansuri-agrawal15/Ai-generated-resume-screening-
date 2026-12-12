import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, ArrowLeft, CheckCircle2, AlertCircle } from 'lucide-react';
import { authService, session } from '../services/api';

export default function Login() {
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [resetMode, setResetMode] = useState(false);
  const [resetMessage, setResetMessage] = useState('');
  const [panelImgFailed, setPanelImgFailed] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setResetMessage('');

    const trimmedEmail = email.trim();
    if (!trimmedEmail || !trimmedEmail.includes('@')) {
      setError('Please enter a valid work email address.');
      return;
    }
    if (!password || password.length < 6) {
      setError('Password must be at least 6 characters.');
      return;
    }

    setIsSubmitting(true);
    try {
      const response = await authService.login({
        email: trimmedEmail,
        password,
      });
      session.save({ token: response.token, user: response.user, remember: rememberMe });
      navigate('/dashboard');
    } catch (err) {
      setError(err.message || 'Unable to sign in.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handlePasswordReset = async (e) => {
    e.preventDefault();
    setError('');
    setResetMessage('');
    setIsSubmitting(true);
    try {
      const res = await authService.requestPasswordReset(email.trim());
      setResetMessage(res.message);
    } catch (err) {
      setError(err.message || 'Could not process password reset.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleSocialPreview = (provider) => {
    setError('');
    setResetMessage(
      `${provider} sign-in is not available yet. Please use your work email and password.`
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
              Calm, evidence-first candidate screening for modern teams.
            </h1>
            <p className="mt-3 text-sm leading-relaxed text-[#D8F3DC]">
              Align every open role with structured resume insights, calibrated
              match distributions, and instant shortlist exports.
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

      {/* Right Login Form Panel */}
      <div className="flex flex-col justify-center px-6 py-10 sm:px-12 lg:px-16">
        <div className="mx-auto w-full max-w-md">
          <div className="mb-8 flex items-center justify-between">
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
              {resetMode ? 'Reset your password' : 'Sign in to HireNexus'}
            </h2>
            <p className="mt-1.5 text-sm text-[#43574D]">
              {resetMode
                ? 'Enter your work email to receive a password reset link.'
                : 'Access your recruiting workspace and active candidate pipelines.'}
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

            {resetMessage && (
              <div
                role="status"
                className="mt-5 flex items-start gap-2.5 rounded-xl border border-[#52B788]/40 bg-[#EFF5F1] px-3.5 py-3 text-sm text-[#0B3B2C]"
              >
                <CheckCircle2 size={17} className="mt-0.5 shrink-0 text-[#1D6F52]" />
                <span>{resetMessage}</span>
              </div>
            )}

            {resetMode ? (
              <form onSubmit={handlePasswordReset} className="mt-6 space-y-4">
                <div>
                  <label
                    htmlFor="reset-email"
                    className="block text-sm font-medium text-[#102019]"
                  >
                    Work Email
                  </label>
                  <input
                    id="reset-email"
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="name@company.com"
                    className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                  />
                </div>

                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="w-full rounded-xl px-4 py-2.5 text-sm font-medium HireNexus-btn-primary disabled:opacity-60"
                >
                  {isSubmitting ? 'Sending...' : 'Send Reset Link'}
                </button>

                <button
                  type="button"
                  onClick={() => {
                    setResetMode(false);
                    setError('');
                    setResetMessage('');
                  }}
                  className="w-full text-center text-sm font-medium text-[#1D6F52] hover:text-[#0B3B2C]"
                >
                  Return to Sign In
                </button>
              </form>
            ) : (
              <>
                <form onSubmit={handleSubmit} className="mt-6 space-y-4">
                  <div>
                    <label
                      htmlFor="login-email"
                      className="block text-sm font-medium text-[#102019]"
                    >
                      Email Address
                    </label>
                    <input
                      id="login-email"
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="you@company.com"
                      className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                    />
                  </div>

                  <div>
                    <div className="flex items-center justify-between">
                      <label
                        htmlFor="login-password"
                        className="block text-sm font-medium text-[#102019]"
                      >
                        Password
                      </label>
                      <button
                        type="button"
                        onClick={() => {
                          setResetMode(true);
                          setError('');
                          setResetMessage('');
                        }}
                        className="text-xs font-medium text-[#1D6F52] hover:text-[#0B3B2C]"
                      >
                        Forgot password?
                      </button>
                    </div>
                    <div className="relative mt-1.5">
                      <input
                        id="login-password"
                        type={showPassword ? 'text' : 'password'}
                        required
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        placeholder="Enter password"
                        className="w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white py-2.5 pl-3.5 pr-10 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                      />
                      <button
                        type="button"
                        onClick={() => setShowPassword((prev) => !prev)}
                        aria-label={showPassword ? 'Hide password' : 'Show password'}
                        className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-md p-1 text-[#6C7F75] hover:text-[#102019]"
                      >
                        {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                      </button>
                    </div>
                  </div>

                  <label className="flex items-center gap-2 text-sm text-[#43574D] cursor-pointer">
                    <input
                      type="checkbox"
                      checked={rememberMe}
                      onChange={(e) => setRememberMe(e.target.checked)}
                      className="h-4 w-4 rounded border-[rgba(16,32,25,0.2)] accent-[#0B3B2C]"
                    />
                    <span>Keep me signed in on this device</span>
                  </label>

                  <button
                    type="submit"
                    disabled={isSubmitting}
                    className="w-full rounded-xl px-4 py-2.5 text-sm font-medium HireNexus-btn-primary disabled:opacity-60"
                  >
                    {isSubmitting ? 'Signing in...' : 'Sign In'}
                  </button>
                </form>

                <div className="my-6 flex items-center gap-3 text-xs text-[#6C7F75]">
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
                    <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true">
                      <path
                        fill="#4285F4"
                        d="M23.5 12.27c0-.79-.07-1.54-.19-2.27H12v4.51h6.47c-.29 1.48-1.14 2.73-2.4 3.58v3h3.86c2.26-2.09 3.57-5.17 3.57-8.82z"
                      />
                      <path
                        fill="#34A853"
                        d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.86-3c-1.08.72-2.45 1.16-4.07 1.16-3.13 0-5.78-2.11-6.73-4.96H1.29v3.09C3.26 21.3 7.31 24 12 24z"
                      />
                      <path
                        fill="#FBBC05"
                        d="M5.27 14.29c-.24-.72-.38-1.49-.38-2.29s.14-1.57.38-2.29V6.62H1.29C.47 8.24 0 10.06 0 12s.47 3.76 1.29 5.38l3.98-3.09z"
                      />
                      <path
                        fill="#EA4335"
                        d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.98 3.09c.95-2.85 3.6-4.96 6.73-4.96z"
                      />
                    </svg>
                    <span>Google</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => handleSocialPreview('GitHub')}
                    className="flex items-center justify-center gap-2 rounded-xl px-3.5 py-2.5 text-sm font-medium HireNexus-btn-secondary"
                  >
                    <svg
                      width="16"
                      height="16"
                      viewBox="0 0 24 24"
                      fill="currentColor"
                      aria-hidden="true"
                    >
                      <path d="M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695-.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99.105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225-.12-.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405c2.295-1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.905 1.23 3.225 0 4.605-2.805 5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 0 .315.225.69.825.57A12.02 12.02 0 0024 12c0-6.63-5.37-12-12-12z" />
                    </svg>
                    <span>GitHub</span>
                  </button>
                </div>

                <p className="mt-6 text-center text-sm text-[#43574D]">
                  New to HireNexus?{' '}
                  <Link
                    to="/register"
                    className="font-semibold text-[#0B3B2C] hover:underline"
                  >
                    Create an account
                  </Link>
                </p>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
