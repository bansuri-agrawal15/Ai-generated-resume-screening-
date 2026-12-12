import { useEffect, useState } from 'react';
import { CheckCircle2 } from 'lucide-react';
import Sidebar from '../components/Sidebar';
import Navbar from '../components/Navbar';
import { settingsService } from '../services/api';

const INTEGRATIONS = [
  {
    id: 'fastapi',
    name: 'FastAPI Screening Backend',
    description:
      'REST endpoint for PDF/DOCX parsing, embedding scoring, and Postgres persistence.',
    status: 'Awaiting Endpoint',
  },
  {
    id: 'greenhouse',
    name: 'Greenhouse ATS',
    description: 'Sync open requisitions and push shortlisted candidates automatically.',
    status: 'Not Connected',
  },
  {
    id: 'slack',
    name: 'Slack Hiring Alerts',
    description: 'Post high-match candidate notifications into role channels.',
    status: 'Not Connected',
  },
  {
    id: 'calendar',
    name: 'Google Calendar',
    description: 'Coordinate recruiter screen availability from candidate profiles.',
    status: 'Not Connected',
  },
];

export default function Settings() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [settings, setSettings] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [savedNotice, setSavedNotice] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      try {
        const res = await settingsService.getSettings();
        if (active) setSettings(res);
      } catch (err) {
        if (active) setError(err.message || 'Unable to load settings.');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    if (!settings) return;
    setSaving(true);
    setSavedNotice('');
    setError('');
    try {
      await settingsService.saveSettings(settings);
      setSavedNotice('Workspace settings saved.');
    } catch (err) {
      setError(err.message || 'Unable to save settings.');
    } finally {
      setSaving(false);
    }
  };

  const updateProfile = (field, value) => {
    setSettings((prev) => ({
      ...prev,
      profile: { ...prev.profile, [field]: value },
    }));
  };

  const toggleNotification = (field) => {
    setSettings((prev) => ({
      ...prev,
      notifications: {
        ...prev.notifications,
        [field]: !prev.notifications[field],
      },
    }));
  };

  const updatePreference = (field, value) => {
    setSettings((prev) => ({
      ...prev,
      preferences: { ...prev.preferences, [field]: value },
    }));
  };

  return (
    <div className="flex min-h-screen bg-[#F7F9F7] text-[#102019]">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Navbar
          variant="dashboard"
          pageTitle="Settings"
          onToggleSidebar={() => setSidebarOpen(true)}
        />

        <main className="mx-auto w-full max-w-5xl flex-1 space-y-6 px-4 py-6 sm:px-6 lg:px-8">
          <div>
            <h2 className="font-display text-2xl font-bold text-[#0B3B2C]">
              Workspace Settings
            </h2>
            <p className="mt-1 text-sm text-[#43574D]">
              Manage your recruiter profile, notification rules, screening
              preferences, and backend integrations.
            </p>
          </div>

          {savedNotice && (
            <div
              role="status"
              className="flex items-center gap-2.5 rounded-xl border border-[#52B788]/40 bg-[#EFF5F1] px-4 py-3 text-sm text-[#0B3B2C]"
            >
              <CheckCircle2 size={17} className="text-[#1D6F52] shrink-0" />
              <span>{savedNotice}</span>
            </div>
          )}

          {error && (
            <div
              role="alert"
              className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
            >
              <span>{error}</span>
            </div>
          )}

          {loading ? (
            <div className="HireNexus-card h-80 animate-pulse p-6" />
          ) : !settings ? null : (
            <form onSubmit={handleSave} className="space-y-6">
              {/* Profile Settings */}
              <section className="HireNexus-card p-6 sm:p-8 space-y-5">
                <div>
                  <h3 className="font-display text-base font-semibold text-[#102019]">
                    Profile Settings
                  </h3>
                  <p className="text-xs text-[#6C7F75]">
                    Your recruiter identity across shortlist logs and shared reports
                  </p>
                </div>

                <div className="grid gap-5 sm:grid-cols-2">
                  <div>
                    <label
                      htmlFor="set-name"
                      className="block text-sm font-medium text-[#102019]"
                    >
                      Full Name
                    </label>
                    <input
                      id="set-name"
                      type="text"
                      value={settings.profile.name}
                      onChange={(e) => updateProfile('name', e.target.value)}
                      className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                    />
                  </div>
                  <div>
                    <label
                      htmlFor="set-role"
                      className="block text-sm font-medium text-[#102019]"
                    >
                      Title
                    </label>
                    <input
                      id="set-role"
                      type="text"
                      value={settings.profile.role}
                      onChange={(e) => updateProfile('role', e.target.value)}
                      className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                    />
                  </div>
                  <div>
                    <label
                      htmlFor="set-email"
                      className="block text-sm font-medium text-[#102019]"
                    >
                      Work Email
                    </label>
                    <input
                      id="set-email"
                      type="email"
                      value={settings.profile.email}
                      onChange={(e) => updateProfile('email', e.target.value)}
                      className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                    />
                  </div>
                  <div>
                    <label
                      htmlFor="set-company"
                      className="block text-sm font-medium text-[#102019]"
                    >
                      Company / Workspace
                    </label>
                    <input
                      id="set-company"
                      type="text"
                      value={settings.profile.company}
                      onChange={(e) => updateProfile('company', e.target.value)}
                      className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 text-sm text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                    />
                  </div>
                </div>
              </section>

              {/* Notifications & Preferences */}
              <div className="grid gap-6 lg:grid-cols-2">
                <section className="HireNexus-card p-6 space-y-4">
                  <div>
                    <h3 className="font-display text-base font-semibold text-[#102019]">
                      Notifications
                    </h3>
                    <p className="text-xs text-[#6C7F75]">
                      Choose when HireNexus alerts your hiring team
                    </p>
                  </div>

                  <div className="space-y-3 pt-1">
                    {[
                      {
                        key: 'dailyDigest',
                        label: 'Daily screening summary digest',
                      },
                      {
                        key: 'highMatchAlert',
                        label: 'Instant alert for 90%+ candidate matches',
                      },
                      {
                        key: 'weeklyPipelineReport',
                        label: 'Weekly hiring pipeline analytics report',
                      },
                      {
                        key: 'shortlistComments',
                        label: 'Activity alerts on shortlisted profiles',
                      },
                    ].map((item) => (
                      <label
                        key={item.key}
                        className="flex items-center justify-between gap-3 rounded-xl border border-[rgba(16,32,25,0.08)] bg-[#F7F9F7] px-4 py-3 text-sm text-[#102019] cursor-pointer"
                      >
                        <span>{item.label}</span>
                        <input
                          type="checkbox"
                          checked={settings.notifications[item.key]}
                          onChange={() => toggleNotification(item.key)}
                          className="h-4 w-4 accent-[#0B3B2C]"
                        />
                      </label>
                    ))}
                  </div>
                </section>

                <section className="HireNexus-card p-6 space-y-4">
                  <div>
                    <h3 className="font-display text-base font-semibold text-[#102019]">
                      Screening Preferences
                    </h3>
                    <p className="text-xs text-[#6C7F75]">
                      Default scoring thresholds and FastAPI client settings
                    </p>
                  </div>

                  <div>
                    <div className="flex items-center justify-between text-sm">
                      <label
                        htmlFor="pref-threshold"
                        className="font-medium text-[#102019]"
                      >
                        Default Shortlist Threshold
                      </label>
                      <span className="font-mono-tabular font-semibold text-[#0B3B2C]">
                        {settings.preferences.minMatchThreshold}%
                      </span>
                    </div>
                    <input
                      id="pref-threshold"
                      type="range"
                      min={50}
                      max={95}
                      step={5}
                      value={settings.preferences.minMatchThreshold}
                      onChange={(e) =>
                        updatePreference(
                          'minMatchThreshold',
                          Number(e.target.value)
                        )
                      }
                      className="mt-2 w-full accent-[#0B3B2C]"
                    />
                  </div>

                  <label className="flex items-center justify-between gap-3 rounded-xl border border-[rgba(16,32,25,0.08)] bg-[#F7F9F7] px-4 py-3 text-sm text-[#102019] cursor-pointer">
                    <span>Blind screening mode (hide candidate names in lists)</span>
                    <input
                      type="checkbox"
                      checked={settings.preferences.blindScreening}
                      onChange={(e) =>
                        updatePreference('blindScreening', e.target.checked)
                      }
                      className="h-4 w-4 accent-[#0B3B2C]"
                    />
                  </label>

                  <div>
                    <label
                      htmlFor="pref-api"
                      className="block text-sm font-medium text-[#102019]"
                    >
                      FastAPI Backend URL
                    </label>
                    <input
                      id="pref-api"
                      type="url"
                      value={settings.preferences.apiBaseUrl}
                      onChange={(e) =>
                        updatePreference('apiBaseUrl', e.target.value)
                      }
                      className="mt-1.5 w-full rounded-xl border border-[rgba(16,32,25,0.14)] bg-white px-3.5 py-2.5 font-mono-tabular text-xs text-[#102019] focus:border-[#1D6F52] focus:outline-none"
                    />
                  </div>
                </section>
              </div>

              {/* Integrations */}
              <section className="HireNexus-card p-6 sm:p-8 space-y-4">
                <div>
                  <h3 className="font-display text-base font-semibold text-[#102019]">
                    Integrations
                  </h3>
                  <p className="text-xs text-[#6C7F75]">
                    External ATS and backend connections
                  </p>
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  {INTEGRATIONS.map((item) => (
                    <div
                      key={item.id}
                      className="flex flex-col justify-between rounded-xl border border-[rgba(16,32,25,0.09)] bg-[#F7F9F7] p-4"
                    >
                      <div>
                        <div className="flex items-center justify-between gap-2">
                          <h4 className="font-display text-sm font-semibold text-[#0B3B2C]">
                            {item.name}
                          </h4>
                          <span className="text-xs font-medium text-[#6C7F75]">
                            {item.status}
                          </span>
                        </div>
                        <p className="mt-1.5 text-xs text-[#43574D]">
                          {item.description}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              </section>

              <div className="flex justify-end">
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-xl px-6 py-2.5 text-sm font-medium HireNexus-btn-primary disabled:opacity-60"
                >
                  {saving ? 'Saving...' : 'Save Settings'}
                </button>
              </div>
            </form>
          )}
        </main>
      </div>
    </div>
  );
}
