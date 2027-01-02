import { MailDef } from '../models/mail';
import { SUMMON_SEALS } from './summon-seals';

/**
 * The letters every player finds in the mailbox of a new game. All others are written on the admin page and kept by the server
 * (server/src/post.ts). Ids are stable: the save remembers read / claimed / deleted by id, so never reuse one for a new letter.
 */
export const MAILS: MailDef[] = [
  {
    id: 'mail-2027-01-02-pages',
    kind: 'system',
    from: 'ผู้เฝ้าหอตำรา',
    title: 'หน้าตำราชุดแรกของท่าน',
    body: [
      'ตำราแห่งวีรชนเปิดรอผู้นำเกาะคนใหม่อยู่แล้ว แต่ละหน้าเรียกวีรชนได้หนึ่งคน',
      'ข้าแนบหน้าตำราดารามาให้เริ่มต้น หากใช้หมดแล้ว ทำภารกิจเพื่อรับเพิ่ม หรือแลกด้วยเพชรได้ที่หน้าอัญเชิญ',
    ],
    sentAt: '2027-01-02T12:00:00+07:00',
    rewards: [{ id: SUMMON_SEALS.standard.id, count: 20 }],
  },
  {
    id: 'mail-2026-11-27-linxue',
    kind: 'letter',
    from: 'หลินเสวี่ย',
    title: 'จดหมายจากหอยา',
    body: [
      'ท่านเจ้าเกาะ ข้าปลูกสมุนไพรชุดใหม่ไว้หลังหอยาแล้ว ใบของมันส่งกลิ่นหอมแม้ในยามที่ลมบนเกาะแรง',
      'ข้าต้มยาฝึกฝนเพิ่มไว้นิดหน่อย ฝากให้เหล่าศิษย์ใหม่ได้ใช้ อย่าลืมพักผ่อนด้วยล่ะ',
    ],
    sentAt: '2026-11-27T07:30:00+07:00',
    rewards: [{ id: 'exp_potion_s', count: 10 }],
  },
  {
    id: 'mail-2026-11-26-merchant',
    kind: 'system',
    from: 'พ่อค้าเรือเหาะ',
    title: 'เรือสินค้าจะแวะทุก 8 ชั่วโมง',
    body: [
      'สวัสดีเจ้าของเกาะ! เรือของข้าจะลอยมาจอดข้างเกาะทุก 8 ชั่วโมง พร้อมสินค้าชุดใหม่',
      'ทุกรอบจะมีของลดราคา 20% หนึ่งชิ้น และช่องพิเศษที่ใช้เพชรอีกสองช่อง มาเร็วก่อนของหมดนะ',
    ],
    sentAt: '2026-11-26T15:00:00+07:00',
    rewards: [],
  },
  {
    id: 'mail-2026-11-25-welcome',
    kind: 'system',
    from: 'สภาเกาะลอยฟ้า',
    title: 'ยินดีต้อนรับสู่ Eldervane',
    body: [
      'ขอต้อนรับผู้นำคนใหม่แห่งเกาะลอยฟ้า',
      'เริ่มจากอัญเชิญฮีโร่ จัดทีมสามแนว แล้วปีนหอคอยเพื่อปลดล็อกอาคารบนเกาะทีละหลัง ของต้อนรับแนบมาพร้อมจดหมายนี้',
    ],
    sentAt: '2026-11-25T10:00:00+07:00',
    rewards: [{ id: 'gems', count: 300 }, { id: 'gold', count: 8000 }],
  },
];
