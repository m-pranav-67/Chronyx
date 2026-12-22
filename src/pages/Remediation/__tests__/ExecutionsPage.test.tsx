import { screen, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import { ExecutionsPage } from '../ExecutionsPage';
import { server } from '../../../test/msw/server';
import { renderWithProviders } from '../../../test/renderWithProviders';

describe('ExecutionsPage', () => {
  it('renders execution status and simulation label', async () => {
    renderWithProviders(<ExecutionsPage />);

    await waitFor(() => {
      expect(screen.getByText('exec-001')).toBeInTheDocument();
    });
    expect(screen.getByText(/SIMULATION/)).toBeInTheDocument();
  });

  it('displays error when execution list fails', async () => {
    server.use(
      http.get('*/api/v1/remediation/executions', () =>
        HttpResponse.json({ detail: 'Execution service unavailable' }, { status: 503 }),
      ),
    );

    renderWithProviders(<ExecutionsPage />);

    await waitFor(() => {
      expect(screen.getByText(/execution service unavailable/i)).toBeInTheDocument();
    });
  });
});
