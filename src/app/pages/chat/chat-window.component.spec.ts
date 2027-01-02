import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import type { Chat, ChatLine } from '../../../../server/src/wire';
import { CHAT_MAX } from '../../core/data/chat';
import { ChatService } from '../../core/services/chat.service';
import { CloudService } from '../../core/services/cloud.service';
import { SaveService } from '../../core/services/save.service';
import { ChatWindowComponent } from './chat-window.component';

const AT = new Date(2027, 0, 2, 14, 0).getTime();
const line = (id: number, who: string, text: string, more: Partial<ChatLine> = {}): ChatLine => ({ id, who, me: who === 'me', name: 'เกาะ' + who, look: 'kael/dark', guild: '', role: null, text, at: AT + id * 1000, ...more });

describe('the chat', () => {
  let f: ComponentFixture<ChatWindowComponent>, el: HTMLElement, rooms: Record<string, ChatLine[]>, gone: number[], muted: number | null, refuse: { status: number; error: string } | null, asked: string[], player: ReturnType<typeof signal<{ id: string; name: string } | null>>;
  const settle = async (): Promise<void> => { await new Promise(done => setTimeout(done, 5)); f.detectChanges(); };
  const open = async (): Promise<void> => { f = TestBed.createComponent(ChatWindowComponent); el = f.nativeElement; document.body.append(el); f.detectChanges(); await settle(); await settle(); };
  const say = async (text: string): Promise<void> => { const i = el.querySelector('input')!; i.value = text; i.dispatchEvent(new Event('input')); f.detectChanges(); el.querySelector('form')!.dispatchEvent(new Event('submit')); await settle(); };
  const tap = async (name: string): Promise<void> => { [...el.querySelectorAll('button')].find(b => b.textContent!.trim().startsWith(name))!.click(); await settle(); await settle(); };
  const shown = () => [...el.querySelectorAll('.line')].map(l => l.textContent);
  beforeEach(() => {
    localStorage.clear();
    rooms = { world: [line(1, 'a', 'หนึ่ง'), line(2, 'a', 'สอง'), line(3, 'me', 'สาม'), line(4, 'b', 'สี่', { guild: 'กิลด์เอ' })], guild: [line(5, 'b', 'ในกิลด์', { role: 'LEADER' })] };
    gone = []; muted = null; refuse = null; asked = []; player = signal<{ id: string; name: string } | null>({ id: 'me', name: 'x' });
    TestBed.configureTestingModule({ providers: [provideRouter([])] });
    const cloud = TestBed.inject(CloudService), save = TestBed.inject(SaveService);
    save.clock = () => AT + 60_000;
    Object.defineProperty(cloud, 'player', { value: player });
    spyOn(cloud, 'talk').and.callFake(((method: string, path: string, body?: { do: string; room: string; text?: string; after: number }, apart?: boolean) => {
      asked.push(method + ' ' + (body ? body.do : path)); expect(apart).withContext('the save has no part in it').toBeTrue();
      if (body && refuse) return Promise.resolve({ status: refuse.status, body: { error: refuse.error } });
      const q = new URLSearchParams(path.split('?')[1]), room = body?.room ?? q.get('room')!, after = body?.after ?? +q.get('after')!;
      if (body?.do === 'say') rooms[room].push(line(Math.max(...Object.values(rooms).flat().map(l => l.id)) + 1, 'me', body.text!));
      return Promise.resolve({ status: 200, body: { lines: rooms[room].filter(l => l.id > after), gone, mutedUntil: muted } satisfies Chat });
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
    expect(shown().at(-1)).toBe('สวัสดี ทุกคน'); expect(el.querySelector('input')!.value).toBe('');
    refuse = { status: 429, error: 'too-many' };
    await say('อีกที');
    expect(el.querySelector('.said')!.textContent).toContain('ถี่ไป'); expect(el.querySelector('input')!.value).toBe('อีกที'); expect(shown()).not.toContain('อีกที');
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
    TestBed.inject(SaveService).update(s => ({ ...s, guild: { id: 'g1', name: 'กิลด์เอ', crest: 0, role: 'MEMBER', joinedAt: 1, coins: 0 } })); f.detectChanges(); await settle(); await settle();
    expect(shown()).toEqual(['ในกิลด์']); expect(el.querySelector('.head')!.textContent).toContain('หัวกิลด์');
    await tap('ทุกคน');
    expect(shown().length).toBe(4);
  });

  it('a line can be reported, and its player hidden on this device', async () => {
    await open();
    expect(el.querySelectorAll('li.me button').length).withContext('not for own lines').toBe(0);
    await tap('หนึ่ง'); await tap('แจ้งแอดมิน');
    expect(asked.at(-1)).toBe('POST flag'); expect(el.querySelector('.said')!.textContent).toContain('แจ้งแอดมินแล้ว');
    await tap('หนึ่ง'); await tap('ซ่อนคนนี้');
    expect(shown()).toEqual(['สาม', 'สี่']); expect(localStorage.getItem('eldervane-chat-hidden')).toContain('เกาะa');
    await tap('ซ่อนอยู่ 1 คน');
    expect(shown().length).toBe(4);
  });

  it('who was told to be quiet sees until when, and can still read', async () => {
    muted = AT + 3_600_000;
    await open();
    expect(el.querySelector('.muted')!.textContent).toContain('15:00'); expect(el.querySelector('form')).toBeNull(); expect(shown().length).toBe(4);
  });

  it('knows which rooms have something new, also after a reload', async () => {
    const cloud = TestBed.inject(CloudService), chat = TestBed.inject(ChatService);
    cloud.chat.set({ world: 4, guild: 5 });
    expect(chat.unread()).toEqual({ world: true, guild: false });
    await open();
    expect(chat.anyUnread()).toBeFalse();
    expect(JSON.parse(localStorage.getItem('eldervane-chat-seen')!).world).toBe(4);
    cloud.chat.set({ world: 7, guild: 5 });
    expect(chat.anyUnread()).toBeTrue();
  });
});
