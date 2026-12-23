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
    <div className="mb-6 flex flex-col gap-4 border-b border-[#3A4147] pb-5 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <div className="flex items-center gap-2.5">
          <h1 className="text-xl font-semibold tracking-tight text-[#F1F3F2] sm:text-2xl">
            {title}
          </h1>
          {badge && (
            <span className="rounded-full border border-[#3A4147] bg-[#252B30] px-2.5 py-0.5 text-[11px] font-medium text-[#C5C8C4]">
              {badge}
            </span>
          )}
        </div>
        <p className="mt-1 text-sm text-[#C5C8C4]">{description}</p>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2.5">{actions}</div>}
    </div>
  );
};
