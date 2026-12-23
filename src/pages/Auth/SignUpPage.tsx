import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { ChronyxLogo } from '../../components/common/ChronyxLogo';
import { AnimatedPage } from '../../components/motion/AnimatedPage';

export const SignUpPage: React.FC = () => {
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    if (!fullName.trim() || !email.trim() || !password || !confirmPassword) {
      setError('All fields are required.');
      return;
    }
    if (password.length < 8) {
      setError('Password must be at least 8 characters long.');
      return;
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }
    if (!acceptedTerms) {
      setError('Please acknowledge the terms to continue.');
      return;
    }
    setSubmitting(true);
    setTimeout(() => {
      setSubmitting(false);
      setError('Registration service is not connected. Connect the FastAPI backend to create an account.');
    }, 350);
  };

  return (
    <AnimatedPage className="flex min-h-screen items-center justify-center bg-[#F6F5F0] px-4 py-12">
      <div className="w-full max-w-md rounded-2xl border border-[#DCE1DA] bg-white p-8 shadow-sm">
        <div className="mb-6 flex justify-center">
          <Link to="/">
            <ChronyxLogo />
          </Link>
        </div>
        <h1 className="text-center text-xl font-semibold text-[#173B3A]">Create your account</h1>
        <p className="mt-1.5 text-center text-xs text-[#26302E]/80">
          Start investigating software failures with NULL FORCE.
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
            <label htmlFor="signup-name" className="block text-xs font-medium text-[#173B3A]">
              Full Name
            </label>
            <input
              id="signup-name"
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Jane Doe"
              className="mt-1.5 w-full rounded-lg border border-[#DCE1DA] bg-[#F6F5F0] px-3 py-2 text-xs text-[#173B3A] placeholder-[#26302E]/50 focus:border-[#59BFA5] focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="signup-email" className="block text-xs font-medium text-[#173B3A]">
              Email Address
            </label>
            <input
              id="signup-email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="engineer@company.com"
              className="mt-1.5 w-full rounded-lg border border-[#DCE1DA] bg-[#F6F5F0] px-3 py-2 text-xs text-[#173B3A] placeholder-[#26302E]/50 focus:border-[#59BFA5] focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="signup-password" className="block text-xs font-medium text-[#173B3A]">
              Password
            </label>
            <input
              id="signup-password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 8 characters"
              className="mt-1.5 w-full rounded-lg border border-[#DCE1DA] bg-[#F6F5F0] px-3 py-2 text-xs text-[#173B3A] placeholder-[#26302E]/50 focus:border-[#59BFA5] focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="signup-confirm" className="block text-xs font-medium text-[#173B3A]">
              Confirm Password
            </label>
            <input
              id="signup-confirm"
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Repeat password"
              className="mt-1.5 w-full rounded-lg border border-[#DCE1DA] bg-[#F6F5F0] px-3 py-2 text-xs text-[#173B3A] placeholder-[#26302E]/50 focus:border-[#59BFA5] focus:outline-none"
            />
          </div>

          <label className="flex items-center gap-2 text-xs text-[#26302E]">
            <input
              type="checkbox"
              checked={acceptedTerms}
              onChange={(e) => setAcceptedTerms(e.target.checked)}
              className="h-3.5 w-3.5 accent-[#173B3A]"
            />
            I accept the workspace terms and privacy policy
          </label>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-[#F2C744] py-2.5 text-xs font-semibold text-[#111315] hover:bg-[#E0B536] transition-colors disabled:opacity-60"
          >
            {submitting ? 'Creating Account...' : 'Create Account'}
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-[#26302E]/80">
          Already have an account?{' '}
          <Link to="/signin" className="font-semibold text-[#173B3A] hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </AnimatedPage>
  );
};
