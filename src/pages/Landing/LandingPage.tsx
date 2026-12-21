import React from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  ShieldCheck,
  SearchCode,
  Activity,
  Archive,
  FileDiff,
  Bot,
  GitBranch,
  Layers,
  Terminal,
} from 'lucide-react';
import { ChronyxLogo } from '../../components/common/ChronyxLogo';

export const LandingPage: React.FC = () => {
  const capabilities = [
    {
      icon: SearchCode,
      title: 'Structured Failure Investigation',
      description:
        'Organize software incidents into dedicated workspaces with failure details, root cause hypotheses, and verification gates.',
    },
    {
      icon: Activity,
      title: 'Execution Trace Analysis',
      description:
        'Inspect execution timelines, function-call hierarchies, and stack traces in a developer-first forensic environment.',
    },
    {
      icon: Archive,
      title: 'Evidence Vault',
      description:
        'Collect and categorize runtime logs, snapshots, test outputs, and dependency metadata in one auditable repository.',
    },
    {
      icon: FileDiff,
      title: 'Patch Inspection',
      description:
        'Compare proposed code changes side-by-side against original failure behaviour before approving for verification.',
    },
    {
      icon: ShieldCheck,
      title: 'Evidence-Driven Verification',
      description:
        'Establish whether a proposed software fix genuinely resolves the original problem with repeatable verification criteria.',
    },
    {
      icon: Bot,
      title: 'Agentic Orchestration Ready',
      description:
        'Configurable workspace architecture designed for future autonomous investigation, trace, and verification agents.',
    },
  ];

  const workflowSteps = [
    { step: '01', title: 'Failure Detection', detail: 'Capture incident context and target repository metadata.' },
    { step: '02', title: 'Evidence Collection', detail: 'Attach runtime logs, stack traces, and execution snapshots.' },
    { step: '03', title: 'Root Cause Analysis', detail: 'Correlate execution paths to isolate the underlying defect.' },
    { step: '04', title: 'Patch Inspection', detail: 'Review proposed code diffs in a structured comparison workspace.' },
    { step: '05', title: 'Verification', detail: 'Validate that the fix resolves the original failure behaviour.' },
  ];

  return (
    <div className="min-h-screen bg-[#080B12] text-white">
      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-[#263449] bg-[#080B12]/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link to="/" className="focus:outline-none">
            <ChronyxLogo />
          </Link>
          <nav className="hidden items-center gap-7 text-sm text-[#91A0B5] md:flex">
            <a href="#overview" className="hover:text-white transition-colors">
              Product
            </a>
            <a href="#capabilities" className="hover:text-white transition-colors">
              Capabilities
            </a>
            <a href="#workflow" className="hover:text-white transition-colors">
              How It Works
            </a>
            <a href="#preview" className="hover:text-white transition-colors">
              Documentation
            </a>
          </nav>
          <div className="flex items-center gap-3">
            <Link
              to="/settings"
              className="hidden rounded-lg border border-[#263449] bg-[#101722] px-3.5 py-2 text-xs font-medium text-[#91A0B5] hover:border-[#364966] hover:text-white transition-colors sm:inline-flex"
            >
              Sign In
            </Link>
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#168BFF] px-4 py-2 text-xs font-semibold text-white hover:bg-[#0866D9] transition-colors"
            >
              Launch Dashboard
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden border-b border-[#263449] chronyx-grid-bg">
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-[#168BFF]/8 via-transparent to-[#080B12]" />
        <div className="relative mx-auto max-w-7xl px-4 py-20 sm:px-6 sm:py-28 lg:px-8">
          <div className="grid items-center gap-12 lg:grid-cols-12">
            <motion.div
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45 }}
              className="lg:col-span-7"
            >
              <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-[#168BFF]/30 bg-[#168BFF]/10 px-3 py-1 text-xs font-medium text-[#168BFF]">
                <Terminal className="h-3.5 w-3.5" />
                <span>Software Failure Investigation & Patch Verification</span>
              </div>
              <h1 className="text-4xl font-bold tracking-tight text-white sm:text-5xl lg:text-6xl leading-[1.1]">
                Every Failure Has a Story.{' '}
                <span className="text-[#168BFF]">Find the Evidence.</span>
              </h1>
              <p className="mt-5 max-w-2xl text-base leading-relaxed text-[#91A0B5] sm:text-lg">
                Investigate software failures, understand execution behaviour and establish
                evidence-backed confidence in software fixes.
              </p>
              <div className="mt-8 flex flex-wrap items-center gap-3.5">
                <Link
                  to="/dashboard"
                  className="inline-flex items-center gap-2 rounded-lg bg-[#168BFF] px-5 py-3 text-sm font-semibold text-white hover:bg-[#0866D9] transition-colors"
                >
                  Launch Chronyx
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <a
                  href="#capabilities"
                  className="inline-flex items-center gap-2 rounded-lg border border-[#263449] bg-[#101722] px-5 py-3 text-sm font-medium text-white hover:border-[#364966] hover:bg-[#151F2D] transition-colors"
                >
                  Explore Platform
                </a>
              </div>
            </motion.div>

            {/* Purely Decorative Abstract Execution Path Composition */}
            <motion.div
              initial={{ opacity: 0, scale: 0.97 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.5, delay: 0.1 }}
              className="lg:col-span-5"
            >
              <div className="relative rounded-2xl border border-[#263449] bg-[#101722]/90 p-6 shadow-2xl">
                <div className="mb-4 flex items-center justify-between border-b border-[#263449] pb-3">
                  <span className="font-mono text-xs text-[#91A0B5]">execution.topology.canvas</span>
                  <span className="h-2 w-2 rounded-full bg-[#168BFF]" />
                </div>
                <svg
                  viewBox="0 0 360 220"
                  className="w-full h-auto"
                  fill="none"
                  aria-hidden="true"
                >
                  <path
                    d="M40 110 C 95 110, 95 45, 150 45 L 210 45 C 265 45, 265 110, 320 110"
                    stroke="#263449"
                    strokeWidth="2"
                  />
                  <path
                    d="M40 110 C 95 110, 95 175, 150 175 L 210 175 C 265 175, 265 110, 320 110"
                    stroke="#168BFF"
                    strokeOpacity="0.45"
                    strokeWidth="2"
                    strokeDasharray="4 4"
                  />
                  <line x1="40" y1="110" x2="320" y2="110" stroke="#168BFF" strokeWidth="2" />
                  <circle cx="40" cy="110" r="8" fill="#101722" stroke="#168BFF" strokeWidth="2" />
                  <circle cx="150" cy="45" r="7" fill="#101722" stroke="#263449" strokeWidth="2" />
                  <circle cx="180" cy="110" r="9" fill="#168BFF" fillOpacity="0.2" stroke="#168BFF" strokeWidth="2" />
                  <circle cx="210" cy="175" r="7" fill="#101722" stroke="#168BFF" strokeWidth="2" />
                  <circle cx="320" cy="110" r="8" fill="#101722" stroke="#168BFF" strokeWidth="2" />
                </svg>
                <div className="mt-4 grid grid-cols-3 gap-2 border-t border-[#263449] pt-3 text-center">
                  <div className="rounded-lg bg-[#151F2D] py-2">
                    <GitBranch className="mx-auto h-3.5 w-3.5 text-[#168BFF]" />
                    <span className="mt-1 block text-[11px] text-[#91A0B5]">Trace Path</span>
                  </div>
                  <div className="rounded-lg bg-[#151F2D] py-2">
                    <Layers className="mx-auto h-3.5 w-3.5 text-[#168BFF]" />
                    <span className="mt-1 block text-[11px] text-[#91A0B5]">Evidence</span>
                  </div>
                  <div className="rounded-lg bg-[#151F2D] py-2">
                    <ShieldCheck className="mx-auto h-3.5 w-3.5 text-[#168BFF]" />
                    <span className="mt-1 block text-[11px] text-[#91A0B5]">Verification</span>
                  </div>
                </div>
              </div>
            </motion.div>
          </div>
        </div>
      </section>

      {/* Platform Overview */}
      <section id="overview" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="rounded-2xl border border-[#263449] bg-[#101722] p-8 sm:p-10">
          <div className="max-w-3xl">
            <p className="text-xs font-semibold uppercase tracking-widest text-[#168BFF]">
              Platform Overview
            </p>
            <h2 className="mt-2 text-2xl font-semibold text-white sm:text-3xl">
              Built for forensic clarity from failure detection to verified resolution.
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-[#91A0B5]">
              Chronyx unifies project configuration, investigation workspaces, execution trace
              inspection, evidence management, patch comparison, and verification criteria into a
              single cohesive engineering environment.
            </p>
          </div>
        </div>
      </section>

      {/* Core Capabilities */}
      <section id="capabilities" className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="mb-8">
          <p className="text-xs font-semibold uppercase tracking-widest text-[#168BFF]">
            Core Capabilities
          </p>
          <h2 className="mt-2 text-2xl font-semibold text-white sm:text-3xl">
            Enterprise-grade investigation architecture
          </h2>
        </div>
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {capabilities.map((cap) => {
            const Icon = cap.icon;
            return (
              <div
                key={cap.title}
                className="rounded-xl border border-[#263449] bg-[#101722] p-6 hover:border-[#168BFF]/50 transition-colors"
              >
                <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-lg border border-[#263449] bg-[#151F2D] text-[#168BFF]">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="text-base font-semibold text-white">{cap.title}</h3>
                <p className="mt-2 text-xs leading-relaxed text-[#91A0B5]">{cap.description}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Investigation Workflow */}
      <section id="workflow" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="mb-8">
          <p className="text-xs font-semibold uppercase tracking-widest text-[#168BFF]">
            Investigation Workflow
          </p>
          <h2 className="mt-2 text-2xl font-semibold text-white sm:text-3xl">
            Five-stage verification pipeline
          </h2>
        </div>
        <div className="grid gap-4 md:grid-cols-5">
          {workflowSteps.map((item) => (
            <div
              key={item.step}
              className="rounded-xl border border-[#263449] bg-[#101722] p-5"
            >
              <span className="font-mono text-xs font-semibold text-[#168BFF]">{item.step}</span>
              <h3 className="mt-2 text-sm font-semibold text-white">{item.title}</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-[#91A0B5]">{item.detail}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Empty Interface Preview */}
      <section id="preview" className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="rounded-2xl border border-[#263449] bg-[#101722] p-6 sm:p-8">
          <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
            <div>
              <h2 className="text-xl font-semibold text-white">Clean, Unpopulated Workspace</h2>
              <p className="mt-1 text-xs text-[#91A0B5]">
                Chronyx starts with zero fabricated data—ready for your real repositories, traces,
                and verification runs.
              </p>
            </div>
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#168BFF]/40 bg-[#168BFF]/10 px-4 py-2 text-xs font-medium text-[#168BFF] hover:bg-[#168BFF]/20 transition-colors"
            >
              Open Workspace
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            {['Projects', 'Investigations', 'Verification Centre'].map((panel) => (
              <div
                key={panel}
                className="rounded-xl border border-dashed border-[#263449] bg-[#080B12] p-5 text-center"
              >
                <p className="text-xs font-medium text-white">{panel}</p>
                <p className="mt-1 text-[11px] text-[#91A0B5]">Awaiting real integration data</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Final CTA */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="rounded-2xl border border-[#168BFF]/30 bg-gradient-to-r from-[#101722] via-[#151F2D] to-[#101722] p-8 text-center sm:p-12">
          <h2 className="text-2xl font-semibold text-white sm:text-3xl">
            Investigate with intelligence. Verify with evidence. Trust the result.
          </h2>
          <p className="mx-auto mt-3 max-w-xl text-sm text-[#91A0B5]">
            Enter the Chronyx workspace to configure projects, explore empty trace and graph
            canvases, and prepare your verification pipeline.
          </p>
          <div className="mt-6">
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-2 rounded-lg bg-[#168BFF] px-6 py-3 text-sm font-semibold text-white hover:bg-[#0866D9] transition-colors"
            >
              Launch Chronyx
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-[#263449] bg-[#080B12] py-8">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 sm:flex-row sm:px-6 lg:px-8">
          <ChronyxLogo size="sm" />
          <p className="text-xs text-[#91A0B5]">
            CHRONYX — Software Failure Investigation & Patch Verification Platform
          </p>
        </div>
      </footer>
    </div>
  );
};
