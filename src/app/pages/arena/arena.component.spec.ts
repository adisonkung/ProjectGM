import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';
import { ARENA_FLOOR, ARENA_STAGE } from '../../core/data/arena';
import type { ArenaBout, ArenaFoe, ArenaView } from '../../core/models/arena';
import { guardOf, lineUp } from '../../core/rules/arena';
import { CloudService } from '../../core/services/cloud.service';
import { SaveService } from '../../core/services/save.service';
import { TeamService } from '../../core/services/team.service';
import { ArenaComponent } from './arena.component';

const keeper = guardOf(7, 1100);
const foe = (id: string, more: Partial<ArenaFoe> = {}): ArenaFoe => ({ id, guard: false, name: 'เกาะ' + id, look: 'kael/dark', guild: '', points: 1100, power: 900, team: lineUp(keeper.team), gain: 21, loss: 9, beaten: false, ...more });
const view = (more: Partial<ArenaView> = {}): ArenaView => ({ points: 1060, best: 1060, place: 3, players: 8, wins: 5, losses: 2, left: 7, foes: [foe('a'), foe('b', { guild: 'กิลด์เอ', beaten: true }), foe('guard-7-1100', { guard: true, name: keeper.name })], log: [], ...more });
const bout: ArenaBout = { id: '', foe: { name: 'เกาะa', look: 'kael/dark', guard: false, points: 1100, power: 900 }, rivals: keeper.team, gain: 21, loss: 9 };

