// The summon book on a phone-sized page, with a virtual clock: frames advance 1/60 s each and draw calls are skipped except on the frames
// that are captured. So the numbers are script time (CPU slowed down), draw calls, full-screen megapixels, shader links and texture uploads
// per frame, not the speed of this machine's software graphics.
//   NODE_PATH=$(npm root -g) [SEED=5] [TOUCH=1] node tools/dev/summon-phone.cjs <url of a build> <out dir> [10|1] [844x390x3] [cpu slowdown 4] [captures 1|0]
const {chromium}=require('playwright'),fs=require('fs');
const [,,url,out,count='10',size='844x390x3',thr='4',shots='1']=process.argv;const [W,H,D]=size.split('x').map(Number);
(async()=>{
 fs.mkdirSync(out,{recursive:true});const b=await chromium.launch({headless:true,args:['--no-sandbox','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
 const touch=W<1100||process.env.TOUCH==='1';const c=await b.newContext({viewport:{width:W,height:H},deviceScaleFactor:D,isMobile:touch,hasTouch:touch});const p=await c.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error'&&!/ERR_|404/.test(m.text()))errs.push(m.text())});
 await p.route(/googleapis|gstatic/,r=>r.abort());const got=[];p.on('response',r=>{const u=r.url();if(/summon-book|portraits/.test(u))got.push(u.split('/').pop())});
 await p.addInitScript(seed=>{
  let s=seed;const rnd=()=>{s=(s*16807)%2147483647;return (s-1)/2147483646};Math.random=()=>rnd();
  const P=WebGL2RenderingContext.prototype;const blank=()=>({draws:0,full:0,fullMpx:0,links:0,up:0,upMB:0,cpu:0});window.__frames=[];window.__links=0;window.__skip=false;window.__late=0;
  const cur=()=>window.__cur||(window.__out=window.__out||blank());const vp=new WeakMap();
  const wrap=(n,f)=>{const o=P[n];P[n]=function(...a){if(f.call(this,a)===false)return;return o.apply(this,a)}};
  wrap('viewport',function(a){vp.set(this,[a[2],a[3]])});
  const d=function(n){const k=cur();k.draws++;if(n===3){const v=vp.get(this)||[0,0];k.full++;k.fullMpx+=v[0]*v[1]/1e6}if(window.__skip&&window.__cur)return false};
  wrap('drawElements',function(a){return d.call(this,a[1])});wrap('drawArrays',function(a){return d.call(this,a[2])});wrap('drawElementsInstanced',function(a){return d.call(this,a[1]*a[4])});
  wrap('linkProgram',function(){cur().links++;window.__links++});
  const up=function(a){const im=a[a.length-1];let mb=0;if(im&&im.width)mb=im.width*im.height*4/1e6;else if(im&&im.byteLength)mb=im.byteLength/1e6;if(mb>.05){cur().up++;cur().upMB+=mb}};wrap('texImage2D',up);wrap('texSubImage2D',up);
  const alloc=function(a){const px=a[a.length-2]*a[a.length-1];if(px>2e5)cur().alloc=(cur().alloc||0)+px/1e6};wrap('texStorage2D',alloc);wrap('renderbufferStorage',alloc);
  // virtual animation clock for the summon scene: only while __run>0 frames are owed
  const raf=window.requestAnimationFrame.bind(window),q=[];window.__virtual=false;window.__vt=0;let id=1e6;
  window.requestAnimationFrame=f=>{if(!window.__virtual)return raf(f);q.push([++id,f]);return id};const caf=window.cancelAnimationFrame.bind(window);window.cancelAnimationFrame=i=>{const k=q.findIndex(x=>x[0]===i);if(k>=0)q.splice(k,1);else caf(i)};
  window.__go=async(n,skip=true)=>{for(let i=0;i<n;i++){window.__vt+=1000/60;const now=q.splice(0);window.__skip=skip;for(const [,f] of now){window.__cur=blank();const t0=performance.now();f(window.__vt);const k=window.__cur;k.cpu=performance.now()-t0;window.__cur=null;if(k.draws>5)window.__frames.push(k)}window.__skip=false;if(i%20===19)await new Promise(r=>setTimeout(r))}};
 },+(process.env.SEED||5));
 const cdp=await c.newCDPSession(p);
 await p.goto(url+'/welcome');await p.locator('#isle-name').fill('Probe');await p.locator('button[type=submit]').click();await p.waitForURL('**/home');await p.waitForTimeout(300);
 await p.addInitScript(()=>{const po=new PerformanceObserver(l=>{for(const e of l.getEntries())(window.__long=window.__long||[]).push(Math.round(e.duration))});po.observe({entryTypes:['longtask']})});
 const ready=()=>p.waitForFunction(()=>document.querySelector('.book-host canvas')&&!document.querySelector('dialog.book .loading'),{},{timeout:200000});
 let t0=Date.now();await p.goto(url+'/gacha');await ready();const prepared=Date.now()-t0;await p.waitForTimeout(1200);
 const prep=await p.evaluate(()=>{const c=document.querySelector('.book-host canvas');return {buffer:[c.width,c.height],links:window.__links,uploads:window.__out,long:(window.__long||[]).filter(x=>x>80)}});
 if(process.env.GATE)await p.screenshot({path:out+'/gate.png'});
 await cdp.send('Emulation.setCPUThrottlingRate',{rate:+thr});
 const start=async()=>{await p.evaluate(()=>{window.__virtual=true;const r=Math.random;});await p.locator('app-summon-button button, .summon-button').nth(count==='10'?1:0).click({timeout:120000});await p.getByRole('button',{name:/^ยืนยันอัญเชิญ/}).click();await p.locator('dialog.book[open]').waitFor({timeout:200000});};
 const go=(n,skip=true)=>p.evaluate(([n,s])=>window.__go(n,s),[n,skip]);const shot=async n=>{if(shots==='0')return;await go(1,false);await p.waitForTimeout(60);await p.screenshot({path:`${out}/${n}.png`,timeout:120000})};
 const med=a=>a.length?a.slice().sort((x,y)=>x-y)[a.length>>1]:0;const r1=x=>Math.round(x*10)/10;
 const take=async()=>{const f=await p.evaluate(()=>window.__frames.splice(0));return {frames:f.length,cpuMedian:r1(med(f.map(x=>x.cpu))),cpuMax:r1(Math.max(0,...f.map(x=>x.cpu))),over50:f.filter(x=>x.cpu>50).length,draws:med(f.map(x=>x.draws)),full:med(f.map(x=>x.full)),fullMpx:r1(med(f.map(x=>x.fullMpx))),links:f.reduce((a,x)=>a+x.links,0),upMB:r1(f.reduce((a,x)=>a+x.upMB,0)),hitches:f.map((x,i)=>({i,...x})).filter(x=>x.links||x.upMB>1||x.alloc).map(x=>`#${x.i} ${Math.round(x.cpu)}ms links${x.links} up${r1(x.upMB)}MB alloc${r1(x.alloc||0)}Mpx`).slice(0,24)}};
 await start();await p.waitForTimeout(1500);const res={prepared,prep,errs};process.on('unhandledRejection',()=>{});
 await go(110);await shot('wide');
 res.pos=await p.evaluate(()=>{const s=document.querySelector('.summon'),r=s.getBoundingClientRect(),k=document.querySelector('.book-host canvas'),c=k.getBoundingClientRect();return {summon:[r.left+r.width/2,r.top+r.height/2].map(Math.round),hidden:s.hidden,canvas:[c.left,c.top,c.width,c.height].map(Math.round),buffer:[k.width,k.height]}});
 res.wide=await take();
 await p.evaluate(()=>document.querySelector('dialog.book .summon').click());
 await go(70);await shot('push');await go(110);await shot('trace');await go(100);await shot('shake');await go(16);await shot('burst');res.trace=await take();
 await go(60);await shot('fly');await go(90);await shot('land');await go(120);await shot('waiting');res.cards=await take();
 const tapTarget='.book-host canvas';await p.evaluate(s=>document.querySelector(s).click(),tapTarget);await go(60);await shot('quote');await go(240);await shot('banner');res.intro=await take();
 await p.evaluate(()=>document.querySelector('.cine').click());await go(80);await shot('opened');res.opened=await take();
 await p.evaluate(()=>document.querySelector('dialog.book .skip')?.click());await go(30);await p.waitForTimeout(300);await shot('summary');res.summary=await take();
 // back to the page: how long until the next pull is ready
 await cdp.send('Emulation.setCPUThrottlingRate',{rate:1});await p.evaluate(()=>{window.__virtual=false;window.__long=[]});t0=Date.now();console.error('errs',errs);await p.waitForTimeout(200);if(!await p.$('.book-return')){await p.screenshot({path:out+'/stuck.png'});console.log(JSON.stringify(res,null,1))}await p.evaluate(()=>document.querySelector('.book-return').click());await p.waitForTimeout(50);await ready();res.nextReadyMs=Date.now()-t0;await p.waitForTimeout(700);res.nextLong=await p.evaluate(()=>window.__long.filter(x=>x>50));
 res.files=got.length;fs.writeFileSync(out+'/report.json',JSON.stringify(res,null,1));console.log(JSON.stringify(res,null,1));await b.close();
})().catch(e=>{console.error(e);process.exit(1)});
