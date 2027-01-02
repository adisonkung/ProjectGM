const two = (n: number): string => String(n).padStart(2, '0');
/** "14:32" for today, "2/1 14:32" for another day (not Angular's DatePipe: that alone is 15 kB in the first download) */
export function when(at: number, now = Date.now()): string {
  const d = new Date(at), time = `${two(d.getHours())}:${two(d.getMinutes())}`;
  return d.toDateString() === new Date(now).toDateString() ? time : `${d.getDate()}/${d.getMonth() + 1} ${time}`;
}
