// Isolated Desktop lab, using the real Pixi renderer and a paused browser clock for exact capture times.
const {chromium}=require('playwright');
const fs=require('node:fs');
const assert=require('node:assert/strict');
const out='docs/reviews/fei-ult-charge';
(async()=>{
  const browser=await chromium.launch({executablePath:'/usr/bin/chromium',headless:true,args:['--no-sandbox','--enable-unsafe-swiftshader']});
  try {
    const page=await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:2});
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    const base=process.env.FEI_TEST_URL||'http://localhost:4200';
    await page.goto(base);await page.waitForURL('**/welcome');
    await page.locator('#isle-name').fill('FeiVFX');await page.locator('button[type=submit]').click();await page.waitForURL('**/home');
    await page.goto(`${base}/sprite-lab?hero=fei&render=pixi&distance=5`);await page.locator('app-sprite-lab').waitFor();
    await page.waitForTimeout(2000);
    // Preload every texture before measuring the visible start/end.
    await page.evaluate(()=>ng.getComponent(document.querySelector('app-sprite-lab')).play('ult'));
    await page.waitForTimeout(3200);
    await page.clock.install();await page.clock.pauseAt(await page.evaluate(()=>Date.now()+1000));
    await page.evaluate(()=>{const c=ng.getComponent(document.querySelector('app-sprite-lab'));c.loop.set(false);c.speed.set(1);c.play('ult')});
    const captures=[];
    async function capture(name,time){
      const state=await page.evaluate(()=>{
        const b=ng.getComponent(document.querySelector('app-board'));
        const c=ng.getComponent(document.querySelector('app-sprite-lab'));
        return {motes:b.pixi.emitters.reduce((n,e)=>n+e.particles.length,0),projectiles:c.projectiles().map(p=>({name:p.name,from:p.from,to:p.to})),bolts:[...b.pixi.bolts.values()].filter(f=>f.sprite.visible).map(f=>({name:f.last.name,x:f.sprite.x,y:f.sprite.y})),pixi:b.pixiLive(),charge:[...b.pixi.fxs.values()].filter(f=>['fe-ult-charge','fe-ult-charge-back'].includes(f.name)).map(f=>({name:f.name,alpha:f.sprite.alpha,visible:f.sprite.visible}))};
      });
      const rect=await page.locator('.stage').boundingBox(), scroll=await page.evaluate(()=>({x:scrollX,y:scrollY}));
      await page.screenshot({fullPage:true,clip:{...rect,x:rect.x+scroll.x,y:rect.y+scroll.y},path:`${out}/${name}.jpg`,type:'jpeg',quality:90});
      captures.push({name,seconds:time,...state});return state;
    }
    await page.clock.runFor(900);const early=await capture('charge',.9);
    assert(early.pixi);assert(early.motes>0);assert.equal(early.charge.filter(f=>f.visible&&f.alpha>.8).length,2);
    assert.equal(early.projectiles.length,0);
    await page.clock.runFor(550);const held=await capture('hold',1.45);
    assert.equal(held.projectiles.length,0);
    await page.clock.runFor(270);const split=await capture('split',1.72);
    assert.equal(split.projectiles.length,5);
    assert.equal(new Set(split.projectiles.map(p=>JSON.stringify(p.from))).size,1);
    assert.equal(new Set(split.bolts.map(p=>`${p.x.toFixed(2)}:${p.y.toFixed(2)}`)).size,5);
    await page.clock.runFor(630);const fade=await capture('fade',2.35);
    assert.equal(fade.charge.filter(f=>f.visible&&f.alpha>0&&f.alpha<.8).length,2);
    await page.clock.runFor(400);const ended=await capture('ended',2.75);
    assert(ended.charge.every(f=>!f.visible||f.alpha<.001));
    // DOM fallback must use the same fan paths, rather than stacking five straight arrows.
    await page.clock.resume();
    await page.goto(`${base}/sprite-lab?hero=fei&render=dom&distance=5`);
    await page.locator('app-sprite-lab').waitFor();await page.waitForTimeout(1000);
    await page.clock.pauseAt(await page.evaluate(()=>Date.now()+1000));
    await page.evaluate(()=>ng.getComponent(document.querySelector('app-sprite-lab')).play('ult'));
    await page.clock.runFor(1720);
    const dom=await page.evaluate(()=>({
      projectiles:ng.getComponent(document.querySelector('app-sprite-lab')).projectiles().length,
      curved:[...document.querySelectorAll('app-projectile')].filter(e=>e.getAnimations().some(a=>a.effect.getKeyframes().length===33)).length,
    }));
    assert.equal(dom.projectiles,5);assert.equal(dom.curved,4);
    captures.push({name:'dom-fan',...dom});
    assert.deepEqual(errors,[]);
    fs.writeFileSync(`${out}/browser-report.json`,JSON.stringify({viewport:'1440x1000 DPR2',errors,captures},null,2));
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
