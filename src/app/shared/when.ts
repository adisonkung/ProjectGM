const two = (n: number): string => String(n).padStart(2, '0');
/** "14:32" for today, "2/1 14:32" for another day (not Angular's DatePipe: that alone is 15 kB in the first download) */
export function when(at: number, now = Date.now()): string {
  const d = new Date(at), time = `${two(d.getHours())}:${two(d.getMinutes())}`;
  return d.toDateString() === new Date(now).toDateString() ? time : `${d.getDate()}/${d.getMonth() + 1} ${time}`;
}

const MINUTE = 60_000, HOUR = 60 * MINUTE, DAY = 24 * HOUR;
/** "3 ชั่วโมงที่แล้ว" */
export function ago(at: number, now: number): string {
  const ms = Math.max(0, now - at);
  if (ms < MINUTE) return 'เมื่อสักครู่';
  if (ms < HOUR) return `${Math.floor(ms / MINUTE)} นาทีที่แล้ว`;
  if (ms < DAY) return `${Math.floor(ms / HOUR)} ชั่วโมงที่แล้ว`;
  return ms < 2 * DAY ? 'เมื่อวาน' : `${Math.floor(ms / DAY)} วันที่แล้ว`;
}
/** an open page leaves a sign on the server every ten minutes */
export const online = (seen: number, now: number): boolean => now - seen < 12 * MINUTE;
/** "3 วัน 4 ชม.", "5 ชม. 20 นาที": until something begins again */
export function timeLeft(ms: number): string {
  const d = Math.floor(ms / DAY), h = Math.floor(ms % DAY / HOUR), m = Math.max(1, Math.floor(ms % HOUR / MINUTE));
  return d ? `${d} วัน ${h} ชม.` : h ? `${h} ชม. ${m} นาที` : `${m} นาที`;
}
