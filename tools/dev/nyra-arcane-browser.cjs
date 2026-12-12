// Isolated actual-engine Desktop captures. Clear native warmup timers before installing a controlled clock.
const {chromium}=require('playwright');const fs=require('node:fs');const assert=require('node:assert/strict');
const out='docs/reviews/nyra-arcane-vfx', before=process.env.NYRA_BEFORE==='1';
(async()=>{const browser=await chromium.launch({executablePath:'/usr/bin/chromium',headless:true,args:['--no-sandbox','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:2});const errors=[];page.on('pageerror',e=>errors.push(e.message));const base=process.env.NYRA_TEST_URL||'http://localhost:4200';
 await page.goto(base);await page.waitForURL('**/welcome');await page.waitForTimeout(1500);await page.locator('#isle-name').fill('NyraVFX');await page.locator('button[type=submit]').click();await page.waitForURL('**/home');
 await page.goto(`${base}/sprite-lab?hero=nyra&render=pixi&combat=1&formation=square&distance=3`);await page.locator('app-sprite-lab').waitFor();await page.waitForTimeout(1500);
 await page.evaluate(()=>ng.getComponent(document.querySelector('app-sprite-lab')).play('ult'));await page.waitForTimeout(3000);await page.evaluate(()=>ng.getComponent(document.querySelector('app-sprite-lab')).play('idle'));await page.waitForTimeout(100);
 await page.clock.install();await page.clock.pauseAt(await page.evaluate(()=>Date.now()+5000));
 const captures=[];
 async function play(a){await page.evaluate(a=>{const c=ng.getComponent(document.querySelector('app-sprite-lab'));c.speed.set(1);c.loop.set(false);c.play(a)},a)}
 async function capture(name,t){const state=await page.evaluate(()=>{const c=ng.getComponent(document.querySelector('app-sprite-lab')),b=ng.getComponent(document.querySelector('app-board'));return {pixi:b.pixiLive(),fx:c.fx().map(f=>f.name),log:c.log().map(l=>l.text),visible:[...b.pixi.fxs.values()].filter(f=>f.sprite.visible).map(f=>f.name)}});
 const r=await page.locator('.stage').boundingBox(),s=await page.evaluate(()=>({x:scrollX,y:scrollY}));await page.screenshot({fullPage:true,clip:{...r,x:r.x+s.x,y:r.y+s.y},path:`${out}/${name}.jpg`,type:'jpeg',quality:90});captures.push({name,seconds:t,...state});return state;}
 await play('skill2');await page.clock.runFor(1040);const eruption=await capture(before?'before-s2':'s2-stones',1.04);if(!before){assert(eruption.fx.includes('ny-s2-erupt'));assert(eruption.log.includes('VFX_SPAWN'))}
 await play('ult');await page.clock.runFor(1050);const charge=await capture(before?'before-charge':'ult-charge',1.05);
 if(!before){for(const n of ['ny-ult-circle','ny-ult-aura-back','ny-ult-aura-front'])assert(charge.visible.includes(n))}
 await page.clock.runFor(620);const giant=await capture(before?'before-giant':'ult-giant',1.67);if(!before)assert(giant.fx.includes('ny-ult-giant'));
 if(!before){await page.clock.runFor(310);assert((await capture('ult-impact',1.98)).fx.includes('ny-ult-impact'));await page.clock.runFor(1100);const ended=await capture('ult-ended',3.08);assert(!ended.visible.some(n=>n.startsWith('ny-ult-')));assert.deepEqual(errors,[]);fs.writeFileSync(`${out}/browser-report.json`,JSON.stringify({viewport:'1440x1000 DPR2',errors,captures},null,2));}
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1});
