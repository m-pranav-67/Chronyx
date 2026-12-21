import React, { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Bell,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  HelpCircle,
  Menu,
  Search,
  User,
  X,
  FolderGit2,
  Settings as SettingsIcon,
} from 'lucide-react';
import { ChronyxLogo } from '../common/ChronyxLogo';
import { SIDEBAR_NAV_ITEMS } from '../navigation/navConfig';

export const AppShell: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [activePopover, setActivePopover] = useState<
    'project' | 'notifications' | 'help' | 'profile' | null
  >(null);
  const navigate = useNavigate();

  const togglePopover = (name: 'project' | 'notifications' | 'help' | 'profile') => {
    setActivePopover((prev) => (prev === name ? null : name));
  };

  return (
    <div className="flex min-h-screen bg-[#080B12] text-white">
      {/* Mobile Backdrop */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 flex flex-col border-r border-[#263449] bg-[#101722] transition-all duration-200 lg:static ${
          collapsed ? 'w-[72px]' : 'w-64'
        } ${mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}`}
      >
        {/* Brand Header */}
        <div className="flex h-16 items-center justify-between border-b border-[#263449] px-4">
          <NavLink to="/" className="focus:outline-none">
            <ChronyxLogo collapsed={collapsed} />
          </NavLink>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="rounded-lg p-1.5 text-[#91A0B5] hover:bg-[#151F2D] hover:text-white lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4" aria-label="Main Navigation">
          {SIDEBAR_NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={() => setMobileOpen(false)}
                title={collapsed ? item.label : undefined}
                className={({ isActive }) =>
                  `group relative flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-[#168BFF]/15 text-[#168BFF] border border-[#168BFF]/30'
                      : 'text-[#91A0B5] hover:bg-[#151F2D] hover:text-white border border-transparent'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </NavLink>
            );
          })}
        </nav>

        {/* Collapse Toggle */}
        <div className="hidden border-t border-[#263449] p-3 lg:block">
          <button
            type="button"
            onClick={() => setCollapsed((c) => !c)}
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-[#263449] bg-[#151F2D] py-2 text-xs font-medium text-[#91A0B5] hover:text-white transition-colors"
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? (
              <ChevronRight className="h-4 w-4" />
            ) : (
              <>
                <ChevronLeft className="h-4 w-4" />
                <span>Collapse</span>
              </>
            )}
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex flex-1 flex-col min-w-0">
        {/* Top Bar */}
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-[#263449] bg-[#080B12]/90 px-4 backdrop-blur-md sm:px-6">
          <div className="flex items-center gap-3 flex-1 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg border border-[#263449] bg-[#101722] p-2 text-[#91A0B5] hover:text-white lg:hidden"
              aria-label="Open navigation menu"
            >
              <Menu className="h-4 w-4" />
            </button>

            {/* Global Search */}
            <div className="relative hidden max-w-md flex-1 sm:block">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#91A0B5]" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search investigations, traces, patches..."
                className="w-full rounded-lg border border-[#263449] bg-[#101722] py-1.5 pl-9 pr-3 text-xs text-white placeholder-[#91A0B5]/70 focus:border-[#168BFF] focus:outline-none"
              />
            </div>
          </div>

          {/* Right Controls */}
          <div className="relative flex items-center gap-2">
            {/* Project Selector */}
            <div className="relative">
              <button
                type="button"
                onClick={() => togglePopover('project')}
                className="flex items-center gap-2 rounded-lg border border-[#263449] bg-[#101722] px-3 py-1.5 text-xs font-medium text-[#91A0B5] hover:border-[#364966] hover:text-white transition-colors"
              >
                <FolderGit2 className="h-3.5 w-3.5 text-[#168BFF]" />
                <span className="hidden md:inline">No Project Selected</span>
                <ChevronDown className="h-3.5 w-3.5" />
              </button>
              {activePopover === 'project' && (
                <div className="absolute right-0 mt-2 w-64 rounded-xl border border-[#263449] bg-[#101722] p-3 shadow-2xl">
                  <p className="text-xs font-semibold text-white">Active Project</p>
                  <p className="mt-1 text-xs text-[#91A0B5]">
                    No projects connected yet. Add a project to select an active workspace.
                  </p>
                  <button
                    type="button"
                    onClick={() => {
                      setActivePopover(null);
                      navigate('/projects');
                    }}
                    className="mt-3 w-full rounded-lg bg-[#168BFF] py-1.5 text-xs font-medium text-white hover:bg-[#0866D9] transition-colors"
                  >
                    Go to Projects
                  </button>
                </div>
              )}
            </div>

            {/* Notifications */}
            <div className="relative">
              <button
                type="button"
                onClick={() => togglePopover('notifications')}
                className="rounded-lg border border-[#263449] bg-[#101722] p-2 text-[#91A0B5] hover:border-[#364966] hover:text-white transition-colors"
                aria-label="Notifications"
              >
                <Bell className="h-4 w-4" />
              </button>
              {activePopover === 'notifications' && (
                <div className="absolute right-0 mt-2 w-72 rounded-xl border border-[#263449] bg-[#101722] p-4 shadow-2xl">
                  <p className="text-xs font-semibold text-white">Notifications</p>
                  <p className="mt-2 text-xs text-[#91A0B5]">
                    No notifications. System events and verification updates will appear here once
                    connected.
                  </p>
                </div>
              )}
            </div>

            {/* Help */}
            <div className="relative">
              <button
                type="button"
                onClick={() => togglePopover('help')}
                className="rounded-lg border border-[#263449] bg-[#101722] p-2 text-[#91A0B5] hover:border-[#364966] hover:text-white transition-colors"
                aria-label="Help"
              >
                <HelpCircle className="h-4 w-4" />
              </button>
              {activePopover === 'help' && (
                <div className="absolute right-0 mt-2 w-72 rounded-xl border border-[#263449] bg-[#101722] p-4 shadow-2xl">
                  <p className="text-xs font-semibold text-white">Chronyx Platform</p>
                  <p className="mt-1.5 text-xs leading-relaxed text-[#91A0B5]">
                    Frontend workspace ready for FastAPI backend and agent service integration.
                  </p>
                </div>
              )}
            </div>

            {/* Profile */}
            <div className="relative">
              <button
                type="button"
                onClick={() => togglePopover('profile')}
                className="flex items-center gap-2 rounded-lg border border-[#263449] bg-[#101722] p-2 text-[#91A0B5] hover:border-[#364966] hover:text-white transition-colors"
                aria-label="Profile and settings"
              >
                <User className="h-4 w-4" />
              </button>
              {activePopover === 'profile' && (
                <div className="absolute right-0 mt-2 w-60 rounded-xl border border-[#263449] bg-[#101722] p-3 shadow-2xl">
                  <p className="text-xs font-semibold text-white">Account Not Configured</p>
                  <p className="mt-1 text-xs text-[#91A0B5]">
                    Sign-in and workspace identity will be available after backend integration.
                  </p>
                  <button
                    type="button"
                    onClick={() => {
                      setActivePopover(null);
                      navigate('/settings');
                    }}
                    className="mt-3 flex w-full items-center justify-center gap-1.5 rounded-lg border border-[#263449] bg-[#151F2D] py-1.5 text-xs font-medium text-white hover:border-[#364966] transition-colors"
                  >
                    <SettingsIcon className="h-3.5 w-3.5" />
                    Open Settings
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
