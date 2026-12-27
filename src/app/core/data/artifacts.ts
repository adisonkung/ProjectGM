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
    text: (v: number) =>
      `เมื่อได้รับความเสียหายจน HP ต่ำกว่า 40% และยังมีชีวิต สร้างโล่ ${v}% ของ HP สูงสุด นาน 5 วินาที`,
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
  thunder_eye: {
    name: 'ดวงตาเทพอัสนี',
    theme: 'อาณาจักรศักดิ์สิทธิ์',
    passive: 'พิพากษาอัสนี',
    cd: 5,
    value: [35, 50, 65],
    text: (v: number) => `โจมตีปกติโดนครบ 5 ครั้ง สายฟ้าสุ่มโจมตีศัตรู 1 ตัว สร้างความเสียหายเวท ${v}% ATK`,
  },
  night_fang: {
    name: 'เขี้ยวรัตติกาล',
    theme: 'แดนรัตติกาล',
    passive: 'ล่าเงา',
    cd: 6,
    value: [90, 135, 180],
    text: (v: number) => `โจมตีโดนแล้วศัตรูเหลือ HP ต่ำกว่า 30% โจมตีซ้ำกายภาพ ${v}% ATK`,
  },
  jade_heart: {
    name: 'หัวใจขุนเขาหยก',
    theme: 'แดนเซียน',
    passive: 'กายาศิลา',
    cd: 12,
    value: [12, 18, 24],
    text: (v: number) => `ถูกโจมตีโดยตรงครบ 6 ครั้ง ลดความเสียหายที่ได้รับ ${v}% นาน 4 วินาที`,
  },
  crimson_thorn: {
    name: 'กุหลาบหนามโลหิต',
    theme: 'แดนรัตติกาล',
    passive: 'หนามย้อนศร',
    cd: 8,
    value: [60, 85, 110],
    text: (v: number) => `ถูกโจมตีโดยตรงครบ 4 ครั้ง สวนกลับศัตรูที่ใกล้ที่สุดไม่เกิน 3 ตัว กายภาพ ${v}% DEF`,
  },
  jade_lotus: {
    name: 'บัวทิพย์คืนชีพ',
    theme: 'แดนเซียน',
    passive: 'น้ำค้างเซียน',
    cd: 8,
    value: [4, 6, 8],
    text: (v: number) => `ใช้สกิล 1 หรือ 2 ฟื้น HP ให้ฝ่ายเราที่มีสัดส่วน HP ต่ำสุด ${v}% ของ HP สูงสุดของเป้าหมาย`,
  },
  dawn_bell: {
    name: 'ระฆังรุ่งอรุณ',
    theme: 'อาณาจักรศักดิ์สิทธิ์',
    passive: 'พรอรุณ',
    cd: 18,
    value: [8, 12, 16],
    text: (v: number) =>
      `ใช้สกิล 1 หรือ 2 มอบโล่ให้เพื่อนที่มีสัดส่วน HP ต่ำสุด ${v}% ของ HP สูงสุดของเป้าหมาย นาน 5 วินาที`,
  },
  soul_lantern: {
    name: 'โคมชำระวิญญาณ',
    theme: 'แดนเซียน',
    passive: 'แสงบริสุทธิ์',
    cd: 20,
    value: [2, 3, 0],
    text: (v: number) => `เมื่อผู้สวมได้รับดีบัฟจากศัตรู ล้างดีบัฟของตนเอง${v ? ' สูงสุด ' + v + ' ชนิด' : 'ทั้งหมด'}`,
  },
  fate_hourglass: {
    name: 'นาฬิกาทรายแห่งชะตา',
    theme: 'แดนรัตติกาล',
    passive: 'หวนเวลา',
    cd: 25,
    value: [10, 15, 20],
    text: (v: number) => `ใช้ท่าไม้ตาย ลดเวลาคูลดาวน์ที่เหลือมากที่สุดของสกิล 1 หรือ 2 ลง ${v}% สูงสุด 3 วินาที`,
  },
  star_core: {
    name: 'แก่นดาวสลาย',
    theme: 'อาณาจักรศักดิ์สิทธิ์',
    passive: 'ประกายดารา',
    cd: 20,
    value: [3, 5, 8],
    text: (v: number) => `ใช้สกิล 1 หรือ 2 เพิ่มเกจท่าไม้ตาย ${v} หน่วย ผลนี้เพิ่มได้ถึง 95 หน่วย`,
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
/** The effect of a proc (`FX`). Where it has a second depth layer, `fxLayers` gives both. */
export const relicFxName = (kind: RelicKind) => 'rl16-' + kind.replace('_', '-');
export const relicArt = (a: Pick<Relic, 'kind' | 'stars'>) => '/ui/artifacts/' + a.kind + '-' + a.stars + '.webp';
export const dustCost = (a: Relic) => 5 * (a.level + 1) * 2 ** (a.stars - 3);
export const essenceCost = (a: Relic) => [3, 8, 15][a.stars - 3];
export const yieldEssence = (a: Relic) => [1, 5, 25][a.stars - 3];
export const PITY_LIMIT = { 4: 5, 5: 8 };
export const WISH_CHANCE = { 4: 0.3, 5: 0.25 };
