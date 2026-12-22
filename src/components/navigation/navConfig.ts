import type { GlyphName } from '../icons/IconRegistry';

export interface NavItem {
  label: string;
  path: string;
  glyph: GlyphName;
}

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
];
