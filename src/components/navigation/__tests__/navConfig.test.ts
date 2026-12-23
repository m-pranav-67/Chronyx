import { describe, expect, it } from 'vitest';
import { SIDEBAR_NAV_ITEMS, type NavItem } from '../navConfig';

describe('navConfig', () => {
  it('includes Remediation Center navigation item', () => {
    const remediationItem = SIDEBAR_NAV_ITEMS.find((item: NavItem) => item.path === '/remediation');
    expect(remediationItem).toBeDefined();
    expect(remediationItem?.label).toBe('Remediation');
  });
});
