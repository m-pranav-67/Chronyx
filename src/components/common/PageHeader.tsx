import React from 'react';

interface PageHeaderProps {
  title: string;
  description: string;
  actions?: React.ReactNode;
  badge?: string;
}

export const PageHeader: React.FC<PageHeaderProps> = ({
  title,
  description,
  actions,
  badge,
}) => {
  return (
    <div className="mb-6 flex flex-col gap-4 border-b border-[#243559] pb-5 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <div className="flex items-center gap-2.5">
          <h1 className="text-xl font-semibold tracking-tight text-white sm:text-2xl">
            {title}
          </h1>
          {badge && (
            <span className="rounded-full border border-[#243559] bg-[#162038] px-2.5 py-0.5 text-[11px] font-medium text-[#CBD5E1]">
              {badge}
            </span>
          )}
        </div>
        <p className="mt-1 text-sm text-[#CBD5E1]">{description}</p>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2.5">{actions}</div>}
    </div>
  );
};
