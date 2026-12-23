export const CYBERNETIC_GLYPH_PALETTE = {
  gold: '#D8B83F',
  silver: '#C5C8C4',
  crimson: '#B51F3A',
  steel: '#8A929A',
} as const;

export type GlyphSemantic =
  | 'repository'
  | 'investigation'
  | 'verification'
  | 'trace'
  | 'error'
  | 'warning'
  | 'success'
  | 'settings'
  | 'security'
  | 'analytics'
  | 'search'
  | 'neutral';

export const SEMANTIC_GLYPH_COLOR: Record<GlyphSemantic, string> = {
  repository: CYBERNETIC_GLYPH_PALETTE.silver,
  investigation: CYBERNETIC_GLYPH_PALETTE.gold,
  verification: CYBERNETIC_GLYPH_PALETTE.gold,
  trace: CYBERNETIC_GLYPH_PALETTE.silver,
  error: CYBERNETIC_GLYPH_PALETTE.crimson,
  warning: CYBERNETIC_GLYPH_PALETTE.gold,
  success: CYBERNETIC_GLYPH_PALETTE.gold,
  settings: CYBERNETIC_GLYPH_PALETTE.steel,
  security: CYBERNETIC_GLYPH_PALETTE.silver,
  analytics: CYBERNETIC_GLYPH_PALETTE.gold,
  search: CYBERNETIC_GLYPH_PALETTE.silver,
  neutral: CYBERNETIC_GLYPH_PALETTE.silver,
};
