export const CORPORATE_GLYPH_PALETTE = {
  crimson: '#DC143C',
  blue: '#3B82F6',
  white: '#FFFFFF',
  slate: '#CBD5E1',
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
  repository: CORPORATE_GLYPH_PALETTE.blue,
  investigation: CORPORATE_GLYPH_PALETTE.crimson,
  verification: CORPORATE_GLYPH_PALETTE.blue,
  trace: CORPORATE_GLYPH_PALETTE.blue,
  error: CORPORATE_GLYPH_PALETTE.crimson,
  warning: CORPORATE_GLYPH_PALETTE.crimson,
  success: CORPORATE_GLYPH_PALETTE.blue,
  settings: CORPORATE_GLYPH_PALETTE.slate,
  security: CORPORATE_GLYPH_PALETTE.blue,
  analytics: CORPORATE_GLYPH_PALETTE.crimson,
  search: CORPORATE_GLYPH_PALETTE.blue,
  neutral: CORPORATE_GLYPH_PALETTE.white,
};
