/**
 * Visual definitions — kept apart from MonsterDefinition so gameplay never depends on art.
 * A monster points at one with `MonsterDefinition.visual`; when real art arrives, switch that entry to
 * `{ kind: 'sprite', sheet }` (or give the monster `animation.sheet`) — no gameplay data changes.
 *
 * MOCK = placeholder shape drawn in CSS: shape + body colour + accent (outline / eyes) + size (× cell).
 */
export type MockShape = 'circle' | 'capsule' | 'square' | 'cap' | 'diamond' | 'triangle' | 'hex' | 'wisp';

export interface MockVisual {
  kind: 'mock';
  shape: MockShape;
  color: string;
  accent: string;
  /** body size relative to a normal unit (1 = 60% of a cell) */
  size: number;
  /** translucent body (spirits / mist) */
  ghost?: boolean;
  /** short text drawn on the body */
  glyph?: string;
}

export interface SpriteVisual {
  kind: 'sprite';
  sheet: string;
}

export type VisualDefinition = MockVisual | SpriteVisual;

export const VISUALS: Record<string, VisualDefinition> = {
  // shapes / colours from the Stage 4–10 design spec (MOCK VISUAL REQUIREMENTS)
  mock_magic_mushroom: { kind: 'mock', shape: 'circle', color: '#8e44c9', accent: '#e9d4ff', size: 0.85 },
  mock_forest_spirit: { kind: 'mock', shape: 'circle', color: '#34d6e0', accent: '#e8fffe', size: 0.8 },
  mock_shadow_panther: { kind: 'mock', shape: 'capsule', color: '#15121c', accent: '#b98bff', size: 0.95 },
  mock_goblin_guard: { kind: 'mock', shape: 'square', color: '#7a5230', accent: '#e0c79a', size: 1 },
  mock_goblin_shaman: { kind: 'mock', shape: 'circle', color: '#3f9a3a', accent: '#d8ffb0', size: 0.9, glyph: '⚚' },
  mock_elder_treant: { kind: 'mock', shape: 'capsule', color: '#6b4726', accent: '#b6e07a', size: 1.6 },
  mock_corrupted_wolf: { kind: 'mock', shape: 'circle', color: '#6e1620', accent: '#ff6a6a', size: 0.9 },
  mock_mist_wraith: { kind: 'mock', shape: 'circle', color: '#5d8fe0', accent: '#e4efff', size: 0.9, ghost: true },
  mock_corrupted_treant: { kind: 'mock', shape: 'square', color: '#1f4a2a', accent: '#8fd08a', size: 1.3 },
  mock_dark_shaman: { kind: 'mock', shape: 'circle', color: '#5a2d78', accent: '#7fe07a', size: 0.95, glyph: '☽' },
  mock_mist_witch: { kind: 'mock', shape: 'circle', color: '#8a5ad6', accent: '#f0e4ff', size: 0.95, glyph: '✦' },
  mock_fallen_guardian: { kind: 'mock', shape: 'capsule', color: '#5a0f14', accent: '#ff4a3a', size: 2 },
  mock_trial_warden: { kind: 'mock', shape: 'square', color: '#6b5420', accent: '#ffd76a', size: 1.4, glyph: '⚖' },
  // Forest Arc (monsters-forest-arc.ts) — ROUND placeholders until the art arrives (user 2026-11-05: "object กลมๆ")
  mock_fa_forest_goblin: { kind: 'mock', shape: 'circle', color: '#6f8f2e', accent: '#e6f2b0', size: 0.85, glyph: 'G' },
  mock_fa_goblin_archer: { kind: 'mock', shape: 'circle', color: '#5d7a2a', accent: '#f2e0a0', size: 0.8, glyph: '➹' },
  mock_fa_forest_wolf: { kind: 'mock', shape: 'circle', color: '#7a6a58', accent: '#f0e6d8', size: 0.85, glyph: 'W' },
  mock_fa_alpha_wolf: { kind: 'mock', shape: 'circle', color: '#4f4a5a', accent: '#ffd76a', size: 1.15, glyph: 'α' },
  mock_fa_mushroom_creature: { kind: 'mock', shape: 'circle', color: '#b0503a', accent: '#ffe8d8', size: 0.95, glyph: 'M' },
  mock_fa_thorn_slime: { kind: 'mock', shape: 'circle', color: '#3c8a4a', accent: '#d8ffb0', size: 0.95, glyph: '✷' },
  mock_fa_mist_bat: { kind: 'mock', shape: 'circle', color: '#5a5a8a', accent: '#d8dcff', size: 0.7, glyph: 'B' },
  mock_fa_young_treant: { kind: 'mock', shape: 'circle', color: '#8a6a3a', accent: '#c8f08a', size: 1.15, glyph: 'T' },
  mock_fa_goblin_king: { kind: 'mock', shape: 'circle', color: '#96372d', accent: '#ffd65c', size: 1.6, glyph: '♛' },
  mock_fa_briar_guard: { kind: 'mock', shape: 'circle', color: '#41723a', accent: '#e2d281', size: 1, glyph: '♠' },
  mock_fa_spore_seer: { kind: 'mock', shape: 'circle', color: '#137267', accent: '#ffd783', size: 0.9, glyph: '✦' },
  mock_fa_blister_beetle: { kind: 'mock', shape: 'circle', color: '#56296d', accent: '#ff68ca', size: .9, glyph: '◆' },
  mock_fa_sicklehorn: { kind: 'mock', shape: 'circle', color: '#123a59', accent: '#66fff4', size: 1.35, glyph: '☽' },
  mock_fa_hollow_maw: { kind: 'mock', shape: 'circle', color: '#522232', accent: '#ff6243', size: 1.75, glyph: '☠' },
  mock_fa_mist_wraith: { kind: 'mock', shape: 'circle', color: '#5d8fe0', accent: '#e4efff', size: 0.9, ghost: true, glyph: '≈' },
  mock_fa_corrupted_wolf: { kind: 'mock', shape: 'circle', color: '#4a2a3a', accent: '#8fd8e8', size: 0.95, glyph: 'W' },
  mock_fa_corrupted_treant: { kind: 'mock', shape: 'circle', color: '#3a2a3a', accent: '#b98bff', size: 1.3, glyph: 'T' },
  mock_fa_dark_shaman: { kind: 'mock', shape: 'circle', color: '#5a2d78', accent: '#7fe07a', size: 0.95, glyph: '☽' },
  mock_fa_mist_witch: { kind: 'mock', shape: 'circle', color: '#8a5ad6', accent: '#f0e4ff', size: 0.95, glyph: '✦' },
  mock_fa_elder_treant: { kind: 'mock', shape: 'circle', color: '#7a5230', accent: '#b6e07a', size: 1.6, glyph: '♣' },
  mock_fa_forest_oblivion: { kind: 'mock', shape: 'circle', color: '#2a1a24', accent: '#7fe8ff', size: 2, glyph: '◉' },
  // farm dungeons (monsters-farm.ts)
  mock_stone_sentinel: { kind: 'mock', shape: 'hex', color: '#7d7466', accent: '#e8dcc0', size: 1.6, glyph: '◈' },
  mock_pack_lord: { kind: 'mock', shape: 'capsule', color: '#3a4a78', accent: '#c8d4ff', size: 1.5, glyph: '♛' },
  mock_ancient_colossus: { kind: 'mock', shape: 'hex', color: '#5c4432', accent: '#ff9a4a', size: 2, glyph: '⛰' },
  mock_treasure_goblin: { kind: 'mock', shape: 'circle', color: '#c89a20', accent: '#fff2a8', size: 0.8, glyph: '$' },
  mock_treasure_goblin_elite: { kind: 'mock', shape: 'circle', color: '#e0b020', accent: '#ffffff', size: 0.95, glyph: '$$' },
};

