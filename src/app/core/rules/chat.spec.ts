import { CHAT_MAX } from '../data/chat';
import { chatText } from './chat';

describe('chatText', () => {
  it('keeps what people write', () => {
    for (const t of ['สวัสดีครับ', 'ผู้เฝ้าประตู ชั้น 13 ยากมาก!', 'gg wp :)', '😅 <b>ไม่ใช่โค้ด</b>', 'น้ำ ปู่ ที่ ซึ่ง']) expect(chatText(t)).toBe(t);
  });
  it('is one line without what nobody can see', () => {
    expect(chatText('  หนึ่ง\n\nสอง\tสาม   สี่  ')).toBe('หนึ่ง สอง สาม สี่');
    expect(chatText('ก\u200b\u202eข\u0000')).toBe('กข');
    expect(chatText(' \n\u200b ')).toBe('');
  });
  it('does not grow over the lines above it, and ends where it has to', () => {
    expect([...chatText('ก' + '\u0e49'.repeat(40))].length).toBe(4);
    expect([...chatText('อ'.repeat(500))].length).toBe(CHAT_MAX);
    expect([...chatText('😅'.repeat(500))].length).withContext('a sign of two halves is never cut').toBe(CHAT_MAX);
  });
});
