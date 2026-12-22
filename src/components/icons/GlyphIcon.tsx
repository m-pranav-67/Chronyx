import React from 'react';
import { SEMANTIC_GLYPH_COLOR, type GlyphSemantic } from './PastelColors';
import { GLYPH_PATHS, type GlyphName } from './IconRegistry';

export interface GlyphIconProps {
  name: GlyphName;
  size?: number;
  semantic?: GlyphSemantic;
  color?: string;
  className?: string;
  ariaLabel?: string;
}

export const GlyphIcon: React.FC<GlyphIconProps> = ({
  name,
  size = 18,
  semantic,
  color,
  className = '',
  ariaLabel,
}) => {
  const entry = GLYPH_PATHS[name];
  const resolvedColor = color ?? SEMANTIC_GLYPH_COLOR[semantic ?? entry.defaultSemantic];

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={`shrink-0 transition-transform duration-150 ${className}`}
      style={{ color: resolvedColor }}
      aria-label={ariaLabel}
      aria-hidden={ariaLabel ? undefined : true}
      role={ariaLabel ? 'img' : undefined}
    >
      {entry.render()}
    </svg>
  );
};