describe('ArenaComponent', () => {
  let f: ComponentFixture<ArenaComponent>, el: HTMLElement, sent: unknown[], answers: Record<string, { status: number; body: unknown }>, player: ReturnType<typeof signal<{ id: string; name: string } | null>>;
  const settle = async (): Promise<void> => { await new Promise(done => setTimeout(done)); f.detectChanges(); };
  const open = async (cleared = ARENA_FLOOR): Promise<void> => {
    TestBed.inject(SaveService).update(s => ({ ...s, cleared })); TestBed.inject(TeamService).auto();
    f = TestBed.createComponent(ArenaComponent); el = f.nativeElement; f.detectChanges(); await settle();
  };
  const tap = async (name: string): Promise<void> => { [...el.querySelectorAll('button')].find(b => b.textContent!.trim().startsWith(name))!.click(); await settle(); };
  beforeEach(() => {
    localStorage.clear();
    sent = []; player = signal<{ id: string; name: string } | null>({ id: 'me', name: 'x' });
    answers = { GET: { status: 200, body: view() }, look: { status: 200, body: bout }, draw: { status: 200, body: view({ foes: [foe('z')] }) } };
    TestBed.configureTestingModule({ providers: [provideRouter([])] });
    const cloud = TestBed.inject(CloudService);
    Object.defineProperty(cloud, 'player', { value: player });
    spyOn(cloud, 'talk').and.callFake(((method: string, _: string, body?: { do: string }) => { if (body) sent.push(body); return Promise.resolve(answers[body?.do ?? method]); }) as never);
  });
  afterEach(() => localStorage.clear());

  it('shows where the player stands, what the week brings and whom they may challenge', async () => {
    await open();
    const me = el.querySelector('.me')!.textContent!;
    for (const t of ['เงิน', '1,060', 'อีก 90 แต้มขึ้นชั้นทอง', '100', '5,000']) expect(me).toContain(t);
    expect(el.querySelectorAll('.pips .on').length).toBe(7);
    const rows = [...el.querySelectorAll('.list li')];
    expect(rows.map(r => r.querySelectorAll('.hero').length)).toEqual([5, 5, 5]);
    expect(rows[0].textContent).toContain('+21');
    expect(rows[1].textContent).toContain('ชนะแล้ว'); expect(rows[1].querySelector('button')).toBeNull();
    expect(rows[2].textContent).toContain('ผู้เฝ้าลาน');
  });

  it('puts both teams face to face first, and only then goes to the field', async () => {
    await open();
    const go = spyOn(TestBed.inject(Router), 'navigate').and.resolveTo(true);
    await tap('ท้าประลอง');
    expect(sent).toEqual([{ do: 'look', foe: 'a' }]);
    expect(el.querySelectorAll('.face-off app-formation-mini').length).toBe(2);
    const zones = [...el.querySelectorAll('.theirs .zones span')].map(z => z.textContent);
    expect(zones).withContext('their front looks at ours').toEqual(['แนวหน้า', 'แนวกลาง', 'แนวหลัง']);
    expect(el.querySelectorAll('.theirs .unit').length).toBe(5);
    expect(el.querySelector('.face-off')!.textContent).toContain(`พลังชีวิต ${ARENA_STAGE.special!.duel!.hp} เท่า`);
    await tap('ลงสนาม');
    expect(go).toHaveBeenCalledOnceWith(['/battle'], { queryParams: { arena: 1, go: 1 } });
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
  });

  it('nobody goes without a team or when the day is used up', async () => {
    answers['GET'] = { status: 200, body: view({ left: 0 }) };
    await open();
    await tap('ท้าประลอง');
    const go = (): HTMLButtonElement => el.querySelector<HTMLButtonElement>('.face-off .go')!;
    expect(go().disabled).toBeTrue(); expect(go().textContent).toContain('วันนี้ครบแล้ว');
    TestBed.inject(TeamService).clear(); f.detectChanges();
    expect(go().disabled).toBeTrue(); expect(go().textContent).toContain('ยังไม่มีใครในทีม');
  });

  it('draws five others, and says why something did not work', async () => {
    await open();
    await tap('สุ่มคู่ใหม่');
    expect([...el.querySelectorAll('.list .who b')].map(b => b.textContent)).toEqual(['เกาะz']);
    answers['look'] = { status: 404, body: { error: 'gone' } };
    await tap('ท้าประลอง');
    expect(el.querySelector('.face-off')).toBeNull();
    expect(el.querySelector('.said')!.textContent).toContain('ไม่อยู่ในรายชื่อแล้ว');
  });

  it('tells of the fights, and lets a defeat be answered', async () => {
    const fight = { name: 'เกาะโจร', look: '', guard: false, power: 800, team: lineUp(keeper.team), at: Date.now() - 3_600_000, left: false };
    answers['GET'] = { status: 200, body: view({ log: [{ ...fight, id: 'f1', attacked: false, won: false, points: -9, revenge: true }, { ...fight, id: 'f2', attacked: true, won: true, points: 18, revenge: false }, { ...fight, id: 'f3', attacked: true, won: false, left: true, points: -12, revenge: false }] }) };
    await open();
    expect(el.querySelector('#ar-log i')!.textContent).toBe('1');
    await tap('ประวัติ');
    const rows = [...el.querySelectorAll('.list li')].map(r => r.textContent!);
    expect(rows[0]).toMatch(/แพ้.*บุกมาตอนคุณไม่อยู่.*−9.*แก้มือ/); expect(rows[1]).toMatch(/ชนะ.*\+18/); expect(rows[2]).toContain('ออกกลางทาง');
    await tap('แก้มือ');
    expect(sent).toEqual([{ do: 'look', foe: 'revenge-f1' }]);
  });

  it('the team that defends can be one of the saved ones', async () => {
    const save = TestBed.inject(SaveService), team = TestBed.inject(TeamService);
    await open();
    expect(el.querySelectorAll('.sets button').length).withContext('nothing saved yet').toBe(1);
    team.savePreset(0); team.remove(save.state().team[0].uid); f.detectChanges();
    const [now, saved] = [...el.querySelectorAll<HTMLButtonElement>('.sets button')];
    expect(now.getAttribute('aria-checked')).toBe('true');
    saved.click(); f.detectChanges();
    expect(save.state().arenaTeam!.length).toBe(5); expect(saved.getAttribute('aria-checked')).toBe('true');
    expect(el.querySelectorAll('.stand .hero').length).toBe(5);
    now.click(); f.detectChanges();
    expect(save.state().arenaTeam?.length ?? 0).toBe(0); expect(el.querySelectorAll('.stand .hero').length).toBe(4);
  });

  it('is closed before its floor and without an account, and tries again when nobody answers', async () => {
    await open(ARENA_FLOOR - 1);
    expect(el.querySelector('.state')!.textContent).toContain(`ชั้น ${ARENA_FLOOR}`); expect(el.querySelector('.state a')!.getAttribute('href')).toBe('/tower');
    player.set(null); f.detectChanges();
    expect(el.querySelector('.state')!.textContent).toContain('เข้าสู่ระบบ');
    player.set({ id: 'me', name: 'x' }); answers['GET'] = { status: 0, body: null };
    await open();
    expect(el.querySelector('.state')!.textContent).toContain('ต่อเซิร์ฟเวอร์ไม่ได้');
    answers['GET'] = { status: 200, body: view() };
    await tap('ลองใหม่');
    expect(el.querySelector('.ground')).not.toBeNull();
  });
});
