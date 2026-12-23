import type { GlyphName } from '../icons/IconRegistry';

export interface NavItem {
  label: string;
  path: string;
  glyph: GlyphName;
  shortDesc: string;
  keywords: string[];
}

<<<<<<< HEAD
export const SIDEBAR_NAV_ITEMS: NavItem[] = [
  { label: 'Overview', path: '/dashboard', glyph: 'dashboard' },
  { label: 'Projects', path: '/projects', glyph: 'repository' },
  { label: 'Incidents', path: '/incidents', glyph: 'investigation' },
  { label: 'Investigations', path: '/investigations', glyph: 'investigation' },
  { label: 'Remediation', path: '/remediation', glyph: 'patch' },
  { label: 'Execution Traces', path: '/traces', glyph: 'trace' },
  { label: 'Evidence Vault', path: '/evidence', glyph: 'evidence' },
  { label: 'Patch Inspector', path: '/patches', glyph: 'patch' },
  { label: 'Verification Centre', path: '/verification', glyph: 'verification' },
  { label: 'Agent Workspace', path: '/agents', glyph: 'agent' },
  { label: 'Analytics', path: '/analytics', glyph: 'analytics' },
  { label: 'Reports', path: '/reports', glyph: 'report' },
  { label: 'Settings', path: '/settings', glyph: 'settings' },
=======
export interface NavGroup {
  id: string;
  code: string;
  title: string;
  items: NavItem[];
}

export const SIDEBAR_NAV_GROUPS: NavGroup[] = [
  {
    id: 'command',
    code: '01',
    title: 'COMMAND',
    items: [
      {
        label: 'Overview',
        path: '/dashboard',
        glyph: 'dashboard',
        shortDesc: 'System telemetry',
        keywords: ['dashboard', 'home', 'metrics', 'summary'],
      },
      {
        label: 'Projects',
        path: '/projects',
        glyph: 'repository',
        shortDesc: 'Repositories',
        keywords: ['repo', 'git', 'codebase', 'targets'],
      },
    ],
  },
  {
    id: 'investigation',
    code: '02',
    title: 'INVESTIGATION',
    items: [
      {
        label: 'Investigations',
        path: '/investigations',
        glyph: 'investigation',
        shortDesc: 'Incident cases',
        keywords: ['bugs', 'failures', 'root cause', 'cases'],
      },
      {
        label: 'Execution Traces',
        path: '/traces',
        glyph: 'trace',
        shortDesc: 'Runtime spans',
        keywords: ['stack', 'spans', 'timeline', 'calls'],
      },
      {
        label: 'Evidence Vault',
        path: '/evidence',
        glyph: 'evidence',
        shortDesc: 'Logs & artefacts',
        keywords: ['logs', 'snapshots', 'files', 'uploads'],
      },
      {
        label: 'Patch Inspector',
        path: '/patches',
        glyph: 'patch',
        shortDesc: 'Code diffs',
        keywords: ['diff', 'fix', 'monaco', 'review'],
      },
    ],
  },
  {
    id: 'intelligence',
    code: '03',
    title: 'INTELLIGENCE',
    items: [
      {
        label: 'Verification Centre',
        path: '/verification',
        glyph: 'verification',
        shortDesc: 'Fix validation',
        keywords: ['tests', 'regression', 'verify', 'pass'],
      },
      {
        label: 'Agent Workspace',
        path: '/agents',
        glyph: 'agent',
        shortDesc: 'Orchestration',
        keywords: ['ai', 'agents', 'nodes', 'automation'],
      },
      {
        label: 'Analytics',
        path: '/analytics',
        glyph: 'analytics',
        shortDesc: 'Topology graphs',
        keywords: ['charts', 'graphs', 'dependencies', 'flow'],
      },
      {
        label: 'Reports',
        path: '/reports',
        glyph: 'report',
        shortDesc: 'Audit exports',
        keywords: ['export', 'pdf', 'summary', 'audit'],
      },
    ],
  },
  {
    id: 'system',
    code: '04',
    title: 'SYSTEM',
    items: [
      {
        label: 'Settings',
        path: '/settings',
        glyph: 'settings',
        shortDesc: 'Preferences',
        keywords: ['config', 'api', 'account', 'backend'],
      },
    ],
  },
>>>>>>> a05cbff (r)
];

export const ALL_NAV_ITEMS: NavItem[] = SIDEBAR_NAV_GROUPS.flatMap((g) => g.items);
