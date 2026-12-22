import { screen, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import { RecommendationsPage } from '../RecommendationsPage';
import { server } from '../../../test/msw/server';
import { renderWithProviders } from '../../../test/renderWithProviders';

describe('RecommendationsPage', () => {
  it('renders recommendation list', async () => {
    renderWithProviders(<RecommendationsPage />);

    await waitFor(() => {
      expect(screen.getByText('Restart payment-api')).toBeInTheDocument();
    });
  });

  it('renders empty state when no recommendations exist', async () => {
    server.use(
      http.get('*/api/v1/remediation/recommendations', () =>
        HttpResponse.json({ items: [], total: 0, limit: 50, offset: 0 }),
      ),
    );

    renderWithProviders(<RecommendationsPage />);

    await waitFor(() => {
      expect(screen.getByText(/no recommendations found/i)).toBeInTheDocument();
    });
  });

  it('renders error state when API fails', async () => {
    server.use(
      http.get('*/api/v1/remediation/recommendations', () =>
        HttpResponse.json({ detail: 'Upstream timeout' }, { status: 504 }),
      ),
    );

    renderWithProviders(<RecommendationsPage />);

    await waitFor(() => {
      expect(screen.getByText(/upstream timeout/i)).toBeInTheDocument();
    });
  });
});
