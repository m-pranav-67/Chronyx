import React, { useEffect, useRef, useState } from 'react';
import { GlyphIcon } from '../icons/GlyphIcon';

interface ExpandableSearchProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
}

export const ExpandableSearch: React.FC<ExpandableSearchProps> = ({
  value,
  onChange,
  placeholder = 'Search...',
}) => {
  const [expanded, setExpanded] = useState(false);
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (expanded) {
      inputRef.current?.focus();
    }
  }, [expanded]);

  const handleClose = () => {
    onChange('');
    setExpanded(false);
  };

  if (!expanded && !value) {
    return (
      <button
        type="button"
        onClick={() => setExpanded(true)}
        className="inline-flex items-center gap-2 rounded-lg border border-[#DCE7E9] bg-white px-3 py-1.5 text-xs text-[#64757A] hover:bg-[#E9F9FB] hover:text-[#121D20] transition-colors"
        aria-label="Open search"
      >
        <GlyphIcon name="search" size={14} />
        <span className="hidden sm:inline">Search</span>
      </button>
    );
  }

  return (
    <div className="relative flex items-center w-56 sm:w-72 transition-all duration-200">
      <GlyphIcon name="search" size={14} className="pointer-events-none absolute left-3" />
      <input
        ref={inputRef}
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === 'Escape') handleClose();
        }}
        placeholder={placeholder}
        className="w-full rounded-lg border border-[#24D2E9] bg-white py-1.5 pl-8 pr-8 text-xs text-[#121D20] placeholder-[#64757A]/70 focus:outline-none"
      />
      <button
        type="button"
        onClick={handleClose}
        className="absolute right-2 rounded p-0.5 text-[#64757A] hover:text-[#121D20]"
        aria-label="Close search"
      >
        <GlyphIcon name="close" size={14} />
      </button>
    </div>
  );
};
