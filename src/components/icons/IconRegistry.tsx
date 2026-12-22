import React from 'react';
import type { GlyphSemantic } from './PastelColors';

export type GlyphName =
  | 'dashboard'
  | 'repository'
  | 'investigation'
  | 'trace'
  | 'evidence'
  | 'patch'
  | 'verification'
  | 'agent'
  | 'analytics'
  | 'report'
  | 'settings'
  | 'search'
  | 'notification'
  | 'help'
  | 'user'
  | 'branch'
  | 'commit'
  | 'terminal'
  | 'check'
  | 'warning'
  | 'error'
  | 'delete'
  | 'upload'
  | 'download'
  | 'plus'
  | 'close'
  | 'menu';

interface GlyphEntry {
  defaultSemantic: GlyphSemantic;
  render: () => React.ReactNode;
}

export const GLYPH_PATHS: Record<GlyphName, GlyphEntry> = {
  dashboard: {
    defaultSemantic: 'repository',
    render: () => (
      <>
        <rect x="3" y="3" width="8" height="8" rx="2" fill="currentColor" fillOpacity="0.18" stroke="currentColor" strokeWidth="1.75" />
        <rect x="13" y="3" width="8" height="5" rx="2" stroke="currentColor" strokeWidth="1.75" />
        <rect x="13" y="10" width="8" height="11" rx="2" fill="currentColor" fillOpacity="0.18" stroke="currentColor" strokeWidth="1.75" />
        <rect x="3" y="13" width="8" height="8" rx="2" stroke="currentColor" strokeWidth="1.75" />
      </>
    ),
  },
  repository: {
    defaultSemantic: 'repository',
    render: () => (
      <>
        <path d="M4 6a2 2 0 0 1 2-2h4l2 2h6a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6Z" fill="currentColor" fillOpacity="0.16" stroke="currentColor" strokeWidth="1.75" strokeLinejoin="round" />
        <path d="M9 14h6" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  investigation: {
    defaultSemantic: 'investigation',
    render: () => (
      <>
        <circle cx="11" cy="11" r="7" fill="currentColor" fillOpacity="0.16" stroke="currentColor" strokeWidth="1.75" />
        <path d="M20 20l-3.8-3.8" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
        <path d="M11 8v3l2 1.5" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" />
      </>
    ),
  },
  trace: {
    defaultSemantic: 'trace',
    render: () => (
      <>
        <rect x="3" y="4" width="18" height="16" rx="2.5" fill="currentColor" fillOpacity="0.14" stroke="currentColor" strokeWidth="1.75" />
        <path d="M6.5 13h2.5l2-4.5 2.5 7 2-3.5H17.5" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" />
      </>
    ),
  },
  evidence: {
    defaultSemantic: 'investigation',
    render: () => (
      <>
        <rect x="3" y="4" width="18" height="4" rx="1.5" fill="currentColor" fillOpacity="0.2" stroke="currentColor" strokeWidth="1.75" />
        <path d="M5 8v10a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8" stroke="currentColor" strokeWidth="1.75" />
        <path d="M10 13h4" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  patch: {
    defaultSemantic: 'repository',
    render: () => (
      <>
        <rect x="4" y="3" width="16" height="18" rx="2.5" fill="currentColor" fillOpacity="0.14" stroke="currentColor" strokeWidth="1.75" />
        <path d="M9 9h6M12 6v6M9 16h6" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  verification: {
    defaultSemantic: 'verification',
    render: () => (
      <>
        <path d="M12 3l7 3v5c0 4.8-3 8.6-7 10-4-1.4-7-5.2-7-10V6l7-3Z" fill="currentColor" fillOpacity="0.18" stroke="currentColor" strokeWidth="1.75" strokeLinejoin="round" />
        <path d="M9 12l2 2 4-4" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" />
      </>
    ),
  },
  agent: {
    defaultSemantic: 'investigation',
    render: () => (
      <>
        <rect x="4" y="7" width="16" height="12" rx="3" fill="currentColor" fillOpacity="0.16" stroke="currentColor" strokeWidth="1.75" />
        <path d="M12 3v4M9 13h.01M15 13h.01" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  analytics: {
    defaultSemantic: 'analytics',
    render: () => (
      <>
        <circle cx="6" cy="18" r="2.5" fill="currentColor" fillOpacity="0.2" stroke="currentColor" strokeWidth="1.75" />
        <circle cx="18" cy="6" r="2.5" fill="currentColor" fillOpacity="0.2" stroke="currentColor" strokeWidth="1.75" />
        <circle cx="18" cy="18" r="2.5" stroke="currentColor" strokeWidth="1.75" />
        <path d="M8.2 16.5L15.8 7.5M8.5 18h7" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  report: {
    defaultSemantic: 'analytics',
    render: () => (
      <>
        <path d="M6 3h8l4 4v14a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Z" fill="currentColor" fillOpacity="0.15" stroke="currentColor" strokeWidth="1.75" strokeLinejoin="round" />
        <path d="M9 12h6M9 16h4" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  settings: {
    defaultSemantic: 'settings',
    render: () => (
      <>
        <circle cx="12" cy="12" r="3.5" fill="currentColor" fillOpacity="0.2" stroke="currentColor" strokeWidth="1.75" />
        <path d="M12 3v2M12 19v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M3 12h2M19 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  search: {
    defaultSemantic: 'search',
    render: () => (
      <>
        <circle cx="10.5" cy="10.5" r="6.5" fill="currentColor" fillOpacity="0.16" stroke="currentColor" strokeWidth="1.75" />
        <path d="M19.5 19.5l-4-4" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  notification: {
    defaultSemantic: 'warning',
    render: () => (
      <>
        <path d="M6 16v-5a6 6 0 1 1 12 0v5l1.5 2H4.5L6 16Z" fill="currentColor" fillOpacity="0.16" stroke="currentColor" strokeWidth="1.75" strokeLinejoin="round" />
        <path d="M10 20a2 2 0 0 0 4 0" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  help: {
    defaultSemantic: 'neutral',
    render: () => (
      <>
        <circle cx="12" cy="12" r="9" fill="currentColor" fillOpacity="0.14" stroke="currentColor" strokeWidth="1.75" />
        <path d="M9.5 9.5a2.5 2.5 0 0 1 4.8.8c0 1.5-2.3 2-2.3 3.2M12 17h.01" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  user: {
    defaultSemantic: 'neutral',
    render: () => (
      <>
        <circle cx="12" cy="8" r="3.5" fill="currentColor" fillOpacity="0.18" stroke="currentColor" strokeWidth="1.75" />
        <path d="M5 19.5c1.4-3 4-4.5 7-4.5s5.6 1.5 7 4.5" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  branch: {
    defaultSemantic: 'repository',
    render: () => (
      <>
        <circle cx="7" cy="6" r="2.2" fill="currentColor" fillOpacity="0.2" stroke="currentColor" strokeWidth="1.75" />
        <circle cx="7" cy="18" r="2.2" stroke="currentColor" strokeWidth="1.75" />
        <circle cx="17" cy="9" r="2.2" fill="currentColor" fillOpacity="0.2" stroke="currentColor" strokeWidth="1.75" />
        <path d="M7 8.2v7.6M9.2 18c4.5 0 7.8-2.2 7.8-6.8" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  commit: {
    defaultSemantic: 'repository',
    render: () => (
      <>
        <circle cx="12" cy="12" r="3.5" fill="currentColor" fillOpacity="0.2" stroke="currentColor" strokeWidth="1.75" />
        <path d="M3 12h5.5M15.5 12H21" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  terminal: {
    defaultSemantic: 'trace',
    render: () => (
      <>
        <rect x="3" y="4" width="18" height="16" rx="2.5" fill="currentColor" fillOpacity="0.14" stroke="currentColor" strokeWidth="1.75" />
        <path d="M7.5 9.5l3 2.5-3 2.5M12.5 14.5h4" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" />
      </>
    ),
  },
  check: {
    defaultSemantic: 'success',
    render: () => (
      <>
        <circle cx="12" cy="12" r="9" fill="currentColor" fillOpacity="0.16" stroke="currentColor" strokeWidth="1.75" />
        <path d="M8.5 12.5l2.3 2.3 4.7-4.8" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" />
      </>
    ),
  },
  warning: {
    defaultSemantic: 'warning',
    render: () => (
      <>
        <path d="M12 3.5L2.8 19.5h18.4L12 3.5Z" fill="currentColor" fillOpacity="0.16" stroke="currentColor" strokeWidth="1.75" strokeLinejoin="round" />
        <path d="M12 9.5v4.5M12 17h.01" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  error: {
    defaultSemantic: 'error',
    render: () => (
      <>
        <circle cx="12" cy="12" r="9" fill="currentColor" fillOpacity="0.16" stroke="currentColor" strokeWidth="1.75" />
        <path d="M9.5 9.5l5 5M14.5 9.5l-5 5" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  delete: {
    defaultSemantic: 'error',
    render: () => (
      <>
        <path d="M4 7h16M9 7V4.5h6V7M6.5 7l1 12.5a1.5 1.5 0 0 0 1.5 1.5h6a1.5 1.5 0 0 0 1.5-1.5L17.5 7" fill="currentColor" fillOpacity="0.14" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" />
      </>
    ),
  },
  upload: {
    defaultSemantic: 'repository',
    render: () => (
      <>
        <path d="M12 15V4M8 8l4-4 4 4" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" />
        <path d="M4 16v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  download: {
    defaultSemantic: 'repository',
    render: () => (
      <>
        <path d="M12 4v11M8 11l4 4 4-4" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" />
        <path d="M4 16v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
      </>
    ),
  },
  plus: {
    defaultSemantic: 'neutral',
    render: () => (
      <path d="M12 5v14M5 12h14" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
    ),
  },
  close: {
    defaultSemantic: 'neutral',
    render: () => (
      <path d="M6 6l12 12M18 6l-12 12" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
    ),
  },
  menu: {
    defaultSemantic: 'neutral',
    render: () => (
      <path d="M4 7h16M4 12h16M4 17h16" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
    ),
  },
};
