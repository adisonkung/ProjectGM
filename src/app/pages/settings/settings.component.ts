import { A11yModule } from '@angular/cdk/a11y';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { BoardRenderer, savedRenderer, saveRenderer } from '../../battle/render/renderer-pref';
import { HEROES } from '../../core/data/heroes';
import { HERO_ART } from '../../core/data/hero-art';
import { smallArt } from '../../core/data/small-art';
import { ISLAND_NAME_MAX, nameLength, normalizeIslandName } from '../../core/rules/account';
import { AccountService } from '../../core/services/account.service';
import { CloudService } from '../../core/services/cloud.service';
import { DeviceService } from '../../core/services/device.service';
import { GameAccessService } from '../../core/services/game-access.service';
import { SoundName, SoundPart, SoundService } from '../../core/services/sound.service';
import { DotKind, GameSettings, buzz, canBuzz, resetSettings, setSettings, settings } from '../../core/settings';
import { SkyFx, saveSkyFx, skyFx } from '../../island/sky-fx';
import { ProfilePortraitComponent } from '../../shared/profile-portrait.component';
import { SaveImportComponent } from '../../shared/save-import.component';
import { touchDevice } from '../../shared/touch-device';
import { when } from '../../shared/when';
import { saveTitleMusic, titleMusicOn } from '../title/title-music';

export type SettingsTab = 'sound' | 'picture' | 'device' | 'fight' | 'account' | 'system';
interface Option { label: string; on: boolean; pick: () => void }
interface Button { label: string; run?: () => void; link?: string; sound?: boolean; off?: boolean }
type Row = { label: string; hint?: string; off?: boolean } & (
  | { kind: 'choice'; options: Option[] }
  | { kind: 'level'; value: number; set: (percent: number) => void; done?: () => void }
  | { kind: 'buttons'; buttons: Button[]; value?: string; portrait?: boolean }
  | { kind: 'keys'; keys: string[] });
interface Section { title: string; rows: Row[] }