export const visualOf = (id: string | undefined): VisualDefinition | undefined => (id ? VISUALS[id] : undefined);
export const mockVisualOf = (id: string | undefined): MockVisual | undefined => {
  const v = visualOf(id);
  return v?.kind === 'mock' ? v : undefined;
};

/** status → small icon over the head (mock mode and real art alike) */
// Display allowlist. Board renders generated art by ID; these strings are legacy metadata.
export const STATUS_ICONS: Record<string, string> = {
  taunt_guard: 'ตั้งรับ', open_wound: 'แผลเปิด', brace_counter: 'ตั้งรับสวนกลับ',
  gate_ward: 'ประตูเหล็ก', gate_stance: 'ยืนหยัด',
  curse_mark: '☠',
  blood_debt: '🩸',
  blood_brand: '⛧',
  sovereign_dominion: '♛',
  slow: '❄', chill: '❄', frost_fatigue: '❄',
  poison: '☠', bleed: '🩸', corruption: '☣', root: '🌿', stun: '💫', untargetable: '👻', boss_seal: '🔒',
  dark_fog: '🌫', soul_link: '🔗', broken: '💥', aegis_exposed:'💥', healing_reduction: '💔', panther_frenzy: '⚡', ancient_rage: '😡',
  guardian_empowered: '🩸', ancient_protection: '🛡', guardian_enrage: '🔥', stone_skin: '🪨', sentinel_fury: '💢', pack_fury: '🐺',
  lord_frenzy: '🌕', duel_enrage: '🔥', taunted: '❗', alpha_howl_buff: '🐺', blood_rage: '😡',
  alpha_pack_command: '🐺', weakened: '⬇', dark_chant_buff: '☽', black_fog: '🌫', veil_curse: '🕸', bark_guard: '🪵',
  blight: '☣', scarlet_fever: '🔥',
  briar_stance: '🛡', spore_haze: '🍄', thorn_fury: '♛',
  jade_fury: '🐯', jade_dread: '⬇',
  enraged_forest: '😡', exposed_core: '💥', oblivion_awakening: '🌑', oblivion_corrosion: '🛡',
};
