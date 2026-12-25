import { approvedMonsterScale } from './monster-display-sizes';
import { bossPoint } from './boss-presentation-scale';
import type { FxDef, SheetDef } from './sprites';

const visualScale = approvedMonsterScale('enemy-jadecrest-guardian.png');
const anchorRatio = visualScale / 1.25;
const crouch = { durationMs: 1200, alpha: [[0,0],[120,1],[1110,1],[1200,0]] as [number,number][] };
// Front and rear paws separate as the tiger rears; the light stays on them until the frame in which they come down.
// These offsets follow the actor in cell percentages, including when mirrored.
const pawCharge = (rear: boolean) => ({
  durationMs: 1300,
  alpha: [[0,0],[485,0],[695,.85],[1235,1],[1300,0]] as [number,number][],
  motion: (rear
    ? [[470,38,-26],[600,8,-203],[775,53,-295],[1235,53,-295],[1250,109,10]]
    : [[470,166,-26],[600,159,-203],[775,158,-309],[1235,158,-309],[1250,204,10]]) as [number,number,number][],
});
const pawLight: FxDef = { file:'fx-jadecrest-s1-gather.png',frames:36,w:108,h:108,frameMs:1300/36,
  at:'self',fitCells:1.26,attach:true };
const flightFrames = 14;
export const JADECREST_PRESENTATION: Partial<SheetDef> = {
  displayScale: visualScale, pixelated: true, hitFlashStrength: .3, preloadFx: ['jc-contact','jc12-struck','jc12-target-front'],
  anchors: { mouth: bossPoint([165,-196.8125], anchorRatio), roarCharge: bossPoint([131.25,-150.5625], anchorRatio), jadeCore: bossPoint([-12.5,-150.5625], anchorRatio) },
  statusFx: { broken: { loop: 'jc-core' }, jade_fury: { start: 'jc12-fury-on-front', loop: 'jc12-fury-front', end: 'jc12-fury-off-front' },
    jade_dread: { start: 'jc12-dread-on-front', loop: 'jc12-dread-front', end: 'jc12-dread-off-front' } }, deathFx: 'jc-death', attackFx: ['jc-claw'],
  monsterFx: {
    stomp: { cast: ['jc12-mark-back', 'jc12-mark-front','jc12-paw-near','jc12-paw-far'], activate: ['jc12-slam-back', 'jc12-slam-front'], tracks: {
      'jc12-paw-near': pawCharge(false), 'jc12-paw-far': pawCharge(true),
    } },
    pounce: { cast: ['jc12-crouch-back', 'jc12-crouch-front','jc12-trail'], activate: ['jc12-land-back', 'jc12-land-front'], tracks: {
      'jc12-crouch-back': crouch, 'jc12-crouch-front': crouch, 'jc12-trail': { durationMs: 1800, alpha: [[0,0],[1200,0],[1260,1],[1720,1],[1800,0]],
        frames: Array.from({length:flightFrames},(_,i)=>[1200+i*600/flightFrames,i] as [number,number]),
        motion: Array.from({length:flightFrames+1},(_,i)=>{
          const u=i/flightFrames;
          return [1200+600*u,0,-450*u*(1-u)] as [number,number,number];
        }),
      },
    } },
    roar: { cast: ['jc12-breath-back', 'jc12-breath-front'], activate: ['jc12-roar-back', 'jc12-roar-front'] },
  },
};
export const JADECREST_FX: Record<string,FxDef> = {
  'jc-pounce-warning': {file:'fx-jadecrest-s2-warning.png',frames:24,w:216,h:112,frameMs:25,repeat:2,
    at:'target',fitCells:2.6,pivot:[.5,.5],dy:27.25,attach:false,layer:'under'},
  'jc-charge-under': { file:'fx-jadecrest-charge-under.png',frames:48,w:320,h:240,frameMs:1600/48,
    at:'self',fitCells:5.8,pivot:[.5,260/384],dy:27.25,attach:false,layer:'under' },
  'jc-charge-front': { file:'fx-jadecrest-charge-front.png',frames:48,w:320,h:240,frameMs:1600/48,
    at:'self',fitCells:5.8,pivot:[.5,260/384],dy:27.25,attach:false },
  'jc-s1-near': pawLight, 'jc-s1-far': pawLight,
  'jc-s1-paw': { file:'fx-jadecrest-s1-paw.png',frames:8,w:166,h:166,frameMs:30,
    at:'self',groundFromBodyFront:true,dx:16,dy:25,fitCells:2.15,attach:false },
  'jc-s1-front': { file:'fx-jadecrest-s1-front.png',frames:24,w:384,h:304,frameMs:800/24,
    at:'self',groundArea:'FRONT_RECT_2X3',groundFromBodyFront:true,dy:32,fitCells:4.15,pivot:[.5,224/304],attach:false,layer:'under' },
  'jc-s2-trail': { file:'fx-jadecrest-s2-trail.png',frames:24,w:320,h:170,frameMs:25,
    at:'self',fitCells:4.1,pivot:[.95,.5],dy:bossPoint([0,-113.0625],anchorRatio)[1],attach:true,followFacing:true,layer:'under' },
  'jc-s2-land': { file:'fx-jadecrest-s2-land.png',frames:32,w:480,h:360,frameMs:25,
    at:'self',fitCells:9.35,pivot:[.5,258/360],dy:27.25,attach:false,layer:'under' },
  'jc-s2-rim': { file:'fx-jadecrest-s2-rim.png',frames:32,w:480,h:360,frameMs:25,
    at:'self',fitCells:9.35,pivot:[.5,258/360],dy:27.25,attach:false },
  'jc-s2-ripple': { file:'fx-jadecrest-s2-ripple.png',frames:32,w:432,h:184,frameMs:25,
    at:'self',fitCells:8.35,pivot:[.5,.5],dy:27.25,attach:false,layer:'under',blend:'add' },
  'jc-s3-charge': { file:'fx-jadecrest-s3-charge.png',frames:48,w:192,h:192,frameMs:1600/48,
    at:'self',anchor:'roarCharge',fitCells:1.8,attach:true },
  'jc-s3-wave': { file:'fx-jadecrest-s3-wave.png',frames:48,w:512,h:464,frameMs:22.5,
    at:'self',anchor:'mouth',fitCells:6.35,pivot:[49/512,182/464],attach:false },
  'jc-contact': { file:'fx-jadecrest-hit.png',frames:10,w:104,h:104,frameMs:32,
    at:'target',fitCells:1.3,dy:-30,blend:'add' },
  'jc-claw': { file:'fx-jadecrest-hit.png',frames:10,w:104,h:104,frameMs:28,
    at:'self',dx:198 * visualScale / 1.8,dy:bossPoint([0,-25.5625],anchorRatio)[1],delayMs:380,fitCells:.65,blend:'add' },
  'jc-core': { file: 'fx-jadecrest-break.png',frames: 8,w: 160,h: 160,frameMs: 100,
    at: 'self',anchor: 'jadeCore',fitCells: 1.6,attach: true,blend: 'add' },
  'jc-death': { file: 'fx-jadecrest-death.png',frames: 8,w: 240,h: 260,frameMs: 130,
    at: 'self',dy: bossPoint([0,-63.0625], anchorRatio)[1],delayMs: 950,fitCells: 2.4,attach: true },
};
