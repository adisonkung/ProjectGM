import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { DEV_FLAGS } from '../../core/data/dev-flags';
import { SUMMON_SEALS, SUMMON_SEAL_COST } from '../../core/data/summon-seals';
import { HEROES } from '../../core/data/heroes';
import { GACHA } from '../../core/data/stars';
import { GachaService } from '../../core/services/gacha.service';
import { SaveService } from '../../core/services/save.service';
import { GachaComponent } from './gacha.component';
import { SummonBookComponent } from './summon-book/summon-book.component';

const flags = DEV_FLAGS as { freeSummons: boolean }, was = flags.freeSummons;

describe('Summon sanctum transactions', () => {
  afterEach(() => { flags.freeSummons = was; });
  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({ imports: [GachaComponent], providers: [provideRouter([])] });
    // Exercise actual services and page transaction flow without running decorative/cinematic loops.
    TestBed.overrideComponent(GachaComponent, { set: { template: '<dialog #infoDialog></dialog><dialog #resultsDialog></dialog><dialog #confirmDialog></dialog><dialog #tradeDialog></dialog>', imports: [] } });
    flags.freeSummons = false;
    TestBed.inject(SaveService).update(s => ({...s, inventory:{...s.inventory,[SUMMON_SEALS.standard.id]:30}}));
  });

  it('charges once while the cinematic plays, then opens results without another pull', async () => {
    const f = TestBed.createComponent(GachaComponent);
    f.detectChanges();
    const c = f.componentInstance, save = TestBed.inject(SaveService), before = (save.state().inventory[SUMMON_SEALS.standard.id] ?? 0);
    c.summon(10);
    expect((save.state().inventory[SUMMON_SEALS.standard.id] ?? 0)).toBe(before);
    const first = c.confirmSummon();
    void c.confirmSummon();
    c.summon(10);
    await first;
    expect((save.state().inventory[SUMMON_SEALS.standard.id] ?? 0)).toBe(before - SUMMON_SEAL_COST.multi);
    expect(c.results().length).toBe(10);
    expect(c.playing()).toBeTrue();
    c.finishSummon();
    expect(c.playing()).toBeFalse();
    // the summon book ends on its own card summary; the results list opens from "ผลครั้งล่าสุด"
    expect(c.resultsDialog().nativeElement.open).toBeFalse();
    c.openResults();
    expect(c.resultsDialog().nativeElement.open).toBeTrue();
    expect((save.state().inventory[SUMMON_SEALS.standard.id] ?? 0)).toBe(before - SUMMON_SEAL_COST.multi);
    c.resultsDialog().nativeElement.close();
    f.destroy();
  });

  it('"สุ่มอีกครั้ง" from the summary asks to confirm the same count again and spends nothing yet', async () => {
    const f = TestBed.createComponent(GachaComponent);
    f.detectChanges();
    const c = f.componentInstance, save = TestBed.inject(SaveService);
    save.update(s => ({ ...s, gems: 5000, inventory: { ...s.inventory, [SUMMON_SEALS.standard.id]: 5000 } }));
    c.summon(10); await c.confirmSummon();
    const after = (save.state().inventory[SUMMON_SEALS.standard.id] ?? 0);
    c.summonAgain();
    expect(c.playing()).toBeFalse();
    expect(c.pending()).toBe(10);
    expect(c.confirmDialog().nativeElement.open).toBeTrue();
    expect((save.state().inventory[SUMMON_SEALS.standard.id] ?? 0)).toBe(after);
    c.cancelSummon();
    f.destroy();
  });

  it('free test mode accepts repeated zero-seal pulls and prevents double-confirm rewards', async () => {
    flags.freeSummons = true;
    const f = TestBed.createComponent(GachaComponent);
    f.detectChanges();
    const c = f.componentInstance, save = TestBed.inject(SaveService);
    save.update(s => ({ ...s, gems: 0, inventory: { ...s.inventory, [SUMMON_SEALS.standard.id]: 0 } }));
    c.summon(10); await c.confirmSummon();
    const after = JSON.stringify(save.state());
    void c.confirmSummon(); c.summon(10);
    expect(JSON.stringify(save.state())).toBe(after);
    expect(c.results().length).toBe(10);
    expect((save.state().inventory[SUMMON_SEALS.standard.id] ?? 0)).toBe(0);
    c.finishSummon();
    c.summon(1); await c.confirmSummon();
    expect(c.results().length).toBe(1);
    expect(c.playing()).toBeTrue();
    expect((save.state().inventory[SUMMON_SEALS.standard.id] ?? 0)).toBe(0);
    expect(c.error()).toBeNull();
    f.destroy();
  });

  it('cancelling or dismissing confirmation spends nothing and leaves previous results intact', () => {
    const f = TestBed.createComponent(GachaComponent);
    f.detectChanges();
    const c = f.componentInstance, save = TestBed.inject(SaveService);
    const before = JSON.stringify(save.state());
    c.summon(10);
    expect(c.confirmDialog().nativeElement.open).toBeTrue();
    expect(c.pending()).toBe(10);
    c.cancelSummon();
    c.confirmSummon();
    expect(c.pending()).toBeNull();
    expect(c.confirmDialog().nativeElement.open).toBeFalse();
    expect(c.playing()).toBeFalse();
    expect(JSON.stringify(save.state())).toBe(before);
    f.destroy();
  });

  it('rechecks affordability on confirmation without spending or playing a cinematic', async () => {
    const f = TestBed.createComponent(GachaComponent);
    f.detectChanges();
    const c = f.componentInstance, save = TestBed.inject(SaveService);
    c.summon(10);
    save.update(s => ({ ...s, gems: 0, inventory: { ...s.inventory, [SUMMON_SEALS.standard.id]: 0 } }));
    const before = JSON.stringify(save.state());
    await c.confirmSummon();
    expect(c.error()).toBe('หน้าตำราดาราไม่พอ');
    expect(c.pending()).toBeNull();
    expect(c.playing()).toBeFalse();
    expect(JSON.stringify(save.state())).toBe(before);
    f.destroy();
  });

  it('leaves the save unchanged when a pull cannot be afforded', () => {
    const f = TestBed.createComponent(GachaComponent);
    f.detectChanges();
    const save = TestBed.inject(SaveService);
    save.update(s => ({ ...s, gems: 0, inventory: { ...s.inventory, [SUMMON_SEALS.standard.id]: 0 } }));
    const before = JSON.stringify(save.state());
    f.componentInstance.summon(1);
    expect(f.componentInstance.playing()).toBeFalse();
    expect(f.componentInstance.pending()).toBeNull();
    expect(f.componentInstance.tradeDialog().nativeElement.open).toBeTrue();
    expect(JSON.stringify(save.state())).toBe(before);
    f.destroy();
  });
});

