/**
 * Player airship with four layered parts and independent paint regions.
 * Drawn and painted parts share the same side-view frame and rigging anchors.
 */

export type AirshipSlot = 'envelope' | 'hull' | 'wings' | 'deco';
export type AirshipColorKey = 'main' | 'envelopeDetail' | 'accent' | 'hullColor';
export type AirshipMount = 'rigged' | 'flush';
export const AIRSHIP_GAPS = [
  { id: 'near', name: 'ใกล้', flushGap: 12, riggedOffset: 14 },
  { id: 'medium', name: 'กลาง', flushGap: 24, riggedOffset: 0 },
  { id: 'far', name: 'ห่าง', flushGap: 36, riggedOffset: -12 },
] as const;
export type AirshipGap = typeof AIRSHIP_GAPS[number]['id'];
export interface AirshipLook {
  envelope: string;
  hull: string;
  wings: string;
  deco: string;
  main: string;
  envelopeDetail: string;
  accent: string;
  hullColor: string;
  mount: AirshipMount;
  gap: AirshipGap;
  directColors: true;
}

export interface AirshipColor { id: string; name: string; hex: string }
export const AIRSHIP_COLORS: AirshipColor[] = [
  { id: 'cream', name: 'ครีม', hex: '#efdcb6' },
  { id: 'pearl', name: 'ขาวมุก', hex: '#f4f1ea' },
  { id: 'crimson', name: 'แดงชาด', hex: '#b8232f' },
  { id: 'sunset', name: 'ส้มอาทิตย์', hex: '#e8772e' },
  { id: 'amber', name: 'ทองอำพัน', hex: '#d9a43a' },
  { id: 'sakura', name: 'ชมพูซากุระ', hex: '#ee9bb8' },
  { id: 'amethyst', name: 'ม่วงอเมทิสต์', hex: '#7c4bb0' },
  { id: 'sapphire', name: 'น้ำเงินไพลิน', hex: '#2f5fb3' },
  { id: 'sky', name: 'ฟ้าคราม', hex: '#5fb2e6' },
  { id: 'teal', name: 'เขียวหยก', hex: '#2fa392' },
  { id: 'emerald', name: 'เขียวมรกต', hex: '#3a8a3f' },
  { id: 'oak', name: 'ไม้โอ๊ก', hex: '#9a6534' },
  { id: 'mahogany', name: 'ไม้มะฮอกกานี', hex: '#6b2f1f' },
  { id: 'ebony', name: 'ดำนิล', hex: '#2b2730' },
  { id: 'silver', name: 'เงิน', hex: '#a9b3bf' },
  { id: 'champagne', name: 'ทองแชมเปญ', hex: '#e6c98a' },
  { id: 'copper', name: 'ทองแดง', hex: '#bd714d' },
  { id: 'coral', name: 'ส้มปะการัง', hex: '#ef655a' },
  { id: 'fuchsia', name: 'ชมพูฟูเชีย', hex: '#d53693' },
  { id: 'lavender', name: 'ลาเวนเดอร์', hex: '#ad98e8' },
  { id: 'indigo', name: 'ครามเข้ม', hex: '#4948a6' },
  { id: 'cyan', name: 'ฟ้าไซแอน', hex: '#24cce4' },
  { id: 'mint', name: 'เขียวมินต์', hex: '#6bdfad' },
  { id: 'lime', name: 'เขียวมะนาว', hex: '#a5cf4b' },
];
export const COLOR_BY_ID: Record<string, AirshipColor> = Object.fromEntries(AIRSHIP_COLORS.map(c => [c.id, c]));

export interface AirshipPart { id: string; name: string }
export const AIRSHIP_PARTS: Record<AirshipSlot, AirshipPart[]> = {
  envelope: [
    { id: 'cigar', name: 'บอลลูนซิการ์' }, { id: 'twin', name: 'บอลลูนคู่' }, { id: 'hot', name: 'บอลลูนลมร้อน' },
    { id: 'whale', name: 'วาฬเหินฟ้า' }, { id: 'zeppelin', name: 'เรือเหาะโครงเหล็ก' }, { id: 'moon', name: 'จันทร์เสี้ยว' },
    { id: 'crystal', name: 'ผลึกเวท' }, { id: 'flower', name: 'ร่มดอกไม้' },
  ],
  hull: [
    { id: 'galleon', name: 'เรือไม้' }, { id: 'basket', name: 'ตะกร้าหวาย' }, { id: 'sleek', name: 'เรือเหล็กลำเพรียว' },
    { id: 'dragon', name: 'เรือมังกร' }, { id: 'junk', name: 'เรือสำเภา' }, { id: 'royal', name: 'เรือหลวง' },
    { id: 'catamaran', name: 'เรือคู่' }, { id: 'pirate', name: 'เรือโจรสลัด' },
  ],
  wings: [
    { id: 'none', name: 'ไม่มี' }, { id: 'bird', name: 'ปีกนก' }, { id: 'bat', name: 'ปีกค้างคาว' }, { id: 'fan', name: 'ใบเรือพัด' },
    { id: 'props', name: 'ใบพัดคู่' }, { id: 'butterfly', name: 'ปีกผีเสื้อ' }, { id: 'square', name: 'ใบเรือสี่เหลี่ยม' }, { id: 'gear', name: 'ปีกจักรกล' },
  ],
  deco: [
    { id: 'none', name: 'ไม่มี' }, { id: 'bunting', name: 'ธงราว' }, { id: 'lanterns', name: 'โคมไฟ' }, { id: 'garland', name: 'พวงมาลัย' },
    { id: 'crown', name: 'มงกุฎ' }, { id: 'stars', name: 'ประกายดาว' }, { id: 'banner', name: 'ธงประจำเกาะ' }, { id: 'ribbons', name: 'ริบบิ้น' },
  ],
};
export const AIRSHIP_SLOTS: { id: AirshipSlot; name: string }[] = [
  { id: 'envelope', name: 'บอลลูน' }, { id: 'hull', name: 'ตัวเรือ' }, { id: 'wings', name: 'ปีก / ใบเรือ' }, { id: 'deco', name: 'ของประดับ' },
];
export const AIRSHIP_COLOR_SLOTS: { key: AirshipColorKey; name: string }[] = [
  { key: 'main', name: 'สีหลักบอลลูน' }, { key: 'envelopeDetail', name: 'สีรายละเอียดบอลลูน' },
  { key: 'accent', name: 'สีลาย / ปีก' }, { key: 'hullColor', name: 'สีตัวเรือ' },
];

