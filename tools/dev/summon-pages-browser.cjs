// Actual Desktop UI, existing transaction path and isolated saves. No fabricated game screenshots.
const {chromium}=require('playwright'),fs=require('node:fs'),assert=require('node:assert/strict');
// Keep the historical screenshots intact. Point SUMMON_REPORT_DIR at a new review directory to retain captures.
const root=process.env.SUMMON_REPORT_DIR || fs.mkdtempSync(require('node:path').join(require('node:os').tmpdir(),'summon-pages-'));
fs.mkdirSync(root,{recursive:true});
console.log('Review directory',root);
const base=process.env.SUMMON_URL||'http://127.0.0.1:4200';
// Run the queued scene callbacks without rewriting the compiled book renderer.
async function advance(page,frames) {
 await page.evaluate(async n=>{
   const clock=window.__sealRAF;
   for(let i=0;i<n;i++){
     const work=[...clock.callbacks.values()];
     clock.callbacks.clear();
     clock.time+=100;
     for(const cb of work)cb(clock.time);
     await new Promise(r=>setTimeout(r,0));
   }
 },frames);
}
async function geometry(locator,count,repeat=false) {
 const g=await locator.evaluate(button=>{
   const rect=selector=>button.querySelector(selector).getBoundingClientRect();
   const price=rect('.price'),pages=rect('.pages'),amount=rect('.amount'),divider=rect('.price-divider');
   return {
     box:button.getBoundingClientRect().toJSON(),price:price.toJSON(),pages:pages.toJSON(),
     sheets:[...button.querySelectorAll('.pages img')].map(img=>[img.naturalWidth,img.naturalHeight]),
     insets:[pages.left-price.left, price.bottom-pages.bottom, price.right-amount.right, pages.top-price.top],
     gap:amount.left-pages.right,
     dividerBetween:divider.left>price.right && rect('.summon-label').left>=divider.right,
     amount:button.querySelector('.amount').textContent,
     amountFont:getComputedStyle(button.querySelector('.amount')).fontSize,
     priceBasis:getComputedStyle(button.querySelector('.price')).flexBasis
   };
 });
 assert.equal(g.sheets.length,count===1?1:3);
 assert(g.sheets.every(([w,h])=>w>0&&h>0));
 assert(g.insets.every(v=>v>=2)&&g.gap>=4&&g.dividerBetween);
 assert.equal(g.pages.width,47);
 assert(Math.abs(g.pages.height-g.price.height*.88)<.1);
 assert.equal(g.amount,'×'+count);
 assert.equal(g.amountFont,'18px');
 assert.equal(g.price.height,repeat?44:52);
 assert.equal(g.priceBasis,repeat?'34%':'38%');
 return g;
}
(async()=>{const browser=await chromium.launch({executablePath:'/usr/bin/chromium',headless:true,args:['--no-sandbox','--enable-unsafe-swiftshader']});const report=[];
try{for(const count of [1,10]){
 const context=await browser.newContext({viewport:{width:1280,height:720}}),page=await context.newPage(),errors=[],external=[];page.setDefaultTimeout(180000);
 page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(r.url().startsWith(base)&&r.status()>=400)errors.push(r.status()+' '+r.url());});page.on('requestfailed',r=>{if(r.url().startsWith(base)){if(r.failure()?.errorText!=='net::ERR_ABORTED')errors.push(r.url()+': '+r.failure()?.errorText);}else external.push(r.url());});
 await page.goto(base);await page.locator('#isle-name').fill('Seal review');await page.locator('button[type=submit]').click();await page.waitForURL('**/home');await page.waitForTimeout(600);await page.goto(base+'/gacha');
 await page.waitForFunction(()=>{const e=document.querySelector('app-summon-book');return e&&!ng.getComponent(e).loading()&&!ng.getComponent(e).fallback();});
 await page.evaluate(()=>{const c=ng.getComponent(document.querySelector('app-gacha'));Object.defineProperty(c.gacha,'freeSummons',{get:()=>false});c.save.update(s=>({...s,gems:1234,inventory:{...s.inventory,astral_summon_seal:30,golden_summon_seal:3,aurora_summon_seal:4}}));});
 await page.evaluate(async()=>{await document.fonts.ready;for(const img of document.querySelectorAll('app-summon-button img'))await img.decode();const v=document.querySelector('.key-art video');if(v)v.pause();});
 const skins=await page.locator('.acts .summon-button').evaluateAll(buttons=>buttons.map(b=>({filter:getComputedStyle(b,'::before').filter,position:getComputedStyle(b,'::before').backgroundPosition,icon:b.querySelector('img').getAttribute('src'),label:b.getAttribute('aria-label')})));assert(skins.every((s,i)=>s.filter==='none'&&s.position===(i===0?'50.3817% 14.4852%':'50.3817% 85.5148%')&&s.icon==='/ui/summon-pages/standard.webp'&&s.label.includes('แผ่น')));
 const buttons=page.locator('.acts .summon-button');
 const gate=[await geometry(buttons.first(),1),await geometry(buttons.last(),10)];
 await page.screenshot({path:root+'/gate-'+count+'.png'});await page.locator('.acts').screenshot({path:root+'/gate-buttons-'+count+'.png'});
 if(count===10){await page.setViewportSize({width:1600,height:900});await page.screenshot({path:root+'/gate-1600.png'});await page.setViewportSize({width:1280,height:720});}
 await page.getByRole('button',{name:'อัตราอัญเชิญ',exact:true}).click();
 const guide=page.locator('app-summon-guide');
 await guide.locator('.prices').waitFor();
 assert.equal(await guide.locator('.prices img[alt="หน้าตำราดารา"]').count(),2);
 assert.deepEqual(await guide.locator('.prices b').allTextContents(),['×1','×10']);
 await page.screenshot({path:root+'/rates-'+count+'.png'});
 await guide.locator('[data-tier="3"]').click();
 const grid=guide.locator('.pool-grid');
 await grid.waitFor();
 const layout=await grid.locator('button').evaluateAll(cards=>{
   const boxes=cards.map(c=>c.getBoundingClientRect());
   return boxes.every((r,i)=>i<5||r.top>=boxes[i-5].bottom);
 });
 assert(layout,'hero rows should never overlap');
 await guide.getByRole('button',{name:'ปิดข้อมูล',exact:true}).click();
 await page.evaluate(()=>{const r=window.__sealRAF={callbacks:new Map(),id:0,time:1000};window.requestAnimationFrame=cb=>{const id=++r.id;r.callbacks.set(id,cb);return id;};window.cancelAnimationFrame=id=>r.callbacks.delete(id);});
 const before=await page.evaluate(()=>JSON.parse(localStorage.getItem('projectgm-save-v1')));
 await page.locator('.acts .summon-button').nth(count===1?0:1).click({force:true});await page.waitForFunction(n=>document.querySelector('.confirm-wallet').textContent.includes('×'+n),count);assert((await page.locator('.confirm-copy').textContent()).includes('หน้าตำราดารา'));await page.evaluate(async()=>{await Promise.all(document.getAnimations().filter(a=>a.effect?.getComputedTiming().iterations!==Infinity).map(a=>a.finished.catch(()=>{})));});await page.screenshot({path:root+'/confirm-'+count+'.png'});await page.getByRole('button',{name:/^ยืนยันอัญเชิญ/}).click({force:true});await page.locator('dialog.book[open]').waitFor();
 await page.getByRole('button',{name:/^ข้าม/}).click({force:true});await advance(page,2);await page.locator('.book-return').waitFor();await page.evaluate(async()=>{await Promise.all(document.getAnimations().filter(a=>a.effect?.getComputedTiming().iterations!==Infinity).map(a=>a.finished.catch(()=>{})));});
 const summary=await geometry(page.locator('.summary .summon-button'),count,true);
 assert.equal(summary.box.width,370);
 assert.equal(summary.box.height,68);
 assert(Math.abs(summary.box.x+summary.box.width/2-640)<1);assert(summary.box.bottom<=700);
 const back=await page.locator('.book-return').boundingBox();assert(back.x<=26&&back.y<=18);assert.equal(await page.locator('.summary .back').count(),0);
 const committed=await page.evaluate(()=>JSON.parse(localStorage.getItem('projectgm-save-v1')));assert.equal(committed.inventory.astral_summon_seal,before.inventory.astral_summon_seal-count);assert.equal(committed.gems,before.gems);assert.equal(committed.inventory.golden_summon_seal,3);assert.equal(committed.inventory.aurora_summon_seal,4);
 await page.screenshot({path:root+'/summary-'+count+'.png'});await page.locator('.summary .summon-button').screenshot({path:root+'/repeat-button-'+count+'.png'});
 await page.locator('.summary .summon-button').click({force:true});await advance(page,2);await page.locator('.confirm-dialog[open]').waitFor();await page.waitForFunction(n=>document.querySelector('.confirm-wallet').textContent.includes('×'+n),count);assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('projectgm-save-v1'))),committed);await page.getByRole('button',{name:'ยกเลิก',exact:true}).click({force:true});
 assert.deepEqual(errors,[]);report.push({count,skins,gate,summary,back,chargedOnce:true,gemsUnchanged:true,otherSealsUnchanged:true,repeatOnlyOpensConfirmation:true,errors,external});console.log('PASS',count);await context.close();
}fs.writeFileSync(root+'/browser-report.json',JSON.stringify(report,null,2)+'\n');}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
