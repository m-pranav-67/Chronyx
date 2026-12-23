import React, { Suspense, lazy } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import { motion } from 'motion/react';
import { ChronyxLogo } from '../../components/common/ChronyxLogo';
import { DittoCornerWaves } from '../../components/common/DittoCornerWaves';
import { GlyphIcon } from '../../components/icons/GlyphIcon';
import type { GlyphName } from '../../components/icons/IconRegistry';
import { useToast } from '../../hooks/useToast';

const NullForce3DLogo = lazy(() =>
  import('../../components/three/NullForce3DLogo').then((m) => ({ default: m.NullForce3DLogo }))
);

export const LandingPage: React.FC = () => {
  const navigate = useNavigate();
  const { addToast } = useToast();

  const handleExploreDemo = () => {
    addToast({
      title: 'Demo Session Requires Backend',
      description:
        'POST /api/auth/demo will issue a restricted demo session once the FastAPI backend is connected. Opening workspace preview.',
      variant: 'info',
    });
    navigate('/dashboard');
  };

  const capabilities: Array<{ glyph: GlyphName; title: string; description: string }> = [
    {
      glyph: 'investigation',
      title: 'Intelligent Investigation',
      description:
        'Organize software incidents into dedicated workspaces with failure details, hypotheses, and verification gates.',
    },
    {
      glyph: 'trace',
      title: 'Root-Cause Discovery',
      description:
        'Inspect execution timelines, function-call hierarchies, and stack traces in a developer-first forensic environment.',
    },
    {
      glyph: 'evidence',
      title: 'Runtime Evidence',
      description:
        'Collect and categorize runtime logs, snapshots, test outputs, and dependency metadata in one auditable vault.',
    },
    {
      glyph: 'patch',
      title: 'Patch Analysis',
      description:
        'Compare proposed code changes side-by-side against original failure behaviour before approving for verification.',
    },
    {
      glyph: 'verification',
      title: 'Automated Verification',
      description:
        'Establish whether a proposed software fix genuinely resolves the original problem with repeatable verification criteria.',
    },
    {
      glyph: 'agent',
      title: 'Agentic Orchestration',
      description:
        'Configurable workspace architecture designed for future autonomous investigation, trace, and verification agents.',
    },
  ];

  return (
    <div className="relative min-h-screen bg-[#17191C] text-[#F1F3F2] overflow-x-hidden">
      <DittoCornerWaves />

      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-[#3A4147] bg-[#17191C]/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link to="/" className="focus:outline-none">
            <ChronyxLogo />
          </Link>
          <nav className="hidden items-center gap-7 text-sm text-[#C5C8C4] md:flex">
            <a href="#capabilities" className="hover:text-[#F1F3F2] transition-colors">
              Capabilities
            </a>
          </nav>
          <div className="flex items-center gap-3">
            <Link
              to="/signin"
              className="hidden rounded-lg border border-[#3A4147] bg-[#252B30] px-3.5 py-2 text-xs font-medium text-[#C5C8C4] hover:border-[#D8B83F] hover:text-[#F1F3F2] transition-colors sm:inline-flex"
            >
              Sign In
            </Link>
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#D8B83F] px-4 py-2 text-xs font-semibold text-[#17191C] hover:bg-[#C7A832] transition-colors"
            >
              Explore NULL FORCE
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </header>

      {/* Vertically Centered 50/50 Hero Section */}
      <section className="relative z-10 flex min-h-[calc(100vh-4rem)] items-center border-b border-[#3A4147]">
        <div className="mx-auto w-full max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
          <div className="grid items-center gap-12 lg:grid-cols-12">
            <motion.div
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4 }}
              className="lg:col-span-6"
            >
              <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-[#3A4147] bg-[#252B30] px-3 py-1 text-xs font-medium text-[#C5C8C4]">
                <GlyphIcon name="terminal" size={14} />
                <span>Software Failure Investigation & Patch Verification</span>
              </div>
              <h1 className="text-4xl font-bold tracking-tight text-[#F1F3F2] sm:text-5xl lg:text-6xl leading-[1.08]">
                Engineering certainty from{' '}
                <span className="text-[#D8B83F]">software failures.</span>
              </h1>
              <p className="mt-5 max-w-xl text-base leading-relaxed text-[#C5C8C4] sm:text-lg">
                NULL FORCE investigates software failures, uncovers root causes and verifies
                repairs through evidence-driven intelligence.
              </p>
              <div className="mt-8 flex flex-wrap items-center gap-3.5">
                <Link
                  to="/dashboard"
                  className="inline-flex items-center gap-2 rounded-lg bg-[#D8B83F] px-5 py-3 text-sm font-semibold text-[#17191C] hover:bg-[#C7A832] transition-colors"
                >
                  Explore NULL FORCE
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <button
                  type="button"
                  onClick={handleExploreDemo}
                  className="inline-flex items-center gap-2 rounded-lg border border-[#3A4147] bg-[#252B30] px-5 py-3 text-sm font-medium text-[#F1F3F2] hover:border-[#D8B83F] transition-colors"
                >
                  Try Demo
                </button>
              </div>
            </motion.div>

            {/* Interactive 3D Logo */}
            <div className="lg:col-span-6">
              <Suspense
                fallback={
                  <div className="flex h-80 w-full sm:h-96 items-center justify-center rounded-2xl border border-[#3A4147] bg-[#252B30]">
                    <span className="font-mono text-xs text-[#C5C8C4]">Loading 3D Brand Mark...</span>
                  </div>
                }
              >
                <NullForce3DLogo />
              </Suspense>
            </div>
          </div>
        </div>
      </section>

      {/* Capabilities */}
      <section id="capabilities" className="relative z-10 mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="mb-8">
          <p className="text-xs font-semibold uppercase tracking-widest text-[#D8B83F]">
            Core Capabilities
          </p>
          <h2 className="mt-2 text-2xl font-semibold text-[#F1F3F2] sm:text-3xl">
            Enterprise-grade investigation architecture
          </h2>
        </div>
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {capabilities.map((cap) => (
            <div
              key={cap.title}
              className="rounded-xl border border-[#3A4147] bg-[#252B30]/90 p-6 hover:border-[#D8B83F] transition-colors"
            >
              <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-lg border border-[#3A4147] bg-[#17191C]">
                <GlyphIcon name={cap.glyph} size={20} />
              </div>
              <h3 className="text-base font-semibold text-[#F1F3F2]">{cap.title}</h3>
              <p className="mt-2 text-xs leading-relaxed text-[#C5C8C4]">{cap.description}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Footer */}
      <footer className="relative z-10 border-t border-[#3A4147] bg-[#17191C]/90 py-8">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 sm:flex-row sm:px-6 lg:px-8">
          <ChronyxLogo size="sm" />
          <div className="flex flex-wrap items-center gap-6 text-xs text-[#C5C8C4]">
            <Link to="/dashboard" className="hover:text-[#F1F3F2]">Product</Link>
            <Link to="/signin" className="hover:text-[#F1F3F2]">Sign In</Link>
            <Link to="/signup" className="hover:text-[#F1F3F2]">Sign Up</Link>
          </div>
          <p className="text-xs text-[#C5C8C4]">
            © {new Date().getFullYear()} NULL FORCE
          </p>
        </div>
      </footer>
    </div>
  );
};
