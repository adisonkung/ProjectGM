import { SoundService } from '../../core/services/sound.service';
import { SOLAR_SKILLS } from '../../core/data/solar-oculus';
import { fxOffset } from '../../core/data/sprites';
import { By } from '@angular/platform-browser';
import { BoardComponent } from '../../battle/board/board.component';
import { ComponentFixture, TestBed, discardPeriodicTasks, fakeAsync, tick } from '@angular/core/testing';

import { provideRouter } from '@angular/router';
import { applyBuff } from '../../battle/engine/buffs';
import { JADECREST_SKILLS } from '../../core/data/jadecrest-guardian';
import { STATUS_EFFECTS } from '../../core/data/status-effects';
import { BattleComponent } from './battle.component';
import { BattleEngine, BattleEvent } from '../../battle/engine/battle-engine';

describe('BattleComponent', () => {
  let component: BattleComponent;
  let fixture: ComponentFixture<BattleComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [BattleComponent],
      providers: [provideRouter([])],
    })
    .compileComponents();

    fixture = TestBed.createComponent(BattleComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('clears the prayer on interrupt and both lance charge layers on Break', fakeAsync(() => {
    component.start();component.openMenu();
    const host=component as unknown as {engine:BattleEngine;handleEvents(events:BattleEvent[]):void};
    const boss=host.engine.units.find(u=>u.side==='enemy')!, hero=host.engine.units.find(u=>u.side==='ally')!;
    boss.sprite='enemy-aegis-sentinel.png';
    const active=()=>component.fx().filter(f=>f.owner===boss.id).map(f=>f.name);
    host.handleEvents([{type:'castStart',src:boss.id,skill:'aegis_guard',label:'S1',castTime:2.5,interruptible:true}]);
    expect(active()).toEqual(['ae12-call-back','ae12-call-front']);
    host.handleEvents([{type:'interrupt',src:hero.id,dst:boss.id,skill:'aegis_guard'}]);
    expect(active()).toEqual([]);
    host.handleEvents([{type:'castStart',src:boss.id,skill:'aegis_lance',label:'S3',castTime:3,interruptible:false}]);
    expect(active()).toEqual(['ae12-forge-back','ae12-forge-front']);
    host.handleEvents([{type:'broken',src:hero.id,dst:boss.id,skill:'aegis_lance'}]);
    expect(active()).toEqual([]);
    tick(2000);component.ngOnDestroy();discardPeriodicTasks();
  }));

  it('plays one Solar sound per volley and cuts the charge on Break', fakeAsync(() => {
    const play = spyOn(TestBed.inject(SoundService), 'play');
    component.start();
    component.openMenu();
    const host = component as unknown as {engine: BattleEngine; handleEvents(events: BattleEvent[]): void};
    const boss = host.engine.units.find(u => u.side === 'enemy')!;
    const hero = host.engine.units.find(u => u.side === 'ally')!;
    boss.sprite = 'enemy-solar-oculus.png';
    const def = SOLAR_SKILLS['solar_eclipse'];
    const src = boss.id, skill = def.id;
    const cells = [{r:0,c:3},{r:1,c:4},{r:2,c:4}];
    host.handleEvents([
      {type:'monsterGround', src, skill:'solar_seals', cells, fx:'so12-seal-front', warning:true},
      {type:'monsterGround', src, skill:'solar_seals', cells, fx:'so12-noon-front'},
      {type:'monsterBeam', src, skill:'solar_sweep', lane:0, fx:'so12-rod', emitterFx:'so12-lens', groundFx:'so12-furrow-front', durationMs:650},
      {type:'monsterGround', src, skill, cells, fx:'so12-sentence-front'},
      {type:'monsterGround', src, skill, cells:[], fx:'so12-sentence-front'},
      {type:'castStart', src, skill:def.name, label:def.label, castTime:3, interruptible:false},
    ]);
    expect(component.fx().some(f => f.name === 'so12-eclipse-back')).toBeTrue();
    const charging = play.calls.mostRecent().args[1]!;
    expect(charging.aborted).toBeFalse();
    host.handleEvents([{type:'broken', src:hero.id, dst:src, skill}]);
    expect(charging.aborted).toBeTrue();
    expect(component.fx().some(f => f.name === 'so12-eclipse-back')).toBeFalse();
    expect(play.calls.allArgs().map(args => args[0])).toEqual([
      'solar-mark','solar-seal','solar-beam','solar-judgement','solar-eclipse','solar-break',
    ]);
    expect(play.calls.mostRecent().args[1]!.aborted).toBeFalse();
    tick(3500);
    component.ngOnDestroy();
    discardPeriodicTasks();
  }));

  it('keeps the Break pose through same-batch and later hits, and resolves the shield FX anchor/facing', fakeAsync(() => {
    component.start();component.openMenu();
    const host=component as unknown as {engine:BattleEngine;handleEvents(events:BattleEvent[]):void;snapshot():void};
    const boss=host.engine.units.find(u=>u.side==='enemy')!, hero=host.engine.units.find(u=>u.side==='ally')!;
    boss.sprite='enemy-aegis-sentinel.png';applyBuff(boss,STATUS_EFFECTS['broken'],hero.id);
    const hit:BattleEvent={type:'damage',dst:boss.id,amount:1,crit:false,blocked:0};
    host.handleEvents([{type:'broken',src:hero.id,dst:boss.id,skill:'aegis_judgement'},hit]);
    const key=component.anims()[boss.id].key;
    expect(component.anims()[boss.id].castClip).toBe('broken');
    host.handleEvents([hit]);expect(component.anims()[boss.id].key).toBe(key);
    host.snapshot();const core=component.fx().find(f=>f.name==='ae-core')!;
    expect(core.offset).toEqual(fxOffset('ae-core', boss.sprite));expect(core.flip).toBeTrue();
    tick(2000);component.ngOnDestroy();discardPeriodicTasks();
  }));
  it('keeps a monster cast pose when its committed leap emits movement', fakeAsync(() => {
    component.start();component.openMenu();
    const host=component as unknown as {engine:BattleEngine;handleEvents(events:BattleEvent[]):void};
    const boss=host.engine.units.find(u=>u.side==='enemy')!;
    boss.sprite='enemy-jadecrest-guardian.png';
    const def=JADECREST_SKILLS['jadecrest_pounce'];boss.castSkills=[{def,cd:0}];
    boss.casting={def,left:1.8,target:null,token:1,nextProgress:.1,breakDamage:0};
    host.handleEvents([{type:'castStart',src:boss.id,skill:def.name,label:def.label,castTime:1.8,interruptible:false}]);
    const key=component.anims()[boss.id].key;
    host.handleEvents([{type:'move',src:boss.id}]);
    expect(component.anims()[boss.id].anim).toBe('cast');expect(component.anims()[boss.id].key).toBe(key);
    tick(2000);component.ngOnDestroy();discardPeriodicTasks();
  }));

  it('pins a landing warning to its committed world cell while the caster is still travelling',fakeAsync(()=>{
    component.start();component.openMenu();
    const host=component as unknown as {engine:BattleEngine;handleEvents(events:BattleEvent[]):void};
    const boss=host.engine.units.find(u=>u.side==='enemy')!;
    boss.pos={r:2,c:4};boss.x=host.engine.formation.originPosition+11;boss.y=1;
    host.handleEvents([{type:'monsterGround',src:boss.id,skill:'jadecrest_pounce',cells:[{r:2,c:4}],fx:'jc12-target-front',durationMs:600,warning:true}]);
    const ring=component.fx().find(f=>f.name==='jc12-target-front')!;
    expect(ring.r).toBe(2);expect(ring.c).toBe(host.engine.formation.originPosition+4-host.engine.cameraX);
    expect(ring.follow).toBeUndefined();
    tick(2000);component.ngOnDestroy();discardPeriodicTasks();
  }));

  it('opens the doors of judgement on the warned cells, not on the actor',fakeAsync(()=>{
    component.start();component.openMenu();
    const host=component as unknown as{engine:BattleEngine;handleEvents(events:BattleEvent[]):void};
    const boss=host.engine.units.find(u=>u.side==='enemy')!;
    boss.sprite='enemy-aegis-sentinel.png';boss.pos={r:2,c:11};boss.x=host.engine.formation.originPosition+11;boss.y=2;
    boss.footprint={cols:4,rows:2,anchorC:2,anchorR:1};boss.actionFacing={left:true};
    host.handleEvents([{type:'castStart',src:boss.id,skill:'aegis_judgement',label:'S2',castTime:1.8,interruptible:false}]);
    const zone=component.zones().find(z=>z.kind==='telegraph')!;
    expect(zone.c).toBe(6+host.engine.formation.originPosition-host.engine.cameraX);expect(zone.w).toBe(3);
    host.handleEvents([{type:'skillActivated',src:boss.id,skill:'aegis_judgement',name:'S2',targets:[]}]);
    const gate=component.fx().find(f=>f.name==='ae12-doors-back')!;
    expect(component.anims()[boss.id]).toEqual(jasmine.objectContaining({ castClip: 'judgement', castTime: 0 }));
    expect(gate.c).toBe(zone.c+1);
    expect(gate.follow).toBeUndefined();
    expect(gate.under).toBeTrue();
    const front=component.fx().find(f=>f.name==='ae12-doors-front')!;expect([front.c,front.r]).toEqual([gate.c,gate.r]);expect(front.under).toBeFalse();
    tick(2000);component.ngOnDestroy();discardPeriodicTasks();
  }));

  it('recoils Aegis art without moving its grid body or heroes and follows the tip with the beam',fakeAsync(()=>{
    component.start();component.openMenu();
    const host=component as unknown as{engine:BattleEngine;handleEvents(events:BattleEvent[]):void;snapshot():void};
    const boss=host.engine.units.find(u=>u.side==='enemy')!;
    boss.sprite='enemy-aegis-sentinel.png';boss.pos={r:2,c:11};boss.x=host.engine.formation.originPosition+11;boss.y=2;
    boss.actionFacing={left:true};const x=boss.x,cell={...boss.pos},t=host.engine.time;
    const heroCells=host.engine.units.filter(u=>u.side==='ally').map(u=>({...u.pos}));
    host.snapshot();const front=component.views().find(u=>u.id===boss.id)!.c;
    host.handleEvents([{type:'skillActivated',src:boss.id,skill:'aegis_lance',name:'S3',targets:[]}]);
    host.engine.time=t+.4;host.snapshot();
    expect(component.views().find(u=>u.id===boss.id)!.c-front).toBeCloseTo(2);
    const beam=component.fx().find(f=>f.name==='ae12-river-front')!;
    expect(beam.follow).toBe(boss.id);const width=beam.stretch!;
    expect(component.anims()[boss.id].castClip).toBe('lance_firing');
    host.engine.time=t+2.9;host.snapshot();expect(component.anims()[boss.id].anim).toBe('walk');
    expect(component.fx().find(f=>f.id===beam.id)!.stretch!).toBeLessThan(width);
    host.engine.time=t+3.3;host.snapshot();expect(component.views().find(u=>u.id===boss.id)!.c).toBeCloseTo(front);
    expect(boss.x).toBe(x);expect(boss.pos).toEqual(cell);
    expect(host.engine.units.filter(u=>u.side==='ally').map(u=>u.pos)).toEqual(heroCells);
    tick(4000);component.ngOnDestroy();discardPeriodicTasks();
  }));

  it('shows the placement board before the battle starts', () => {
    expect(component).toBeTruthy();
    const el: HTMLElement = fixture.nativeElement;
    expect(el.querySelector('app-placement')).not.toBeNull();
    expect(el.querySelector('app-board')).toBeNull();
  });

  it('switches to the battle board after start', () => {
    component.start();
    fixture.detectChanges();
    const el: HTMLElement = fixture.nativeElement;
    expect(el.querySelector('app-board')).not.toBeNull();
    component.ngOnDestroy();
  });

  it('battle screen: wave panel + clock on top, one speed button cycling x1/x2/x4, party inside the field', () => {
    component.viewport.set({width: 820, height: 500});
    component.start();
    fixture.detectChanges();
    const el: HTMLElement = fixture.nativeElement;
    expect(el.querySelector('.screen .hud-top .wave-panel')).not.toBeNull();
    expect(el.querySelector('.screen .hud-top .clock')).not.toBeNull();
    expect(el.querySelector('.screen app-party-bar.party-in .auto')).not.toBeNull();
    expect(el.querySelectorAll('.hud-right .hud-btn').length).toBe(2);
    const spd = el.querySelector<HTMLButtonElement>('.hud-btn.spd')!;
    expect(spd.textContent).toContain('x1');
    spd.click(); fixture.detectChanges();
    expect(component.speed()).toBe(2);
    spd.click(); spd.click(); fixture.detectChanges();
    expect(component.speed()).toBe(1);
    component.ngOnDestroy();
  });

  it('settings popup pauses the fight: resume / restart / exit to placement', () => {
    component.start();
    fixture.detectChanges();
    const el: HTMLElement = fixture.nativeElement;
    component.openMenu();
    fixture.detectChanges();
    expect(component.paused()).toBeTrue();
    const btns = [...el.querySelectorAll<HTMLButtonElement>('.menu button')].map(b => b.textContent!.trim());
    expect(btns.some(t => t.includes('เล่นต่อ'))).toBeTrue();
    expect(btns.some(t => t.includes('เริ่มใหม่'))).toBeTrue();
    expect(btns.some(t => t.includes('ออกจากด่าน'))).toBeTrue();
    // paused: the engine clock does not advance
    const t0 = component.time();
    (component as unknown as { tick(): void }).tick();
    expect(component.time()).toBe(t0);
    component.resume();
    expect(component.paused()).toBeFalse();
    expect(component.menuOpen()).toBeFalse();
    component.openMenu();
    const enter = spyOn(component, 'enter');
    component.restart();
    expect(enter).toHaveBeenCalledTimes(1);
    expect(component.running()).toBeFalse();
    expect(component.paused()).toBeFalse();
    expect(component.time()).toBe(0);
    component.openMenu();
    component.exitStage();
    fixture.detectChanges();
    expect(component.running()).toBeFalse();
    expect(el.querySelector('app-placement')).not.toBeNull();
    component.ngOnDestroy();
  });

  it('stage end: a short outro on the battle screen before the result popup', fakeAsync(() => {
    component.start();
    component.setSpeed(4);
    component.fx.set([{id:99999,r:1,c:5,name:'vn-ult-phantom-1',angle:0,owner:99999,managed:true}]);
    const step = () => (component as unknown as { tick(): void }).tick();
    for (let i = 0; i < 6000 && !component.ending(); i++) step();
    expect(component.ending()).toBeTrue();
    expect(component.fx().some(f=>f.owner===99999)).toBeFalse();
    expect(component.result()).toBeNull();
    expect(component.outcome()).not.toBeNull(); // rewards already granted
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.overlay')).toBeNull();
    // Combat is over: death clips must finish instead of freezing on the final simulation snapshot.
    const board=fixture.debugElement.query(By.directive(BoardComponent)).componentInstance as BoardComponent;
    expect(board.gameTime()).toBeUndefined();
    tick(BattleComponent.OUTRO_MS + 10);
    fixture.detectChanges();
    expect(component.ending()).toBeFalse();
    expect(component.result()).not.toBeNull();
    expect(fixture.nativeElement.querySelector('.overlay .result-card')).not.toBeNull();
    discardPeriodicTasks();
    component.ngOnDestroy();
  }));

  it('ground FX retain the cast cell after target death; immunity does not show Bind, successful Root does', fakeAsync(() => {
    component.start();
    component.openMenu();
    const host = component as unknown as { engine: BattleEngine; handleEvents(events: BattleEvent[]): void };
    const engine = host.engine;
    const caster = engine.units.find(u => u.side === 'ally')!;
    const target = engine.units.find(u => u.side === 'enemy')!;
    caster.sprite = 'hero-mirelle.png'; caster.pos = { r: 1, c: 5 };
    target.pos = { r: 1, c: 9 };
    host.handleEvents([{ type: 'cast', src: caster.id, dst: target.id, kind: 'skill2', skill: 'Glassbind' }]);
    // The original target moved and died during the cast. Engine AoE uses its captured cast-start cell.
    target.pos = { r: 2, c: 12 }; target.alive = false;
    host.handleEvents([{ type: 'animEvent', src: caster.id, kind: 'skill2', event: 'VFX_SPAWN', name: 'GLASSBIND_VFX' }]);
    const main = component.fx().find(f => f.name === 'mf5-s2-cage-front')!;
    expect(main.r).toBe(1.5);
    expect(main.c).toBe(9.5 + engine.formation.originPosition - engine.cameraX);
    host.handleEvents([{ type: 'immune', src: caster.id, dst: target.id, skill: 'Root' }]);
    expect(component.fx().some(f => f.name === 'mf5-s2-cuff')).toBeFalse();
    target.alive = true;
    host.handleEvents([{ type: 'buff', src: caster.id, dst: target.id, buff: 'root', name: 'Root', refreshed: false }]);
    expect(component.fx().filter(f => f.name === 'mf5-s2-cuff').length).toBe(1);
    tick(2000);
    component.ngOnDestroy();
    discardPeriodicTasks();
  }));

  it('keeps Mordrienne ground effects upright against targets in other lanes', fakeAsync(() => {
    component.start();
    component.openMenu();
    const host = component as unknown as { engine: BattleEngine; handleEvents(events: BattleEvent[]): void };
    const caster = host.engine.units.find(u => u.side === 'ally')!;
    const target = host.engine.units.find(u => u.side === 'enemy')!;
    caster.sprite = 'hero-mordrienne.png';
    caster.pos = { r: 0, c: 5 };
    target.pos = { r: 2, c: 9 };
    const source = { src: caster.id, dst: target.id };
    host.handleEvents([
      { ...source, type: 'cast', kind: 'skill2', skill: 'Cinderbind Hex' },
      { ...source, type: 'animEvent', kind: 'skill2', event: 'VFX_SPAWN', name: 'HEX_SPAWN', index: 0 },
      { ...source, type: 'animEvent', kind: 'skill2', event: 'CHARGE_START', name: 'HEX_LOOP' },
      { ...source, type: 'animEvent', kind: 'skill2', event: 'VFX_SPAWN', name: 'HEX_BURST', index: 1 },
      { ...source, type: 'cast', kind: 'ult', skill: 'House of Ashes' },
      { ...source, type: 'animEvent', kind: 'ult', event: 'VFX_SPAWN', name: 'CASTLE_RISE' },
      { type: 'FIELD_STARTED', fieldId: 1, src: caster.id, at: target.pos, area: 'ADJACENT_8', duration: 6 },
    ]);
    for (const name of ['mo6-s2-eye', 'mo6-s2-gaze-back', 'mo6-s2-gaze-front', 'mo9-ult-rise-back', 'mo9-ult-rise-front', 'mo9-ult-hold-back', 'mo9-ult-hold-front']) {
      expect(component.fx().find(f => f.name === name)?.angle).withContext(name).toBe(0);
    }
    component.ngOnDestroy();
    discardPeriodicTasks();
  }));

  it('cleans all pending/lingering execution layers on cancel, death, interrupt, normal end and wave transitions', fakeAsync(() => {
    component.start();component.openMenu();
    const host=component as unknown as {engine:BattleEngine;handleEvents(events:BattleEvent[]):void};
    const caster=host.engine.units.find(u=>u.side==='ally')!, target=host.engine.units.find(u=>u.side==='enemy')!;
    caster.sprite='hero-vaelric.png';
    const cast:BattleEvent={type:'cast',src:caster.id,dst:target.id,kind:'ult',skill:'Funeral of a Thousand Cuts'};
    const endings:BattleEvent[]=[
      {type:'castCancel',src:caster.id,skill:'ult',reason:'phase'},
      {type:'death',dst:caster.id},{type:'interrupt',src:target.id,dst:caster.id,skill:'interrupt'},
      {type:'ADVANCE_STARTED',from:0,to:1,duration:1}, {type:'REGROUP_STARTED',heroes:[caster.id]},
    ];
    for(const end of endings) {
      host.handleEvents([cast]);expect(component.fx().filter(f=>f.owner===caster.id).length).toBe(27);
      host.handleEvents([end]);expect(component.fx().filter(f=>f.owner===caster.id)).toEqual([]);
    }
    host.handleEvents([cast]);
    host.handleEvents([{type:'animEvent',src:caster.id,kind:'ult',event:'ANIMATION_END',name:'ULT_END'}]);
    expect(component.fx().every(f=>!!f.track)).toBeTrue();expect(component.fx().length).toBe(27);
    component.onFxFinished(component.fx().map(f=>f.id));expect(component.fx()).toEqual([]);
    host.handleEvents([cast]);component.exitStage();expect(component.fx()).toEqual([]);
    tick(5000);component.ngOnDestroy();discardPeriodicTasks();
  }));

  it('field events own the managed loop and only natural expiry produces the visual shatter', fakeAsync(() => {
    component.start(); component.openMenu();
    const host = component as unknown as { engine: BattleEngine; handleEvents(events: BattleEvent[]): void };
    const caster = host.engine.units.find(u => u.side === 'ally')!;
    caster.sprite = 'hero-mirelle.png';
    const base = { fieldId: 1, src: caster.id, at: { r: 1, c: 9 }, area: 'ADJACENT_8' as const, duration: 6 };
    host.handleEvents([{ ...base, type: 'FIELD_STARTED' }]);
    expect(component.fx().some(f => f.name === 'mf8-ult-rise-front' && !f.loop && f.managed)).toBeTrue();
    host.handleEvents([{ ...base, type: 'FIELD_ENDED', reason: 'SOURCE_DIED' }]);
    expect(component.fx()).toEqual([]);
    host.handleEvents([{ ...base, fieldId: 2, type: 'FIELD_STARTED' }]);
    host.handleEvents([{ ...base, fieldId: 2, type: 'FIELD_ENDED', reason: 'EXPIRED' }]);
    expect(component.fx().map(f => f.name)).toEqual(['mf8-ult-shatter-front', 'mf8-ult-shatter-back']);
    expect(component.floats().some(f => f.kind === 'dmg')).toBeFalse();
    component.ngOnDestroy(); discardPeriodicTasks();
  }));
});
