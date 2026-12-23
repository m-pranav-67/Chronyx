import React, { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Eye, EyeOff } from 'lucide-react';
import { ChronyxLogo } from '../../components/common/ChronyxLogo';
import { AnimatedPage } from '../../components/motion/AnimatedPage';
import { useAuth } from '../../context/AuthContext';

export const SignInPage: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { login, isAuthenticated } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const from =
    (location.state as { from?: { pathname?: string } } | null)?.from?.pathname ||
    '/dashboard';

  useEffect(() => {
    if (isAuthenticated) {
      navigate(from, { replace: true });
    }
  }, [isAuthenticated, navigate, from]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    if (!email.trim() || !password.trim()) {
      setError('Please enter both your username and password.');
      return;
    }
    setSubmitting(true);
    try {
      await login(email.trim(), password);
      navigate(from, { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Invalid username or password.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AnimatedPage className="flex min-h-screen items-center justify-center bg-[#F6F5F0] px-4 py-12">
      <div className="w-full max-w-md rounded-2xl border border-[#DCE1DA] bg-white p-8 shadow-sm">
        <div className="mb-6 flex justify-center">
          <Link to="/">
            <ChronyxLogo />
          </Link>
        </div>
        <h1 className="text-center text-xl font-semibold text-[#173B3A]">Sign in to NULL FORCE</h1>
        <p className="mt-1.5 text-center text-xs text-[#26302E]/80">
          Access your failure investigation and verification workspace.
        </p>

        {error && (
          <div
            role="alert"
            className="mt-4 rounded-lg border border-[#DE8585] bg-[#DE8585]/15 px-3.5 py-2.5 text-xs text-[#173B3A]"
          >
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label htmlFor="signin-email" className="block text-xs font-medium text-[#173B3A]">
              Email Address
            </label>
            <input
              id="signin-email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="engineer@company.com"
              className="mt-1.5 w-full rounded-lg border border-[#DCE1DA] bg-[#F6F5F0] px-3 py-2 text-xs text-[#173B3A] placeholder-[#26302E]/50 focus:border-[#59BFA5] focus:outline-none"
            />
          </div>

          <div>
            <div className="flex items-center justify-between">
              <label htmlFor="signin-password" className="block text-xs font-medium text-[#173B3A]">
                Password
              </label>
            </div>
            <div className="relative mt-1.5">
              <input
                id="signin-password"
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded-lg border border-[#DCE1DA] bg-[#F6F5F0] py-2 pl-3 pr-9 text-xs text-[#173B3A] placeholder-[#26302E]/50 focus:border-[#59BFA5] focus:outline-none"
              />
              <button
                type="button"
                onClick={() => setShowPassword((s) => !s)}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[#26302E]/70 hover:text-[#173B3A]"
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
              </button>
            </div>
          </div>

          <label className="flex items-center gap-2 text-xs text-[#26302E]">
            <input
              type="checkbox"
              checked={rememberMe}
              onChange={(e) => setRememberMe(e.target.checked)}
              className="h-3.5 w-3.5 accent-[#173B3A]"
            />
            Remember me
          </label>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-[#F2C744] py-2.5 text-xs font-semibold text-[#111315] hover:bg-[#E0B536] transition-colors disabled:opacity-60"
          >
            {submitting ? 'Signing In...' : 'Sign In'}
          </button>
        </form>
      </div>
    </AnimatedPage>
  );
};
