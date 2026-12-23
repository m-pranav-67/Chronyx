import React, { useEffect, useMemo, useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate, Link } from 'react-router-dom';
import { ChevronDown, Search } from 'lucide-react';
import { ChronyxLogo } from '../common/ChronyxLogo';
import { DittoCornerWaves } from '../common/DittoCornerWaves';
import { SIDEBAR_NAV_GROUPS, ALL_NAV_ITEMS } from '../navigation/navConfig';
import { OriginMenu } from '../interactions/OriginMenu';
import { GlyphIcon } from '../icons/GlyphIcon';

export const AppShell: React.FC = () => {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [sidebarWidth, setSidebarWidth] = useState(256);
  const [topbarHeight, setTopbarHeight] = useState(64);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [expandedGroups, setExpandedGroups] = useState<Record<string, boolean>>({
    command: true,
    investigation: true,
    intelligence: true,
    system: true,
  });
  const [activePopover, setActivePopover] = useState<'project' | 'help' | 'profile' | null>(null);
  const navigate = useNavigate();
  const location = useLocation();

  const isCompactSidebar = sidebarWidth < 130;

  const startSidebarResize = (e: React.MouseEvent) => {
    e.preventDefault();
    const onMove = (ev: MouseEvent) => {
      const next = Math.max(72, Math.min(360, ev.clientX));
      setSidebarWidth(next);
    };
    const onUp = () => {
      window.removeEventListener('mousemove', onMove);
      window.removeEventListener('mouseup', onUp);
    };
    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseup', onUp);
  };

  const startTopbarResize = (e: React.MouseEvent) => {
    e.preventDefault();
    const onMove = (ev: MouseEvent) => {
      const next = Math.max(52, Math.min(112, ev.clientY));
      setTopbarHeight(next);
    };
    const onUp = () => {
      window.removeEventListener('mousemove', onMove);
      window.removeEventListener('mouseup', onUp);
    };
    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseup', onUp);
  };

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setSearchOpen((prev) => !prev);
      } else if (e.key === 'Escape') {
        setSearchOpen(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  const toggleGroup = (id: string) => {
    setExpandedGroups((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const togglePopover = (name: 'project' | 'help' | 'profile') => {
    setActivePopover((prev) => (prev === name ? null : name));
  };

  const searchResults = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return ALL_NAV_ITEMS;
    return ALL_NAV_ITEMS.filter(
      (item) =>
        item.label.toLowerCase().includes(q) ||
        item.shortDesc.toLowerCase().includes(q) ||
        item.keywords.some((k) => k.includes(q))
    );
  }, [searchQuery]);

  const currentBreadcrumb = useMemo(() => {
    for (const group of SIDEBAR_NAV_GROUPS) {
      const match = group.items.find(
        (item) =>
          location.pathname === item.path || location.pathname.startsWith(`${item.path}/`)
      );
      if (match) {
        return { group: group.title, item: match };
      }
    }
    return null;
  }, [location.pathname]);

  return (
    <div className="relative flex min-h-screen bg-[#17191C] text-[#F1F3F2]">
      <DittoCornerWaves />

      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 backdrop-blur-xs lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Resizable Modular Cybernetic Sidebar */}
      <aside
        style={{ width: `${sidebarWidth}px` }}
        className={`relative fixed inset-y-0 left-0 z-50 flex flex-col border-r border-[#3A4147] bg-[#17191C]/95 backdrop-blur-sm text-[#F1F3F2] transition-transform duration-200 lg:static lg:translate-x-0 shrink-0 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div
          style={{ height: `${topbarHeight}px` }}
          className="flex items-center justify-between border-b border-[#3A4147] px-4 shrink-0"
        >
          <NavLink to="/" className="focus:outline-none">
            <ChronyxLogo collapsed={isCompactSidebar} />
          </NavLink>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="rounded-lg p-1.5 text-[#C5C8C4] hover:bg-[#252B30] hover:text-white lg:hidden"
            aria-label="Close navigation"
          >
            <GlyphIcon name="close" size={16} color="#F1F3F2" />
          </button>
        </div>

        {/* Grouped Modular Navigation Blocks */}
        <nav className="flex-1 space-y-4 overflow-y-auto px-3 py-4" aria-label="Main Navigation">
          {SIDEBAR_NAV_GROUPS.map((group) => {
            const isOpen = expandedGroups[group.id] ?? true;
            return (
              <div key={group.id} className="space-y-1">
                {!isCompactSidebar && (
                  <button
                    type="button"
                    onClick={() => toggleGroup(group.id)}
                    className="flex w-full items-center justify-between px-2 py-1 text-[10px] font-semibold tracking-[0.14em] text-[#C5C8C4]/70 hover:text-[#D8B83F] transition-colors"
                  >
                    <span>
                      {group.code} — {group.title}
                    </span>
                    <ChevronDown
                      className={`h-3 w-3 transition-transform duration-150 ${
                        isOpen ? 'rotate-0' : '-rotate-90'
                      }`}
                    />
                  </button>
                )}

                {(isOpen || isCompactSidebar) && (
                  <div className="space-y-1">
                    {group.items.map((item) => (
                      <NavLink
                        key={item.path}
                        to={item.path}
                        onClick={() => setMobileOpen(false)}
                        title={isCompactSidebar ? item.label : undefined}
                        className={({ isActive }) =>
                          `group relative flex h-10 items-center ${
                            isCompactSidebar ? 'justify-center px-0' : 'gap-2.5 px-3'
                          } rounded-lg border transition-colors duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#D8B83F]/60 ${
                            isActive
                              ? 'border-[#D8B83F]/70 bg-[#D8B83F]/15 text-[#F1F3F2]'
                              : 'border-transparent bg-transparent text-[#C5C8C4] hover:border-[#3A4147] hover:bg-[#252B30] hover:text-[#F1F3F2]'
                          }`
                        }
                      >
                        {({ isActive }) => (
                          <>
                            {isActive && (
                              <span className="absolute left-0 top-2 bottom-2 w-0.5 rounded-r bg-[#D8B83F]" />
                            )}
                            <span
                              className={`flex h-5 w-5 shrink-0 items-center justify-center transition-all duration-150 ease-out ${
                                isCompactSidebar || isActive
                                  ? 'opacity-100 scale-100'
                                  : 'opacity-0 scale-90 group-hover:opacity-100 group-hover:scale-100 group-focus-visible:opacity-100 group-focus-visible:scale-100'
                              }`}
                            >
                              <GlyphIcon name={item.glyph} size={17} />
                            </span>
                            {!isCompactSidebar && (
                              <span className="truncate text-xs font-medium">{item.label}</span>
                            )}
                          </>
                        )}
                      </NavLink>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </nav>

        {/* Sidebar Horizontal Resize Handle (ew-resize arrow) */}
        <div
          onMouseDown={startSidebarResize}
          role="separator"
          aria-orientation="vertical"
          aria-label="Resize sidebar"
          className="hidden lg:block absolute inset-y-0 right-0 w-1.5 cursor-ew-resize hover:bg-[#D8B83F]/50 transition-colors"
        />
      </aside>

      {/* Main Content Area */}
      <div className="flex flex-1 flex-col min-w-0">
        <header
          style={{ height: `${topbarHeight}px` }}
          className="relative sticky top-0 z-30 flex items-center justify-between gap-4 border-b border-[#3A4147] bg-[#17191C]/95 px-4 backdrop-blur-md sm:px-6 shrink-0"
        >
          <div className="flex items-center gap-3 flex-1 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg border border-[#3A4147] bg-[#252B30] p-2 text-[#F1F3F2] lg:hidden"
              aria-label="Open navigation menu"
            >
              <GlyphIcon name="menu" size={16} />
            </button>

            {/* Global Ctrl+K Navigation Search Trigger */}
            <button
              type="button"
              onClick={() => setSearchOpen(true)}
              className="inline-flex items-center gap-2.5 rounded-lg border border-[#3A4147] bg-[#252B30] px-3 py-1.5 text-xs text-[#C5C8C4] hover:border-[#D8B83F] hover:text-white transition-colors"
            >
              <Search className="h-3.5 w-3.5 text-[#D8B83F]" />
              <span className="hidden sm:inline">Jump to workspace...</span>
              <kbd className="hidden rounded border border-[#3A4147] bg-[#17191C] px-1.5 py-0.5 font-mono text-[10px] text-[#C5C8C4] md:inline">
                Ctrl+K
              </kbd>
            </button>
          </div>

          <div className="relative flex items-center gap-2">
            <OriginMenu
              open={activePopover === 'project'}
              onClose={() => setActivePopover(null)}
              trigger={
                <button
                  type="button"
                  onClick={() => togglePopover('project')}
                  className="flex items-center gap-2 rounded-lg border border-[#3A4147] bg-[#252B30] px-3 py-1.5 text-xs font-medium text-[#C5C8C4] hover:border-[#D8B83F] hover:text-white transition-colors"
                >
                  <GlyphIcon name="repository" size={16} />
                  <span className="hidden md:inline">No Project Selected</span>
                  <ChevronDown className="h-3.5 w-3.5" />
                </button>
              }
            >
              <p className="text-xs font-semibold text-[#111315]">Active Project</p>
              <p className="mt-1 text-xs text-[#737873]">
                No projects connected yet. Add a project to select an active workspace.
              </p>
              <button
                type="button"
                onClick={() => {
                  setActivePopover(null);
                  navigate('/projects');
                }}
                className="mt-3 w-full rounded-lg bg-[#D8B83F] py-1.5 text-xs font-semibold text-[#17191C] hover:bg-[#C7A832] transition-colors"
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
                  className="rounded-lg border border-[#3A4147] bg-[#252B30] p-2 text-[#C5C8C4] hover:border-[#D8B83F] hover:text-white transition-colors"
                  aria-label="Help"
                >
                  <GlyphIcon name="help" size={16} />
                </button>
              }
            >
              <p className="text-xs font-semibold text-[#111315]">Null Force Platform</p>
              <p className="mt-1.5 text-xs leading-relaxed text-[#737873]">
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
                  className="flex items-center gap-2 rounded-lg border border-[#3A4147] bg-[#252B30] p-2 text-[#C5C8C4] hover:border-[#D8B83F] hover:text-white transition-colors"
                  aria-label="Profile and settings"
                >
                  <GlyphIcon name="user" size={16} />
                </button>
              }
            >
              <p className="text-xs font-semibold text-[#111315]">Account Not Configured</p>
              <p className="mt-1 text-xs text-[#737873]">
                Sign-in and workspace identity will be available after backend integration.
              </p>
              <button
                type="button"
                onClick={() => {
                  setActivePopover(null);
                  navigate('/signin');
                }}
                className="mt-3 flex w-full items-center justify-center gap-1.5 rounded-lg bg-[#D8B83F] py-1.5 text-xs font-semibold text-[#17191C] hover:bg-[#C7A832] transition-colors"
              >
                Sign In
              </button>
            </OriginMenu>
          </div>

          {/* Top Bar Vertical Resize Handle (ns-resize arrow) */}
          <div
            onMouseDown={startTopbarResize}
            role="separator"
            aria-orientation="horizontal"
            aria-label="Resize top bar"
            className="hidden lg:block absolute inset-x-0 bottom-0 h-1.5 cursor-ns-resize hover:bg-[#D8B83F]/50 transition-colors"
          />
        </header>

        {/* Global Navigation Search Modal */}
        {searchOpen && (
          <div
            className="fixed inset-0 z-50 flex items-start justify-center bg-black/60 pt-24 px-4 backdrop-blur-xs"
            onClick={() => setSearchOpen(false)}
          >
            <div
              className="w-full max-w-lg rounded-xl border border-[#3A4147] bg-[#252B30] shadow-2xl overflow-hidden"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="flex items-center gap-3 border-b border-[#3A4147] px-4 py-3">
                <Search className="h-4 w-4 text-[#D8B83F]" />
                <input
                  type="text"
                  autoFocus
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && searchResults.length > 0) {
                      navigate(searchResults[0].path);
                      setSearchOpen(false);
                      setSearchQuery('');
                    }
                  }}
                  placeholder="Search workspaces (e.g. Traces, Evidence, Verification)..."
                  className="w-full bg-transparent text-sm text-[#F1F3F2] placeholder-[#C5C8C4]/60 focus:outline-none"
                />
              </div>
              <div className="max-h-72 overflow-y-auto p-2 space-y-1">
                {searchResults.length === 0 ? (
                  <p className="py-6 text-center text-xs text-[#C5C8C4]">
                    No matching workspaces found.
                  </p>
                ) : (
                  searchResults.map((item) => (
                    <button
                      key={item.path}
                      type="button"
                      onClick={() => {
                        navigate(item.path);
                        setSearchOpen(false);
                        setSearchQuery('');
                      }}
                      className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-xs hover:bg-[#17191C] transition-colors"
                    >
                      <div className="flex items-center gap-2.5">
                        <GlyphIcon name={item.glyph} size={16} />
                        <span className="font-medium text-[#F1F3F2]">{item.label}</span>
                      </div>
                      <span className="text-[11px] text-[#C5C8C4]/70">{item.shortDesc}</span>
                    </button>
                  ))
                )}
              </div>
            </div>
          </div>
        )}

        <main className="relative z-10 flex-1 p-4 sm:p-6 lg:p-8">
          <div className="mx-auto max-w-7xl">
            {/* Contextual Breadcrumbs */}
            {currentBreadcrumb && (
              <nav aria-label="Breadcrumb" className="mb-4 flex items-center gap-2 text-xs text-[#C5C8C4]">
                <Link to="/dashboard" className="hover:text-[#D8B83F] transition-colors">
                  NULL FORCE
                </Link>
                <span>/</span>
                <span className="uppercase tracking-wider text-[10px] text-[#C5C8C4]/75">
                  {currentBreadcrumb.group}
                </span>
                <span>/</span>
                <span className="font-medium text-[#D8B83F]">{currentBreadcrumb.item.label}</span>
              </nav>
            )}
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
};
