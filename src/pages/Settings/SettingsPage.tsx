import React, { useState } from 'react';
import { Settings as SettingsIcon } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { StatusBadge } from '../../components/common/StatusBadge';
import { ToggleSquash } from '../../components/interactions/ToggleSquash';
import { HoldToConfirm } from '../../components/interactions/HoldToConfirm';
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
                  ? 'bg-[#E9F9FB] text-[#121D20] border border-[#24D2E9]/50 font-semibold'
                  : 'text-[#64757A] hover:bg-white hover:text-[#121D20] border border-transparent'
              }`}
            >
              <span>{sec}</span>
            </button>
          ))}
        </nav>

        {/* Settings Panel */}
        <form
          onSubmit={handleSaveLocal}
          className="rounded-xl border border-[#DCE7E9] bg-white p-6 lg:col-span-9 space-y-5 shadow-xs"
        >
          <div className="flex items-center justify-between border-b border-[#DCE7E9] pb-4">
            <div className="flex items-center gap-2">
              <SettingsIcon className="h-4 w-4 text-[#3C5BE7]" />
              <h2 className="text-base font-semibold text-[#121D20]">{activeSection}</h2>
            </div>
            <StatusBadge label="Unconfigured" />
          </div>

          {activeSection === 'General' && (
            <div className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-[#121D20]">
                  FastAPI Backend Endpoint (Future Integration)
                </label>
                <input
                  type="url"
                  value={backendUrl}
                  onChange={(e) => setBackendUrl(e.target.value)}
                  placeholder="https://api.nullforce.internal"
                  className="mt-1.5 w-full max-w-md rounded-lg border border-[#DCE7E9] bg-[#F5F9FA] px-3 py-2 text-xs font-mono text-[#121D20] placeholder-[#64757A]/60 focus:border-[#24D2E9] focus:outline-none"
                />
              </div>
            </div>
          )}

          {activeSection === 'Profile' && (
            <p className="text-xs text-[#64757A]">
              No user account is signed in. Authentication and profile details will appear here
              after backend integration.
            </p>
          )}

          {activeSection === 'Appearance' && (
            <div className="flex items-center justify-between max-w-md text-xs text-[#121D20]">
              <span>Compact Table & Panel Density</span>
              <ToggleSquash
                checked={compactDensity}
                onChange={setCompactDensity}
                label="Compact Table and Panel Density"
              />
            </div>
          )}

          {activeSection === 'Notifications' && (
            <div className="flex items-center justify-between max-w-md text-xs text-[#121D20]">
              <span>Notify on Verification Completion (when connected)</span>
              <ToggleSquash
                checked={notifyVerification}
                onChange={setNotifyVerification}
                label="Notify on Verification Completion"
              />
            </div>
          )}

          {(activeSection === 'Project Preferences' ||
            activeSection === 'Data Management' ||
            activeSection === 'Agent Configuration') && (
            <p className="text-xs text-[#64757A]">
              {activeSection} controls will become active once a Null Force backend service is
              connected.
            </p>
          )}

          {activeSection === 'System Information' && (
            <dl className="space-y-2 text-xs">
              <div className="flex justify-between max-w-md border-b border-[#DCE7E9] pb-2">
                <dt className="text-[#64757A]">Frontend Mode</dt>
                <dd className="font-mono text-[#121D20]">Standalone UI (No Backend)</dd>
              </div>
              <div className="flex justify-between max-w-md border-b border-[#DCE7E9] pb-2">
                <dt className="text-[#64757A]">Backend Status</dt>
                <dd className="font-mono text-[#C98F35]">Not Connected</dd>
              </div>
            </dl>
          )}

          <div className="flex flex-wrap items-center gap-3 pt-2">
            <button
              type="submit"
              className="rounded-lg bg-[#24D2E9] px-4 py-2 text-xs font-semibold text-[#121D20] hover:bg-[#1EC0D6] transition-colors"
            >
              Save Local Preferences
            </button>
            <HoldToConfirm
              label="Reset Local Preferences"
              onConfirm={() => {
                setBackendUrl('');
                setCompactDensity(false);
                setNotifyVerification(true);
                addToast({
                  title: 'Local preferences reset',
                  variant: 'info',
                });
              }}
            />
          </div>
        </form>
      </div>
    </div>
  );
};
