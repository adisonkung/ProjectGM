// Real Desktop lab/status playback in an isolated save. Freeze JS time for reproducible VFX screenshots.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const out='docs/reviews/han-stone-vfx';
const before=process.env.HAN_BEFORE==='1';
(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',headless:true,args:['--no-sandbox','--enable-unsafe-swiftshader']});
 try{
  const page=await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:2});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  const base=process.env.HAN_TEST_URL||'http://localhost:4200';
  await page.goto(base);await page.waitForURL('**/welcome');await page.waitForTimeout(2000);await page.locator('#isle-name').fill('HanStone');await page.locator('button[type=submit]').click();await page.waitForURL('**/home');
  await page.goto(`${base}/sprite-lab?hero=han&render=pixi${before?'&combat=1':''}`);await page.locator('app-sprite-lab').waitFor();await page.waitForTimeout(1800);
  // Warm the main and status assets before measuring the visible phases.
  await page.evaluate(()=>ng.getComponent(document.querySelector('app-sprite-lab')).play('ult'));await page.waitForTimeout(2500);
  await page.evaluate(()=>ng.getComponent(document.querySelector('app-sprite-lab')).play('idle'));await page.waitForTimeout(100);
  await page.clock.install();await page.clock.pauseAt(await page.evaluate(()=>Date.now()+5000));
  async function play(action){await page.evaluate(a=>{const c=ng.getComponent(document.querySelector('app-sprite-lab'));c.speed.set(1);c.loop.set(false);c.play(a)},action)}
  const captures=[];
  async function capture(name,t){
   const state=await page.evaluate(()=>{const c=ng.getComponent(document.querySelector('app-sprite-lab')),b=ng.getComponent(document.querySelector('app-board'));return{pixi:b.pixiLive(),fx:c.fx().map(f=>f.name),statuses:(c.reviewStatuses()[1]||[]).map(s=>s.id)}});
   const rect=await page.locator('.stage').boundingBox(),scroll=await page.evaluate(()=>({x:scrollX,y:scrollY}));
   await page.screenshot({fullPage:true,clip:{...rect,x:rect.x+scroll.x,y:rect.y+scroll.y},path:`${out}/${name}.jpg`,type:'jpeg',quality:90});
   captures.push({name,seconds:t,...state});return state;
  }
  await play('skill2');await page.clock.runFor(2000);const s2=await capture(before?'before-s2':'s2-rocks',2);
  if(!before){
   assert(s2.pixi);assert(s2.fx.includes('hn-s2-aura'));assert(s2.statuses.includes('iron_body'));
   await page.clock.runFor(3900);assert((await capture('s2-late',5.9)).fx.includes('hn-s2-aura'));
   await page.clock.runFor(750);assert(!(await capture('s2-ended',6.65)).fx.includes('hn-s2-aura'));
  }
  await play('ult');await page.clock.runFor(1300);const main=await capture(before?'before-ult':'ult-main',1.3);
  if(!before){
   assert(main.fx.includes('hn-ult-mountain'));assert(main.statuses.includes('unshakable_mountain'));
   await page.clock.runFor(1100);assert((await capture('ult-guard',2.4)).fx.includes('hn-ult-aura'));
   await page.clock.runFor(4100);assert((await capture('ult-late',6.5)).fx.includes('hn-ult-aura'));
   await page.clock.runFor(650);assert(!(await capture('ult-ended',7.15)).fx.includes('hn-ult-aura'));
   await play('skill2');await page.clock.runFor(1200);await play('idle');await page.clock.runFor(100);
   const reset=await capture('cancelled',.1);assert(!reset.fx.some(n=>n==='hn-s2-aura'||n==='hn-ult-aura'));
   assert.deepEqual(errors,[]);
   fs.writeFileSync(`${out}/browser-report.json`,JSON.stringify({viewport:'1440x1000 DPR2',errors,captures},null,2));
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