describe('GachaComponent', () => {
  let component: GachaComponent;
  let fixture: ComponentFixture<GachaComponent>;
  afterEach(() => { flags.freeSummons = was; });

  beforeEach(async () => {
    // Test the page/transaction boundary without constructing a real WebGL renderer.
    spyOn<any>(SummonBookComponent.prototype, 'mount').and.stub();
    localStorage.clear();
    await TestBed.configureTestingModule({ imports: [GachaComponent], providers: [provideRouter([])] }).compileComponents();
    flags.freeSummons = false;
    TestBed.inject(SaveService).update(s => ({...s, inventory:{...s.inventory,[SUMMON_SEALS.standard.id]:30}}));
    TestBed.inject(SaveService).reset();
    TestBed.inject(SaveService).update(s => ({...s, inventory:{...s.inventory,[SUMMON_SEALS.standard.id]:30}}));
    fixture = TestBed.createComponent(GachaComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
    component.book()!.loading.set(false);
    fixture.detectChanges();
  });

  it('links each live rate to the matching hero list without rolling or spending', () => {
    const root = fixture.nativeElement as HTMLElement;
    const save = TestBed.inject(SaveService);
    save.update(s => ({ ...s, pity: 17 }));
    const before = JSON.stringify(save.state());
    component.openInfo('rates');
    fixture.detectChanges();
    const button = (selector: string) => root.querySelector<HTMLButtonElement>('app-summon-guide ' + selector)!;
    expect(root.querySelector('.meter')?.getAttribute('aria-valuenow')).toBe('17');
    expect(root.querySelector('.free')).toBeNull();
    for (const [star, rate] of Object.entries(GACHA.rates)) {
      const row = button(`[data-tier="${star}"]`);
      expect(row.textContent).toContain(Math.round(rate * 100) + '%');
      row.click();
      fixture.detectChanges();
      const labels = Array.from(root.querySelectorAll('.pool-grid > button'), b => b.getAttribute('aria-label'));
      const expected = HEROES.filter(h => h.star === +star);
      expect(labels.length).toBe(expected.length);
      for (const h of expected) expect(labels.some(text => text?.startsWith(h.name + ' '))).toBeTrue();
      button('[data-section="rates"]').click();
      fixture.detectChanges();
    }
    expect(JSON.stringify(save.state())).toBe(before);
    expect(component.pending()).toBeNull();
    component.closeInfo();
  });

  it('shows the selected hero, searches by name and can clear a filter with no matches', () => {
    component.openInfo('pool');
    fixture.detectChanges();
    const root = fixture.nativeElement as HTMLElement;
    const search = root.querySelector<HTMLInputElement>('.filters input')!;
    const applyQuery = (text: string) => {
      search.value = text;
      search.dispatchEvent(new Event('input'));
      fixture.detectChanges();
    };
    const cards = () => root.querySelectorAll<HTMLButtonElement>('.pool-grid > button');
    expect(cards().length).toBe(HEROES.length);
    cards()[1].click();
    fixture.detectChanges();
    expect(root.querySelector('aside h3')?.textContent).toBe(HEROES[1].name);
    applyQuery('  FEI ');
    expect(cards().length).toBe(1);
    expect(root.querySelector('aside h3')?.textContent).toBe('เฟย');
    applyQuery('unknown hero');
    expect(cards().length).toBe(0);
    root.querySelector<HTMLButtonElement>('.empty button')!.click();
    fixture.detectChanges();
    expect(cards().length).toBe(HEROES.length);
    expect(search.value).toBe('');
    component.closeInfo();
  });

  it('retains both the class filter and its visible selection when switching chapters', () => {
    const root = fixture.nativeElement as HTMLElement;
    const select = () => root.querySelector<HTMLSelectElement>('.filters select')!;
    component.openInfo('pool');
    fixture.detectChanges();
    select().value = 'mage';
    select().dispatchEvent(new Event('change'));
    fixture.detectChanges();
    component.openInfo('memory');
    fixture.detectChanges();
    component.openInfo('pool');
    fixture.detectChanges();
    expect(select().value).toBe('mage');
    expect(root.querySelectorAll('.pool-grid > button').length).toBe(HEROES.filter(h => h.cls === 'mage').length);
    component.closeInfo();
  });

  it('previews each memory path through six stars using the current duplicate conversion', () => {
    const root = fixture.nativeElement as HTMLElement;
    component.openInfo('memory');
    fixture.detectChanges();
    for (const [base, total, converted] of [[1, 610, 30], [2, 570, 40], [3, 500, 55]]) {
      root.querySelector<HTMLButtonElement>(`.yields button:has(app-hero-stars[aria-label="${base} ดาว"])`)!.click();
      fixture.detectChanges();
      expect(root.querySelectorAll('.growth li').length).toBe(6 - base);
      expect(root.querySelector('.growth h3 b')?.textContent).toBe(String(total));
      expect(root.querySelector('.growth p b')?.textContent).toContain(String(converted));
    }
    component.closeInfo();
  });

  it('prepares a hidden book on entry without rolling or spending', () => {
    fixture.destroy();
    const service = TestBed.inject(GachaService), summon = spyOn(service, 'summon').and.callThrough();
    const save = TestBed.inject(SaveService), before = JSON.stringify(save.state());
    fixture = TestBed.createComponent(GachaComponent); component = fixture.componentInstance;
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('app-summon-book')).not.toBeNull();
    expect(fixture.nativeElement.querySelector('dialog.book')?.open).toBeFalse();
    expect(component.playing()).toBeFalse();
    expect(summon).not.toHaveBeenCalled();
    expect(JSON.stringify(save.state())).toBe(before);
  });

  it('does not spend a confirmed intent until the prepared room is ready', async () => {
    const c = component, save = TestBed.inject(SaveService), seals = (save.state().inventory[SUMMON_SEALS.standard.id] ?? 0);
    const summon = spyOn(TestBed.inject(GachaService), 'summon').and.callThrough();
    c.book()!.loading.set(true); fixture.detectChanges();
    c.summon(1); await c.confirmSummon();
    expect(c.pending()).toBe(1); expect(c.playing()).toBeFalse();
    expect((save.state().inventory[SUMMON_SEALS.standard.id] ?? 0)).toBe(seals); expect(summon).not.toHaveBeenCalled();
    c.book()!.loading.set(false); fixture.detectChanges();
    await Promise.all([c.confirmSummon(), c.confirmSummon()]);
    expect((save.state().inventory[SUMMON_SEALS.standard.id] ?? 0)).toBe(seals - SUMMON_SEAL_COST.single);
    expect(summon).toHaveBeenCalledTimes(1);
    expect(c.playing()).toBeTrue();
  });

  it('a 10-pull spends 10 seals and shows 10 results (1★–3★ only, at least one 2★+)', async () => {
    const save = TestBed.inject(SaveService);
    const seals = (save.state().inventory[SUMMON_SEALS.standard.id] ?? 0);
    component.summon(10);
    await component.confirmSummon();
    fixture.detectChanges();
    // the summon cinematic plays first; the results grid shows once it ends / is skipped
    expect((fixture.nativeElement as HTMLElement).querySelector('app-summon-book')).not.toBeNull();
    component.finishSummon();
    component.openResults();
    fixture.detectChanges();
    expect((save.state().inventory[SUMMON_SEALS.standard.id] ?? 0)).toBe(seals - SUMMON_SEAL_COST.multi);
    const res = component.results();
    expect(res.length).toBe(10);
    expect(res.every(r => r.star >= 1 && r.star <= 3)).toBeTrue();
    expect(res.some(r => r.star >= 2)).toBeTrue();
    expect((fixture.nativeElement as HTMLElement).querySelectorAll('.res').length).toBe(10);
  });

  it('shows the selected seal costs and enables both buttons at zero seals in free test mode', () => {
    flags.freeSummons = true;
    TestBed.inject(SaveService).update(s => ({ ...s, gems: 0, inventory: { ...s.inventory, [SUMMON_SEALS.standard.id]: 0 } }));
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    const buttons = [...el.querySelectorAll<HTMLButtonElement>('.summon-button')];
    expect(buttons.every(b => !b.disabled)).toBeTrue();
    expect(buttons[0].querySelector('.price')?.textContent).toContain(String(SUMMON_SEAL_COST.single));
    expect(buttons[1].querySelector('.price')?.textContent).toContain(String(SUMMON_SEAL_COST.multi));
    component.summon(10); fixture.detectChanges();
    expect(el.querySelector('.confirm-wallet')?.textContent).toContain('ราคาเดิม');
    expect(el.querySelector('.confirm-wallet')?.textContent).toContain(String(SUMMON_SEAL_COST.multi));
    expect(el.querySelector('.confirm-note')?.textContent).toContain('ไม่หักหน้าตำราดารา');
    expect(el.querySelector<HTMLButtonElement>('.confirm-actions .primary')?.disabled).toBeFalse();
    component.cancelSummon();
  });

  it('not enough pages: says how many are missing and sells them for gems', () => {
    const save = TestBed.inject(SaveService), el = fixture.nativeElement as HTMLElement, pages = () => save.state().inventory[SUMMON_SEALS.standard.id] ?? 0;
    save.update(s => ({ ...s, gems: 950, inventory: { ...s.inventory, [SUMMON_SEALS.standard.id]: 3 } }));
    fixture.detectChanges();
    el.querySelectorAll<HTMLButtonElement>('.summon-button')[1].click(); fixture.detectChanges();
    const box = el.querySelector<HTMLDialogElement>('.trade-dialog')!, packs = () => [...box.querySelectorAll<HTMLButtonElement>('.pack')];
    expect(box.open).toBeTrue();
    expect(component.pending()).toBeNull();
    expect(box.querySelector('.confirm-copy')!.textContent).toContain('10 แผ่น ตอนนี้มี 3 แผ่น');
    packs()[1].click(); fixture.detectChanges();
    expect([save.state().gems, pages()]).toEqual([950 - GACHA.multi, 13]);
    expect(box.querySelector('.confirm-copy')!.textContent).toContain('ได้รับหน้าตำราดารา 10 แผ่น');
    expect(packs().every(p => p.disabled)).toBeTrue();   // 50 gems are left
    box.close();
    component.summon(10);
    expect(component.pending()).toBe(10);
    component.cancelSummon();
  });

  it('points to pages that wait in the mailbox before it takes gems for some', () => {
    const save = TestBed.inject(SaveService), el = fixture.nativeElement as HTMLElement, pages = () => save.state().inventory[SUMMON_SEALS.standard.id] ?? 0;
    save.clock = () => Date.parse('2027-01-03T12:00:00+07:00');
    save.update(s => ({ ...s, inventory: { ...s.inventory, [SUMMON_SEALS.standard.id]: 0 } }));
    const gems = save.state().gems;
    component.summon(10); fixture.detectChanges();
    const letters = () => el.querySelector<HTMLButtonElement>('.from-letters');
    expect(letters()!.textContent).toContain('มี 20 แผ่นรออยู่ในจดหมาย');
    letters()!.click(); fixture.detectChanges();
    expect([pages(), save.state().gems]).toEqual([20, gems]);
    expect(letters()).toBeNull();
    expect(el.querySelector('.trade-dialog .confirm-copy')!.textContent).toContain('ได้รับหน้าตำราดารา 20 แผ่น');
    component.tradeDialog().nativeElement.close();
  });

  it('the + beside the pages opens the exchange at any time', () => {
    const el = fixture.nativeElement as HTMLElement;
    el.querySelector<HTMLButtonElement>('.resource.extra .add')!.click(); fixture.detectChanges();
    expect(component.tradeDialog().nativeElement.open).toBeTrue();
    expect(el.querySelector('.trade-dialog .confirm-copy')!.textContent).toContain('หนึ่งแผ่นอัญเชิญได้หนึ่งครั้ง');
    component.tradeDialog().nativeElement.close();
  });
});
