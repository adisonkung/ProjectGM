import { guardianPose, AEGIS_BEAM_MOTION } from './guardian-motion';
import { FX, SHEETS } from '../../core/data/sprites';
import { fxLength, fxPoseAt } from './fx-clip';
import { AEGIS_SKILLS } from '../../core/data/aegis-sentinel';

describe('guardian art offset and beam recoil',()=>{
 it('moves only the two requested guardian sprites one cell forward',()=>{
  expect(guardianPose('enemy-aegis-sentinel.png').forward).toBe(1);
  expect(guardianPose('enemy-jadecrest-guardian.png').forward).toBe(1);
  expect(guardianPose('enemy-solar-oculus.png').forward).toBe(0);
 });
 it('recoils exactly two cells, holds throughout the full beam and walks back continuously',()=>{
  const m=AEGIS_BEAM_MOTION;
  expect(guardianPose('enemy-aegis-sentinel.png',0).forward).toBe(1);
  for(const t of [.16,.7,1.5,2.54])expect(guardianPose('enemy-aegis-sentinel.png',t)).toEqual({forward:-1,walking:false});
  expect(guardianPose('enemy-aegis-sentinel.png',2.9).walking).toBeTrue();
  expect(guardianPose('enemy-aegis-sentinel.png',m.returnUntil)).toEqual({forward:1,walking:false});
  for(const t of [m.recoil,m.holdUntil,m.returnUntil])expect(Math.abs(guardianPose('enemy-aegis-sentinel.png',t-.00001).forward-guardianPose('enemy-aegis-sentinel.png',t+.00001).forward)).toBeLessThan(.001);
 });
 it('finishes each charge on the activation clock, including the delayed lance light',()=>{
  const clips=SHEETS['enemy-aegis-sentinel.png'].monsterFx!;
  for(const id of ['aegis_guard','aegis_judgement','aegis_lance']){
   const skill=AEGIS_SKILLS[id], clip=clips[skill.clip!];
   expect(clip.cast!.length).toBeGreaterThan(0);
   for(const key of clip.cast!){
    const fx=FX[key], track=clip.tracks?.[key];
    expect(fxLength(fx)).withContext(key).toBeCloseTo(skill.castTime,5);
    if (track) expect(track.durationMs).toBeCloseTo(skill.castTime*1000,5);
    expect(fxPoseAt(fx,skill.castTime-.1,false,track).visible).toBeTrue();
    expect(fxPoseAt(fx,skill.castTime,false,track).done).toBeTrue();
   }
  }
 });
 it('lets a status stand only when it has finished rising, for every boss drawn that way',()=>{
  const seen:string[]=[];
  for(const sheet of Object.values(SHEETS))for(const [status,fx] of Object.entries(sheet.statusFx??{})){
   if(!fx.start||!fx.end||!FX[fx.loop].pair)continue;
   if(!/^(aw11|et1[01]|sh11|ae12|jc12)-/.test(fx.loop))continue;
   seen.push(status);
   for(const name of [fx.loop,FX[fx.loop].pair!])expect(FX[name].delayMs).withContext(name).toBeCloseTo(fxLength(FX[fx.start])*1000,3);
  }
  expect(seen).toEqual(jasmine.arrayWithExactContents(['alpha_pack_command','root','root','bark_guard','aegis_guard','jade_fury','jade_dread']));
 });
 it('starts and settles the two-cell return gently',()=>{
  const m=AEGIS_BEAM_MOTION;
  const at=(t:number)=>guardianPose('enemy-aegis-sentinel.png',m.holdUntil+t*(m.returnUntil-m.holdUntil)).forward;
  expect(at(.1)).toBeLessThan(-.9);
  expect(at(.5)).toBeCloseTo(0);
  expect(at(.9)).toBeGreaterThan(.9);
 });
 it('keeps the beam, muzzle, held firing pose and recovery on the same release clock',()=>{
  for(const name of SHEETS['enemy-aegis-sentinel.png'].monsterFx!['lance'].activate!){
   expect(fxLength(FX[name])).withContext(name).toBeLessThanOrEqual(AEGIS_BEAM_MOTION.holdUntil);
   expect(fxLength(FX[name])).withContext(name).toBeGreaterThan(AEGIS_BEAM_MOTION.holdUntil-.2);
   expect(FX[name].attach).withContext(name).toBeTrue();
  }
  expect(SHEETS['enemy-aegis-sentinel.png'].casts!['lance_firing'].ms).toBe(2550);
  expect(AEGIS_SKILLS['aegis_lance'].recovery).toBe(AEGIS_BEAM_MOTION.returnUntil);
 });
});
