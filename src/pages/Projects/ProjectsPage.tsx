import React, { useState } from 'react';
import { FolderGit2, Plus, Search, Settings2, GitBranch } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { Modal } from '../../components/common/Modal';
import { StatusBadge } from '../../components/common/StatusBadge';
import { useToast } from '../../hooks/useToast';
import type { Project } from '../../types/chronyx';

const LANGUAGES = ['TypeScript', 'Python', 'Go', 'Rust', 'Java', 'C#', 'C++'];
const FRAMEWORKS = ['None / Custom', 'React', 'FastAPI', 'Django', 'Next.js', 'Spring Boot', 'Express'];

export const ProjectsPage: React.FC = () => {
  const { addToast } = useToast();
  const [projects, setProjects] = useState<Project[]>([]);
  const [search, setSearch] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedProject, setSelectedProject] = useState<Project | null>(null);

  // Form state
  const [name, setName] = useState('');
  const [repoUrl, setRepoUrl] = useState('');
  const [language, setLanguage] = useState('TypeScript');
  const [framework, setFramework] = useState('None / Custom');
  const [defaultBranch, setDefaultBranch] = useState('main');
  const [errors, setErrors] = useState<{ name?: string; repoUrl?: string }>({});

  const filteredProjects = projects.filter(
    (p) =>
      p.name.toLowerCase().includes(search.toLowerCase()) ||
      p.repositoryUrl.toLowerCase().includes(search.toLowerCase())
  );

  const handleAddProject = (e: React.FormEvent) => {
    e.preventDefault();
    const nextErrors: { name?: string; repoUrl?: string } = {};
    if (!name.trim()) nextErrors.name = 'Project name is required.';
    if (!repoUrl.trim()) {
      nextErrors.repoUrl = 'Repository URL is required.';
    } else if (!/^https?:\/\/.+/.test(repoUrl.trim())) {
      nextErrors.repoUrl = 'Enter a valid http:// or https:// repository URL.';
    }

    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    const newProject: Project = {
      id: `local-${Date.now()}`,
      name: name.trim(),
      repositoryUrl: repoUrl.trim(),
      language,
      framework,
      defaultBranch: defaultBranch.trim() || 'main',
      createdAt: new Date().toISOString(),
      status: 'unconfigured',
    };

    setProjects((prev) => [newProject, ...prev]);
    setSelectedProject(newProject);
    setModalOpen(false);
    setName('');
    setRepoUrl('');
    setErrors({});
    addToast({
      title: 'Project configuration saved locally',
      description:
        'Backend is not connected. Repository has not been cloned or analysed yet.',
      variant: 'info',
    });
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Projects"
        description="Configure repository targets, language profiles, and project-level investigation settings."
        actions={
          <button
            type="button"
            onClick={() => setModalOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#168BFF] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#0866D9] transition-colors"
          >
            <Plus className="h-3.5 w-3.5" />
            Add Project
          </button>
        }
      />

      {/* Search & Filter Bar */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="relative max-w-sm flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#91A0B5]" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search projects by name or repository URL..."
            className="w-full rounded-lg border border-[#263449] bg-[#101722] py-2 pl-9 pr-3 text-xs text-white placeholder-[#91A0B5]/70 focus:border-[#168BFF] focus:outline-none"
          />
        </div>
        <StatusBadge label={`${projects.length} Configured Locally`} variant="neutral" />
      </div>

      {/* Main Content */}
      {filteredProjects.length === 0 ? (
        <EmptyState
          icon={FolderGit2}
          title="No projects connected yet."
          description="Add a project configuration with a repository URL, language, and framework to prepare your workspace for future backend integration."
          actionLabel="Add Project"
          onAction={() => setModalOpen(true)}
        />
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Project Listing */}
          <div className="space-y-3 lg:col-span-7">
            {filteredProjects.map((project) => (
              <button
                key={project.id}
                type="button"
                onClick={() => setSelectedProject(project)}
                className={`w-full rounded-xl border p-4 text-left transition-colors ${
                  selectedProject?.id === project.id
                    ? 'border-[#168BFF] bg-[#151F2D]'
                    : 'border-[#263449] bg-[#101722] hover:border-[#364966]'
                }`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="text-sm font-semibold text-white">{project.name}</h3>
                    <p className="mt-1 font-mono text-xs text-[#91A0B5] break-all">
                      {project.repositoryUrl}
                    </p>
                  </div>
                  <StatusBadge label="Pending Backend" variant="warning" />
                </div>
                <div className="mt-3 flex flex-wrap items-center gap-3 text-[11px] text-[#91A0B5]">
                  <span>Language: {project.language}</span>
                  <span>•</span>
                  <span>Framework: {project.framework}</span>
                  <span>•</span>
                  <span className="inline-flex items-center gap-1">
                    <GitBranch className="h-3 w-3" />
                    {project.defaultBranch}
                  </span>
                </div>
              </button>
            ))}
          </div>

          {/* Project Detail Layout */}
          <div className="rounded-xl border border-[#263449] bg-[#101722] p-5 lg:col-span-5">
            {selectedProject ? (
              <div className="space-y-4">
                <div className="flex items-center justify-between border-b border-[#263449] pb-3">
                  <div className="flex items-center gap-2">
                    <Settings2 className="h-4 w-4 text-[#168BFF]" />
                    <h2 className="text-sm font-semibold text-white">Project Configuration</h2>
                  </div>
                  <StatusBadge label="Local Draft" />
                </div>
                <dl className="space-y-3 text-xs">
                  <div>
                    <dt className="text-[#91A0B5]">Project Name</dt>
                    <dd className="mt-0.5 font-medium text-white">{selectedProject.name}</dd>
                  </div>
                  <div>
                    <dt className="text-[#91A0B5]">Repository URL</dt>
                    <dd className="mt-0.5 font-mono text-white break-all">
                      {selectedProject.repositoryUrl}
                    </dd>
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <dt className="text-[#91A0B5]">Language</dt>
                      <dd className="mt-0.5 font-medium text-white">{selectedProject.language}</dd>
                    </div>
                    <div>
                      <dt className="text-[#91A0B5]">Framework</dt>
                      <dd className="mt-0.5 font-medium text-white">{selectedProject.framework}</dd>
                    </div>
                  </div>
                </dl>
                <div className="rounded-lg border border-[#263449] bg-[#080B12] p-3 text-xs text-[#91A0B5]">
                  Repository connection and automated analysis require an active Chronyx backend
                  service.
                </div>
              </div>
            ) : (
              <EmptyState
                compact
                icon={FolderGit2}
                title="Select a project"
                description="Choose a project from the list to inspect its configuration."
              />
            )}
          </div>
        </div>
      )}

      {/* Add Project Modal */}
      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Add Project Configuration"
        description="Define repository metadata for future backend connection. No external repository access is performed."
      >
        <form onSubmit={handleAddProject} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-white">Project Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. core-payment-service"
              className="mt-1.5 w-full rounded-lg border border-[#263449] bg-[#080B12] px-3 py-2 text-xs text-white placeholder-[#91A0B5]/60 focus:border-[#168BFF] focus:outline-none"
            />
            {errors.name && <p className="mt-1 text-[11px] text-amber-400">{errors.name}</p>}
          </div>

          <div>
            <label className="block text-xs font-medium text-white">Repository URL</label>
            <input
              type="text"
              value={repoUrl}
              onChange={(e) => setRepoUrl(e.target.value)}
              placeholder="https://github.com/organization/repository"
              className="mt-1.5 w-full rounded-lg border border-[#263449] bg-[#080B12] px-3 py-2 text-xs font-mono text-white placeholder-[#91A0B5]/60 focus:border-[#168BFF] focus:outline-none"
            />
            {errors.repoUrl && <p className="mt-1 text-[11px] text-amber-400">{errors.repoUrl}</p>}
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium text-white">Programming Language</label>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-[#263449] bg-[#080B12] px-3 py-2 text-xs text-white focus:border-[#168BFF] focus:outline-none"
              >
                {LANGUAGES.map((lang) => (
                  <option key={lang} value={lang}>
                    {lang}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-white">Framework</label>
              <select
                value={framework}
                onChange={(e) => setFramework(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-[#263449] bg-[#080B12] px-3 py-2 text-xs text-white focus:border-[#168BFF] focus:outline-none"
              >
                {FRAMEWORKS.map((fw) => (
                  <option key={fw} value={fw}>
                    {fw}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-white">Default Branch</label>
            <input
              type="text"
              value={defaultBranch}
              onChange={(e) => setDefaultBranch(e.target.value)}
              placeholder="main"
              className="mt-1.5 w-full rounded-lg border border-[#263449] bg-[#080B12] px-3 py-2 text-xs font-mono text-white focus:border-[#168BFF] focus:outline-none"
            />
          </div>

          <div className="flex justify-end gap-2.5 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="rounded-lg border border-[#263449] bg-[#151F2D] px-4 py-2 text-xs font-medium text-[#91A0B5] hover:text-white transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="rounded-lg bg-[#168BFF] px-4 py-2 text-xs font-medium text-white hover:bg-[#0866D9] transition-colors"
            >
              Save Configuration
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