export const DEFAULT_AIRSHIP: AirshipLook = { envelope: 'cigar', hull: 'galleon', wings: 'bird', deco: 'bunting', main: 'sky', envelopeDetail: 'original', accent: 'pearl', hullColor: 'oak', mount: 'rigged', gap: 'medium', directColors: true };

const FANTASY_SETS = [
  { id: 'aether-cathedra', name: 'อาเธอร์คาเธดรา', main: 'sky', accent: 'silver', hullColor: 'pearl', rigY: [157, 163, 163], parts: {
    envelope: 'กังหันเวทแซฟไฟร์', hull: 'ลำเรือวิหารเงิน', wings: 'ใบปีกโลหะเงิน', deco: 'ตราเคลือบฟ้าคราม',
  } },
  { id: 'garnet-regent', name: 'ผู้สำเร็จราชการโกเมน', main: 'crimson', accent: 'crimson', hullColor: 'ebony', rigY: [163, 163, 161], parts: {
    envelope: 'แกนพัลส์โกเมน', hull: 'ลำเรือเกราะกราไฟต์', wings: 'ครีบเกราะโกเมน', deco: 'ตราผนึกเครื่องยนต์',
  } },
  { id: 'emerald-rapier', name: 'เรเปียร์มรกต', main: 'emerald', accent: 'amber', hullColor: 'amber', rigY: [157, 159, 151], parts: {
    envelope: 'เครื่องลอยตัวมรกต', hull: 'ลำเรือแข่งทองแชมเปญ', wings: 'ครีบลู่ลมมรกต', deco: 'เข็มทิศมรกต',
  } },
  { id: 'skyfarer', name: 'นักเดินทางฟ้าคราม', main: 'sky', accent: 'pearl', hullColor: 'oak', rigY: [111, 134, 132], parts: {
    envelope: 'ใบเรือกระเบนเมฆ', hull: 'ลำเรือนักเดินทาง', wings: 'ปีกผ้าเมฆ', deco: 'เข็มทิศฟ้าคราม',
  } },
  { id: 'moon-court', name: 'ราชสำนักจันทรา', main: 'amethyst', accent: 'amethyst', hullColor: 'ebony', rigY: [145, 156, 148], parts: {
    envelope: 'จันทร์เสี้ยวเวท', hull: 'ลำเรือราชสำนัก', wings: 'ปีกอีกาจันทรา', deco: 'โคมรูนจันทรา',
  } },
  { id: 'jade-dragon', name: 'มังกรหยก', main: 'teal', accent: 'teal', hullColor: 'emerald', rigY: [135, 141, 133], parts: {
    envelope: 'ผลึกวิญญาณมังกร', hull: 'สำเภาศาลาหยก', wings: 'ครีบหยก', deco: 'กระดิ่งผูกชาด',
  } },
  { id: 'copperwind', name: 'โจรสลัดลมทองแดง', main: 'amber', accent: 'amber', hullColor: 'oak', rigY: [157, 188, 186], parts: {
    envelope: 'บอลลูนเกราะทองแดง', hull: 'ลำเรือโจรสลัดทองแดง', wings: 'กังหันไอน้ำคู่', deco: 'มาตรวัดไอน้ำ',
  } },
  { id: 'cloud-citadel', name: 'ปราการเหนือเมฆ', main: 'cream', accent: 'sapphire', hullColor: 'pearl', rigY: [165, 193, 166], parts: {
    envelope: 'ป้อมหินลอยฟ้า', hull: 'ลำเรือกำแพงงาช้าง', wings: 'ปีกเกราะไพลิน', deco: 'ตราธงราชองครักษ์',
  } },
  { id: 'ember-phoenix', name: 'วิหคเพลิงชาด', main: 'crimson', accent: 'crimson', hullColor: 'ebony', rigY: [178, 177, 155], parts: {
    envelope: 'วิญญาณฟีนิกซ์', hull: 'ลำเรือออบซิเดียน', wings: 'ปีกวิหคเพลิง', deco: 'โคมถ่านเพลิง',
  } },
  { id: 'abyssal-whale', name: 'วาฬแห่งห้วงลึก', main: 'teal', accent: 'sky', hullColor: 'ebony', rigY: [125, 174, 165], parts: {
    envelope: 'วาฬกระดูกเรืองแสง', hull: 'ลำเรือแก้วสมุทร', wings: 'ครีบทะเลลึก', deco: 'ทุ่นโคมสมุทร',
  } },
  { id: 'blossom-caravan', name: 'คาราวานบุปผา', main: 'sakura', accent: 'teal', hullColor: 'mahogany', rigY: [173, 181, 191], parts: {
    envelope: 'บัวชมพูลอยฟ้า', hull: 'เรือศาลาพ่อค้า', wings: 'พัดกลีบบัวหยก', deco: 'ระฆังบุปผา',
  } },
  { id: 'astral-surveyor', name: 'นักสำรวจดารา', main: 'amethyst', accent: 'silver', hullColor: 'silver', rigY: [175, 195, 163], parts: {
    envelope: 'ปริซึมวงโคจร', hull: 'ลำเรือนักสำรวจดารา', wings: 'ใบปีกเงินอักขระ', deco: 'วงแหวนวัดดาว',
  } },
];

export const AIRSHIP_PRESETS: { id: string; name: string; look: AirshipLook }[] = [
  ...FANTASY_SETS.map(({ id, name }) => ({
    id, name, look: { ...DEFAULT_AIRSHIP, envelope: id, hull: id, wings: id, deco: id, main: 'original', accent: 'original', hullColor: 'original' },
  })),
  { id: 'classic', name: 'เรือเหาะคลาสสิก', look: DEFAULT_AIRSHIP },
];

const FANTASY_BY_ID = new Map(FANTASY_SETS.map(set => [set.id, set]));

for (const { id: slot } of AIRSHIP_SLOTS) {
  AIRSHIP_PARTS[slot].unshift(...FANTASY_SETS.map(({ id, parts }) => ({ id, name: parts[slot] })));
}

