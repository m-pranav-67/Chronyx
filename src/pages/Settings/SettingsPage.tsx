import React, { useState } from 'react';
import { Settings as SettingsIcon } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { StatusBadge } from '../../components/common/StatusBadge';
import { useToast } from '../../hooks/useToast';

type SettingsSection =
  | 'General'
  | 'Profile'
  | 'Appearance'
  | 'Notifications'
  | 'Project Preferences'
  | 'Data Management'
  | 'Agent Configuration'
  | 'System Information';

const SECTIONS: SettingsSection[] = [
  'General',
  'Profile',
  'Appearance',
  'Notifications',
  'Project Preferences',
  'Data Management',
  'Agent Configuration',
  'System Information',
];

export const SettingsPage: React.FC = () => {
  const { addToast } = useToast();
  const [activeSection, setActiveSection] = useState<SettingsSection>('General');
  const [backendUrl, setBackendUrl] = useState('');
  const [compactDensity, setCompactDensity] = useState(false);
  const [notifyVerification, setNotifyVerification] = useState(true);

  const handleSaveLocal = (e: React.FormEvent) => {
    e.preventDefault();
    addToast({
      title: 'Preferences updated in local state',
      description: 'No external backend is connected; settings are not persisted remotely.',
      variant: 'info',
    });
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Settings"
        description="Configure local interface preferences and future FastAPI backend integration."
        badge="Local State Only"
      />

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Settings Navigation */}
        <nav className="space-y-1 lg:col-span-3" aria-label="Settings sections">
          {SECTIONS.map((sec) => (
            <button
              key={sec}
              type="button"
              onClick={() => setActiveSection(sec)}
              className={`flex w-full items-center justify-between rounded-lg px-3.5 py-2.5 text-left text-xs font-medium transition-colors ${
                activeSection === sec
                  ? 'bg-[#168BFF]/15 text-[#168BFF] border border-[#168BFF]/30'
                  : 'text-[#91A0B5] hover:bg-[#101722] hover:text-white border border-transparent'
              }`}
            >
              <span>{sec}</span>
            </button>
          ))}
        </nav>

        {/* Settings Panel */}
        <form
          onSubmit={handleSaveLocal}
          className="rounded-xl border border-[#263449] bg-[#101722] p-6 lg:col-span-9 space-y-5"
        >
          <div className="flex items-center justify-between border-b border-[#263449] pb-4">
            <div className="flex items-center gap-2">
              <SettingsIcon className="h-4 w-4 text-[#168BFF]" />
              <h2 className="text-base font-semibold text-white">{activeSection}</h2>
            </div>
            <StatusBadge label="Unconfigured" />
          </div>

          {activeSection === 'General' && (
            <div className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-white">
                  FastAPI Backend Endpoint (Future Integration)
                </label>
                <input
                  type="url"
                  value={backendUrl}
                  onChange={(e) => setBackendUrl(e.target.value)}
                  placeholder="https://api.chronyx.internal"
                  className="mt-1.5 w-full max-w-md rounded-lg border border-[#263449] bg-[#080B12] px-3 py-2 text-xs font-mono text-white placeholder-[#91A0B5]/60 focus:border-[#168BFF] focus:outline-none"
                />
              </div>
            </div>
          )}

          {activeSection === 'Profile' && (
            <p className="text-xs text-[#91A0B5]">
              No user account is signed in. Authentication and profile details will appear here
              after backend integration.
            </p>
          )}

          {activeSection === 'Appearance' && (
            <label className="flex items-center justify-between max-w-md text-xs text-white">
              <span>Compact Table & Panel Density</span>
              <input
                type="checkbox"
                checked={compactDensity}
                onChange={(e) => setCompactDensity(e.target.checked)}
                className="h-4 w-4 accent-[#168BFF]"
              />
            </label>
          )}

          {activeSection === 'Notifications' && (
            <label className="flex items-center justify-between max-w-md text-xs text-white">
              <span>Notify on Verification Completion (when connected)</span>
              <input
                type="checkbox"
                checked={notifyVerification}
                onChange={(e) => setNotifyVerification(e.target.checked)}
                className="h-4 w-4 accent-[#168BFF]"
              />
            </label>
          )}

          {(activeSection === 'Project Preferences' ||
            activeSection === 'Data Management' ||
            activeSection === 'Agent Configuration') && (
            <p className="text-xs text-[#91A0B5]">
              {activeSection} controls will become active once a Chronyx backend service is
              connected.
            </p>
          )}

          {activeSection === 'System Information' && (
            <dl className="space-y-2 text-xs">
              <div className="flex justify-between max-w-md border-b border-[#263449] pb-2">
                <dt className="text-[#91A0B5]">Frontend Mode</dt>
                <dd className="font-mono text-white">Standalone UI (No Backend)</dd>
              </div>
              <div className="flex justify-between max-w-md border-b border-[#263449] pb-2">
                <dt className="text-[#91A0B5]">Backend Status</dt>
                <dd className="font-mono text-amber-400">Not Connected</dd>
              </div>
            </dl>
          )}

          <div className="pt-2">
            <button
              type="submit"
              className="rounded-lg bg-[#168BFF] px-4 py-2 text-xs font-medium text-white hover:bg-[#0866D9] transition-colors"
            >
              Save Local Preferences
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
