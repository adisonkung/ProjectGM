import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import type { Chat, ChatCard, ChatLine, ChatMarks, ChatPeople } from '../../../../server/src/wire';
import { CHAT_MAX } from '../../core/data/chat';
import { ChatService } from '../../core/services/chat.service';
import { CloudService } from '../../core/services/cloud.service';
import { GuildService } from '../../core/services/guild.service';
import { SaveService } from '../../core/services/save.service';
import { ChatStripComponent } from './chat-strip.component';
import { ChatWindowComponent } from './chat-window.component';

const AT = new Date(2027, 0, 2, 14, 0).getTime();
const line = (id: number, who: string, text: string, more: Partial<ChatLine> = {}): ChatLine => ({ id, who, me: who === 'me', name: 'เกาะ' + who, look: 'kael/dark', guild: '', role: null, text, at: AT + id * 1000, ...more });
const person = (who: string, guild = '') => ({ who, name: 'เกาะ' + who, look: 'kael/dark', guild });
const SILENT: ChatMarks = { world: 0, guild: 0, recruit: 0, people: 0, waiting: 0 };

describe('the chat', () => {
  let f: ComponentFixture<unknown>, el: HTMLElement, rooms: Record<string, ChatLine[]>, gone: number[], muted: number | null, refuse: { status: number; error: string } | null, asked: string[], marks: ChatMarks, people: ChatPeople, player: ReturnType<typeof signal<{ id: string; name: string } | null>>;
  const settle = async (): Promise<void> => { await new Promise(done => setTimeout(done, 5)); f.detectChanges(); };
  const open = async (what: typeof ChatWindowComponent | typeof ChatStripComponent = ChatWindowComponent): Promise<void> => { f = TestBed.createComponent<unknown>(what); el = f.nativeElement; document.body.append(el); f.detectChanges(); await settle(); await settle(); };
  const say = async (text: string): Promise<void> => { const i = el.querySelector('form input') as HTMLInputElement; i.value = text; i.dispatchEvent(new Event('input')); f.detectChanges(); el.querySelector('form')!.dispatchEvent(new Event('submit')); await settle(); };
  const tap = async (name: string): Promise<void> => { [...el.querySelectorAll('button')].find(b => b.textContent!.trim().startsWith(name))!.click(); await settle(); await settle(); };
  const shown = () => [...el.querySelectorAll('.line')].map(l => l.textContent);
  const join = (id = 'g1'): void => { TestBed.inject(SaveService).update(s => ({ ...s, guild: { id, name: 'กิลด์เอ', crest: 0, role: 'MEMBER', joinedAt: 1, coins: 0 } })); };
  beforeEach(() => {
    localStorage.clear();
    rooms = { world: [line(1, 'a', 'หนึ่ง'), line(2, 'a', 'สอง'), line(3, 'me', 'สาม'), line(4, 'b', 'สี่', { guild: 'กิลด์เอ' })], guild: [line(5, 'b', 'ในกิลด์', { role: 'LEADER' })], recruit: [], '@a': [] };
    gone = []; muted = null; refuse = null; asked = []; marks = SILENT; people = { people: [], blocked: [] }; player = signal<{ id: string; name: string } | null>({ id: 'me', name: 'x' });
    TestBed.configureTestingModule({ providers: [provideRouter([])] });
    const cloud = TestBed.inject(CloudService), save = TestBed.inject(SaveService);
    save.clock = () => AT + 60_000;
    Object.defineProperty(cloud, 'player', { value: player });
    spyOn(cloud, 'talk').and.callFake(((method: string, path: string, body?: { do: string; room: string; who: string; text?: string; after: number }, apart?: boolean) => {
      asked.push(method + ' ' + (body ? body.do : decodeURIComponent(path))); expect(apart).withContext('the save has no part in it').toBeTrue();
      if (body && refuse) return Promise.resolve({ status: refuse.status, body: { error: refuse.error } });
      if (body?.do === 'block') people = { people: people.people.filter(p => p.who !== body.who), blocked: [person(body.who)] };
      if (body?.do === 'unblock') people = { ...people, blocked: [] };
      if (path === 'chat/people' || body?.do.endsWith('block')) return Promise.resolve({ status: 200, body: people });
      if (path.startsWith('chat/find')) return Promise.resolve({ status: 200, body: { found: [person('a'), person('c', 'กิลด์ซี')].filter(p => p.name.includes(decodeURIComponent(path.split('=')[1]))) } });
      const q = new URLSearchParams(path.split('?')[1]), room = body?.room ?? q.get('room')!, after = body?.after ?? +q.get('after')!;
      if (body?.do === 'say') rooms[room].push(line(Math.max(...Object.values(rooms).flat().map(l => l.id)) + 1, 'me', body.text!));
      return Promise.resolve({ status: 200, body: { lines: rooms[room].filter(l => l.id > after), gone, mutedUntil: muted, marks } satisfies Chat });
    }) as never);
  });
  afterEach(() => { f?.destroy(); el?.remove(); localStorage.clear(); });

  it('shows who said what, one head for lines that follow each other', async () => {
    await open();
    expect(shown()).toEqual(['หนึ่ง', 'สอง', 'สาม', 'สี่']);
    expect([...el.querySelectorAll('.head b')].map(b => b.textContent)).toEqual(['เกาะa', 'เกาะb']);
    expect(el.querySelectorAll('li.me').length).toBe(1);
    expect(el.querySelector('li:last-child .head')!.textContent).toContain('กิลด์เอ');
  });

  it('says something, and keeps the words when it did not work', async () => {
    await open();
    await say('  สวัสดี   ทุกคน ');
    expect(shown().at(-1)).toBe('สวัสดี ทุกคน'); expect((el.querySelector('form input') as HTMLInputElement).value).toBe('');
    refuse = { status: 429, error: 'too-many' };
    await say('อีกที');
    expect(el.querySelector('.said')!.textContent).toContain('ถี่ไป'); expect((el.querySelector('form input') as HTMLInputElement).value).toBe('อีกที'); expect(shown()).not.toContain('อีกที');
  });

  it('counts down before a line is too long, and does not send it', async () => {
    await open();
    const n = asked.length;
    await say('ก'.repeat(CHAT_MAX + 3));
    expect(el.querySelector('.count')!.textContent).toBe('-3'); expect(asked.length).toBe(n);
    expect(el.querySelector<HTMLButtonElement>('form .go')!.disabled).toBeTrue();
  });

  it('an open chat asks again, adds what is new and takes away what the admin deleted', async () => {
    jasmine.clock().install();
    try {
      const chat = TestBed.inject(ChatService), tick = async (ms: number): Promise<void> => { jasmine.clock().tick(ms); for (let i = 0; i < 12; i++) await Promise.resolve(); };
      chat.open(); TestBed.flushEffects(); await tick(0);
      expect(chat.lines().length).toBe(4);
      rooms['world'].push(line(9, 'b', 'ใหม่')); gone = [2];
      await tick(2600);
      expect(chat.lines().map(l => l.id)).toEqual([1, 3, 4, 9]); expect(asked.at(-1)).toContain('after=4');
      chat.close(); const n = asked.length;
      await tick(60_000);
      expect(asked.length).withContext('a closed one is quiet').toBe(n);
    } finally { jasmine.clock().uninstall(); }
  });

  it('the guild has a room of its own, and who has none is shown the way', async () => {
    await open();
    await tap('กิลด์');
    expect(el.querySelector('.none a')!.getAttribute('href')).toBe('/guild'); expect(el.querySelector('form')).toBeNull();
    join(); f.detectChanges(); await settle(); await settle();
    expect(shown()).toEqual(['ในกิลด์']); expect(el.querySelector('h2')!.textContent).toBe('กิลด์เอ'); expect(el.querySelector('.head')!.textContent).toContain('หัวกิลด์');
    await tap('ทุกคน');
    expect(shown().length).toBe(4);
  });

  it('a line can be reported, and its player blocked and heard again', async () => {
    await open();
    expect(el.querySelectorAll('li.me button').length).withContext('not for own lines').toBe(0);
    await tap('หนึ่ง'); await tap('แจ้งแอดมิน');
    expect(asked.at(-1)).toBe('POST flag'); expect(el.querySelector('.said')!.textContent).toContain('แจ้งแอดมินแล้ว');
    await tap('หนึ่ง'); await tap('บล็อก');
    expect(asked.at(-1)).toBe('POST block'); expect(shown()).toEqual(['สาม', 'สี่']);
    await tap('ส่วนตัว');
    expect([...el.querySelectorAll('li .who b')].map(b => b.textContent)).withContext('not among those one could write to').toEqual(['เกาะc', 'เกาะa']);
    await tap('เลิกบล็อก'); await tap('ทุกคน');
    expect(shown().length).toBe(4);
  });

  it('two talk alone: from a line in a room, with the way back to the list', async () => {
    rooms['@a'] = [line(6, 'a', 'มีอะไรไหม')];
    await open();
    await tap('หนึ่ง'); await tap('คุยส่วนตัว');
    expect(el.querySelector('h2')!.textContent).toBe('เกาะa'); expect(shown()).toEqual(['มีอะไรไหม']); expect(el.querySelector('[role=tab][aria-selected=true]')!.textContent).toContain('ส่วนตัว');
    await say('ไม่มี แค่ทักทาย');
    expect(rooms['@a'].at(-1)!.text).toBe('ไม่มี แค่ทักทาย');
    refuse = { status: 403, error: 'refused' }; await say('อีกที');
    expect(el.querySelector('.said')!.textContent).toContain('ส่งถึงผู้เล่นคนนี้ไม่ได้'); refuse = null;
    people = { people: [{ ...person('a'), text: 'ไม่มี แค่ทักทาย', me: true, at: AT, fresh: false }, { ...person('b', 'กิลด์เอ'), text: 'อยู่ไหม', me: false, at: AT, fresh: true }], blocked: [] };
    el.querySelector<HTMLButtonElement>('[aria-label=กลับไปรายชื่อ]')!.click(); await settle(); await settle();
    expect([...el.querySelectorAll('.one')].map(o => o.querySelector('small')!.textContent)).toEqual(['คุณ: ไม่มี แค่ทักทาย', 'อยู่ไหม', 'กิลด์ กิลด์ซี']);
    expect(el.querySelectorAll('.one.fresh').length).toBe(1);
  });

  it('a player is found by a part of the name', async () => {
    await open(); await tap('ส่วนตัว');
    const i = el.querySelector<HTMLInputElement>('input[type=search]')!; i.value = 'ะc'; i.dispatchEvent(new Event('input')); f.detectChanges();
    await new Promise(done => setTimeout(done, 380)); await settle();
    expect(asked.at(-1)).toBe('GET chat/find?name=ะc'); expect([...el.querySelectorAll('.one b')].map(b => b.textContent)).toEqual(['เกาะc']);
    rooms['@c'] = []; await tap('เกาะc');
    expect(TestBed.inject(ChatService).room()).toBe('@c'); expect(el.querySelector('.none')!.textContent).toContain('ยังไม่เคยคุยกัน');
  });

  it('where guilds look for players their card stands below the line, with the button to join', async () => {
    const card: ChatCard = { id: '11111', name: 'กิลด์รับคน', crest: 1, exp: 0, members: 3, rule: 'APPROVAL', minFloor: 0 };
    rooms['recruit'] = [line(7, 'a', 'รับคน', { guild: 'กิลด์รับคน', card }), line(8, 'b', 'ปิดแล้ว', { guild: 'อีกกิลด์', card: { ...card, id: '2', rule: 'CLOSED' } }), line(9, 'c', 'หากิลด์')];
    const gs = TestBed.inject(GuildService), tell = spyOn(gs, 'tell').and.resolveTo(null);
    await open(); await tap('หากิลด์');
    const cards = [...el.querySelectorAll('app-chat-guild')];
    expect(cards.length).toBe(2); expect(cards[0].textContent).toContain('สมาชิก 3/20'); expect(cards[1].querySelector('button')).toBeNull(); expect(cards[1].textContent).toContain('ปิดรับสมาชิก');
    await tap('ขอเข้า');
    expect(tell).toHaveBeenCalledWith({ do: 'join', id: '11111' }); expect(el.querySelector('.said')!.textContent).toContain('ส่งคำขอถึงกิลด์');
    join(); f.detectChanges();
    expect(el.querySelector('app-chat-guild button')).withContext('who has a guild does not need one').toBeNull();
  });

  it('who was told to be quiet sees until when, and can still read', async () => {
    muted = AT + 3_600_000;
    await open();
    expect(el.querySelector('.muted')!.textContent).toContain('15:00'); expect(el.querySelector('form')).toBeNull(); expect(shown().length).toBe(4);
  });

  it('knows which rooms have something new, also after a reload, and past what this player does not get to see', async () => {
    const cloud = TestBed.inject(CloudService), chat = TestBed.inject(ChatService);
    cloud.chat.set(marks = { world: 6, guild: 5, recruit: 9, people: 0, waiting: 0 });
    expect(chat.unread()).toEqual({ world: true, guild: false, recruit: true, people: false });
    await open();
    expect(chat.anyUnread()).withContext('the room for guilds does not light the button').toBeFalse(); expect(el.querySelectorAll('[role=tab] i').length).toBe(1);
    expect(JSON.parse(localStorage.getItem('eldervane-chat-seen')!).world).withContext('line 6 is of somebody blocked').toBe(6);
    cloud.chat.set({ ...marks, world: 7, waiting: 2 }); f.detectChanges();
    expect(chat.anyUnread()).toBeTrue(); expect(el.querySelector('[role=tab] em')!.textContent).toBe('2');
  });

  it('the strip on the home page shows what was said last, and asks only when there is something new', async () => {
    const cloud = TestBed.inject(CloudService), chat = TestBed.inject(ChatService);
    cloud.chat.set(marks = { ...SILENT, world: 4 });
    await open(ChatStripComponent);
    expect(el.textContent).toContain('เกาะb'); expect(el.querySelector('.text')!.textContent).toBe('สี่'); expect(asked).toEqual(['GET chat?room=world&after=0']);
    expect(el.querySelector('i')).not.toBeNull();
    join(); cloud.chat.set(marks = { ...SILENT, world: 4, guild: 5, people: 6, waiting: 1 }); f.detectChanges(); await settle(); await settle();
    expect(el.querySelector('small')!.textContent).toContain('กิลด์ เกาะb'); expect(asked.length).toBe(2); expect(el.querySelector('em')!.textContent).toBe('1');
    el.querySelector('button')!.click();
    expect(chat.room()).withContext('to where the sign points').toBe('people');
    player.set(null); f.detectChanges();
    expect(el.querySelector('button')).toBeNull();
  });
});