/** a saved look made safe: unknown ids fall back to the default */
export function normalizeAirship(raw: unknown): AirshipLook {
  const r = (raw && typeof raw === 'object' ? raw : {}) as Partial<AirshipLook>;
  const part = (slot: AirshipSlot) => (AIRSHIP_PARTS[slot].some(p => p.id === r[slot]) ? r[slot]! : DEFAULT_AIRSHIP[slot]);
  const parts = { envelope: part('envelope'), hull: part('hull'), wings: part('wings'), deco: part('deco') };
  const validColor = (color: unknown): color is string =>
    typeof color === 'string' && (color === 'original' || Object.hasOwn(COLOR_BY_ID, color));
  const col = (key: Exclude<AirshipColorKey, 'envelopeDetail'>, ...slots: AirshipSlot[]) => {
    const saved = r[key];
    if (!validColor(saved)) return DEFAULT_AIRSHIP[key];
    // Previously a saved color matching the painted part's native color meant no filter.
    if (r.directColors !== true && slots.every(slot => FANTASY_BY_ID.get(parts[slot])?.[key] === saved)) return 'original';
    return saved;
  };
  const mount = r.mount === 'flush' ? 'flush' : DEFAULT_AIRSHIP.mount;
  const gap = AIRSHIP_GAPS.find(option => option.id === r.gap)?.id ?? (mount === 'flush' ? 'near' : DEFAULT_AIRSHIP.gap);
  const main = col('main', 'envelope');
  const accent = col('accent', 'wings', 'deco');
  // A pre-split save used one color for the whole painted balloon, or the wing accent for vector trim.
  const oldDetail = FANTASY_BY_ID.has(parts.envelope) ? main : accent === 'pearl' ? 'original' : accent;
  const envelopeDetail = validColor(r.envelopeDetail) ? r.envelopeDetail : r.envelopeDetail === undefined ? oldDetail : DEFAULT_AIRSHIP.envelopeDetail;
  return { ...parts, main, envelopeDetail, accent, hullColor: col('hullColor', 'hull'), mount, gap, directColors: true };
}

// ------------------------------------------------------------------ colour helpers
function mix(hex: string, to: string, t: number): string {
  const p = (h: string) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const a = p(hex), b = p(to);
  return '#' + a.map((v, i) => Math.round(v + (b[i] - v) * t).toString(16).padStart(2, '0')).join('');
}
const light = (h: string, t = 0.45) => mix(h, '#ffffff', t);
const dark = (h: string, t = 0.45) => mix(h, '#000000', t);

// ------------------------------------------------------------------ anchors shared by the parts
const CX = 240;
/** envelope parts report their bottom line (rigging starts there) and top (for crowns / flags) */
interface Env { svg: string; top: number; bottom: number; left: number; right: number }
/** hulls report their deck line and ends */
interface Hull { back: string; svg: string; deck: number; left: number; right: number; bottom: number }

