import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import { createTimeline, stagger } from 'animejs';
import { ChronyxLogo } from '../../components/common/ChronyxLogo';
import { GlyphIcon } from '../../components/icons/GlyphIcon';
import type { GlyphName } from '../../components/icons/IconRegistry';
import { useAnimeScope } from '../../animations/useAnime';
import { animatePageSections } from '../../animations/pageTransitions';

export const LandingPage: React.FC = () => {
  const [tilt, setTilt] = useState({ rx: 6, ry: -10 });

  const rootRef = useAnimeScope<HTMLDivElement>((el) => {
    const tl = createTimeline({ defaults: { ease: 'out(3)' } });
    tl.add(el.querySelectorAll('[data-hero-item]'), {
      opacity: [0, 1],
      translateY: [18, 0],
      duration: 440,
      delay: stagger(70),
    }).add(
      el.querySelectorAll('[data-3d-layer]'),
      {
        opacity: [0, 1],
        scale: [0.92, 1],
        duration: 420,
        delay: stagger(80),
      },
      '-=260'
    );

    animatePageSections(el);
  }, []);

  const handleStageMove = (e: React.MouseEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    setTilt({ rx: -y * 14, ry: x * 16 });
  };

  const capabilities: Array<{ glyph: GlyphName; title: string; description: string }> = [
    {
      glyph: 'investigation',
      title: 'Structured Failure Investigation',
      description:
        'Organize software incidents into dedicated workspaces with failure details, root cause hypotheses, and verification gates.',
    },
    {
      glyph: 'trace',
      title: 'Execution Trace Analysis',
      description:
        'Inspect execution timelines, function-call hierarchies, and stack traces in a developer-first forensic environment.',
    },
    {
      glyph: 'evidence',
      title: 'Evidence Vault',
      description:
        'Collect and categorize runtime logs, snapshots, test outputs, and dependency metadata in one auditable repository.',
    },
    {
      glyph: 'patch',
      title: 'Patch Inspection',
      description:
        'Compare proposed code changes side-by-side against original failure behaviour before approving for verification.',
    },
    {
      glyph: 'verification',
      title: 'Evidence-Driven Verification',
      description:
        'Establish whether a proposed software fix genuinely resolves the original problem with repeatable verification criteria.',
    },
    {
      glyph: 'agent',
      title: 'Agentic Orchestration Ready',
      description:
        'Configurable workspace architecture designed for future autonomous investigation, trace, and verification agents.',
    },
  ];

  return (
    <div ref={rootRef} className="min-h-screen text-white">
      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-white/15 bg-[#0D1B3E]/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link to="/" className="focus:outline-none">
            <ChronyxLogo />
          </Link>
          <nav className="hidden items-center gap-7 text-sm text-[#CBD5E1] md:flex">
            <a href="#capabilities" className="hover:text-white transition-colors">
              Capabilities
            </a>
            <a href="#workflow" className="hover:text-white transition-colors">
              Architecture
            </a>
          </nav>
          <div className="flex items-center gap-3">
            <Link
              to="/settings"
              className="hidden rounded-lg border border-white/20 bg-[#162038]/80 px-3.5 py-2 text-xs font-medium text-white hover:border-[#DC143C] transition-colors sm:inline-flex"
            >
              Sign In
            </Link>
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#DC143C] px-4 py-2 text-xs font-semibold text-white hover:bg-[#B91C1C] transition-colors shadow-lg"
            >
              Launch Dashboard
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </header>

      {/* 3D Perspective Hero Stage */}
      <section className="relative overflow-hidden border-b border-white/15 aurora-grid-bg">
        <div className="relative mx-auto max-w-7xl px-4 py-20 sm:px-6 sm:py-28 lg:px-8">
          <div className="grid items-center gap-12 lg:grid-cols-12">
            <div className="lg:col-span-6">
              <div
                data-hero-item
                className="mb-5 inline-flex items-center gap-2 rounded-full border border-white/20 bg-[#162038]/90 px-3 py-1 text-xs font-medium text-white shadow-md"
              >
                <GlyphIcon name="terminal" size={14} />
                <span>Software Failure Investigation & Patch Verification</span>
              </div>
              <h1
                data-hero-item
                className="text-4xl font-bold tracking-tight text-white sm:text-5xl lg:text-6xl leading-[1.08]"
              >
                Every Failure Has a Story.{' '}
                <span className="text-[#DC143C]">Find the Evidence.</span>
              </h1>
              <p
                data-hero-item
                className="mt-5 max-w-xl text-base leading-relaxed text-[#E2E8F0] sm:text-lg"
              >
                Investigate software failures, understand execution behaviour and establish
                evidence-backed confidence in software fixes.
              </p>
              <div data-hero-item className="mt-8 flex flex-wrap items-center gap-3.5">
                <Link
                  to="/dashboard"
                  className="inline-flex items-center gap-2 rounded-lg bg-[#DC143C] px-5 py-3 text-sm font-semibold text-white hover:bg-[#B91C1C] transition-colors shadow-xl"
                >
                  Launch Null Force
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <a
                  href="#capabilities"
                  className="inline-flex items-center gap-2 rounded-lg border border-white/20 bg-[#162038]/85 px-5 py-3 text-sm font-medium text-white hover:border-[#3B82F6] transition-colors"
                >
                  Explore Platform
                </a>
              </div>
            </div>

            {/* Interactive 3D Floating Slab Composition */}
            <div
              className="lg:col-span-6 flex items-center justify-center"
              onMouseMove={handleStageMove}
              onMouseLeave={() => setTilt({ rx: 6, ry: -10 })}
            >
              <div
                style={{
                  transform: `perspective(1200px) rotateX(${tilt.rx}deg) rotateY(${tilt.ry}deg)`,
                  transformStyle: 'preserve-3d',
                  transition: 'transform 220ms cubic-bezier(0.22, 1, 0.36, 1)',
                }}
                className="relative w-full max-w-md h-80"
              >
                {/* Back 3D Layer */}
                <div
                  data-3d-layer
                  style={{ transform: 'translateZ(-40px) translateX(-18px) translateY(-14px)' }}
                  className="absolute inset-0 rounded-2xl border border-[#2563EB]/50 bg-[#0D1B3E]/90 shadow-2xl"
                />

                {/* Middle 3D Layer */}
                <div
                  data-3d-layer
                  style={{ transform: 'translateZ(20px)' }}
                  className="absolute inset-0 rounded-2xl border border-white/20 bg-[#162038]/95 p-6 shadow-2xl backdrop-blur-md"
                >
                  <div className="flex items-center justify-between border-b border-white/10 pb-3">
                    <span className="font-mono text-xs text-[#CBD5E1]">nullforce.core.stage</span>
                    <span className="h-2.5 w-2.5 rounded-full bg-[#DC143C]" />
                  </div>
                  <div className="mt-6 grid grid-cols-3 gap-3">
                    <div className="rounded-xl border border-white/10 bg-[#0B132B]/80 p-3 text-center">
                      <GlyphIcon name="trace" size={20} className="mx-auto" />
                      <span className="mt-2 block text-[11px] font-medium text-white">Traces</span>
                    </div>
                    <div className="rounded-xl border border-white/10 bg-[#0B132B]/80 p-3 text-center">
                      <GlyphIcon name="evidence" size={20} className="mx-auto" />
                      <span className="mt-2 block text-[11px] font-medium text-white">Evidence</span>
                    </div>
                    <div className="rounded-xl border border-white/10 bg-[#0B132B]/80 p-3 text-center">
                      <GlyphIcon name="verification" size={20} className="mx-auto" />
                      <span className="mt-2 block text-[11px] font-medium text-white">Verify</span>
                    </div>
                  </div>
                </div>

                {/* Front Floating 3D Accent Card */}
                <div
                  data-3d-layer
                  style={{ transform: 'translateZ(65px) translateX(24px) translateY(180px)' }}
                  className="absolute right-0 top-0 w-56 rounded-xl border border-[#DC143C]/60 bg-[#0B132B]/95 p-4 shadow-2xl"
                >
                  <div className="flex items-center gap-2.5">
                    <GlyphIcon name="patch" size={18} />
                    <span className="text-xs font-semibold text-white">Patch Verification</span>
                  </div>
                  <p className="mt-1.5 text-[11px] text-[#CBD5E1]">
                    Evidence-backed confidence before deployment.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Core Capabilities */}
      <section data-aurora-section id="capabilities" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="mb-8">
          <p className="text-xs font-semibold uppercase tracking-widest text-[#DC143C]">
            Core Capabilities
          </p>
          <h2 className="mt-2 text-2xl font-semibold text-white sm:text-3xl">
            Enterprise-grade investigation architecture
          </h2>
        </div>
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {capabilities.map((cap) => (
            <div key={cap.title} className="floating-3d-card rounded-xl p-6">
              <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-lg border border-white/15 bg-[#0B132B]">
                <GlyphIcon name={cap.glyph} size={20} />
              </div>
              <h3 className="text-base font-semibold text-white">{cap.title}</h3>
              <p className="mt-2 text-xs leading-relaxed text-[#CBD5E1]">{cap.description}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Footer */}
      <footer id="workflow" className="border-t border-white/15 bg-[#0B132B]/90 py-8">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 sm:flex-row sm:px-6 lg:px-8">
          <ChronyxLogo size="sm" />
          <p className="text-xs text-[#CBD5E1]">
            NULL FORCE — Software Failure Investigation & Patch Verification Platform
          </p>
        </div>
      </footer>
    </div>
  );
};
