import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { authService } from '../services/api';
import { Menu, Search, X, ChevronDown, LogOut, LayoutDashboard } from 'lucide-react';


function BrandMark() {
  return (
    <span
      className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-[#0B3B2C] text-white shrink-0"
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
          stroke="#74C69D"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </span>
  );
}

export default function Navbar({
  variant = 'landing',
  pageTitle = 'Dashboard',
  searchQuery = '',
  onSearchChange,
  onToggleSidebar,
}) {
  const user = JSON.parse(localStorage.getItem('user') || 'null') || {
    name: 'Recruiter',
    role: 'Recruiter',
    avatar: ''
  };
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [profileMenuOpen, setProfileMenuOpen] = useState(false);

  if (variant === 'landing') {
    return (
      <header className="sticky top-0 z-30 border-b border-[rgba(16,32,25,0.08)] bg-[#F7F9F7]/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-8 px-6 py-4">
          {/* Zone 1: Brand Wordmark */}
          <Link
            to="/"
            className="flex items-center gap-2.5 text-lg font-bold tracking-tight text-[#0B3B2C] whitespace-nowrap shrink-0 font-display focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#114B38] rounded-md"
          >
            <BrandMark />
            <span>HireNexus</span>
          </Link>

          {/* Zone 2: Concise single-line nav links */}
          <nav
            aria-label="Primary navigation"
            className="hidden md:flex items-center gap-7 text-sm font-medium text-[#43574D]"
          >
            <a
              href="#platform"
              className="hover:text-[#0B3B2C] transition-colors whitespace-nowrap shrink-0"
            >
              Platform
            </a>
            <a
              href="#workflow"
              className="hover:text-[#0B3B2C] transition-colors whitespace-nowrap shrink-0"
            >
              Workflow
            </a>
            <a
              href="#metrics"
              className="hover:text-[#0B3B2C] transition-colors whitespace-nowrap shrink-0"
            >
              Results
            </a>
            <Link
              to="/login"
              className="hover:text-[#0B3B2C] transition-colors whitespace-nowrap shrink-0"
            >
              Sign In
            </Link>
          </nav>

          {/* Zone 3: Single Primary Action */}
          <div className="flex items-center gap-3 shrink-0">
            <Link
              to="/dashboard"
              className="hidden sm:inline-flex items-center justify-center rounded-xl px-4 py-2.5 text-sm font-medium HireNexus-btn-primary whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0B3B2C]"
            >
              Start Free Trial
            </Link>

            <button
              type="button"
              onClick={() => setMobileMenuOpen((prev) => !prev)}
              aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
              aria-expanded={mobileMenuOpen}
              className="inline-flex md:hidden h-10 w-10 items-center justify-center rounded-lg border border-[rgba(16,32,25,0.14)] bg-white text-[#102019]"
            >
              {mobileMenuOpen ? <X size={18} /> : <Menu size={18} />}
            </button>
          </div>
        </div>

        {mobileMenuOpen && (
          <div className="border-t border-[rgba(16,32,25,0.08)] bg-white px-6 py-4 md:hidden">
            <nav className="flex flex-col gap-3 text-sm font-medium text-[#102019]">
              <a
                href="#platform"
                onClick={() => setMobileMenuOpen(false)}
                className="py-2 hover:text-[#0B3B2C]"
              >
                Platform
              </a>
              <a
                href="#workflow"
                onClick={() => setMobileMenuOpen(false)}
                className="py-2 hover:text-[#0B3B2C]"
              >
                Workflow
              </a>
              <a
                href="#metrics"
                onClick={() => setMobileMenuOpen(false)}
                className="py-2 hover:text-[#0B3B2C]"
              >
                Results
              </a>
              <Link
                to="/login"
                onClick={() => setMobileMenuOpen(false)}
                className="py-2 hover:text-[#0B3B2C]"
              >
                Sign In
              </Link>
              <Link
                to="/dashboard"
                onClick={() => setMobileMenuOpen(false)}
                className="mt-1 inline-flex items-center justify-center rounded-xl px-4 py-2.5 text-sm font-medium HireNexus-btn-primary"
              >
                Start Free Trial
              </Link>
            </nav>
          </div>
        )}
      </header>
    );
  }

  // Dashboard / Workspace Navbar
  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-4 border-b border-[rgba(16,32,25,0.08)] bg-white/90 px-4 sm:px-6 lg:px-8 backdrop-blur-md">
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={onToggleSidebar}
          aria-label="Open sidebar navigation"
          className="inline-flex lg:hidden h-10 w-10 items-center justify-center rounded-lg border border-[rgba(16,32,25,0.12)] text-[#102019] hover:bg-[#EFF5F1] shrink-0"
        >
          <Menu size={18} />
        </button>

        <div className="flex items-center gap-2 text-sm min-w-0">
          <h1 className="font-display text-base sm:text-lg font-semibold text-[#102019] truncate">
            {pageTitle}
          </h1>
        </div>
      </div>

      <div className="flex items-center gap-3 sm:gap-4 shrink-0">
        {typeof onSearchChange === 'function' && (
          <label className="relative hidden md:block w-64 lg:w-72">
            <span className="sr-only">Search candidates or roles</span>
            <Search
              size={16}
              className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[#6C7F75]"
            />
            <input
              type="search"
              value={searchQuery}
              onChange={(e) => onSearchChange(e.target.value)}
              placeholder="Search candidates or roles..."
              className="w-full rounded-xl border border-[rgba(16,32,25,0.12)] bg-[#F7F9F7] py-2 pl-9 pr-3 text-sm text-[#102019] placeholder:text-[#6C7F75] focus:border-[#1D6F52] focus:bg-white focus:outline-none"
            />
          </label>
        )}

        <div className="relative">
          <button
            type="button"
            onClick={() => setProfileMenuOpen((prev) => !prev)}
            aria-expanded={profileMenuOpen}
            aria-label="Account menu"
            className="flex items-center gap-2.5 rounded-xl border border-[rgba(16,32,25,0.1)] bg-[#F7F9F7] px-2.5 py-1.5 text-left hover:bg-[#EFF5F1] transition-colors"
          >
            {user.avatar ? (
              <img
                src={user.avatar}
                alt={user.name}
                referrerPolicy="no-referrer"
                className="h-8 w-8 rounded-lg object-cover bg-[#D8F3DC] shrink-0"
              />
            ) : (
              <span
                aria-hidden="true"
                className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#D8F3DC] text-xs font-semibold text-[#0B3B2C]"
              >
                {(user.name || 'R').charAt(0).toUpperCase()}
              </span>
            )}
            <div className="hidden sm:block leading-tight">
              <p className="text-xs font-semibold text-[#102019] whitespace-nowrap">
                {user.name}
              </p>
              <p className="text-[11px] text-[#6C7F75] whitespace-nowrap">
                {user.role}
              </p>
            </div>
            <ChevronDown size={14} className="text-[#6C7F75] hidden sm:block" />
          </button>

          {profileMenuOpen && (
            <div
              role="menu"
              className="absolute right-0 mt-2 w-52 rounded-xl border border-[rgba(16,32,25,0.1)] bg-white p-1.5 shadow-lg"
            >
              <button
                type="button"
                role="menuitem"
                onClick={() => {
                  setProfileMenuOpen(false);
                  navigate('/dashboard');
                }}
                className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-[#102019] hover:bg-[#EFF5F1]"
              >
                <LayoutDashboard size={15} className="text-[#43574D]" />
                <span>Recruiter Dashboard</span>
              </button>
              <button
                type="button"
                role="menuitem"
                onClick={() => {
                  setProfileMenuOpen(false);
                  authService.logout();
                  navigate('/login');
                }}
                className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-[#102019] hover:bg-[#EFF5F1]"
              >
                <LogOut size={15} className="text-[#43574D]" />
                <span>Sign Out</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}