// ------------------------------------------------------------------ envelopes
function envelope(id: string): Env {
  switch (id) {
    case 'twin': return {
      top: 46, bottom: 156, left: 60, right: 420,
      svg: `<rect x="150" y="96" width="180" height="10" rx="5" fill="url(#gold)"/>
        <g><ellipse cx="160" cy="100" rx="100" ry="54" fill="url(#m)"/><path d="M60 100 Q160 82 260 100 L260 112 Q160 94 60 112Z" fill="url(#a)"/>
        <ellipse cx="140" cy="76" rx="44" ry="12" fill="#fff" opacity=".3"/><ellipse cx="160" cy="100" rx="100" ry="54" fill="none" stroke="url(#gold)" stroke-width="4"/></g>
        <g><ellipse cx="320" cy="100" rx="100" ry="54" fill="url(#m)"/><path d="M220 100 Q320 82 420 100 L420 112 Q320 94 220 112Z" fill="url(#a)"/>
        <ellipse cx="300" cy="76" rx="44" ry="12" fill="#fff" opacity=".3"/><ellipse cx="320" cy="100" rx="100" ry="54" fill="none" stroke="url(#gold)" stroke-width="4"/></g>`,
    };
    case 'hot': {
      const gores = [-80, -48, -16, 16, 48].map((x, i) => `<path d="M${CX + x} 26 Q${CX + x * 1.25 + 16} 100 ${CX + x * 0.5 + 8} 176 L${CX + (x + 32) * 0.5 + 8} 176 Q${CX + (x + 32) * 1.25 + 16} 100 ${CX + x + 32} 26Z" fill="url(#${i % 2 ? 'a' : 'm'})"/>`).join('');
      return {
        top: 8, bottom: 190, left: 130, right: 350,
        svg: `<defs><clipPath id="hotc"><path d="M240 8 C330 8 352 80 330 120 C312 152 282 168 270 190 L210 190 C198 168 168 152 150 120 C128 80 150 8 240 8Z"/></clipPath></defs>
          <g clip-path="url(#hotc)"><rect x="120" y="0" width="240" height="200" fill="url(#m)"/>${gores}<ellipse cx="205" cy="52" rx="34" ry="20" fill="#fff" opacity=".28"/></g>
          <path d="M240 8 C330 8 352 80 330 120 C312 152 282 168 270 190 L210 190 C198 168 168 152 150 120 C128 80 150 8 240 8Z" fill="none" stroke="url(#gold)" stroke-width="4"/>
          <rect x="206" y="184" width="68" height="10" rx="4" fill="url(#gold)"/>`,
      };
    }
    case 'whale': return {
      top: 36, bottom: 168, left: 30, right: 420,
      svg: `<path d="M418 104 C418 60 360 36 270 36 C170 36 110 64 70 96 C56 84 36 60 26 58 C34 80 40 96 36 112 C30 128 30 140 24 152 C42 146 58 126 72 118 C120 152 190 168 270 168 C360 168 418 148 418 104Z" fill="url(#m)"/>
        <path d="M120 132 C170 160 300 168 380 148 C400 140 412 128 416 116 C380 136 300 146 220 140 C180 138 150 134 120 132Z" fill="url(#a)"/>
        <path d="M250 150 q-20 34 -54 40 q14 -24 18 -42z" fill="url(#a)" stroke="url(#gold)" stroke-width="2.5"/>
        <circle cx="372" cy="96" r="7" fill="#1b1a22"/><circle cx="374" cy="94" r="2.5" fill="#fff"/>
        <path d="M300 64 q40 -4 76 14" stroke="#fff" stroke-width="5" fill="none" opacity=".35" stroke-linecap="round"/>
        <path d="M418 104 C418 60 360 36 270 36 C170 36 110 64 70 96 C56 84 36 60 26 58 C34 80 40 96 36 112 C30 128 30 140 24 152 C42 146 58 126 72 118 C120 152 190 168 270 168 C360 168 418 148 418 104Z" fill="none" stroke="url(#gold)" stroke-width="4"/>`,
    };
    case 'zeppelin': return {
      top: 40, bottom: 166, left: 40, right: 440,
      svg: `<path d="M68 70 L32 34 L44 102 L32 170 L68 134Z" fill="url(#a)" stroke="url(#gold)" stroke-width="4" stroke-linejoin="round"/>
        <path d="M80 103 C80 62 150 40 250 40 L360 42 C410 46 440 80 440 103 C440 126 410 160 360 164 L250 166 C150 166 80 144 80 103Z" fill="url(#m)"/>
        <path d="M380 44 C418 54 440 80 440 103 C440 126 418 152 380 162 C394 140 398 66 380 44Z" fill="url(#a)"/>
        ${[130, 175, 220, 265, 310, 350].map(x => `<path d="M${x} ${x < 200 ? 50 : 42} Q${x + 10} 103 ${x} ${x < 200 ? 156 : 164}" stroke="${'#000'}" stroke-opacity=".18" stroke-width="3" fill="none"/>`).join('')}
        <path d="M84 96 L436 96" stroke="#fff" stroke-opacity=".25" stroke-width="3"/>
        <ellipse cx="220" cy="64" rx="90" ry="12" fill="#fff" opacity=".25"/>
        <path d="M80 103 C80 62 150 40 250 40 L360 42 C410 46 440 80 440 103 C440 126 410 160 360 164 L250 166 C150 166 80 144 80 103Z" fill="none" stroke="url(#gold)" stroke-width="4"/>`,
    };
    case 'moon': return {
      top: 22, bottom: 172, left: 70, right: 410,
      svg: `<path d="M70 50 C90 170 330 200 410 70 C376 106 300 116 240 110 C160 102 100 84 70 50Z" fill="url(#m)" stroke="url(#gold)" stroke-width="4" stroke-linejoin="round"/>
        <path d="M92 86 C140 150 300 172 384 104" stroke="url(#a)" stroke-width="10" fill="none" stroke-linecap="round"/>
        ${[[150, 52], [240, 44], [330, 56]].map(([x, y]) => `<path d="M${x} ${y} L${x} ${y + 64}" stroke="url(#gold)" stroke-width="2"/><path d="M${x} ${y - 14} l5 10 11 1 -8 7 3 11 -11 -6 -11 6 3 -11 -8 -7 11 -1z" fill="url(#a)" stroke="url(#gold)" stroke-width="2"/>`).join('')}
        <path d="M100 104 C140 140 190 158 250 164" stroke="#fff" stroke-width="5" fill="none" opacity=".35" stroke-linecap="round"/>`,
    };
    case 'crystal': return {
      top: 10, bottom: 176, left: 120, right: 360,
      svg: `<ellipse cx="240" cy="96" rx="140" ry="90" fill="url(#glow)"/>
        <path d="M240 10 L300 86 L240 176 L180 86Z" fill="url(#m)" stroke="url(#gold)" stroke-width="4" stroke-linejoin="round"/>
        <path d="M240 10 L262 86 L240 176 L218 86Z" fill="url(#a)" opacity=".75"/>
        <path d="M168 60 L196 100 L168 150 L140 100Z" fill="url(#m)" stroke="url(#gold)" stroke-width="3" stroke-linejoin="round"/>
        <path d="M312 60 L340 100 L312 150 L284 100Z" fill="url(#m)" stroke="url(#gold)" stroke-width="3" stroke-linejoin="round"/>
        <path d="M168 60 L176 100 L168 150 L160 100Z M312 60 L320 100 L312 150 L304 100Z" fill="url(#a)" opacity=".6"/>
        <path d="M232 30 L214 84" stroke="#fff" stroke-width="5" opacity=".55" stroke-linecap="round"/>`,
    };
    case 'flower': {
      const petals = [-120, -80, -40, 0, 40, 80, 120].map((dx, i) => `<ellipse cx="${CX + dx}" cy="${118 - Math.cos(dx / 80) * 30}" rx="46" ry="34" fill="url(#${i % 2 ? 'a' : 'm'})" stroke="url(#gold)" stroke-width="3"/>`).join('');
      return {
        top: 26, bottom: 156, left: 74, right: 406,
        svg: `<path d="M90 130 C90 50 170 26 240 26 C310 26 390 50 390 130Z" fill="url(#m)" stroke="url(#gold)" stroke-width="4"/>
          <path d="M140 110 C150 64 190 44 240 44 C290 44 330 64 340 110" stroke="url(#a)" stroke-width="8" fill="none"/>
          ${petals}<circle cx="240" cy="30" r="12" fill="url(#gold)"/><ellipse cx="200" cy="60" rx="40" ry="10" fill="#fff" opacity=".3"/>`,
      };
    }
    default: return { // cigar
      top: 24, bottom: 172, left: 30, right: 430,
      svg: `<path d="M86 76 L44 42 L56 100 L44 158 L86 124Z" fill="url(#a)" stroke="url(#gold)" stroke-width="4" stroke-linejoin="round"/>
        <defs><clipPath id="cig"><ellipse cx="250" cy="98" rx="176" ry="74"/></clipPath></defs>
        <ellipse cx="250" cy="98" rx="176" ry="74" fill="url(#m)"/>
        <g clip-path="url(#cig)"><path d="M60 40 Q250 8 440 40 L440 56 Q250 26 60 56Z" fill="url(#a)"/><path d="M60 92 Q250 70 440 92 L440 110 Q250 88 60 110Z" fill="url(#a)"/>
          <path d="M60 148 Q250 128 440 148 L440 166 Q250 146 60 166Z" fill="url(#a)"/><ellipse cx="200" cy="56" rx="80" ry="18" fill="#fff" opacity=".28"/></g>
        <ellipse cx="250" cy="98" rx="176" ry="74" fill="none" stroke="url(#gold)" stroke-width="5"/>
        <path d="M424 98 q16 -6 24 0 q-8 6 -24 0z" fill="url(#gold)"/>`,
    };
  }
}

