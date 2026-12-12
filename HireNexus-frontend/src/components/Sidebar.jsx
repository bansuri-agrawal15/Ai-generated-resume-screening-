import { Link, NavLink, useNavigate } from 'react-router-dom';
import { authService } from '../services/api';
import {
  LayoutDashboard,
  Briefcase,
  Users,
  BarChart3,
  FileText,
  Settings,
  UploadCloud,
  LogOut,
  X,
} from 'lucide-react';

const NAV_ITEMS = [
  { label: 'Dashboard', to: '/dashboard', icon: LayoutDashboard },
  { label: 'Jobs', to: '/jobs', icon: Briefcase },
  { label: 'Candidates', to: '/candidates', icon: Users },
  { label: 'Analytics', to: '/analytics', icon: BarChart3 },
  { label: 'Reports', to: '/reports', icon: FileText },
  { label: 'Settings', to: '/settings', icon: Settings },
];

export default function Sidebar({ isOpen = false, onClose }) {
  const navigate = useNavigate();

  const handleSignOut = () => {
    authService.logout();
    if (onClose) onClose();
    navigate('/');
  };

  const sidebarBody = (
    <div className="flex h-full flex-col justify-between bg-white border-r border-[rgba(16,32,25,0.08)] px-4 py-5">
      <div>
        <div className="flex items-center justify-between px-2 pb-6">
          <Link
            to="/"
            onClick={onClose}
            className="flex items-center gap-2.5 text-lg font-bold tracking-tight text-[#0B3B2C] font-display whitespace-nowrap"
          >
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
            <span>HireNexus</span>
          </Link>

          {onClose && (
            <button
              type="button"
              onClick={onClose}
              aria-label="Close navigation drawer"
              className="inline-flex lg:hidden h-9 w-9 items-center justify-center rounded-lg text-[#43574D] hover:bg-[#EFF5F1]"
            >
              <X size={18} />
            </button>
          )}
        </div>

        <Link
          to="/upload"
          onClick={onClose}
          className="mb-6 flex w-full items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium HireNexus-btn-primary whitespace-nowrap"
        >
          <UploadCloud size={16} />
          <span>Screen Resumes</span>
        </Link>

        <nav aria-label="Workspace navigation" className="space-y-1">
          {NAV_ITEMS.map(({ label, to, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={onClose}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors whitespace-nowrap ${
                  isActive
                    ? 'bg-[#0B3B2C] text-white'
                    : 'text-[#43574D] hover:bg-[#EFF5F1] hover:text-[#0B3B2C]'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <Icon
                    size={18}
                    className={isActive ? 'text-[#95D5B2]' : 'text-[#6C7F75]'}
                  />
                  <span>{label}</span>
                </>
              )}
            </NavLink>
          ))}
        </nav>
      </div>

      <div className="border-t border-[rgba(16,32,25,0.08)] pt-4 space-y-3">
        <button
          type="button"
          onClick={handleSignOut}
          className="flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium text-[#43574D] hover:bg-[#EFF5F1] hover:text-[#0B3B2C] transition-colors"
        >
          <LogOut size={17} className="text-[#6C7F75]" />
          <span>Back to Home</span>
        </button>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop persistent sidebar */}
      <aside className="hidden lg:block w-64 shrink-0">{sidebarBody}</aside>

      {/* Mobile slide-over drawer */}
      {isOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-[#0B3B2C]/35 backdrop-blur-[1px]"
            onClick={onClose}
            aria-hidden="true"
          />
          <aside className="relative z-50 w-72 max-w-[85vw] h-full">
            {sidebarBody}
          </aside>
        </div>
      )}
    </>
  );
}
