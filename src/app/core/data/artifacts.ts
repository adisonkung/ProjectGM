import { Relic, RelicKind, RelicStat } from '../models/artifact';
export const RELICS = {
  dragon_pearl: {
    name: 'ไข่มุกมังกรเพลิง',
    theme: 'แดนเซียน',
    passive: 'อุกกาบาตเพลิง',
    cd: 7,
    value: [40, 60, 80],
    text: (v: number) =>
      `เมื่อสกิล 1 หรือ 2 โจมตีโดน เรียกอุกกาบาตสร้างความเสียหายเวท ${v}% ATK รอบเป้าหมายรัศมี 1 ช่อง หนึ่งครั้งต่อการร่าย`,
  },
  eternal_aegis: {
    name: 'โล่พิทักษ์นิรันดร์',
    theme: 'อาณาจักรศักดิ์สิทธิ์',
    passive: 'ปราการสุดท้าย',
    cd: 25,
    value: [12, 18, 24],
    text: (v: number) => `เมื่อได้รับความเสียหายจน HP ต่ำกว่า 40% และยังมีชีวิต สร้างโล่ ${v}% ของ HP สูงสุด นาน 5 วินาที`,
  },
  moon_chalice: {
    name: 'จอกจันทราโลหิต',
    theme: 'แดนรัตติกาล',
    passive: 'เก็บเกี่ยววิญญาณ',
    cd: 4,
    value: [5, 8, 12],
    gauge: [4, 7, 10],
    text: (v: number) =>
      `เมื่อสังหารศัตรูด้วยการโจมตีหรือสกิล ฟื้น HP ${v}% ของ HP สูงสุด และรับเกจอัลติเมต ${v === 5 ? 4 : v === 8 ? 7 : 10} หน่วย`,
  },
};
export const KINDS = Object.keys(RELICS) as RelicKind[];
export const RELIC_CAP = 5;
export const RELIC_STATS = {
  atk: { label: 'ATK', base: [1, 2, 3], step: [1, 1, 1] },
  hp: { label: 'HP', base: [5, 8, 10], step: [2, 3, 4] },
  def: { label: 'DEF', base: [1, 2, 3], step: [1, 1, 1] },
  critChance: { label: 'Crit', base: [0.5, 1, 1], step: [0.3, 0.5, 1] },
  critDamage: { label: 'Crit DMG', base: [1, 2, 2], step: [0.6, 1.2, 2] },
};
export const STATS = Object.keys(RELIC_STATS) as RelicStat[];
export function relicValue(item: Relic | undefined, stat: RelicStat) {
  if (!item || item.stat !== stat) return 0;
  const { base, step } = RELIC_STATS[stat],
    i = item.stars - 3;
  const raw = base[i] + step[i] * item.level;
  return stat.startsWith('crit') ? Math.round(raw * 10) / 1000 : Math.round(raw);
}
export const relicArt = (a: Pick<Relic, 'kind' | 'stars'>) => '/ui/artifacts/' + a.kind + '-' + a.stars + '.webp';
export const dustCost = (a: Relic) => 5 * (a.level + 1) * 2 ** (a.stars - 3);
export const essenceCost = (a: Relic) => [3, 8, 15][a.stars - 3];
export const yieldEssence = (a: Relic) => [1, 5, 25][a.stars - 3];
export const PITY_LIMIT = { 4: 5, 5: 8 };
// Keep the wish above the natural 1/3 until the full roster ships.
export const WISH_CHANCE = KINDS.length === 3 ? { 4: 0.5, 5: 0.5 } : { 4: 0.3, 5: 0.25 };
