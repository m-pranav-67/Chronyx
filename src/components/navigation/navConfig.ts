import {
  LayoutDashboard,
  FolderGit2,
  SearchCode,
  Activity,
  Archive,
  FileDiff,
  ShieldCheck,
  Bot,
  Network,
  FileText,
  Settings,
} from 'lucide-react';
import type { LucideIcon } from 'lucide-react';

export interface NavItem {
  label: string;
  path: string;
  icon: LucideIcon;
}

export const SIDEBAR_NAV_ITEMS: NavItem[] = [
  { label: 'Overview', path: '/dashboard', icon: LayoutDashboard },
  { label: 'Projects', path: '/projects', icon: FolderGit2 },
  { label: 'Investigations', path: '/investigations', icon: SearchCode },
  { label: 'Execution Traces', path: '/traces', icon: Activity },
  { label: 'Evidence Vault', path: '/evidence', icon: Archive },
  { label: 'Patch Inspector', path: '/patches', icon: FileDiff },
  { label: 'Verification Centre', path: '/verification', icon: ShieldCheck },
  { label: 'Agent Workspace', path: '/agents', icon: Bot },
  { label: 'Analytics', path: '/analytics', icon: Network },
  { label: 'Reports', path: '/reports', icon: FileText },
  { label: 'Settings', path: '/settings', icon: Settings },
];
