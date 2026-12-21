import React from 'react';

interface SkeletonHandoffProps {
  loading: boolean;
  skeletonHeightClass?: string;
  children: React.ReactNode;
}

export const SkeletonHandoff: React.FC<SkeletonHandoffProps> = ({
  loading,
  skeletonHeightClass = 'h-32',
  children,
}) => {
  if (loading) {
    return (
      <div
        aria-busy="true"
        className={`w-full animate-pulse rounded-xl border border-[#DCE7E9] bg-[#E9F9FB]/60 ${skeletonHeightClass}`}
      />
    );
  }

  return <div className="transition-opacity duration-200">{children}</div>;
};
