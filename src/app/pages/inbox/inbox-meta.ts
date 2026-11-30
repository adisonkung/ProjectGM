import { MailKind, NewsKind } from '../../core/models/mail';
import { itemNameTh } from '../../core/rules/bag';

const MONTHS = ['ม.ค.', 'ก.พ.', 'มี.ค.', 'เม.ย.', 'พ.ค.', 'มิ.ย.', 'ก.ค.', 'ส.ค.', 'ก.ย.', 'ต.ค.', 'พ.ย.', 'ธ.ค.'];
const pad = (n: number) => String(n).padStart(2, '0');

/** "30 พ.ย. 12:30" (local time) */
export function thaiDate(ms: number, time = true): string {
  const d = new Date(ms);
  return `${d.getDate()} ${MONTHS[d.getMonth()]}${time ? ` ${pad(d.getHours())}:${pad(d.getMinutes())}` : ` ${d.getFullYear() + 543}`}`;
}

export const MAIL_KIND: Record<MailKind, { label: string; tone: string }> = {
  system: { label: 'ระบบ', tone: 'steel' },
  event: { label: 'กิจกรรม', tone: 'gold' },
  compensation: { label: 'ชดเชย', tone: 'jade' },
  letter: { label: 'จดหมายส่วนตัว', tone: 'rose' },
};

export const NEWS_KIND: Record<NewsKind, { label: string; en: string }> = {
  patch: { label: 'อัปเดตแพตช์', en: 'PATCH NOTES' },
  fix: { label: 'แก้ไขบั๊ก', en: 'BUG FIX' },
  emergency: { label: 'ประกาศฉุกเฉิน', en: 'EMERGENCY' },
};

/** reward id → icon id for app-dungeon-reward-icon (currencies use the generated coin / gem art) */
export const rewardIcon = (id: string) => (id === 'gems' ? 'gem' : id === 'gold' ? 'coin' : id);
export const rewardName = (id: string) => (id === 'gems' ? 'เพชร' : id === 'gold' ? 'ทอง' : itemNameTh(id));
export const rewardCount = (n: number) => '×' + n.toLocaleString('en-US');

/** fixed scatter for ambient motes (no randomness → stable screenshots / tests) */
export const MOTES = Array.from({ length: 18 }, (_, i) => ({
  x: (i * 37 + 11) % 100,
  delay: -((i * 7) % 13) * 0.9,
  dur: 9 + ((i * 5) % 7),
  size: 2 + (i % 3),
}));
/** sparks of a claim burst: angle (deg) and distance (px) */
export const SPARKS = Array.from({ length: 14 }, (_, i) => ({ a: i * (360 / 14) + (i % 2) * 9, d: 54 + (i % 3) * 16 }));