// ------------------------------------------------------------------ hulls
function hull(id: string): Hull {
  switch (id) {
    case 'basket': return {
      back: '', deck: 236, left: 176, right: 304, bottom: 300,
      svg: `<path d="M172 236 L308 236 L296 298 Q240 306 184 298Z" fill="url(#h)" stroke="url(#gold)" stroke-width="4" stroke-linejoin="round"/>
        ${[250, 264, 278, 292].map(y => `<path d="M${176 + (y - 236) * 0.18} ${y} L${304 - (y - 236) * 0.18} ${y}" stroke="#000" stroke-opacity=".25" stroke-width="2"/>`).join('')}
        ${[196, 216, 236, 256, 276].map(x => `<path d="M${x} 238 L${x + (x < 240 ? 2 : -2)} 298" stroke="#000" stroke-opacity=".18" stroke-width="2"/>`).join('')}
        <rect x="166" y="230" width="148" height="10" rx="5" fill="url(#gold)"/>`,
    };
    case 'sleek': return {
      back: '', deck: 228, left: 110, right: 410, bottom: 276,
      svg: `<path d="M110 232 L360 226 Q404 228 418 250 Q396 272 340 276 L150 276 Q118 268 110 232Z" fill="url(#h)" stroke="url(#gold)" stroke-width="4" stroke-linejoin="round"/>
        <path d="M330 228 Q360 206 392 228Z" fill="#9fdcff" stroke="url(#gold)" stroke-width="3"/>
        <path d="M120 254 L404 252" stroke="url(#a)" stroke-width="7"/>
        ${[150, 190, 230, 270, 310].map(x => `<circle cx="${x}" cy="240" r="2.6" fill="#fff" opacity=".55"/>`).join('')}
        <path d="M110 232 L84 220 L96 246Z" fill="url(#a)" stroke="url(#gold)" stroke-width="3"/>`,
    };
    case 'dragon': return {
      back: `<path d="M118 228 Q90 210 96 182 Q112 204 130 210Z" fill="url(#h)" stroke="url(#gold)" stroke-width="3"/>`,
      deck: 230, left: 110, right: 380, bottom: 290,
      svg: `<path d="M110 228 L372 228 Q366 270 320 288 L170 288 Q122 272 110 228Z" fill="url(#h)" stroke="url(#gold)" stroke-width="4" stroke-linejoin="round"/>
        ${[150, 190, 230, 270, 310].map(x => `<circle cx="${x}" cy="250" r="15" fill="url(#a)" stroke="url(#gold)" stroke-width="3"/><circle cx="${x}" cy="250" r="4" fill="url(#gold)"/>`).join('')}
        <path d="M360 232 Q384 196 380 170 Q396 160 414 168 Q424 178 412 186 Q402 184 398 190 Q402 214 372 240Z" fill="url(#h)" stroke="url(#gold)" stroke-width="3.5" stroke-linejoin="round"/>
        <circle cx="404" cy="174" r="3.5" fill="#ffd34d"/><path d="M394 166 l6 -14 4 13" fill="url(#gold)"/>`,
    };
    case 'junk': return {
      back: '', deck: 232, left: 100, right: 390, bottom: 290,
      svg: `<path d="M100 206 Q124 230 150 232 L330 232 Q362 230 390 200 Q380 262 330 288 L160 288 Q112 262 100 206Z" fill="url(#h)" stroke="url(#gold)" stroke-width="4" stroke-linejoin="round"/>
        <path d="M118 244 Q240 256 372 240" stroke="url(#a)" stroke-width="8" fill="none"/>
        <circle cx="360" cy="236" r="9" fill="#fff" stroke="url(#gold)" stroke-width="3"/><circle cx="362" cy="236" r="3.5" fill="#1b1a22"/>
        ${[170, 210, 250, 290].map(x => `<path d="M${x} 262 L${x} 282" stroke="#000" stroke-opacity=".22" stroke-width="3"/>`).join('')}`,
    };
    case 'royal': return {
      back: '', deck: 228, left: 120, right: 362, bottom: 296,
      svg: `<path d="M120 228 L362 228 Q370 268 330 290 Q240 304 150 290 Q112 268 120 228Z" fill="url(#h)" stroke="url(#gold)" stroke-width="5" stroke-linejoin="round"/>
        <path d="M128 238 Q240 250 356 238" stroke="url(#gold)" stroke-width="4" fill="none"/>
        ${[170, 220, 270, 320].map(x => `<circle cx="${x}" cy="262" r="11" fill="#ffe7a8" stroke="url(#gold)" stroke-width="3.5"/>`).join('')}
        <path d="M362 228 Q392 216 396 196 Q400 216 386 236Z M120 228 Q92 214 86 196 Q84 218 100 236Z" fill="url(#gold)"/>
        <path d="M150 292 Q240 312 330 292" stroke="url(#a)" stroke-width="6" fill="none"/>`,
    };
    case 'catamaran': return {
      back: '', deck: 236, left: 120, right: 370, bottom: 290,
      svg: `<rect x="132" y="230" width="226" height="12" rx="4" fill="url(#h)" stroke="url(#gold)" stroke-width="3"/>
        <path d="M120 248 L360 248 Q374 264 350 272 L134 272 Q114 264 120 248Z" fill="url(#h)" stroke="url(#gold)" stroke-width="3.5"/>
        <path d="M150 264 L376 264 Q388 280 366 290 L164 290 Q142 280 150 264Z" fill="url(#h)" stroke="url(#gold)" stroke-width="3.5"/>
        <path d="M150 256 L350 256" stroke="url(#a)" stroke-width="5"/><path d="M176 278 L362 278" stroke="url(#a)" stroke-width="5"/>
        ${[160, 330].map(x => `<rect x="${x}" y="240" width="8" height="28" fill="url(#gold)"/>`).join('')}`,
    };
    case 'pirate': return {
      back: `<path d="M110 232 L110 188 L170 188 L170 232Z" fill="url(#h)" stroke="url(#gold)" stroke-width="4"/>
        ${[122, 140, 158].map(x => `<rect x="${x - 6}" y="200" width="12" height="14" rx="2" fill="#ffd77a"/>`).join('')}
        <path d="M104 188 L176 188" stroke="url(#a)" stroke-width="6"/>`,
      deck: 232, left: 104, right: 380, bottom: 292,
      svg: `<path d="M104 232 L380 226 Q372 270 326 292 L156 292 Q112 274 104 232Z" fill="url(#h)" stroke="url(#gold)" stroke-width="4" stroke-linejoin="round"/>
        <path d="M110 248 L374 244" stroke="url(#a)" stroke-width="6"/>
        ${[160, 200, 240, 280, 320].map(x => `<rect x="${x - 8}" y="256" width="16" height="12" rx="2" fill="#1b1a22" stroke="url(#gold)" stroke-width="2"/>`).join('')}
        <path d="M378 228 L420 214" stroke="url(#h)" stroke-width="6" stroke-linecap="round"/>`,
    };
    default: return { // galleon
      back: '', deck: 230, left: 120, right: 372, bottom: 290,
      svg: `<path d="M114 230 L372 230 Q366 272 320 288 L164 288 Q118 272 114 230Z" fill="url(#h)" stroke="url(#gold)" stroke-width="4" stroke-linejoin="round"/>
        <path d="M122 246 L364 246" stroke="url(#gold)" stroke-width="3" opacity=".85"/>
        ${[260, 274].map(y => `<path d="M${130 + (y - 246) * 1.2} ${y} L${356 - (y - 246) * 1.2} ${y}" stroke="#000" stroke-opacity=".2" stroke-width="2"/>`).join('')}
        ${[176, 240, 304].map(x => `<circle cx="${x}" cy="262" r="8" fill="#1b1a22" stroke="url(#gold)" stroke-width="3"/>`).join('')}
        <path d="M372 232 L406 222" stroke="url(#h)" stroke-width="6" stroke-linecap="round"/>`,
    };
  }
}

