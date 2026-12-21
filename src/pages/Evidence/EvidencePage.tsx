import React, { useRef, useState } from 'react';
import { Archive, Search, Upload, FileText, X } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { StatusBadge } from '../../components/common/StatusBadge';
import { useToast } from '../../hooks/useToast';
import type { EvidenceCategory, EvidenceItem } from '../../types/chronyx';

const EVIDENCE_CATEGORIES: Array<'All' | EvidenceCategory> = [
  'All',
  'Runtime Logs',
  'Stack Traces',
  'Error Messages',
  'Execution Snapshots',
  'Test Results',
  'Dependency Information',
  'Code References',
  'System Events',
];

export const EvidencePage: React.FC = () => {
  const { addToast } = useToast();
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [items, setItems] = useState<EvidenceItem[]>([]);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState<'All' | EvidenceCategory>('All');
  const [selectedItem, setSelectedItem] = useState<EvidenceItem | null>(null);
  const [dragActive, setDragActive] = useState(false);

  const handleFiles = (fileList: FileList | null) => {
    if (!fileList || fileList.length === 0) return;
    const selectedCategory: EvidenceCategory =
      category === 'All' ? 'Runtime Logs' : category;

    const newItems: EvidenceItem[] = Array.from(fileList).map((file) => ({
      id: `local-ev-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
      name: file.name,
      category: selectedCategory,
      sizeBytes: file.size,
      mimeType: file.type || 'application/octet-stream',
      uploadedAt: new Date().toISOString(),
      source: 'local-selection',
    }));

    setItems((prev) => [...newItems, ...prev]);
    addToast({
      title: `${newItems.length} local file(s) selected`,
      description:
        'Files are displayed in the local UI only. Backend storage and analysis are not yet connected.',
      variant: 'info',
    });
  };

  const filtered = items.filter((item) => {
    const matchesSearch = item.name.toLowerCase().includes(search.toLowerCase());
    const matchesCat = category === 'All' || item.category === category;
    return matchesSearch && matchesCat;
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Evidence Vault"
        description="Organize runtime logs, stack traces, execution snapshots, and verification artefacts."
        actions={
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#168BFF] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#0866D9] transition-colors"
          >
            <Upload className="h-3.5 w-3.5" />
            Select Local Evidence
          </button>
        }
      />

      <input
        ref={fileInputRef}
        type="file"
        multiple
        className="hidden"
        onChange={(e) => handleFiles(e.target.files)}
      />

      {/* Upload Dropzone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragActive(true);
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragActive(false);
          handleFiles(e.dataTransfer.files);
        }}
        className={`rounded-xl border border-dashed p-6 text-center transition-colors ${
          dragActive
            ? 'border-[#168BFF] bg-[#168BFF]/10'
            : 'border-[#263449] bg-[#101722]/60'
        }`}
      >
        <Upload className="mx-auto h-6 w-6 text-[#168BFF]" />
        <p className="mt-2 text-xs font-medium text-white">
          Drag and drop local evidence files here, or{' '}
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            className="text-[#168BFF] hover:underline"
          >
            browse files
          </button>
        </p>
        <p className="mt-1 text-[11px] text-[#91A0B5]">
          Selected files are held in local browser memory only; no backend upload or processing is
          performed.
        </p>
      </div>

      {/* Search & Category Filters */}
      <div className="space-y-3">
        <div className="relative max-w-md">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#91A0B5]" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search evidence by filename..."
            className="w-full rounded-lg border border-[#263449] bg-[#101722] py-2 pl-9 pr-3 text-xs text-white placeholder-[#91A0B5]/70 focus:border-[#168BFF] focus:outline-none"
          />
        </div>

        <div className="flex flex-wrap gap-2">
          {EVIDENCE_CATEGORIES.map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setCategory(cat)}
              className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                category === cat
                  ? 'border-[#168BFF] bg-[#168BFF]/15 text-[#168BFF]'
                  : 'border-[#263449] bg-[#101722] text-[#91A0B5] hover:text-white'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Evidence Table or Empty State */}
      {filtered.length === 0 ? (
        <EmptyState
          icon={Archive}
          title="Evidence will appear here once added."
          description="Select local files above or connect a backend evidence collector to populate the vault."
        />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-[#263449] bg-[#101722]">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#263449] bg-[#151F2D] text-[#91A0B5]">
              <tr>
                <th className="px-4 py-3 font-medium">File Name</th>
                <th className="px-4 py-3 font-medium">Category</th>
                <th className="px-4 py-3 font-medium">Size</th>
                <th className="px-4 py-3 font-medium">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#263449]">
              {filtered.map((item) => (
                <tr
                  key={item.id}
                  onClick={() => setSelectedItem(item)}
                  className="cursor-pointer hover:bg-[#151F2D]/60 transition-colors"
                >
                  <td className="px-4 py-3 font-medium text-white flex items-center gap-2">
                    <FileText className="h-3.5 w-3.5 text-[#168BFF]" />
                    {item.name}
                  </td>
                  <td className="px-4 py-3 text-[#91A0B5]">{item.category}</td>
                  <td className="px-4 py-3 font-mono text-[#91A0B5]">
                    {(item.sizeBytes / 1024).toFixed(1)} KB
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge label="Local Selection Only" variant="neutral" />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Detail Drawer */}
      {selectedItem && (
        <div className="fixed inset-y-0 right-0 z-50 w-full max-w-md border-l border-[#263449] bg-[#101722] p-6 shadow-2xl">
          <div className="flex items-center justify-between border-b border-[#263449] pb-4">
            <h2 className="text-sm font-semibold text-white">Evidence Metadata</h2>
            <button
              type="button"
              onClick={() => setSelectedItem(null)}
              className="rounded-lg p-1 text-[#91A0B5] hover:bg-[#151F2D] hover:text-white"
              aria-label="Close drawer"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
          <dl className="mt-4 space-y-3 text-xs">
            <div>
              <dt className="text-[#91A0B5]">Name</dt>
              <dd className="mt-0.5 font-medium text-white">{selectedItem.name}</dd>
            </div>
            <div>
              <dt className="text-[#91A0B5]">Category</dt>
              <dd className="mt-0.5 text-white">{selectedItem.category}</dd>
            </div>
            <div>
              <dt className="text-[#91A0B5]">MIME Type</dt>
              <dd className="mt-0.5 font-mono text-white">{selectedItem.mimeType}</dd>
            </div>
            <div>
              <dt className="text-[#91A0B5]">Size</dt>
              <dd className="mt-0.5 font-mono text-white">{selectedItem.sizeBytes} bytes</dd>
            </div>
          </dl>
        </div>
      )}
    </div>
  );
};