const TABS: { id: SettingsTab; label: string; icon: string }[] = [
  { id: 'sound', label: 'เสียง', icon: 'M4 15v-3a8 8 0 0 1 16 0v3M4 14h2.2a1.3 1.3 0 0 1 1.3 1.3v3.4A1.3 1.3 0 0 1 6.2 20H6a2 2 0 0 1-2-2zM20 14h-2.2a1.3 1.3 0 0 0-1.3 1.3v3.4a1.3 1.3 0 0 0 1.3 1.3H18a2 2 0 0 0 2-2z' },
  { id: 'picture', label: 'กราฟิก', icon: 'M4 4.5h16a1.5 1.5 0 0 1 1.5 1.5v9.5A1.5 1.5 0 0 1 20 17H4a1.5 1.5 0 0 1-1.5-1.5V6A1.5 1.5 0 0 1 4 4.5zM8.5 20.5h7M12 17v3.5M12 7.5c.4 2.3 1 2.9 3.3 3.3-2.3.4-2.9 1-3.3 3.3-.4-2.3-1-2.9-3.3-3.3 2.3-.4 2.9-1 3.3-3.3z' },
  { id: 'device', label: 'เครื่อง', icon: 'M8.5 2.5h7A1.5 1.5 0 0 1 17 4v16a1.5 1.5 0 0 1-1.5 1.5h-7A1.5 1.5 0 0 1 7 20V4a1.5 1.5 0 0 1 1.5-1.5zM10.7 18.5h2.6M3.5 9v6M20.5 9v6' },
  { id: 'fight', label: 'ต่อสู้', icon: 'M4 3.5l12 12M20 3.5l-12 12M12.8 18.5l5.7-5.7M11.2 18.5L5.5 12.8M16.8 16.8L20 20M7.2 16.8L4 20' },
  { id: 'account', label: 'บัญชี', icon: 'M12 12a4.2 4.2 0 1 0 0-8.4A4.2 4.2 0 0 0 12 12zM4 20.5c.7-4 3.9-6 8-6s7.3 2 8 6' },
  { id: 'system', label: 'ระบบ', icon: 'M12 18.2a6.2 6.2 0 1 0 0-12.4 6.2 6.2 0 0 0 0 12.4zM12 14.4a2.4 2.4 0 1 0 0-4.8 2.4 2.4 0 0 0 0 4.8zM12 3v2.8M12 18.2V21M3 12h2.8M18.2 12H21M5.6 5.6l2 2M16.4 16.4l2 2M5.6 18.4l2-2M16.4 7.6l2-2' },
];
/** pages a player does not want to come back to from here */
const NO_WAY_BACK = /^\/([?#]|$|settings|account|welcome|battle|lab|sprite-lab|echo-lab|art-catalog)/;

/**
 * Settings (user 2026-12-31: "simple like this picture, but beautiful and complete"): six icons on the left, one list of rows on
 * the right, every choice in plain sight. All rows come from `sections()`; a new setting is one more entry there.
 * `/settings` opens on sound, `/account` on the account.
 */
@Component({
  selector: 'app-settings',
  imports: [A11yModule, RouterLink, ProfilePortraitComponent, SaveImportComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './settings.component.html',
  styleUrl: './settings.component.scss',
})
export class SettingsComponent {
  readonly account = inject(AccountService);
  readonly cloud = inject(CloudService);
  private readonly access = inject(GameAccessService);
  private readonly sound = inject(SoundService);
  private readonly device = inject(DeviceService);
  private readonly router = inject(Router);
  private readonly from = this.router.getCurrentNavigation()?.previousNavigation?.finalUrl?.toString() ?? '/';

  readonly tabs = TABS;
  readonly tab = signal<SettingsTab>((inject(ActivatedRoute).snapshot.data['tab'] as SettingsTab | undefined) ?? 'sound');
  readonly tabName = computed(() => TABS.find(t => t.id === this.tab())!.label);

  back(): void { void this.router.navigateByUrl(NO_WAY_BACK.test(this.from) ? '/home' : this.from); }
  tabKey(e: KeyboardEvent): void {
    const step = e.key === 'ArrowDown' ? 1 : e.key === 'ArrowUp' ? -1 : 0;
    if (!step) return;
    e.preventDefault();
    const i = TABS.findIndex(t => t.id === this.tab()), next = TABS[(i + step + TABS.length) % TABS.length].id;
    this.tab.set(next);
    document.getElementById('set-tab-' + next)?.focus();
  }

  // ---------------------------------------------------------------- the rows
  private readonly sky = signal<SkyFx | 'auto'>(skyFx() ?? 'auto');
  private readonly titleMusic = signal(titleMusicOn());
  private readonly renderer = signal(savedRenderer());
  /** the first tap on "reset" only asks */
  private readonly sure = signal(false);

  readonly sections = computed((): Section[] => {
    switch (this.tab()) {
      case 'sound': return this.soundRows();
      case 'picture': return this.pictureRows();
      case 'device': return this.deviceRows();
      case 'fight': return this.fightRows();
      case 'account': return this.accountRows();
      case 'system': return this.systemRows();
    }
  });

  private choice<T>(label: string, options: [string, T][], now: T, set: (v: T) => void, more: { hint?: string; off?: boolean } = {}): Row {
    return { kind: 'choice', label, ...more, options: options.map(([name, v]) => ({ label: name, on: v === now, pick: () => set(v) })) };
  }
  private onOff(label: string, now: boolean, set: (v: boolean) => void, more: { hint?: string; off?: boolean } = {}): Row {
    return this.choice(label, [['เปิด', true], ['ปิด', false]], now, set, more);
  }
  /** a row for one entry of the settings */
  private one<K extends keyof GameSettings>(key: K, label: string, options: [string, GameSettings[K]][], hint?: string): Row {
    return this.choice(label, options, settings()[key], v => setSettings({ [key]: v } as Partial<GameSettings>), { hint });
  }
  private flag(key: 'embers' | 'awake' | 'haptics' | 'autoUlt' | 'shake' | 'musicAway', label: string, hint?: string): Row {
    return this.onOff(label, settings()[key], v => setSettings({ [key]: v }), { hint });
  }

  private soundRows(): Section[] {
    const s = this.sound.levels(), off = !s.enabled;
    const level = (label: string, value: number, set: (v: number) => void, done?: SoundName): Row => ({
      kind: 'level', label, off, value: Math.round(value * 100), set: p => set(p / 100), done: done && (() => this.sound.play(done)) });
    const part = (label: string, k: SoundPart, done?: SoundName): Row => level(label, s[k], v => this.sound.setLevel(k, v), done);
    const listen = (label: string, name: SoundName): Button => ({ label, sound: true, off, run: () => this.sound.play(name) });
    return [
      { title: 'ระดับเสียง', rows: [
        this.onOff('เสียงในเกม', s.enabled, v => this.sound.setEnabled(v)),
        level('เสียงรวม', s.volume, v => this.sound.setVolume(v), 'tap'),
        part('เพลงประกอบ', 'music'),
        part('เสียงต่อสู้', 'fight', 'solar-bolt'),
        part('เสียงปุ่มและหน้าต่าง', 'ui', 'tap'),
      ] },
      { title: 'เพิ่มเติม', rows: [
        this.onOff('เพลงหน้าเข้าเกม', this.titleMusic(), v => { saveTitleMusic(v); this.titleMusic.set(v); }, { off }),
        { ...this.flag('musicAway', 'เล่นเพลงต่อเมื่อสลับไปแอปอื่น'), off },
        { kind: 'buttons', label: 'ลองฟัง', buttons: [listen('ปุ่ม', 'tap'), listen('หน้าต่าง', 'open'), listen('อัปเลเวล', 'levelup'), listen('อัญเชิญ', 'summon'), listen('ชัยชนะ', 'victory')] },
      ] },
    ];
  }

  private pictureRows(): Section[] {
    return [
      { title: 'ภาพ', rows: [
        this.one('quality', 'คุณภาพภาพ', [['อัตโนมัติ', 'auto'], ['ประหยัด', 'low'], ['สมดุล', 'mid'], ['สวยสุด', 'high']], 'อัตโนมัติจะปรับตามเครื่อง'),
        this.one('fps', 'เฟรมต่อวินาที', [['30', 30], ['60', 60], ['สูงสุด', 0]], '30 ช่วยให้เครื่องเย็นและประหยัดแบต'),
        ...(this.device.canFill ? [this.onOff('เล่นเต็มจอ', this.device.filled(), v => void this.device.fill(v))] : []),
      ] },
      { title: 'เอฟเฟกต์', rows: [
        this.choice<SkyFx | 'auto'>('เมฆและแสงบนเกาะลอยฟ้า', [['อัตโนมัติ', 'auto'], ['ประหยัด', 'lite'], ['เต็ม', 'full']], this.sky(), v => { saveSkyFx(v === 'auto' ? null : v); this.sky.set(v); }),
        this.flag('embers', 'ละอองไฟในเมนู'),
      ] },
    ];
  }

  private deviceRows(): Section[] {
    const { dots } = settings(), set = (v: Partial<GameSettings['dots']>): void => setSettings({ dots: { ...dots, ...v } });
    const dot = (label: string, k: DotKind): Row => this.onOff(label, dots.all && dots[k], v => set({ [k]: v }), { off: !dots.all });
    const screen: Row[] = [
      ...(this.device.canStayAwake ? [this.flag('awake', 'เปิดหน้าจอค้างไว้', 'หน้าจอไม่ดับเองระหว่างเล่น')] : []),
      ...(touchDevice() && canBuzz() ? [this.onOff('การสั่น', settings().haptics, v => { setSettings({ haptics: v }); buzz(40); }, { hint: 'สั่นเมื่อใช้อัลติและโจมตีหนัก' })] : []),
    ];
    return [
      ...(screen.length ? [{ title: 'หน้าจอและการสั่น', rows: screen }] : []),
      { title: 'จุดแดงแจ้งเตือน', rows: [
        this.onOff('ทั้งหมด', dots.all, v => set({ all: v })),
        dot('จดหมาย', 'mail'), dot('ประกาศ', 'news'), dot('ภารกิจพร้อมรับ', 'missions'), dot('เกาะลอยฟ้าและคลังเต็ม', 'island'),
        dot('ฮีโร่พร้อมพัฒนา', 'heroes'), dot('เช็กอินกิลด์', 'guild'),
      ] },
    ];
  }

  private fightRows(): Section[] {
    const key = (label: string, ...keys: string[]): Row => ({ kind: 'keys', label, keys });
    return [
      { title: 'การต่อสู้', rows: [
        this.one('speed', 'ความเร็วเมื่อเริ่มด่าน', [['×1', 1], ['×2', 2], ['×4', 4]]),
        this.flag('autoUlt', 'อัลติอัตโนมัติเมื่อเริ่มด่าน'),
        this.one('cutIn', 'ภาพฮีโร่ก่อนอัลติ', [['ทุกครั้ง', 'all'], ['ครั้งแรก', 'first'], ['ปิด', 'off']]),
        this.one('numbers', 'ตัวเลขดาเมจ', [['ทั้งหมด', 'all'], ['เฉพาะคริ', 'crit'], ['ปิด', 'off']]),
        this.flag('shake', 'จอสั่นและซูมเมื่อโจมตีหนัก'),
      ] },
      { title: 'อัญเชิญ', rows: [this.one('summon', 'ฉากเปิดสมุด', [['เต็ม', 'full'], ['ข้ามไปการ์ด', 'short']])] },
      ...(touchDevice() ? [] : [{ title: 'ปุ่มลัด', rows: [
        key('ใช้อัลติของฮีโร่', '1', '2', '3', '4', '5'), key('ดาบพันรอย', 'S', 'Space'), key('ตั้งศัตรูที่แตะไว้เป็นเป้าหลัก', 'F'), key('ยกเลิกเป้าหลัก', 'Esc'),
      ] }]),
    ];
  }

  private accountRows(): Section[] {
    const player = this.cloud.player();
    return [
      { title: 'โปรไฟล์', rows: [
        { kind: 'buttons', label: 'ชื่อเกาะ', value: this.account.islandName(), buttons: [{ label: 'เปลี่ยนชื่อ', run: () => this.edit() }] },
        { kind: 'buttons', label: 'รูปและกรอบ', portrait: true, buttons: [{ label: 'ตกแต่ง', run: () => this.dialog.set('look') }] },
      ] },
      ...(player ? [{ title: 'เล่นออนไลน์', rows: [
        { kind: 'buttons', label: 'เข้าเล่นในชื่อ', value: player.name, buttons: [{ label: this.leaving() ? 'กำลังออก…' : 'ออกจากระบบ', off: this.leaving(), run: () => void this.signOut() }] },
        { kind: 'buttons', label: 'เซฟบนเซิร์ฟเวอร์', hint: 'บันทึกเองหลังเล่นไม่กี่วินาที เปลี่ยนเครื่องแล้วเล่นต่อได้', value: this.saved(), buttons: [{ label: 'บันทึกตอนนี้', off: this.cloud.sync() === 'saving', run: () => void this.sendNow() }] },
      ] } satisfies Section] : []),
      { title: player ? 'สำรองเซฟ' : 'ย้ายเซฟไปเครื่องอื่น', rows: [
        { kind: 'buttons', label: 'ส่งออกเซฟ', hint: player ? 'เก็บสำเนาไว้เอง' : 'เซฟเก็บอยู่ในเบราว์เซอร์ของเครื่องนี้', buttons: [{ label: 'สร้างรหัส', run: () => void this.makeCode() }, { label: 'ดาวน์โหลดไฟล์', run: () => this.download() }] },
        { kind: 'buttons', label: 'นำเข้าเซฟ', hint: 'ใช้รหัสหรือไฟล์จากเครื่องอื่น', buttons: [{ label: 'ใส่รหัสหรือไฟล์', run: () => this.dialog.set('import') }] },
        ...(this.backup() ? [{ kind: 'buttons', label: 'เซฟก่อนหน้า', buttons: [{ label: 'ย้อนกลับ', run: () => this.undo() }] } satisfies Row] : []),
      ] },
    ];
  }

  private systemRows(): Section[] {
    return [
      { title: 'แก้ปัญหา', rows: [
        this.choice<BoardRenderer>('ตัววาดฉากต่อสู้', [['การ์ดจอ', 'pixi'], ['สำรอง', 'dom']], this.renderer(), v => { saveRenderer(v); this.renderer.set(v); }, { hint: 'ใช้สำรองเมื่อฉากต่อสู้ไม่ขึ้นหรือภาพเพี้ยน' }),
        { kind: 'buttons', label: 'คืนค่าเริ่มต้น', hint: 'เฉพาะการตั้งค่า เซฟเกมอยู่ครบ', buttons: [{ label: this.sure() ? 'กดอีกครั้งเพื่อยืนยัน' : 'คืนค่าทั้งหมด', run: () => this.reset() }] },
      ] },
      { title: 'ห้องทดสอบ', rows: [
        { kind: 'buttons', label: 'ห้องทดสอบท่า', hint: 'ลองท่าและสกิลกับหุ่นฝึก', buttons: [{ label: 'เปิดห้อง', link: '/sprite-lab' }] },
        { kind: 'buttons', label: 'ห้องทดลองต่อสู้', hint: 'ลองสู้ด่านไหนก็ได้ ไม่มีผลกับเซฟ', buttons: [{ label: 'เปิดห้อง', link: '/lab' }] },
        ...(this.access.isGm() ? [{ kind: 'buttons', label: 'คลังอาร์ตเกม', hint: 'สำหรับ GM', buttons: [{ label: 'เปิดคลัง', link: '/art-catalog' }] } satisfies Row] : []),
      ] },
    ];
  }

  private reset(): void {
    if (!this.sure()) {
      this.sure.set(true);
      setTimeout(() => this.sure.set(false), 4000);
      return;
    }
    this.sure.set(false);
    resetSettings();
    this.sound.reset();
    saveSkyFx(null); this.sky.set('auto');
    saveTitleMusic(true); this.titleMusic.set(true);
    saveRenderer('pixi'); this.renderer.set('pixi');
    this.flash('คืนค่าเริ่มต้นแล้ว');
  }

  // ---------------------------------------------------------------- account
  readonly dialog = signal<'name' | 'look' | 'code' | 'import' | null>(null);
  readonly max = ISLAND_NAME_MAX;
  readonly draft = signal('');
  readonly draftLength = computed(() => nameLength(normalizeIslandName(this.draft())));
  readonly draftError = computed(() => this.account.nameError(this.draft()));
  readonly lookTab = signal<'portrait' | 'frame'>('portrait');
  readonly portraits = [{ id: 'default', name: 'เกาะลอยฟ้า', src: smallArt('ui/eldervane/citadel.webp') }, ...HEROES.filter(h => HERO_ART[h.id]).map(h => ({ id: h.id, name: h.name.split(' ')[0], src: smallArt(HERO_ART[h.id].portrait) }))];
  readonly code = signal('');
  readonly copied = signal(false);
  readonly notice = signal('');
  private readonly backup = signal(this.account.hasBackup());

  private edit(): void { this.draft.set(this.account.islandName()); this.dialog.set('name'); }
  saveName(): void {
    if (!this.account.setName(this.draft())) return;
    this.dialog.set(null);
    this.flash('เปลี่ยนชื่อเกาะแล้ว');
  }

  private async makeCode(): Promise<void> {
    this.copied.set(false);
    this.code.set(await this.account.transferCode());
    this.dialog.set('code');
  }
  async copy(box: HTMLTextAreaElement): Promise<void> {
    try {
      await navigator.clipboard.writeText(this.code());
      this.copied.set(true);
    } catch {
      box.select();
      this.flash('คัดลอกอัตโนมัติไม่ได้ กดค้างที่รหัสแล้วคัดลอกเอง');
    }
  }
  private download(): void {
    const url = URL.createObjectURL(new Blob([this.account.fileText()], { type: 'application/json' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = this.account.fileName();
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    this.flash('ดาวน์โหลดไฟล์เซฟแล้ว');
  }
  imported(): void {
    this.dialog.set(null);
    this.backup.set(this.account.hasBackup());
    this.flash('นำเข้าเซฟแล้ว ยินดีต้อนรับกลับสู่เกาะ ' + this.account.islandName());
  }
  private undo(): void {
    if (!this.account.restoreBackup()) return;
    this.backup.set(false);
    this.flash('กลับไปใช้เซฟก่อนหน้าแล้ว');
  }

  readonly leaving = signal(false);
  private saved(): string {
    const at = this.cloud.savedAt();
    switch (this.cloud.sync()) {
      case 'saving': return 'กำลังบันทึก…';
      case 'waiting': return 'รอส่ง เก็บในเครื่องแล้ว';
      case 'saved': return at ? 'ล่าสุด ' + when(at) : 'ยังไม่มี';
    }
  }
  private async sendNow(): Promise<void> {
    await this.cloud.flush();
    this.flash(this.cloud.sync() === 'saved' ? 'บันทึกขึ้นเซิร์ฟเวอร์แล้ว' : 'ต่อเซิร์ฟเวอร์ไม่ได้ เซฟอยู่ในเครื่องแล้ว จะส่งให้เองเมื่อต่อได้');
  }
  private async signOut(): Promise<void> {
    this.leaving.set(true);
    const out = await this.cloud.logout();
    this.leaving.set(false);
    if (out) void this.router.navigateByUrl('/');
    else this.flash('ยังออกไม่ได้ เพราะส่งเซฟขึ้นเซิร์ฟเวอร์ไม่สำเร็จ ลองใหม่เมื่อต่อเน็ตได้');
  }

  private flash(msg: string): void {
    this.notice.set(msg);
    setTimeout(() => this.notice() === msg && this.notice.set(''), 3500);
  }
}