// ------------------------------------------------------------------ wings / sails (back layer, front layer)
function wings(id: string, h: Hull, e: Env): { back: string; front: string } {
  const wx = (h.left + h.right) / 2 - 24, wy = h.deck + 4;
  switch (id) {
    case 'bird': {
      const w = (dx: number, s: number, o: number) => `<g transform="translate(${wx + dx} ${wy}) rotate(22) scale(${s * 1.2})" opacity="${o}">
        <path d="M0 0 C-40 -30 -110 -50 -150 -40 C-130 -30 -126 -24 -140 -16 C-116 -14 -112 -6 -124 2 C-96 2 -90 8 -100 16 C-60 14 -24 12 0 0Z" fill="url(#a)" stroke="url(#gold)" stroke-width="3" stroke-linejoin="round"/>
        <path d="M-20 -6 C-60 -20 -100 -26 -130 -24" stroke="#fff" stroke-opacity=".45" stroke-width="3" fill="none"/></g>`;
      return { back: w(40, 0.85, 0.75), front: w(0, 1, 1) };
    }
    case 'bat': {
      const w = (dx: number, s: number, o: number) => `<g transform="translate(${wx + dx} ${wy}) rotate(22) scale(${s * 1.2})" opacity="${o}">
        <path d="M0 0 L-30 -60 L-150 -50 Q-130 -28 -138 -10 Q-112 -22 -100 -2 Q-82 -18 -66 2 Q-48 -12 -30 8Z" fill="url(#a)" stroke="url(#gold)" stroke-width="3" stroke-linejoin="round"/>
        <path d="M-30 -60 L-100 -2 M-30 -60 L-66 2 M-30 -60 L-138 -10" stroke="#000" stroke-opacity=".25" stroke-width="2.5"/></g>`;
      return { back: w(40, 0.85, 0.7), front: w(0, 1, 1) };
    }
    case 'fan': {
      const sail = (x: number, top: number) => `<path d="M${x} ${h.deck} L${x} ${top}" stroke="#5a3a1c" stroke-width="5"/>
        <path d="M${x} ${top + 4} C${x + 56} ${top} ${x + 80} ${top + 40} ${x + 70} ${h.deck - 8} L${x} ${h.deck - 8}Z" fill="url(#a)" stroke="url(#gold)" stroke-width="3"/>
        ${[1, 2, 3, 4].map(i => `<path d="M${x} ${top + 4 + i * (h.deck - top - 12) / 5} L${x + 72} ${top + 4 + i * (h.deck - top - 12) / 5}" stroke="#000" stroke-opacity=".25" stroke-width="2"/>`).join('')}`;
      return { back: '', front: sail(wx - 20, e.bottom - 40) + sail(wx + 80, e.bottom - 30) };
    }
    case 'props': {
      const prop = (x: number, y: number) => `<path d="M${x} ${y} L${x - 40} ${y}" stroke="#5a3a1c" stroke-width="5"/>
        <ellipse cx="${x - 44}" cy="${y}" rx="16" ry="13" fill="url(#gold)"/>
        <ellipse cx="${x - 58}" cy="${y}" rx="8" ry="44" fill="url(#a)" stroke="url(#gold)" stroke-width="3" opacity=".95"/>
        <ellipse cx="${x - 58}" cy="${y}" rx="44" ry="7" fill="url(#a)" stroke="url(#gold)" stroke-width="3" opacity=".6"/>`;
      return { back: prop(h.left + 20, h.deck - 18), front: prop(h.left + 4, h.deck + 26) };
    }
    case 'butterfly': {
      const w = (dx: number, s: number, o: number) => `<g transform="translate(${wx + dx} ${wy - 4}) rotate(14) scale(${s * 1.25})" opacity="${o}">
        <path d="M0 0 C-20 -70 -110 -90 -120 -40 C-126 -10 -60 0 0 0Z" fill="url(#a)" fill-opacity=".75" stroke="url(#gold)" stroke-width="3"/>
        <path d="M0 0 C-50 10 -96 30 -84 58 C-70 80 -20 40 0 0Z" fill="url(#m)" fill-opacity=".8" stroke="url(#gold)" stroke-width="3"/>
        <circle cx="-74" cy="-40" r="10" fill="#fff" opacity=".55"/><circle cx="-60" cy="38" r="7" fill="#fff" opacity=".5"/></g>`;
      return { back: w(40, 0.85, 0.7), front: w(0, 1, 1) };
    }
    case 'square': {
      const top = e.bottom - 44;
      const x = (h.left + h.right) / 2 + 20;
      // a wider sail on a mast that rises through the rigging
      return {
        back: '',
        front: `<path d="M${x} ${h.deck} L${x} ${top - 6}" stroke="#5a3a1c" stroke-width="6"/><path d="M${x - 60} ${top + 10} Q${x} ${top + 4} ${x + 60} ${top + 10} Q${x + 70} ${(top + h.deck) / 2} ${x + 60} ${h.deck - 10} Q${x} ${h.deck - 2} ${x - 60} ${h.deck - 10} Q${x - 50} ${(top + h.deck) / 2} ${x - 60} ${top + 10}Z" fill="url(#a)" stroke="url(#gold)" stroke-width="3"/>
          <path d="M${x - 66} ${top + 10} L${x + 66} ${top + 10} M${x - 66} ${h.deck - 10} L${x + 66} ${h.deck - 10}" stroke="#5a3a1c" stroke-width="4"/>
          <circle cx="${x}" cy="${(top + h.deck) / 2}" r="9" fill="url(#gold)"/>`,
      };
    }
    case 'gear': {
      const w = (dx: number, s: number, o: number) => `<g transform="translate(${wx + dx} ${wy}) rotate(22) scale(${s * 1.2})" opacity="${o}">
        <path d="M0 0 L-140 -46 L-146 -30 L-10 10Z" fill="url(#h)" stroke="url(#gold)" stroke-width="3"/>
        <path d="M-40 -12 L-120 -70 L-126 -56 L-50 0Z" fill="url(#a)" stroke="url(#gold)" stroke-width="3"/>
        <circle cx="-14" cy="0" r="16" fill="url(#gold)"/><circle cx="-14" cy="0" r="7" fill="${'#3a2a18'}"/>
        ${[0, 45, 90, 135, 180, 225, 270, 315].map(a => `<rect x="-17" y="-22" width="6" height="8" fill="url(#gold)" transform="rotate(${a} -14 0)"/>`).join('')}</g>`;
      return { back: w(40, 0.85, 0.75), front: w(0, 1, 1) };
    }
    default: return { back: '', front: '' };
  }
}

