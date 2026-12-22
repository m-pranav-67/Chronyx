import React, { useEffect, useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { ChevronDown, ChevronLeft, ChevronRight } from 'lucide-react';
import { ChronyxLogo } from '../common/ChronyxLogo';
import { SIDEBAR_NAV_ITEMS } from '../navigation/navConfig';
import { ExpandableSearch } from '../interactions/ExpandableSearch';
import { OriginMenu } from '../interactions/OriginMenu';
import { GlyphIcon } from '../icons/GlyphIcon';

export const AppShell: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [booting, setBooting] = useState(true);
  const [activePopover, setActivePopover] = useState<'project' | 'help' | 'profile' | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    const timer = setTimeout(() => setBooting(false), 320);
    return () => clearTimeout(timer);
  }, []);

  const togglePopover = (name: 'project' | 'help' | 'profile') => {
    setActivePopover((prev) => (prev === name ? null : name));
  };

  if (booting) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#0B132B] text-white">
        <ChronyxLogo size="lg" />
        <div className="mt-6 h-1 w-48 overflow-hidden rounded-full bg-[#162038]">
          <div className="h-full w-1/2 animate-pulse rounded-full bg-[#DC143C]" />
        </div>
        <p className="mt-3 font-mono text-xs tracking-wider text-[#CBD5E1]">
          INITIALIZING WORKSPACE...
        </p>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen bg-[#0B132B] text-white">
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 backdrop-blur-xs lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 flex flex-col border-r border-[#243559] bg-[#0F172A] transition-all duration-200 lg:static ${
          collapsed ? 'w-[72px]' : 'w-64'
        } ${mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}`}
      >
        <div className="flex h-16 items-center justify-between border-b border-[#243559] px-4">
          <NavLink to="/" className="focus:outline-none">
            <ChronyxLogo collapsed={collapsed} />
          </NavLink>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="rounded-lg p-1.5 text-[#CBD5E1] hover:bg-[#162038] hover:text-white lg:hidden"
            aria-label="Close navigation"
          >
            <GlyphIcon name="close" size={16} />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4" aria-label="Main Navigation">
          {SIDEBAR_NAV_ITEMS.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              onClick={() => setMobileOpen(false)}
              title={collapsed ? item.label : undefined}
              className={({ isActive }) =>
                `group relative flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-[#2563EB]/20 text-white border border-[#2563EB]/60 font-semibold'
                    : 'text-[#CBD5E1] hover:bg-[#162038] hover:text-white border border-transparent'
                }`
              }
            >
              <GlyphIcon name={item.glyph} size={20} />
              {!collapsed && <span className="truncate">{item.label}</span>}
            </NavLink>
          ))}
        </nav>

        <div className="hidden border-t border-[#243559] p-3 lg:block">
          <button
            type="button"
            onClick={() => setCollapsed((c) => !c)}
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-[#243559] bg-[#162038] py-2 text-xs font-medium text-[#CBD5E1] hover:border-[#3B82F6] hover:text-white transition-colors"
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
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-[#243559] bg-[#0F172A]/95 px-4 backdrop-blur-md sm:px-6">
          <div className="flex items-center gap-3 flex-1 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg border border-[#243559] bg-[#162038] p-2 text-[#CBD5E1] hover:text-white lg:hidden"
              aria-label="Open navigation menu"
            >
              <GlyphIcon name="menu" size={16} />
            </button>

            <ExpandableSearch
              value={searchQuery}
              onChange={setSearchQuery}
              placeholder="Search investigations, traces, patches..."
            />
          </div>

          <div className="relative flex items-center gap-2">
            <OriginMenu
              open={activePopover === 'project'}
              onClose={() => setActivePopover(null)}
              trigger={
                <button
                  type="button"
                  onClick={() => togglePopover('project')}
                  className="flex items-center gap-2 rounded-lg border border-[#243559] bg-[#162038] px-3 py-1.5 text-xs font-medium text-[#CBD5E1] hover:border-[#3B82F6] hover:text-white transition-colors"
                >
                  <GlyphIcon name="repository" size={16} />
                  <span className="hidden md:inline">No Project Selected</span>
                  <ChevronDown className="h-3.5 w-3.5" />
                </button>
              }
            >
              <p className="text-xs font-semibold text-white">Active Project</p>
              <p className="mt-1 text-xs text-[#CBD5E1]">
                No projects connected yet. Add a project to select an active workspace.
              </p>
              <button
                type="button"
                onClick={() => {
                  setActivePopover(null);
                  navigate('/projects');
                }}
                className="mt-3 w-full rounded-lg bg-[#DC143C] py-1.5 text-xs font-semibold text-white hover:bg-[#B91C1C] transition-colors"
              >
                Go to Projects
              </button>
            </OriginMenu>

            <OriginMenu
              open={activePopover === 'help'}
              onClose={() => setActivePopover(null)}
              widthClass="w-72"
              trigger={
                <button
                  type="button"
                  onClick={() => togglePopover('help')}
                  className="rounded-lg border border-[#243559] bg-[#162038] p-2 text-[#CBD5E1] hover:border-[#3B82F6] hover:text-white transition-colors"
                  aria-label="Help"
                >
                  <GlyphIcon name="help" size={16} />
                </button>
              }
            >
              <p className="text-xs font-semibold text-white">Null Force Platform</p>
              <p className="mt-1.5 text-xs leading-relaxed text-[#CBD5E1]">
                Frontend workspace ready for FastAPI backend and agent service integration.
              </p>
            </OriginMenu>

            <OriginMenu
              open={activePopover === 'profile'}
              onClose={() => setActivePopover(null)}
              widthClass="w-60"
              trigger={
                <button
                  type="button"
                  onClick={() => togglePopover('profile')}
                  className="flex items-center gap-2 rounded-lg border border-[#243559] bg-[#162038] p-2 text-[#CBD5E1] hover:border-[#3B82F6] hover:text-white transition-colors"
                  aria-label="Profile and settings"
                >
                  <GlyphIcon name="user" size={16} />
                </button>
              }
            >
              <p className="text-xs font-semibold text-white">Account Not Configured</p>
              <p className="mt-1 text-xs text-[#CBD5E1]">
                Sign-in and workspace identity will be available after backend integration.
              </p>
              <button
                type="button"
                onClick={() => {
                  setActivePopover(null);
                  navigate('/settings');
                }}
                className="mt-3 flex w-full items-center justify-center gap-1.5 rounded-lg border border-[#243559] bg-[#0F172A] py-1.5 text-xs font-medium text-white hover:border-[#3B82F6] transition-colors"
              >
                <GlyphIcon name="settings" size={14} />
                Open Settings
              </button>
            </OriginMenu>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
