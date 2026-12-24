// The Receipts page. It loads the first time someone opens #/receipts and uses the helpers in index.html.
// Take a photo and it sends itself. When the items on it are found, the member adds the prices.
window.Slips=(()=>{
document.head.append(Object.assign(document.createElement('style'),{textContent:`
.rp{padding-bottom:28px}.rp .sign p{text-wrap:balance}
.spike{position:relative;width:min(300px,86vw);height:246px;margin:14px auto 0}
.spike .base{position:absolute;left:50%;bottom:0;width:172px;height:26px;margin-left:-86px;border-radius:50%;background:#1C2126;box-shadow:0 5px 0 #0C0F12}
.spike .pin{position:absolute;left:50%;width:6px;margin-left:-3px;background:linear-gradient(90deg,#F2F5F7 0 2px,#8C979F 2px)}
.spike .low{top:60px;bottom:13px}.spike .tip{top:0;height:62px;clip-path:polygon(50% 0,100% 18px,100% 100%,0 100%,0 18px)}
.slipb{position:absolute;left:50%;top:40px;width:226px;margin-left:-113px;background:#FDFCF8;transform-origin:50% 20px;rotate:var(--r)}
.slipb.old{height:158px;background:repeating-linear-gradient(#FDFCF8 0 15px,#D5D4CD 15px 20px) 0 28px/100% 100px no-repeat #F1EFE8;box-shadow:0 0 0 1px #D0CEC6}
.slipb.main{padding:34px 16px 11px;box-shadow:0 0 0 1px #D0CEC6;font:700 14px/1.3 ui-monospace,Menlo,Consolas,monospace;color:#1C2126}
.slipb.main::before{content:"";position:absolute;left:50%;top:15px;width:14px;height:10px;margin-left:-7px;border-radius:50%;background:#1C2126}
.slipb::after{content:"";position:absolute;left:0;right:0;top:100%;height:8px;background:linear-gradient(135deg,var(--sp,#FDFCF8) 50%,transparent 51%) 0 0/12px 8px,linear-gradient(225deg,var(--sp,#FDFCF8) 50%,transparent 51%) 0 0/12px 8px}.slipb.old::after{--sp:#F1EFE8}
.slipb ol,.slipb dl{list-style:none;margin:0;padding:0}.slipb li{display:flex;gap:9px}.slipb dl{display:grid;grid-template-columns:1fr auto;margin:8px -8px 0;padding:6px 8px;background:var(--tag)}.slipb dd{margin:0;text-align:right}
.rpgo{display:grid;justify-items:center;gap:2px;width:min(420px,100%);margin:24px auto 0}.rpgo .btn{width:100%;min-height:58px;gap:12px;font-size:18px;box-shadow:0 8px 18px rgba(10,14,18,.3)}.rpgo .btn svg{width:25px;height:25px;fill:none;stroke:currentColor;stroke-width:2;stroke-linejoin:round}
.rpgo .file+.file{display:inline-flex;align-items:center;min-height:46px;padding:0 16px;background:var(--blk);color:#fff;font-weight:700;border-radius:0 0 4px 4px}
.rps{max-width:760px;margin-inline:auto}.rpn{padding:22px 0 0;font:800 21px/1.25 Archivo,sans-serif;letter-spacing:-.02em;text-align:center;text-wrap:balance}.rpn+p{margin-top:4px;color:var(--mute);text-align:center;text-wrap:balance}
.rpl{list-style:none;margin:0;padding:0}.rpl>li{display:grid;grid-template-columns:62px minmax(0,1fr);gap:0 18px;padding:20px 0;border-bottom:1px solid var(--line)}
.rpl .th{position:relative;display:block;width:62px;height:84px;overflow:hidden;background:#F1EFE8;box-shadow:0 0 0 1px #C9C7BF}.rpl .th img{width:100%;height:100%;object-fit:cover}.rpl .th svg{display:block;width:62px;height:84px}
.rpl h3{font:800 20px/1.2 Archivo,sans-serif;letter-spacing:-.02em}.rpl h3 small{display:inline-block;white-space:nowrap;margin-left:8px;padding:2px 7px;background:var(--tag);color:var(--blk);font:700 13px/1.4 "Open Sans",sans-serif;letter-spacing:0}.rpl .st{margin-top:3px}.rpl .st+.link{margin-right:18px}
.rpi{grid-column:1/-1;list-style:none;margin:14px 0 0;padding:0;border-top:2px solid var(--ink)}.rpi>li{border-bottom:1px solid var(--line);padding:12px 0}.rpi>li:last-child{border:0;padding-bottom:0}
.rpi .h{display:flex;align-items:center;justify-content:space-between;gap:16px}.rpi b{display:block;line-height:1.35;overflow-wrap:anywhere}.rpi .h small{display:block;color:var(--mute);font-size:14px}.rpi .h .btn{flex:none;min-height:46px;padding:0 20px}
.rpi .pts{flex:none;padding:6px 11px;background:var(--tag);color:var(--blk);font:850 18px/1.1 Archivo,sans-serif;letter-spacing:-.02em;text-align:center}.rpi .pts.no{background:none;color:var(--mute);font:600 15px/1.3 "Open Sans",sans-serif;letter-spacing:0;padding-inline:0}
.rpf{display:grid;grid-template-columns:1fr 1fr;gap:12px 14px;margin:14px 0 6px;max-width:520px}.rpf>*{grid-column:1/-1}.rpf .half{grid-column:auto}.rpf label.f{display:block;font-weight:700;font-size:15px}.rpf label.f small{font-weight:400;color:var(--mute)}
.rpf .f input{display:block;width:100%;min-width:0;height:50px;margin-top:5px;padding:0 13px;border:2px solid var(--mute);border-radius:4px;background:#fff;color:#1C2126;color-scheme:light;font-size:17px;appearance:none}.rpf .f input[aria-invalid=true]{border-color:var(--ink);box-shadow:inset 0 -5px var(--tag)}
.rpf input[type=date]{line-height:46px}.rpf input::-webkit-date-and-time-value{margin:0;text-align:left}
.rpf .kinds{grid-template-columns:repeat(3,1fr);margin:0}.rpf .kinds legend{padding:0;margin-bottom:5px;font-weight:700;font-size:15px}.rpf .kinds label{line-height:1.2;text-align:center;padding:4px;border-color:var(--mute)}.rpf .say{min-height:0;font-weight:700}.rpf .say:not(:empty){padding:10px 13px;border-left:6px solid var(--tag);background:var(--soft)}
.rpx{padding:24px 0 0}
.rpgo .btn.on{position:relative;background:linear-gradient(90deg,#FFD60A var(--p,3%),#C9AC1B var(--p,3%));opacity:1;cursor:default}.rpgo .msg{width:100%;margin-bottom:10px;padding:13px 18px;border-radius:4px;background:var(--blk);color:#fff;font-weight:600;line-height:1.4;text-align:center}
.rpgo .sub{min-height:46px;padding:0 16px;background:var(--blk);color:#fff;font-weight:700;border-radius:0 0 4px 4px}
.slipb.main b{display:block;margin:2px 0 6px;font:900 27px/1 Archivo,sans-serif;letter-spacing:-.035em}.slipb.main p{padding-bottom:14px}
@media(prefers-reduced-motion:no-preference){.slipb.land{animation:land .32s cubic-bezier(.5,0,.9,.5)}@keyframes land{from{translate:0 -120px;opacity:0}40%{opacity:1}}.rpi .pts.new{animation:pop .26s ease-out}@keyframes pop{from{scale:1.35;opacity:0}}}
@media(max-height:760px){.rp .signrow{margin-bottom:0}.spike{margin-top:6px;zoom:.84}.rpgo{margin-top:14px}}@media(max-height:620px){#rphero{display:flex;flex-direction:column}.spike{order:3;margin-top:22px}}@media(min-width:900px){.rpl>li{grid-template-columns:78px minmax(0,1fr)}.rpl .th,.rpl .th svg{width:78px;height:106px}.rpi{grid-column:2}}
`}));
const CAM='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M4 8h4l2-3h4l2 3h4v11H4zM12 16.500a3.500 3.500 0 1 0 0-7 3.500 3.500 0 0 0 0 7z"/></svg>';
const THUMB='<svg viewBox="0 0 62 84" aria-hidden="true"><path fill="#C2C0B8" d="M18 12h26v4H18zM10 24h28v3H10zM44 24h8v3h-8zM10 32h22v3H10zM44 32h8v3h-8zM10 48h25v3H10zM44 48h8v3h-8zM10 60h16v3H10z"/><path fill="#FFD60A" d="M6 38h50v7H6z"/></svg>';
// Copies of this site that are not at savingsfor.me show one made-up receipt, so the page can be tried.
const SAMPLE=[{ref:'sample',at:new Date(Date.now()-36e5*20).toISOString(),state:'read',items:[{key:'a',type:'upc',value:'012345678905',name:'Sample: 20V cordless drill kit',store:'',cents:null,done:false},{key:'b',type:'upc',value:'036000291452',name:'Sample: LED shop light, 4 ft',store:'',cents:null,done:false}]}];
let rows=null,bad='',open='',pics=new Map(),landed=false,told={},job=null;
try{told=JSON.parse(localStorage.getItem('sfm-told'))||{}}catch{}
const remember=(k,v)=>{told[k]=v;const l=Object.entries(told);if(l.length>300)told=Object.fromEntries(l.slice(-300));try{localStorage.setItem('sfm-told',JSON.stringify(told))}catch{}};
const host=()=>$('receipts'),id=(r,i)=>r.ref+'|'+i.type+':'+i.value,today=()=>{const d=new Date();return new Date(d-d.getTimezoneOffset()*6e4).toISOString().slice(0,10)},local=t=>{const d=new Date(t);return new Date(d-d.getTimezoneOffset()*6e4).toISOString().slice(0,10)};
const when=t=>new Date(t).toLocaleString('en-US',{month:'short',day:'numeric',hour:'numeric',minute:'2-digit'}),plain=i=>i.name&&!/^Item [\w-]+$/.test(i.name)?i.name:'',things=n=>n+' item'+(n===1?'':'s');
const TYPES={upc:'Barcode',ean:'Barcode',retailer_sku:'Store number',model:'Model',other:'Item number'};
// Items typed by hand are only remembered on this device, next to the receipt they came from.
const typed=r=>Object.entries(told).filter(([k,v])=>v.hand&&k.startsWith(r.ref+'|')).map(([k,v])=>({hand:true,type:k.split('|')[1].split(':')[0],value:k.split(':')[1],name:'',cents:v.c,done:true}));
const say=r=>{const left=r.items.filter(i=>!i.done).length;
 if(r.lost)return 'The items did not load. Try again in a minute.';
 if(left)return 'We found these. Add what you paid to share them.';
 if(r.items.length)return 'All shared. Thank you!';
 return {reading:'Thank you! We usually find the items within a day.',read:'No item numbers showed up on this one. You can type one in.',needs_review:'This one is hard to read. You can type an item in.',failed:'This one is hard to read. Try another photo, or type an item in.'}[r.state]||'Got it. Thank you!'};
function item(r,i){
 const k=id(r,i),t=told[k],nm=plain(i),num=`${TYPES[i.type]||'Item'} ${i.value}`,done=i.done||t?.ok;
 const end=!done?open===k?'':`<button class="btn" data-rc="open" data-k="${esc(k)}">Add price<span class="vh"> ${esc(nm||num)}</span></button>`:t?.g>0?`<span class="pts${t.new?' new':''}">+${t.g}<span class="vh"> points</span></span>`:`<span class="pts no">${t?.g===0&&t.d!=='regular'?'Shared':t?.d==='regular'?'Saved':'Shared'}</span>`;
 return `<li><div class="h"><div><b>${esc(nm||num)}</b><small>${nm?esc(num):''}${nm&&i.cents!=null?', ':''}${i.cents!=null?money(i.cents):''}</small></div>${end}</div>${open===k&&!done?form(r,i):''}</li>`}
function form(r,i){return `<form class="rpf" data-ref="${esc(r.ref)}" data-k="${i?esc(id(r,i)):''}" novalidate>${i?'':'<label class="f">Item number <small>the long number on the item’s line</small><input name="num" inputmode="numeric" autocomplete="off" maxlength="20"></label>'}
<fieldset class="kinds"><legend>How was it priced?</legend>${[['clearance','Clearance'],['penny','Penny'],['regular','Regular']].map(([v,n])=>`<label><input type="radio" name="kind" value="${v}">${n}</label>`).join('')}</fieldset>
<label class="f half">Price for one<input name="price" inputmode="decimal" autocomplete="off" maxlength="9" placeholder="0.00"></label><label class="f half">Store number<input name="store" inputmode="numeric" autocomplete="off" maxlength="5" placeholder="Optional" value="${esc(S.sno||'')}"></label>
<label class="f">Date on the receipt<input name="date" type="date" max="${today()}" value="${local(r.at)}"></label>
<p class="say" role="alert"></p><button class="btn k" type="submit">Share it</button><button class="link" type="button" data-rc="open" data-k="">Not now</button></form>`}
function list(){
 if(rows===null)return `<p class="rpx" role="status">${bad?`${bad} <button class="link" data-rc="again">Try again</button>`:'Getting your receipts.'}</p>`;
 if(!rows.length)return '<p class="rpx">Nothing sent yet. Your receipts and their items will show here.</p>';
 return `${bad?`<p class="rpx">${bad} <button class="link" data-rc="again">Try again</button></p>`:''}<ul class="rpl">${rows.map(r=>{const all=[...r.items,...typed(r)],n=r.items.filter(i=>!i.done&&!told[id(r,i)]?.ok).length,pic=pics.get(r.ref);
 return `<li data-ref="${esc(r.ref)}"><span class="th" aria-hidden="true">${pic?`<img src="${pic}" alt="">`:THUMB}</span><div><h3>${when(r.at)}${n?`<small>${n} to add</small>`:''}</h3><p class="st">${say({...r,items:r.items.map(i=>({...i,done:i.done||told[id(r,i)]?.ok}))})}</p>${r.ref==='sample'||pic?'':`<button class="link" data-rc="see" data-k="${esc(r.ref)}">See photo</button>`}${open===r.ref+'|new'?'':`<button class="link" data-rc="open" data-k="${esc(r.ref)}|new">Type an item</button>`}</div>${all.length||open===r.ref+'|new'?`<ul class="rpi">${all.map(i=>item(r,i)).join('')}${open===r.ref+'|new'?`<li>${form(r)}</li>`:''}</ul>`:''}</li>`}).join('')}</ul>`}
const POINTS='<dl><dt>First to share it</dt><dd>+3</dd><dt>Second</dt><dd>+1</dd><dt>Each day, up to</dt><dd>10</dd></dl>';
function slip(){const j=job,done=j?.state==='done';
 return done?`<b>${j.ok?'Thank you!':j.same?'Got that one':'Try another'}</b><p>${!j.ok?j.same?'You already sent it. Got another?':'That photo did not open.':!LIVE?'This is a copy of the site, so nothing was sent.':`Your receipt${j.ok>1?'s are':' is'} in. We usually find the items within a day.`}</p><dl><dt>First to share it</dt><dd>+3</dd></dl>`:`<ol><li><span>1</span>Take a photo</li><li><span>2</span>We find the items</li><li><span>3</span>Add the prices</li></ol>${POINTS}`}
const cam=(t,cls='btn')=>`<label class="${cls} file">${CAM}${t}<input type="file" accept="image/*" capture="environment" data-rc="file"></label>`;
function keys(){const j=job,st=j?.state;
 if(!S.member&&INAPP)return '<button class="btn" data-do="join">Join and share a receipt</button>';// Google does not work inside other apps, so a photo taken here would be lost
 if(st==='sending')return `<button class="btn on" disabled style="--p:${j.p}%">Sending${j.total>1?` ${j.n} of ${j.total}`:''}</button>`;
 if(st==='failed')return `<p class="msg">${j.msg}</p><button class="btn" data-rc="resend">Try again</button><button class="sub" data-rc="drop">Not now</button>`;
 if(st==='blurry')return `<p class="msg">That one came out a little blurry. One more try?</p>${cam('Take it again')}<button class="sub" data-rc="sure">Send it anyway</button>`;
 if(st==='join')return `<p class="msg">Your photo is ready. Join and it sends itself.</p><button class="btn" data-do="join">Join and send it</button><button class="sub" data-rc="drop">Not now</button>`;
 return cam(st==='done'?'Take another':'Take a photo')+'<label class="file">Choose from my photos<input type="file" accept="image/*" multiple data-rc="file"></label>'}
function hero(){const few=Math.min(2,rows?.length||0),had=host().querySelector('.rpgo')?.contains(document.activeElement);
 $('rphero').innerHTML=`<div class="spike"><span class="base"></span><span class="pin low"></span>${few>1?'<span class="slipb old" style="--r:-13deg"></span>':''}${few?'<span class="slipb old" style="--r:9deg"></span>':''}<div class="slipb main${landed?' land':''}" style="--r:-2deg">${slip()}</div><span class="pin tip"></span></div><div class="rpgo">${keys()}</div>`;
 landed=false;if(had)host().querySelector('.rpgo :is(input,button:not(:disabled))')?.focus({preventScroll:true})}
function draw(){
 host().innerHTML=`<div class="lane rp"><div class="signrow"><div class="sign"><h1>Receipts</h1><p>Got a Home Depot receipt? Help other shoppers find the deal.</p></div></div><div id="rphero"></div></div>
<div class="rps"><p class="rpn">Found by shoppers, shared with shoppers.</p><p>Deals you add earn points toward your next rank.</p>
${S.member?`<section class="s"><div class="hd"><h2>Your receipts</h2></div><div id="rclist">${list()}</div></section>`:''}</div><p class="vh" id="rcsay" role="status"></p>`;
 hero();for(const t of Object.values(told))delete t.new}
const redraw=()=>{const n=$('rclist');if(n)n.innerHTML=list();for(const t of Object.values(told))delete t.new;tally()};
const tally=()=>ready((rows||[]).filter(r=>r.ref!=='sample').reduce((n,r)=>n+r.items.filter(i=>!i.done&&!told[id(r,i)]?.ok).length,0));
async function load(){
 if(!S.member)return;if(!LIVE){rows??=SAMPLE;redraw();return}
 try{const l=await AC.sent();rows=l;bad='';S.sent=l.length;keep()}catch(e){if(e.code==='out'){gone();tell('You were signed out. Join again to get back in.');return}bad='Your receipts did not load.'}
 if(page==='receipts'&&!host().querySelector('.rpf:focus-within'))redraw();else tally()}
function show(){if(job?.state==='done')job=null;draw();if(S.member){load();if(!job||job.state==='join')pickUp()}}

/* sending: a photo goes as soon as it is taken */
const free=c=>{if(c)c.width=c.height=0};
// Long receipts keep more height, so the print stays big enough to read.
async function shrink(f){
 let b;try{b=await createImageBitmap(f,{imageOrientation:'from-image'})}catch{const u=URL.createObjectURL(f),i=new Image();i.src=u;try{await i.decode();b=i}finally{setTimeout(()=>URL.revokeObjectURL(u),5e3)}}
 const w=b.width,h=b.height;if(!w||!h)throw 0;const L=Math.max(w,h),s=Math.min(w,h),k=Math.min(1,(L/s>2?4000:2400)/L),c=document.createElement('canvas');c.width=Math.round(w*k);c.height=Math.round(h*k);c.getContext('2d').drawImage(b,0,0,c.width,c.height);b.close?.();return c}
// A blurry photo cannot be read, so it offers one more try before a day is lost.
function soft(c){const w=480,h=Math.round(w*c.height/c.width),n=document.createElement('canvas');n.width=w;n.height=h;const x=n.getContext('2d',{willReadFrequently:true});const cw=Math.min(c.width,960),ch=cw*h/w;x.drawImage(c,(c.width-cw)/2,Math.max(0,(c.height-ch)/2),cw,Math.min(ch,c.height),0,0,w,h);const d=x.getImageData(0,0,w,h).data,g=new Float32Array(w*h);let hi=0,lo=255,edge=0;for(let i=0;i<g.length;i++){g[i]=.3*d[4*i]+.6*d[4*i+1]+.1*d[4*i+2]}const s=[...g].sort((a,b)=>a-b);lo=s[s.length*.02|0];hi=s[s.length*.98|0];const steps=[];for(let y=1;y<h-1;y++)for(let i=y*w+1;i<y*w+w-1;i++)steps.push(Math.abs(4*g[i]-g[i-1]-g[i+1]-g[i-w]-g[i+w]));steps.sort((a,b)=>b-a);edge=steps[steps.length*.01|0];free(n);return hi-lo>25&&edge/(hi-lo)<SOFT}
const SOFT=.32;
async function pack(c){let b;for(const k of [.86,.72,.55]){b=await new Promise(r=>c.toBlob(r,'image/jpeg',k));if(b&&b.size<=48e5)break}free(c);if(!b||b.size>48e5)throw Object.assign(new Error('big'),{code:'big'});return b}
// Someone who has not joined can take the photo first. It waits on their own device, for two hours at most, until they are back from Google.
const shelf=(mode,f)=>new Promise((ok,no)=>{const o=indexedDB.open('sfm-receipts',1);o.onupgradeneeded=()=>o.result.createObjectStore('wait');o.onerror=no;o.onsuccess=()=>{const d=o.result,t=d.transaction('wait',mode),q=f(t.objectStore('wait'));t.oncomplete=()=>{d.close();ok(q?.result)};t.onerror=t.onabort=()=>{d.close();no()}}});
const unwait=()=>shelf('readwrite',s=>s.delete('l')).catch(()=>{});
const wait=async l=>shelf('readwrite',(b=>s=>s.put({at:Date.now(),l:b},'l'))(await Promise.all(l.map(b=>b.arrayBuffer()))));
async function pickUp(){let w;try{w=await shelf('readonly',s=>s.get('l'))}catch{}
 if(!w?.l?.length||job?.state==='sending')return;if(Date.now()-w.at>72e5){unwait();return}
 begin(w.l.map(b=>new Blob([b],{type:'image/jpeg'})),true)}
const begin=(q,packed)=>{job={q,packed,n:0,total:q.length,ok:0,same:0,state:'sending',p:3};return next()};
async function take(files){const l=[...files].filter(f=>f.size).slice(0,10);if(l.length&&job?.state!=='sending')await begin(l)}
async function next(){const j=job;if(!j.q.length)return finish();j.n++;j.state='sending';j.p=3;j.blob=null;hero();
 try{if(j.packed)j.blob=j.q[0];else{const c=await shrink(j.q[0]);let b=false;try{b=j.total===1&&!j.sure&&soft(c)}catch{}if(b){free(c);j.state='blurry';j.n=0;hero();tellAll('That one came out a little blurry.');return}j.blob=await pack(c)}}
 catch(e){if(e?.code==='big'){fail(e);return}j.q.shift();return next()}
 if(!S.member){(j.held||=[]).push(j.blob);j.q.shift();if(j.q.length)return next();try{await wait(j.held)}catch{}j.state='join';hero();sheet(SH.join('Your photo is ready. Join and it sends itself.'));return}
 return push()}
const tellAll=t=>{const n=$('rcsay');if(n)n.textContent=t};
const WHY={offline:'No signal right now. Your photo is saved here.',busy:'We are busy right now. Your photo is saved here.',slow:'Wow, that is a lot of receipts. Try again in an hour.',big:'That photo is too large to send. Try from a little farther away.'};
const fail=e=>{job.state='failed';job.msg=WHY[e.code]||'That did not go through. Your photo is saved here.';hero();tellAll(job.msg)};
async function push(){const j=job;j.state='sending';hero();
 const step=v=>{j.p=Math.max(3,v*96);host().querySelector('.rpgo .on')?.style.setProperty('--p',j.p+'%')};
 try{let r;if(LIVE)r=await AC.send(j.blob,step);else{step(.6);await new Promise(s=>setTimeout(s,500));r={ref:'copy'+Date.now()}}
  if(job!==j)return;if(r.again)j.same++;else{j.ok++;pics.set(r.ref,URL.createObjectURL(j.blob));rows=[{ref:r.ref,at:new Date().toISOString(),state:'reading',items:[]},...(rows||[]).filter(x=>x.ref!==r.ref)];S.sent=rows.length;keep()}
  j.q.shift();return next()}
 catch(e){if(job!==j)return;if(e.code==='out'){gone();await wait([j.blob]).catch(()=>{});job={state:'join',q:[]};if(page==='receipts')draw();sheet(SH.join('Join again and your receipt sends itself.'));return}fail(e)}}
function finish(){const j=job;j.state='done';landed=!!j.ok;unwait();if(page!=='receipts'){if(j.ok)tell('Thank you! Your receipt is in.');return}
 hero();redraw();if(LIVE&&j.ok)load();host().querySelector('.spike').scrollIntoView({block:'center',behavior:'smooth'});tellAll(host().querySelector('.slipb.main p').textContent)}

/* adding a price */
const kindOf=n=>n.length===12?'upc':n.length===13||n.length===8?'ean':n.length===6||n.length===10?'retailer_sku':n.length===9?'other':'';
async function submit(f){
 const d=new FormData(f),r=rows.find(x=>x.ref===f.dataset.ref),i=r?.items.find(x=>id(r,x)===f.dataset.k),no=(t,n)=>{f.querySelector('.say').textContent=t;const e=n&&f.elements[n];if(e){const x=e.length?e[0]:e;x.setAttribute('aria-invalid','true');x.focus()}};
 for(const e of f.elements)e.removeAttribute?.('aria-invalid');f.querySelector('.say').textContent='';
 let type=i?.type,value=i?.value;if(!i){value=String(d.get('num')).replace(/\D/g,'');type=kindOf(value);if(!type)return no('Check the item number. It has 6, 8, 9, 10, 12 or 13 digits.','num')}
 let kind=d.get('kind');if(!kind)return no('Pick how it was priced.','kind');
 const raw=String(d.get('price')).replace(/[$,\s]/g,'');if(!/^\d*\.?\d{1,2}$/.test(raw)||!(+raw>0))return no('Type the price for one, like 12.50.','price');const cents=Math.round(+raw*100);if(cents>1e7)return no('Check that price.','price');
 if(cents===1&&kind!=='penny')kind='penny';if(kind==='penny'&&cents!==1)return no('A penny item rings up at $0.01.','price');
 const store=String(d.get('store')).replace(/\D/g,'').replace(/^0+/,'');if(store.length>4||store&&store.length<3)return no('A store number has 3 or 4 digits.','store');if(kind==='penny'&&!store)return no('For a penny item, add the store number.','store');
 const date=d.get('date');if(!date||date>today())return no('Check the date on the receipt.','date');
 const k=r.ref+'|'+type+':'+value,b=f.querySelector('[type=submit]');if(!i&&told[k]?.ok)return no('You already added that one to this receipt.','num');
 const it={key:i?.key,type,value,name:plain(i||{}),store,cents,kind,date};S.sno=store||S.sno;keep();b.disabled=true;b.textContent='Saving';
 try{let g=told[k]?.g??null;
  if(LIVE){if(kind!=='regular'&&!told[k]){g=await AC.share(it);remember(k,{g,d:kind,c:cents,hand:!i})}await AC.settle(r.ref,it)}else{await new Promise(s=>setTimeout(s,300));g=kind==='regular'?0:3}
  remember(k,{g,d:kind,c:cents,hand:!i,ok:1,new:1});if(!LIVE)setTimeout(()=>{delete told[k]?.new;localStorage.removeItem('sfm-told')},0);if(i){i.done=true;i.cents=cents}open='';
  const left=r.items.findIndex(x=>!x.done);redraw();
  const line=!LIVE?'This is a copy of the site, so nothing was shared.':kind==='regular'?'Saved. Thank you! Clearance items are the ones that earn points.':g>0?`Thank you! You earned ${g} point${g===1?'':'s'}.`:g===0?'Shared, thank you! No points this time: others got there first, or you hit 10 for today.':'Shared, thank you! Your points will show on your badge.';tell(line);$('rcsay').textContent=line;
  (left>=0&&host().querySelector(`[data-ref="${CSS.escape(r.ref)}"] .rpi [data-rc=open]`)||host().querySelector(`[data-ref="${CSS.escape(r.ref)}"] [data-rc=open]`))?.focus({preventScroll:true});if(LIVE&&g)myCard()}
 catch(e){b.disabled=false;b.textContent='Try again';if(e.code==='out'){gone();sheet(SH.join('You were signed out. Join again to add your prices.'));return}no(e.code==='offline'?'No connection. Try again when the signal is back.':e.code==='busy'?'The service is busy. Try again shortly.':/rate limit/.test(e.more||'')?'That is a lot of items in one hour. Try again later.':'That did not save. Check the number and try again.')}}

$('receipts').addEventListener('click',async e=>{const b=e.target.closest('button[data-rc]');if(!b)return;const k=b.dataset.k;
 if(b.dataset.rc==='resend')job.blob?push():begin(job.q);if(b.dataset.rc==='sure'){job.sure=true;next()}if(b.dataset.rc==='drop'){job=null;unwait();hero()}
 if(b.dataset.rc==='again'){bad='';if(rows===null)redraw();load()}
 if(b.dataset.rc==='open'){const was=open;open=k;redraw();const f=host().querySelector('.rpf');if(f){f.querySelector('input').focus({preventScroll:true});f.closest('li').scrollIntoView({block:'nearest',behavior:'smooth'})}else [...host().querySelectorAll('[data-rc=open]')].find(n=>n.dataset.k===was)?.focus({preventScroll:true})}
 if(b.dataset.rc==='see'){b.disabled=true;b.textContent='Opening';try{const u=await AC.picture(k);sheet(`<h2 id="dlgh">Your receipt</h2><img src="${esc(u)}" alt="The receipt photo you sent" referrerpolicy="no-referrer" style="max-height:62vh">${CL}`)}catch(x){if(x.code==='out')gone();tell('The photo did not open. Try again in a minute.')}b.disabled=false;b.textContent='See photo'}});
$('receipts').addEventListener('change',e=>{const n=e.target;if(n.dataset.rc==='file'){const l=[...n.files];n.value='';take(l)}
 if(n.name==='kind'){const f=n.form;if(n.value==='penny')f.elements.price.value='0.01';else if(f.elements.price.value==='0.01')f.elements.price.value='';f.querySelector('[type=submit]').textContent=n.value==='regular'?'Save it':'Share it'}});
$('receipts').addEventListener('submit',e=>{e.preventDefault();submit(e.target)});
return {show,take,clear(){job=null;unwait();rows=null;open='';told={};pics.forEach(u=>URL.revokeObjectURL(u));pics.clear();try{localStorage.removeItem('sfm-told')}catch{}}}
})();