// ------------------------------------------------------------------ decorations (back layer, front layer)
function deco(id: string, h: Hull, e: Env, cols: { a: string }): { back: string; front: string } {
  switch (id) {
    case 'bunting': {
      const flags = (x1: number, y1: number, x2: number, y2: number, n: number) => {
        let s = `<path d="M${x1} ${y1} Q${(x1 + x2) / 2} ${Math.max(y1, y2) + 18} ${x2} ${y2}" stroke="#5a3a1c" stroke-width="2" fill="none"/>`;
        for (let i = 1; i < n; i++) {
          const t = i / n, x = x1 + (x2 - x1) * t, y = y1 + (y2 - y1) * t + Math.sin(Math.PI * t) * 14;
          s += `<path d="M${x - 10} ${y} L${x + 10} ${y} L${x} ${y + 22}Z" fill="url(#${i % 2 ? 'a' : 'gold'})" stroke="#5a3a1c" stroke-width="1.2"/>`;
        }
        return s;
      };
      return { back: flags(h.left + 6, h.deck - 4, (h.left + h.right) / 2, e.bottom + 4, 6) + flags((h.left + h.right) / 2, e.bottom + 4, h.right - 6, h.deck - 4, 6), front: '' };
    }
    case 'lanterns': {
      const lamp = (x: number, y: number) => `<path d="M${x} ${y - 16} L${x} ${y - 6}" stroke="#5a3a1c" stroke-width="2"/><circle cx="${x}" cy="${y + 4}" r="20" fill="url(#lamp)"/>
        <rect x="${x - 7}" y="${y - 7}" width="14" height="20" rx="5" fill="${cols.a}" stroke="url(#gold)" stroke-width="2"/><rect x="${x - 3}" y="${y - 2}" width="6" height="10" fill="#fff3c4"/>`;
      return { back: '', front: [h.left + 14, (h.left + h.right) / 2, h.right - 14].map(x => lamp(x, h.bottom + 18)).join('') + lamp(h.left - 4, h.deck + 4) + lamp(h.right + 4, h.deck + 4) };
    }
    case 'garland': {
      let s = `<path d="M${h.left + 4} ${h.deck + 2} Q${(h.left + h.right) / 2} ${h.deck + 30} ${h.right - 4} ${h.deck + 2}" stroke="#3f7a3a" stroke-width="5" fill="none"/>`;
      for (let i = 0; i <= 8; i++) {
        const t = i / 8, x = h.left + 4 + (h.right - h.left - 8) * t, y = h.deck + 2 + Math.sin(Math.PI * t) * 14;
        s += `<circle cx="${x}" cy="${y}" r="7" fill="${i % 2 ? cols.a : '#fff6e2'}" stroke="url(#gold)" stroke-width="1.5"/><circle cx="${x}" cy="${y}" r="2.5" fill="#ffd34d"/>`;
      }
      return { back: '', front: s };
    }
    case 'crown': {
      const y = e.top + 4;
      return {
        back: '', front: `<path d="M${CX - 36} ${y} L${CX - 40} ${y - 34} L${CX - 18} ${y - 16} L${CX} ${y - 42} L${CX + 18} ${y - 16} L${CX + 40} ${y - 34} L${CX + 36} ${y}Z" fill="url(#gold)" stroke="#8a5a1a" stroke-width="2.5" stroke-linejoin="round"/>
          <circle cx="${CX}" cy="${y - 12}" r="6" fill="${cols.a}"/><circle cx="${CX - 22}" cy="${y - 8}" r="4" fill="${cols.a}"/><circle cx="${CX + 22}" cy="${y - 8}" r="4" fill="${cols.a}"/>`,
      };
    }
    case 'stars': {
      const star = (x: number, y: number, r: number) => `<path d="M${x} ${y - r} Q${x + r * 0.18} ${y - r * 0.18} ${x + r} ${y} Q${x + r * 0.18} ${y + r * 0.18} ${x} ${y + r} Q${x - r * 0.18} ${y + r * 0.18} ${x - r} ${y} Q${x - r * 0.18} ${y - r * 0.18} ${x} ${y - r}Z" fill="#fff6c8"/>`;
      return { back: `<ellipse cx="${CX}" cy="${(e.top + h.bottom) / 2}" rx="220" ry="150" fill="url(#glow)" opacity=".7"/>`,
        front: [[e.left + 10, e.top + 20, 12], [e.right - 6, e.top + 30, 10], [CX + 30, e.top - 6, 9], [h.left - 16, h.deck + 30, 11], [h.right + 20, h.bottom - 6, 13], [CX - 70, h.bottom + 22, 8]].map(([x, y, r]) => star(x, y, r)).join('') };
    }
    case 'banner': {
      const x = h.left + 22, top = Math.min(e.bottom + 12, h.deck - 70);
      return {
        back: '', front: `<path d="M${x} ${h.deck} L${x} ${top - 40}" stroke="#5a3a1c" stroke-width="4"/><circle cx="${x}" cy="${top - 42}" r="5" fill="url(#gold)"/>
          <path d="M${x} ${top - 36} L${x - 70} ${top - 30} Q${x - 60} ${top - 14} ${x - 72} ${top + 2} L${x} ${top - 4}Z" fill="url(#a)" stroke="url(#gold)" stroke-width="2.5"/>
          <path d="M${x - 30} ${top - 28} l4 8 9 1 -7 6 2 9 -8 -5 -8 5 2 -9 -7 -6 9 -1z" fill="url(#gold)"/>`,
      };
    }
    case 'ribbons': {
      const r = (y: number, c: string) => `<path d="M${e.left + 10} ${y} C${e.left - 20} ${y + 10} ${e.left - 30} ${y - 16} ${e.left - 60} ${y - 4} C${e.left - 80} ${y + 4} ${e.left - 90} ${y + 20} ${e.left - 110} ${y + 12}" stroke="${c}" stroke-width="11" fill="none" stroke-linecap="round"/>`;
      return { back: r((e.top + e.bottom) / 2 - 16, cols.a) + r((e.top + e.bottom) / 2 + 12, '#f6d58e'), front: '' };
    }
    default: return { back: '', front: '' };
  }
}

