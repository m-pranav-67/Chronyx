import { screen, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import { RecoveryPage } from '../RecoveryPage';
import {
  mockRecoveryInconclusive,
  mockRecoveryRegression,
} from '../../../test/fixtures/remediationFixtures';
import { server } from '../../../test/msw/server';
import { renderWithProviders } from '../../../test/renderWithProviders';

describe('RecoveryPage', () => {
  it('renders RECOVERED status and rollback approval requirement', async () => {
    renderWithProviders(<RecoveryPage />);

    await waitFor(() => {
      expect(screen.getByText('RECOVERED')).toBeInTheDocument();
    });
    expect(screen.getByText('RECOMMENDED')).toBeInTheDocument();
  });

  it('renders INCONCLUSIVE status for missing telemetry', async () => {
    server.use(
      http.get('*/api/v1/remediation/recovery-verifications', () =>
        HttpResponse.json({
          items: [mockRecoveryInconclusive],
          total: 1,
          limit: 50,
          offset: 0,
        }),
      ),
    );

    renderWithProviders(<RecoveryPage />);

    await waitFor(() => {
      expect(screen.getByText('INCONCLUSIVE')).toBeInTheDocument();
    });
    expect(
      screen.getByText(/no telemetry metrics observed within the evaluation window/i),
    ).toBeInTheDocument();
  });

  it('renders REGRESSION_DETECTED status', async () => {
    server.use(
      http.get('*/api/v1/remediation/recovery-verifications', () =>
        HttpResponse.json({
          items: [mockRecoveryRegression],
          total: 1,
          limit: 50,
          offset: 0,
        }),
      ),
    );

    renderWithProviders(<RecoveryPage />);

    await waitFor(() => {
      expect(screen.getByText('REGRESSION_DETECTED')).toBeInTheDocument();
    });
  });
});
