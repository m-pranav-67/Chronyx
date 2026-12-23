import { screen, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import { ApprovalsPage } from '../ApprovalsPage';
import { server } from '../../../test/msw/server';
import { renderWithProviders } from '../../../test/renderWithProviders';

describe('ApprovalsPage', () => {
  it('displays pending approval', async () => {
    renderWithProviders(<ApprovalsPage />);

    await waitFor(() => {
      expect(screen.getByText('app-001')).toBeInTheDocument();
    });
    expect(screen.getByText('Approval Queue')).toBeInTheDocument();
  });

  it('displays error message when list request fails', async () => {
    server.use(
      http.get('*/api/v1/remediation/approvals', () =>
        HttpResponse.json({ detail: 'Approval service unavailable' }, { status: 503 }),
      ),
    );

    renderWithProviders(<ApprovalsPage />);

    await waitFor(() => {
      expect(screen.getByText(/approval service unavailable/i)).toBeInTheDocument();
    });
  });
});