/** the whole airship as an SVG string */
function airshipDrawing(look: AirshipLook) {
  const l = normalizeAirship(look);
  const color = (key: AirshipColorKey) => (COLOR_BY_ID[l[key]] ?? COLOR_BY_ID[DEFAULT_AIRSHIP[key]]).hex;
  const M = color('main'), A = color('accent'), H = color('hullColor');
  const D = COLOR_BY_ID[l.envelopeDetail]?.hex ?? COLOR_BY_ID[DEFAULT_AIRSHIP.accent].hex;
  const painted: Record<string, typeof FANTASY_SETS[number] | undefined> = Object.fromEntries(AIRSHIP_SLOTS.map(({ id }) =>
    [id, FANTASY_BY_ID.get(l[id])]));
  const e = painted['envelope'] ? { svg: '', top: 24, bottom: 173, left: 75, right: 405 } : envelope(l.envelope);
  const h = painted['hull'] ? { back: '', svg: '', deck: 230, left: 90, right: 390, bottom: 296 } : hull(l.hull);
  const rigY = painted['envelope']?.rigY;
  const gap = AIRSHIP_GAPS.find(option => option.id === l.gap)!;
  const envelopeShift = l.mount === 'flush' ? h.deck - gap.flushGap - (rigY?.[1] ?? e.bottom) : gap.riggedOffset;
  const envelopeSvg = e.svg.replaceAll('url(#a)', 'url(#envelope-detail)').replaceAll('url(#glow)', 'url(#envelope-glow)');
  const lift = {
    ...e,
    svg: envelopeShift && envelopeSvg ? `<g transform="translate(0 ${envelopeShift})">${envelopeSvg}</g>` : envelopeSvg,
    top: e.top + envelopeShift,
    bottom: e.bottom + envelopeShift,
  };
  const w = painted['wings'] ? { back: '', front: '' } : wings(l.wings, h, e);
  const d = painted['deco'] ? { back: '', front: '' } : deco(l.deco, h, lift, { a: A });
  // Rigging starts at each painted sail's attachment points or the vector envelope base.
  const span = Math.min(h.right - h.left, e.right - e.left) - 60;
  const paintedRig = rigY || painted['hull'];
  const rig = l.mount === 'flush' ? '' : (rigY ? [-0.34, 0, 0.34] : [-0.5, -0.17, 0.17, 0.5]).map((t, i) => {
    const xb = CX + t * span;
    const xt = rigY ? 168 + 72 * i : CX + t * span * 0.8;
    const yt = (rigY?.[i] ?? e.bottom - 6) + envelopeShift;
    return `<path d="M${xt} ${yt} L${xb} ${h.deck + 17}" stroke="${paintedRig ? '#b9a184' : '#5a3a1c'}" stroke-width="${paintedRig ? 1.35 : 3}"/>`;
  }).join('');
  const defs = `<defs>
<linearGradient id="m" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${light(M, 0.4)}"/><stop offset=".5" stop-color="${M}"/><stop offset="1" stop-color="${dark(M, 0.35)}"/></linearGradient>
<linearGradient id="envelope-detail" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${light(D, 0.25)}"/><stop offset=".55" stop-color="${D}"/><stop offset="1" stop-color="${dark(D, 0.4)}"/></linearGradient>
<radialGradient id="envelope-glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="${light(D, 0.5)}" stop-opacity=".55"/><stop offset="1" stop-color="${D}" stop-opacity="0"/></radialGradient>
<linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${light(A, 0.25)}"/><stop offset=".55" stop-color="${A}"/><stop offset="1" stop-color="${dark(A, 0.4)}"/></linearGradient>
<linearGradient id="h" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${light(H, 0.2)}"/><stop offset=".55" stop-color="${H}"/><stop offset="1" stop-color="${dark(H, 0.45)}"/></linearGradient>
<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff0c0"/><stop offset=".4" stop-color="#e2b25e"/><stop offset=".7" stop-color="#b8812f"/><stop offset="1" stop-color="#f6d58e"/></linearGradient>
<radialGradient id="lamp" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff6c8"/><stop offset=".45" stop-color="#ffc24d" stop-opacity=".9"/><stop offset="1" stop-color="#ffc24d" stop-opacity="0"/></radialGradient>
<radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="${light(A, 0.5)}" stop-opacity=".55"/><stop offset="1" stop-color="${A}" stop-opacity="0"/></radialGradient>
</defs>`;
  return { l, painted, defs, e: lift, h, w, d, rig, envelopeShift };
}

const shipSvg = (defs: string, body: string) =>
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -30 480 370">${defs}${body}</svg>`;

/** Standalone drawing for the original vector parts. */
export function airshipSvg(look: AirshipLook): string {
  const { defs, e, h, w, d, rig } = airshipDrawing(look);
  return shipSvg(defs, d.back + w.back + rig + e.svg + h.back + h.svg + w.front + d.front);
}

export interface AirshipLayer {
  src: string;
  tint?: string;
  shiftY?: number;
  detail?: { mask: string; tint?: string };
}

/** Paint and vector layers share a frame, so players can combine pieces from any set. */
export function airshipLayers(look: AirshipLook): AirshipLayer[] {
  const { l, painted, defs, e, h, w, d, rig, envelopeShift } = airshipDrawing(look);
  const vector = (body: string): AirshipLayer =>
    ({ src: 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(shipSvg(defs, body)) });
  if (!Object.values(painted).some(Boolean)) {
    return [vector(d.back + w.back + rig + e.svg + h.back + h.svg + w.front + d.front)];
  }

  const layers: AirshipLayer[] = [];
  let body = '';
  const flush = () => {
    if (body) layers.push(vector(body));
    body = '';
  };
  const paint = (slot: AirshipSlot, color: AirshipColorKey, shiftY?: number) => {
    const set = painted[slot];
    if (!set) return;
    flush();
    const tint = COLOR_BY_ID[l[color]]?.hex;
    const detailTint = COLOR_BY_ID[l.envelopeDetail]?.hex;
    layers.push({
      src: `island/airships/${set.id}-${slot}.webp`,
      tint,
      shiftY,
      ...(slot === 'envelope' && detailTint !== tint ? {
        detail: { mask: `island/airships/${set.id}-envelope-detail.webp`, tint: detailTint },
      } : {}),
    });
  };
  body += d.back + w.back;
  paint('wings', 'accent');
  body += rig + e.svg;
  paint('envelope', 'main', envelopeShift || undefined);
  body += h.back + h.svg;
  paint('hull', 'hullColor');
  body += w.front + d.front;
  paint('deco', 'accent');
  flush();
  return layers;
}
