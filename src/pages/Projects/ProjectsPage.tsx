import React, { useState } from 'react';
import { FolderGit2, Plus, Settings2, GitBranch } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { Modal } from '../../components/common/Modal';
import { StatusBadge } from '../../components/common/StatusBadge';
import { MagneticButton } from '../../components/interactions/MagneticButton';
import { ExpandableSearch } from '../../components/interactions/ExpandableSearch';
import { HoldToConfirm } from '../../components/interactions/HoldToConfirm';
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
          <MagneticButton
            type="button"
            onClick={() => setModalOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#24D2E9] px-3.5 py-2 text-xs font-semibold text-[#121D20] hover:bg-[#1EC0D6] transition-colors"
          >
            <Plus className="h-3.5 w-3.5" />
            Add Project
          </MagneticButton>
        }
      />

      {/* Search & Filter Bar */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <ExpandableSearch
          value={search}
          onChange={setSearch}
          placeholder="Search projects by name or repository URL..."
        />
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
                    ? 'border-[#24D2E9] bg-[#E9F9FB]'
                    : 'border-[#DCE7E9] bg-white hover:border-[#24D2E9]/60'
                }`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="text-sm font-semibold text-[#121D20]">{project.name}</h3>
                    <p className="mt-1 font-mono text-xs text-[#64757A] break-all">
                      {project.repositoryUrl}
                    </p>
                  </div>
                  <StatusBadge label="Pending Backend" variant="warning" />
                </div>
                <div className="mt-3 flex flex-wrap items-center gap-3 text-[11px] text-[#64757A]">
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
          <div className="rounded-xl border border-[#DCE7E9] bg-white p-5 lg:col-span-5 shadow-xs">
            {selectedProject ? (
              <div className="space-y-4">
                <div className="flex items-center justify-between border-b border-[#DCE7E9] pb-3">
                  <div className="flex items-center gap-2">
                    <Settings2 className="h-4 w-4 text-[#3C5BE7]" />
                    <h2 className="text-sm font-semibold text-[#121D20]">Project Configuration</h2>
                  </div>
                  <StatusBadge label="Local Draft" />
                </div>
                <dl className="space-y-3 text-xs">
                  <div>
                    <dt className="text-[#64757A]">Project Name</dt>
                    <dd className="mt-0.5 font-medium text-[#121D20]">{selectedProject.name}</dd>
                  </div>
                  <div>
                    <dt className="text-[#64757A]">Repository URL</dt>
                    <dd className="mt-0.5 font-mono text-[#121D20] break-all">
                      {selectedProject.repositoryUrl}
                    </dd>
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <dt className="text-[#64757A]">Language</dt>
                      <dd className="mt-0.5 font-medium text-[#121D20]">{selectedProject.language}</dd>
                    </div>
                    <div>
                      <dt className="text-[#64757A]">Framework</dt>
                      <dd className="mt-0.5 font-medium text-[#121D20]">{selectedProject.framework}</dd>
                    </div>
                  </div>
                </dl>
                <div className="rounded-lg border border-[#DCE7E9] bg-[#F5F9FA] p-3 text-xs text-[#64757A]">
                  Repository connection and automated analysis require an active Null Force backend
                  service.
                </div>
                <div className="pt-2">
                  <HoldToConfirm
                    label="Remove Local Draft"
                    onConfirm={() => {
                      setProjects((prev) => prev.filter((p) => p.id !== selectedProject.id));
                      setSelectedProject(null);
                      addToast({
                        title: 'Local project draft removed',
                        variant: 'info',
                      });
                    }}
                  />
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
            <label className="block text-xs font-medium text-[#121D20]">Project Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. core-payment-service"
              className="mt-1.5 w-full rounded-lg border border-[#DCE7E9] bg-[#F5F9FA] px-3 py-2 text-xs text-[#121D20] placeholder-[#64757A]/60 focus:border-[#24D2E9] focus:outline-none"
            />
            {errors.name && <p className="mt-1 text-[11px] text-[#D46879]">{errors.name}</p>}
          </div>

          <div>
            <label className="block text-xs font-medium text-[#121D20]">Repository URL</label>
            <input
              type="text"
              value={repoUrl}
              onChange={(e) => setRepoUrl(e.target.value)}
              placeholder="https://github.com/organization/repository"
              className="mt-1.5 w-full rounded-lg border border-[#DCE7E9] bg-[#F5F9FA] px-3 py-2 text-xs font-mono text-[#121D20] placeholder-[#64757A]/60 focus:border-[#24D2E9] focus:outline-none"
            />
            {errors.repoUrl && <p className="mt-1 text-[11px] text-[#D46879]">{errors.repoUrl}</p>}
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium text-[#121D20]">Programming Language</label>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-[#DCE7E9] bg-[#F5F9FA] px-3 py-2 text-xs text-[#121D20] focus:border-[#24D2E9] focus:outline-none"
              >
                {LANGUAGES.map((lang) => (
                  <option key={lang} value={lang}>
                    {lang}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-[#121D20]">Framework</label>
              <select
                value={framework}
                onChange={(e) => setFramework(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-[#DCE7E9] bg-[#F5F9FA] px-3 py-2 text-xs text-[#121D20] focus:border-[#24D2E9] focus:outline-none"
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
            <label className="block text-xs font-medium text-[#121D20]">Default Branch</label>
            <input
              type="text"
              value={defaultBranch}
              onChange={(e) => setDefaultBranch(e.target.value)}
              placeholder="main"
              className="mt-1.5 w-full rounded-lg border border-[#DCE7E9] bg-[#F5F9FA] px-3 py-2 text-xs font-mono text-[#121D20] focus:border-[#24D2E9] focus:outline-none"
            />
          </div>

          <div className="flex justify-end gap-2.5 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="rounded-lg border border-[#DCE7E9] bg-white px-4 py-2 text-xs font-medium text-[#64757A] hover:text-[#121D20] transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="rounded-lg bg-[#24D2E9] px-4 py-2 text-xs font-semibold text-[#121D20] hover:bg-[#1EC0D6] transition-colors"
            >
              Save Configuration
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
