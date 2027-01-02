import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import type { GuildOrder, GuildSeen } from '../../../../server/src/wire';
import { ACTIONS } from '../../core/actions/all';
import { perform } from '../../core/actions/perform';
import { GUILD_CHECKIN_COINS, GUILD_SEATS } from '../../core/data/guild';
import { newGameState } from '../../core/data/starter';
import type { GameState } from '../../core/models/game-state';
import { GuildListing, GuildMember, GuildRole, GuildView } from '../../core/models/guild';
import { CLOUD_FETCH, CloudService } from '../../core/services/cloud.service';
import { SaveService } from '../../core/services/save.service';
import { GuildComponent } from './guild.component';

const member = (id: string, name: string, role: GuildRole, more: Partial<GuildMember> = {}): GuildMember => ({ id, name, look: 'aren/default', role, power: 1000, cleared: 4, points: 100, today: false, seen: Date.now() - 3 * 3_600_000, ...more });

describe('GuildComponent', () => {
  let f: ComponentFixture<GuildComponent>, el: HTMLElement, state: GameState, rev: number, seen: GuildSeen, orders: GuildOrder[], asked: string[], refuse: string | null, down: boolean, accounts: boolean;
  const LIST: GuildListing[] = [
    { id: '11111', name: 'สวนมรกต', crest: 3, rule: 'OPEN', minFloor: 0, exp: 2500, members: 9, leader: 'เกาะหยก' },
    { id: '22222', name: 'หอเงาจันทร์', crest: 2, rule: 'APPROVAL', minFloor: 5, exp: 0, members: 3, leader: 'เกาะเงา' },
    { id: '33333', name: 'บ้านเต็ม', crest: 0, rule: 'OPEN', minFloor: 0, exp: 0, members: GUILD_SEATS.first, leader: 'เกาะแน่น' },
  ];
  const view = (role: GuildRole, more: Partial<GuildView> = {}): GuildView => ({ id: '11111', name: 'สวนมรกต', crest: 3, rule: 'APPROVAL', minFloor: 0, exp: 2500, members: 3, leader: 'เกาะหยก', notice: 'มาเช็กอินกัน', me: 'me',
    people: [member('lead', 'เกาะหยก', role === 'LEADER' ? 'OFFICER' : 'LEADER', { today: true, seen: Date.now() }), member('me', 'เกาะฉัน', role), member('new', 'เกาะใหม่', 'MEMBER')], asks: role === 'MEMBER' ? [] : [{ id: 'ask', name: 'เกาะรอ', look: '/', power: 5, cleared: 2, at: Date.now() - 60_000 }], feed: [{ kind: 'join', text: 'เกาะใหม่ เข้าร่วมกิลด์', at: Date.now() - 86_400_000 }], ...more });
  /** the server now has this player in the guild, as `role`. null = in none */
  const place = (role: GuildRole | null, more?: Partial<GuildView>): void => {
    rev++;
    const { guild: _, ...rest } = state;
    state = role ? { ...rest, guild: { id: '11111', name: 'สวนมรกต', crest: 3, role, joinedAt: 1, coins: 0 } } : rest;
    seen = role ? { guild: view(role, more), list: [], asked: [] } : { guild: null, list: LIST, asked: [] };
  };
  const fetch = async (path: string, init: RequestInit): Promise<Response> => {
    const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } });
    const save = () => ({ rev, tag: 't', at: 1, device: '', island: '', cleared: 0, heroes: 1, gems: 1, bytes: 1 }), body = init.body ? JSON.parse(init.body as string) : null;
    asked.push(init.method + ' ' + path);
    if (path === 'me') return json({ online: accounts, player: accounts ? { id: 'me', name: 'x' } : null, save: save() });
    if (path === 'save') return json({ save: save(), now: Date.now(), state });
    if (path === 'act') { const r = perform(state, body.list, n => ACTIONS.get(n), { now: Date.now(), luck: () => .5 }); state = r.state; rev++; return json({ save: save(), now: Date.now(), state, outcomes: r.outcomes }); }
    if (down) return json({ error: 'server' }, 500);
    if (init.method === 'POST') { orders.push(body); if (refuse) return json({ error: refuse }, 409); }
    return json(path.startsWith('guild?q=') ? { ...seen, list: seen.list.filter(g => g.name.includes(decodeURIComponent(path.slice(8)))) } : seen);
  };
  const settle = async (ms = 30): Promise<void> => { f.detectChanges(); await new Promise(done => setTimeout(done, ms)); f.detectChanges(); };
  const button = (text: string, root: Element = el) => [...root.querySelectorAll('button')].find(b => b.textContent!.includes(text))!;
  const tap = async (text: string, root?: Element): Promise<void> => { button(text, root).click(); await settle(); };
  async function open(): Promise<void> {
    await TestBed.inject(CloudService).ready();
    f = TestBed.createComponent(GuildComponent); el = f.nativeElement;
    await settle();
  }

  beforeEach(() => {
    localStorage.clear();
    state = newGameState(); rev = 1; orders = []; asked = []; refuse = null; down = false; accounts = true;
    place(null);
    TestBed.configureTestingModule({ providers: [provideRouter([]), { provide: CLOUD_FETCH, useValue: fetch }] });
  });
  afterEach(() => { TestBed.resetTestingModule(); localStorage.clear(); });

  it('needs other people: without accounts there is nothing to join', async () => {
    accounts = false;
    await open();
    expect(el.querySelector('.state')!.textContent).toContain('เข้าสู่ระบบ');
    expect(asked.some(a => a.includes('guild'))).toBeFalse();
  });

  it('says so when the server does not answer, and opens at the second try', async () => {
    down = true;
    await open();
    expect(el.querySelector('.state')!.textContent).toContain('ต่อเซิร์ฟเวอร์ไม่ได้');
    down = false;
    await tap('ลองใหม่');
    expect(el.querySelectorAll('.search .list li').length).toBe(3);
  });

  it('founding needs a good name, hears when it is taken, and opens the hub', async () => {
    await open();
    await tap('ก่อตั้งกิลด์');
    expect(el.querySelector('.err')!.textContent).toContain('ตั้งชื่อ');
    const box = el.querySelector<HTMLInputElement>('.create input')!;
    box.value = 'ดาราฟ้าใหม่'; box.dispatchEvent(new Event('input'));
    refuse = 'name-taken';
    await tap('ก่อตั้งกิลด์');
    expect(el.querySelector('.toast')!.textContent).toContain('มีกิลด์ใช้แล้ว');
    refuse = null; place('LEADER');
    await tap('ก่อตั้งกิลด์');
    expect(orders.at(-1)).toEqual({ do: 'found', name: 'ดาราฟ้าใหม่', crest: 0, rule: 'OPEN', minFloor: 0 });
    expect(el.querySelector('.hub .name')!.textContent).toContain('สวนมรกต');
    expect(TestBed.inject(SaveService).state().guild!.role).toBe('LEADER');
  });

  it('lists the guilds there are, says why one is closed, and asks where asking is needed', async () => {
    await open();
    const rows = () => [...el.querySelectorAll('.search .list li')];
    expect(rows().map(r => r.querySelector('button')!.textContent!.trim())).toEqual(['เข้าร่วม', 'เข้าไม่ได้', 'เข้าไม่ได้']);
    expect(rows()[0].textContent).toContain('LV 2');
    expect(rows()[1].querySelector('button')!.title).toContain('ชั้น 5');
    f.componentInstance.find('เงา');
    await settle(450);
    expect(rows().length).toBe(1);
    state = { ...state, cleared: 5 }; rev++;
    await TestBed.inject(CloudService).check();
    seen = { ...seen, asked: [] };
    await settle();
    seen = { guild: null, list: LIST, asked: ['22222'] };
    await tap('ส่งคำขอ', rows()[0]);
    expect(orders.at(-1)).toEqual({ do: 'join', id: '22222' });
    expect(el.querySelector('.toast')!.textContent).toContain('รอหัวกิลด์อนุมัติ');
    await tap('ยกเลิกคำขอ');
    expect(orders.at(-1)).toEqual({ do: 'unask', id: '22222' });
  });

  it('checks in once, and the guild shows it', async () => {
    place('MEMBER');
    await open();
    expect(el.querySelector('.tabs .dot')).not.toBeNull();
    expect(el.querySelector('.goal-count')!.textContent).toContain('1 / 3');
    seen = { ...seen, guild: { ...view('MEMBER'), exp: 2600, people: view('MEMBER').people.map(p => ({ ...p, today: true })) } };
    await tap('รับ ' + GUILD_CHECKIN_COINS);
    expect(TestBed.inject(SaveService).state().guild!.coins).toBe(GUILD_CHECKIN_COINS);
    expect(asked.indexOf('POST act')).withContext('first the check-in goes up, then the guild is looked at').toBeLessThan(asked.lastIndexOf('GET guild'));
    expect(button('เช็กอินแล้ววันนี้').disabled).toBeTrue();
    expect(el.querySelector('.goal-count')!.textContent).toContain('3 / 3');
  });

  it('a member sees the people and nothing to decide', async () => {
    place('MEMBER');
    await open();
    await tap('สมาชิก', el.querySelector('.tabs')!);
    expect(el.querySelectorAll('.members li').length).toBe(3);
    expect(el.querySelector('.members')!.textContent).toContain('ออนไลน์');
    expect(el.querySelector('.side')).toBeNull();
    expect(button('จัดการ')).toBeUndefined();
  });

  it('the leader answers requests, gives places, and asks before somebody goes', async () => {
    place('LEADER');
    await open();
    await tap('สมาชิก', el.querySelector('.tabs')!);
    await tap('รับเข้า');
    expect(orders.at(-1)).toEqual({ do: 'accept', id: 'ask' });
    const row = (name: string) => [...el.querySelectorAll('.members li')].find(r => r.textContent!.includes(name))!;
    expect(row('เกาะฉัน').querySelector('button')).toBeNull();
    await tap('จัดการ', row('เกาะใหม่'));
    await tap('ตั้งเป็นรองหัวกิลด์');
    expect(orders.at(-1)).toEqual({ do: 'role', id: 'new', role: 'OFFICER' });
    await tap('จัดการ', row('เกาะใหม่'));
    await tap('นำออกจากกิลด์');
    expect(orders.length).toBe(2);
    await tap('นำออก', el.querySelector('[role="alertdialog"]')!);
    expect(orders.at(-1)).toEqual({ do: 'remove', id: 'new' });
  });

  it('what the leader writes stays while the page looks again, and goes up when it is kept', async () => {
    place('LEADER');
    await open();
    await tap('สมาชิก', el.querySelector('.tabs')!);
    const text = el.querySelector('textarea')!;
    expect([text.value, button('บันทึก').disabled]).toEqual(['มาเช็กอินกัน', true]);
    text.value = 'คืนนี้เจอกัน'; text.dispatchEvent(new Event('input'));
    seen = { ...seen, guild: { ...seen.guild!, exp: 2700 } };
    await f.componentInstance.load(); await settle();
    expect(text.value).toBe('คืนนี้เจอกัน');
    await tap('ปิดรับ');
    await tap('บันทึก');
    expect(orders.at(-1)).toEqual({ do: 'edit', notice: 'คืนนี้เจอกัน', crest: 3, rule: 'CLOSED', minFloor: 0 });
  });

  it('leaving says who leads next, or that the guild ends', async () => {
    place('LEADER');
    await open();
    await tap('ออกจากกิลด์');
    expect(el.querySelector('[role="alertdialog"]')!.textContent).toContain('เกาะหยก จะเป็นหัวกิลด์แทนคุณ');
    place(null);
    await tap('ออกจากกิลด์', el.querySelector('[role="alertdialog"]')!);
    expect(orders.at(-1)).toEqual({ do: 'leave' });
    expect(TestBed.inject(SaveService).state().guild).toBeUndefined();
    expect(el.querySelector('.create')).not.toBeNull();
    place('LEADER', { people: [member('me', 'เกาะฉัน', 'LEADER')], members: 1 });
    await f.componentInstance.load(); await settle();
    await tap('ออกจากกิลด์');
    expect(el.querySelector('[role="alertdialog"]')!.textContent).toContain('กิลด์จะถูกยุบ');
  });

  it('notices by itself that somebody sent the player away', async () => {
    place('MEMBER');
    await open();
    expect(el.querySelector('.hub')).not.toBeNull();
    place(null);
    await TestBed.inject(CloudService).check(); await settle();
    await settle();
    expect(el.querySelector('.hub')).toBeNull();
    expect(el.querySelector('.create')).not.toBeNull();
  });
});
