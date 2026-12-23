import { render, screen, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { AuthProvider } from '../../../context/AuthContext';
import { RequireAuth } from '../RequireAuth';
import { server } from '../../../test/msw/server';

describe('RequireAuth', () => {
  it('redirects unauthenticated users to /signin', async () => {
    server.use(
      http.get('*/api/v1/auth/me', () =>
        HttpResponse.json({ detail: 'Authentication required.' }, { status: 401 }),
      ),
    );

    render(
      <AuthProvider>
        <MemoryRouter initialEntries={['/dashboard']}>
          <Routes>
            <Route path="/signin" element={<div>Sign In Screen</div>} />
            <Route element={<RequireAuth />}>
              <Route path="/dashboard" element={<div>Protected Dashboard</div>} />
            </Route>
          </Routes>
        </MemoryRouter>
      </AuthProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText('Sign In Screen')).toBeInTheDocument();
    });
  });

  it('renders protected route when session is valid', async () => {
    server.use(
      http.get('*/api/v1/auth/me', () =>
        HttpResponse.json({
          user_id: 'usr-1',
          username: 'admin1',
          role: 'ADMIN',
          is_admin: true,
          status: 'ACTIVE',
          created_at: '2026-12-23T00:00:00Z',
          updated_at: '2026-12-23T00:00:00Z',
        }),
      ),
    );

    render(
      <AuthProvider>
        <MemoryRouter initialEntries={['/dashboard']}>
          <Routes>
            <Route path="/signin" element={<div>Sign In Screen</div>} />
            <Route element={<RequireAuth />}>
              <Route path="/dashboard" element={<div>Protected Dashboard</div>} />
            </Route>
          </Routes>
        </MemoryRouter>
      </AuthProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText('Protected Dashboard')).toBeInTheDocument();
    });
  });
});
