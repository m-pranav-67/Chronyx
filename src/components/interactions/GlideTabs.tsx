interface GlideTabsProps<T extends string> {
  items: T[];
  value: T;
  onChange: (value: T) => void;
  layoutId?: string;
  ariaLabel?: string;
}

export function GlideTabs<T extends string>({
  items,
  value,
  onChange,
  ariaLabel,
}: GlideTabsProps<T>) {
  return (
    <div
      className="inline-flex flex-wrap gap-1 rounded-xl border border-[#DCE7E9] bg-[#F5F9FA] p-1"
      role="tablist"
      aria-label={ariaLabel}
    >
      {items.map((item) => {
        const active = value === item;
        return (
          <button
            key={item}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => onChange(item)}
            className={`rounded-lg px-3.5 py-1.5 text-xs font-medium transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-[#24D2E9]/50 ${
              active
                ? 'bg-white text-[#121D20] shadow-xs border border-[#DCE7E9]'
                : 'text-[#64757A] hover:text-[#121D20] border border-transparent'
            }`}
          >
            {item}
          </button>
        );
      })}
    </div>
  );
}
