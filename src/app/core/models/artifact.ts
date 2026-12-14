export type RelicKind =
  | 'dragon_pearl'
  | 'eternal_aegis'
  | 'moon_chalice'
  | 'thunder_eye'
  | 'night_fang'
  | 'jade_heart'
  | 'crimson_thorn'
  | 'jade_lotus'
  | 'dawn_bell'
  | 'soul_lantern'
  | 'fate_hourglass'
  | 'star_core';
export type RelicStar = 3 | 4 | 5;
export type RelicStat = 'atk' | 'hp' | 'def' | 'critChance' | 'critDamage';
export interface Relic {
  id: number;
  kind: RelicKind;
  stars: RelicStar;
  stat: RelicStat;
  level: number;
  locked: boolean;
  rolls: number;
  pending?: RelicStat;
}
export interface RelicVault {
  bag: Relic[];
  dust: number;
  essence: number;
  pity: Record<4 | 5, number>;
  wish: RelicKind;
}
