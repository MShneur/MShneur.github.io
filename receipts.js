// The Receipts page. It loads the first time someone opens #/receipts and uses the helpers in index.html.
// Take a photo, cover your details, send it, then confirm the items found on it.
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
.rps{max-width:760px;margin-inline:auto}.rpn{max-width:46em;padding:18px 0 0;font-size:15px;color:var(--mute)}.rpn a{color:var(--go);font-weight:700;text-decoration:underline;text-underline-offset:3px}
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
#mk{width:100vw;height:100dvh;max-width:none;max-height:none;margin:0;padding:0;border:0;background:#14181C;color:#fff;overflow:hidden}#mk[open]{display:grid;grid-template-rows:auto minmax(0,1fr) auto}#mk::backdrop{background:#14181C}
.mkt{padding:calc(10px + env(safe-area-inset-top)) 16px 10px}.mkt div{display:flex;align-items:center;justify-content:space-between;gap:12px}.mkt h2{font:850 27px/1 Archivo,sans-serif;letter-spacing:-.035em;color:var(--tag)}.mkt button{flex:none;width:48px;height:48px;margin-right:-12px;font-size:30px;line-height:1}
.mkt p{max-width:44em;font-size:15px;line-height:1.4}.mkv{position:relative;display:grid;place-items:center;overflow:hidden;padding:0 10px}.mkv canvas{display:block;touch-action:none;cursor:crosshair;background:#FDFCF8;outline-offset:2px}
.mkb{padding:12px 16px calc(12px + env(safe-area-inset-bottom));background:#1C2126}.mkb .r{display:grid;grid-template-columns:auto auto minmax(0,1fr);gap:10px;max-width:640px;margin:auto}.mkb .r button{min-height:56px;padding:0 16px;font-weight:700;border-radius:4px}.mkb .r button:not(.btn){box-shadow:inset 0 0 0 2px #59636B}.mkb button:disabled{opacity:.45;cursor:default}
.mkb .btn{position:relative;overflow:hidden;font-size:18px;white-space:normal;line-height:1.15}.mkb .btn.on{opacity:1!important;background:linear-gradient(90deg,#FFD60A var(--p,0%),#8A7A1E var(--p,0%));transition:none}.mkb p{max-width:640px;margin:9px auto 0;font-size:14px;line-height:1.4;color:#DDE3E7}.mkb p.bad{padding-left:10px;border-left:5px solid var(--tag);color:#fff;font-weight:700}
#mk :focus-visible{outline:3px solid #6FB1FF}
@media(prefers-reduced-motion:no-preference){.slipb.land{animation:land .32s cubic-bezier(.5,0,.9,.5)}@keyframes land{from{translate:0 -120px;opacity:0}40%{opacity:1}}.rpi .pts.new{animation:pop .26s ease-out}@keyframes pop{from{scale:1.35;opacity:0}}}
@media(max-height:760px){.rp .signrow{margin-bottom:0}.spike{margin-top:6px;zoom:.84}.rpgo{margin-top:14px}}@media(max-height:620px){.rp{display:flex;flex-direction:column}.spike{order:3;margin-top:22px}}@media(max-height:700px){.mkt p{font-size:14px}.mkb .r button{min-height:50px}}@media(min-width:900px){.rpl>li{grid-template-columns:78px minmax(0,1fr)}.rpl .th,.rpl .th svg{width:78px;height:106px}.rpi{grid-column:2}}
`}));
const CAM='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M4 8h4l2-3h4l2 3h4v11H4zM12 16.500a3.500 3.500 0 1 0 0-7 3.500 3.500 0 0 0 0 7z"/></svg>';
const THUMB='<svg viewBox="0 0 62 84" aria-hidden="true"><path fill="#C2C0B8" d="M18 12h26v4H18zM10 24h28v3H10zM44 24h8v3h-8zM10 32h22v3H10zM44 32h8v3h-8zM10 48h25v3H10zM44 48h8v3h-8zM10 60h16v3H10z"/><path fill="#FFD60A" d="M6 38h50v7H6z"/></svg>';
// Copies of this site that are not at savingsfor.me show one made-up receipt, so the page can be tried.
const SAMPLE=[{ref:'sample',at:new Date(Date.now()-36e5*20).toISOString(),state:'read',items:[{key:'a',type:'upc',value:'012345678905',name:'Sample: 20V cordless drill kit',store:'',cents:null,done:false},{key:'b',type:'upc',value:'036000291452',name:'Sample: LED shop light, 4 ft',store:'',cents:null,done:false}]}];
let rows=null,bad='',open='',pics=new Map(),landed=false,told={};
try{told=JSON.parse(localStorage.getItem('sfm-told'))||{}}catch{}
const remember=(k,v)=>{told[k]=v;const l=Object.entries(told);if(l.length>300)told=Object.fromEntries(l.slice(-300));try{localStorage.setItem('sfm-told',JSON.stringify(told))}catch{}};
const host=()=>$('receipts'),id=(r,i)=>r.ref+'|'+i.type+':'+i.value,today=()=>{const d=new Date();return new Date(d-d.getTimezoneOffset()*6e4).toISOString().slice(0,10)},local=t=>{const d=new Date(t);return new Date(d-d.getTimezoneOffset()*6e4).toISOString().slice(0,10)};
const when=t=>new Date(t).toLocaleString('en-US',{month:'short',day:'numeric',hour:'numeric',minute:'2-digit'}),plain=i=>i.name&&!/^Item [\w-]+$/.test(i.name)?i.name:'',things=n=>n+' item'+(n===1?'':'s');
const TYPES={upc:'Barcode',ean:'Barcode',retailer_sku:'Store number',model:'Model',other:'Item number'};
// Items typed by hand are only remembered on this device, next to the receipt they came from.
const typed=r=>Object.entries(told).filter(([k,v])=>v.hand&&k.startsWith(r.ref+'|')).map(([k,v])=>({hand:true,type:k.split('|')[1].split(':')[0],value:k.split(':')[1],name:'',cents:v.c,done:true}));
const say=r=>{const left=r.items.filter(i=>!i.done).length;
 if(r.lost)return 'The items did not load. Try again in a minute.';
 if(left)return 'We read it. Confirm the items that are right.';
 if(r.items.length)return 'All done. Thank you.';
 return {reading:'We are reading it, usually within a day. Your items will show here.',read:'We read it, but found no item numbers. You can type one.',needs_review:'This one is hard to read. You can type an item number.',failed:'We could not read this one. Send a sharper photo, or type an item number.'}[r.state]||'Received.'};
function item(r,i){
 const k=id(r,i),t=told[k],nm=plain(i),num=`${TYPES[i.type]||'Item'} ${i.value}`,done=i.done||t?.ok;
 const end=!done?open===k?'':`<button class="btn" data-rc="open" data-k="${esc(k)}">Confirm<span class="vh"> ${esc(nm||num)}</span></button>`:t?.g>0?`<span class="pts${t.new?' new':''}">+${t.g}<span class="vh"> points</span></span>`:`<span class="pts no">${t?.g===0&&t.d!=='regular'?'Shared, no points':t?.d==='regular'?'Saved':'Confirmed'}</span>`;
 return `<li><div class="h"><div><b>${esc(nm||num)}</b><small>${nm?esc(num):''}${nm&&i.cents!=null?', ':''}${i.cents!=null?money(i.cents):''}</small></div>${end}</div>${open===k&&!done?form(r,i):''}</li>`}
function form(r,i){return `<form class="rpf" data-ref="${esc(r.ref)}" data-k="${i?esc(id(r,i)):''}" novalidate>${i?'':'<label class="f">Item number <small>the long number on the item’s line</small><input name="num" inputmode="numeric" autocomplete="off" maxlength="20"></label>'}
<fieldset class="kinds"><legend>How was it priced?</legend>${[['clearance','Clearance'],['penny','Penny'],['regular','Regular']].map(([v,n])=>`<label><input type="radio" name="kind" value="${v}">${n}</label>`).join('')}</fieldset>
<label class="f half">Price for one<input name="price" inputmode="decimal" autocomplete="off" maxlength="9" placeholder="0.00"></label><label class="f half">Store number<input name="store" inputmode="numeric" autocomplete="off" maxlength="5" placeholder="Optional" value="${esc(S.sno||'')}"></label>
<label class="f">Date on the receipt<input name="date" type="date" max="${today()}" value="${local(r.at)}"></label>
<p class="say" role="alert"></p><button class="btn k" type="submit">Confirm and share</button><button class="link" type="button" data-rc="open" data-k="">Not now</button></form>`}
function list(){
 if(rows===null)return `<p class="rpx" role="status">${bad?`${bad} <button class="link" data-rc="again">Try again</button>`:'Getting your receipts.'}</p>`;
 if(!rows.length)return '<p class="rpx">Nothing sent yet. Your receipts and their items will show here.</p>';
 return `${bad?`<p class="rpx">${bad} <button class="link" data-rc="again">Try again</button></p>`:''}<ul class="rpl">${rows.map(r=>{const all=[...r.items,...typed(r)],n=r.items.filter(i=>!i.done&&!told[id(r,i)]?.ok).length,pic=pics.get(r.ref);
 return `<li data-ref="${esc(r.ref)}"><span class="th" aria-hidden="true">${pic?`<img src="${pic}" alt="">`:THUMB}</span><div><h3>${when(r.at)}${n?`<small>${n} to confirm</small>`:''}</h3><p class="st">${say({...r,items:r.items.map(i=>({...i,done:i.done||told[id(r,i)]?.ok}))})}</p>${r.ref==='sample'||pic?'':`<button class="link" data-rc="see" data-k="${esc(r.ref)}">See photo</button>`}${open===r.ref+'|new'?'':`<button class="link" data-rc="open" data-k="${esc(r.ref)}|new">Type an item</button>`}</div>${all.length||open===r.ref+'|new'?`<ul class="rpi">${all.map(i=>item(r,i)).join('')}${open===r.ref+'|new'?`<li>${form(r)}</li>`:''}</ul>`:''}</li>`}).join('')}</ul>`}
function draw(){
 const inn=S.member,few=Math.min(2,rows?.length||0);
 host().innerHTML=`<div class="lane rp"><div class="signrow"><div class="sign"><h1>Receipts</h1><p>Clearance ${inn?'and penny ':''}items on your Home Depot receipts earn points.</p></div></div>
<div class="spike"><span class="base"></span><span class="pin low"></span>${few>1?'<span class="slipb old" style="--r:-13deg"></span>':''}${few?'<span class="slipb old" style="--r:9deg"></span>':''}<div class="slipb main${landed?' land':''}" style="--r:-2deg"><ol><li><span>1</span>Take a photo</li><li><span>2</span>Cover your details</li><li><span>3</span>Confirm the items</li></ol><dl><dt>First to report</dt><dd>+3</dd><dt>Second</dt><dd>+1</dd><dt>Most in a day</dt><dd>10</dd></dl></div><span class="pin tip"></span></div>
<div class="rpgo">${inn?`<label class="btn file">${CAM}Take a photo<input type="file" accept="image/*" capture="environment" data-rc="file"></label><label class="file">Choose from my photos<input type="file" accept="image/*" multiple data-rc="file"></label>`:'<button class="btn" data-do="join">Join to send a receipt</button>'}</div></div>
<div class="rps"><p class="rpn">The photo stays private. Other members only see the item, price, date and store number, and only after you confirm them. Points show on your badge and have no cash value. <a href="privacy.html#receipts">How receipts are handled</a></p>
${inn?`<section class="s"><div class="hd"><h2>Your receipts</h2></div><div id="rclist">${list()}</div></section>`:''}</div><p class="vh" id="rcsay" role="status"></p>`;
 landed=false;for(const t of Object.values(told))delete t.new}
const redraw=()=>{const n=$('rclist');if(n)n.innerHTML=list();for(const t of Object.values(told))delete t.new;tally()};
const tally=()=>ready((rows||[]).filter(r=>r.ref!=='sample').reduce((n,r)=>n+r.items.filter(i=>!i.done&&!told[id(r,i)]?.ok).length,0));
async function load(){
 if(!S.member)return;if(!LIVE){rows??=SAMPLE;redraw();return}
 try{const l=await AC.sent();rows=l;bad='';S.sent=l.length;keep()}catch(e){if(e.code==='out'){gone();tell('You were signed out. Join again to get back in.');return}bad='Your receipts did not load.'}
 if(page==='receipts'&&!host().querySelector('.rpf:focus-within'))redraw();else tally()}
function show(){draw();if(S.member)load()}

/* the marker */
let mk,cv,base=null,marks=[],now=null,queue=[],nth=0,total=0,sending=false,blob=null;
const q=s=>mk.querySelector(s);
function build(){
 mk=document.createElement('dialog');mk.id='mk';mk.setAttribute('aria-labelledby','mkh');
 mk.innerHTML=`<div class="mkt"><div><h2 id="mkh">Cover your details</h2><button data-mk="x" aria-label="Close without sending">×</button></div><p>Swipe over card digits, your name, phone and address. Leave the item numbers, prices, date and store number.</p></div><div class="mkv"><canvas tabindex="0" role="img" aria-label="Your receipt photo. Swipe on it to cover your details."></canvas></div><div class="mkb"><div class="r"><button data-mk="undo">Undo</button><button data-mk="turn">Turn</button><button class="btn" data-mk="send"></button></div><p id="mks" role="status"></p></div>`;
 document.body.append(mk);cv=q('canvas');
 mk.addEventListener('click',e=>{const f=e.target.closest('[data-mk]')?.dataset.mk;if(f==='x')stop();if(f==='undo'){marks.pop();blob=null;paint()}if(f==='turn')turn();if(f==='send')post()});
 mk.addEventListener('cancel',e=>{e.preventDefault();stop()});
 const at=e=>{const b=cv.getBoundingClientRect();return [(e.clientX-b.left)/b.width,(e.clientY-b.top)/b.height]};
 cv.addEventListener('pointerdown',e=>{if(sending||now||e.button)return;cv.setPointerCapture(e.pointerId);now={id:e.pointerId,w:26/Math.max(cv.clientWidth,cv.clientHeight),p:[at(e)]};marks.push(now);blob=null;paint()});
 cv.addEventListener('pointermove',e=>{if(now?.id!==e.pointerId)return;const l=e.getCoalescedEvents?.()||[];for(const c of l.length?l:[e])now.p.push(at(c));paint()});
 for(const t of ['pointerup','pointercancel'])cv.addEventListener(t,e=>{if(now?.id===e.pointerId){now=null;paint()}});
 new ResizeObserver(()=>mk.open&&base?.width&&fit()).observe(q('.mkv'))}
function ink(c,W,H){c.strokeStyle=c.fillStyle='#000';c.lineCap=c.lineJoin='round';for(const m of marks){c.lineWidth=m.w*Math.max(W,H);c.beginPath();const [a,...l]=m.p;c.moveTo(a[0]*W,a[1]*H);c.lineTo(a[0]*W+.01,a[1]*H);for(const p of l)c.lineTo(p[0]*W,p[1]*H);c.stroke()}}
function paint(){const c=cv.getContext('2d');c.drawImage(base,0,0,cv.width,cv.height);ink(c,cv.width,cv.height);q('[data-mk=undo]').disabled=sending||!marks.length}
function fit(){const v=q('.mkv'),w=v.clientWidth-20,h=v.clientHeight,k=Math.min(w/base.width,h/base.height),d=Math.min(2,devicePixelRatio||1);cv.style.width=Math.round(base.width*k)+'px';cv.style.height=Math.round(base.height*k)+'px';cv.width=Math.round(base.width*k*d);cv.height=Math.round(base.height*k*d);paint()}
function turn(){if(sending)return;const n=document.createElement('canvas');n.width=base.height;n.height=base.width;const c=n.getContext('2d');c.translate(n.width,0);c.rotate(Math.PI/2);c.drawImage(base,0,0);free(base);base=n;for(const m of marks)m.p=m.p.map(([x,y])=>[1-y,x]);blob=null;fit()}
const free=c=>{if(c)c.width=c.height=0};
const note=(t,isBad=false)=>{const n=q('#mks');n.className=isBad?'bad':'';n.textContent=t};
const FINE='It goes to a private folder. Nobody else sees an item until you confirm it.';
// Long receipts keep more height, so the print stays big enough to read.
async function shrink(f){
 let b;try{b=await createImageBitmap(f,{imageOrientation:'from-image'})}catch{const u=URL.createObjectURL(f),i=new Image();i.src=u;try{await i.decode();b=i}finally{setTimeout(()=>URL.revokeObjectURL(u),5e3)}}
 const w=b.width,h=b.height;if(!w||!h)throw 0;const L=Math.max(w,h),s=Math.min(w,h),k=Math.min(1,(L/s>2?4000:2400)/L),c=document.createElement('canvas');c.width=Math.round(w*k);c.height=Math.round(h*k);c.getContext('2d').drawImage(b,0,0,c.width,c.height);b.close?.();return c}
// Blurry photos cannot be read, so it says so before a day is lost. It only warns.
function soft(c){const w=480,h=Math.round(w*c.height/c.width),n=document.createElement('canvas');n.width=w;n.height=h;const x=n.getContext('2d',{willReadFrequently:true});const cw=Math.min(c.width,960),ch=cw*h/w;x.drawImage(c,(c.width-cw)/2,Math.max(0,(c.height-ch)/2),cw,Math.min(ch,c.height),0,0,w,h);const d=x.getImageData(0,0,w,h).data,g=new Float32Array(w*h);let hi=0,lo=255,edge=0;for(let i=0;i<g.length;i++){g[i]=.3*d[4*i]+.6*d[4*i+1]+.1*d[4*i+2]}const s=[...g].sort((a,b)=>a-b);lo=s[s.length*.02|0];hi=s[s.length*.98|0];const steps=[];for(let y=1;y<h-1;y++)for(let i=y*w+1;i<y*w+w-1;i++)steps.push(Math.abs(4*g[i]-g[i-1]-g[i+1]-g[i-w]-g[i+w]));steps.sort((a,b)=>b-a);edge=steps[steps.length*.01|0];free(n);return hi-lo>25&&edge/(hi-lo)<SOFT}
const SOFT=.32;
async function take(files){
 const l=[...files].filter(f=>f.size).slice(0,10);if(!l.length)return;queue=l;nth=0;total=l.length;await next()}
async function next(){
 const f=queue.shift();if(!f){finish();return}nth++;
 let c;try{c=await shrink(f)}catch{tell('That photo could not be opened. Try taking it again.');return queue.length?next():finish()}
 if(!mk)build();free(base);base=c;marks=[];now=null;blob=null;sending=false;
 q('[data-mk=send]').textContent=total>1?`Send ${nth} of ${total}`:'Send receipt';for(const b of mk.querySelectorAll('button'))b.disabled=false;
 if(!mk.open)mk.showModal();fit();let b=false;try{b=soft(c)}catch{}note(b?'This photo may be blurry. If you cannot read the numbers, close it and take it again.':FINE,b);q('[data-mk=send]').focus({preventScroll:true})}
let sentN=0,sameN=0;
function finish(){mk?.close();free(base);base=null;const n=sentN,s=sameN;sentN=sameN=0;if(!n&&!s)return;
 landed=!!n;draw();if(LIVE)load();host().querySelector('.spike').scrollIntoView({block:'center',behavior:'smooth'});
 tell(n?LIVE?`${n>1?n+' receipts sent':'Got it'}. We usually read ${n>1?'them':'it'} within a day.`:'This is a copy of the site, so nothing was sent.':'You already sent that one.')}
function stop(){if(sending)return;queue=[];finish();host()?.querySelector('.rpgo input')?.focus({preventScroll:true})}
const flat=async()=>{const c=document.createElement('canvas');c.width=base.width;c.height=base.height;const x=c.getContext('2d');x.drawImage(base,0,0);ink(x,c.width,c.height);let b;for(const k of [.86,.72,.55]){b=await new Promise(r=>c.toBlob(r,'image/jpeg',k));if(b&&b.size<=48e5)break}free(c);if(!b||b.size>48e5)throw Object.assign(new Error('big'),{code:'big'});return b};
const WHY={offline:'No connection. Your photo is still here. Try again when the signal is back.',busy:'The service is busy. Your photo is still here. Try again shortly.',slow:'That is a lot of photos in one hour. Try again a little later.',big:'That photo is too large to send. Take it again from a little farther away.'};
async function post(){
 if(sending)return;sending=true;const b=q('[data-mk=send]'),old=b.textContent;for(const x of mk.querySelectorAll('button'))x.disabled=true;b.classList.add('on');b.style.setProperty('--p','3%');b.textContent='Sending';note('Sending your receipt.');
 try{blob??=await flat();let r;if(LIVE)r=await AC.send(blob,p=>b.style.setProperty('--p',Math.max(3,p*96)+'%'));else{await new Promise(s=>setTimeout(s,500));r={ref:'copy'+Date.now()}}
  if(r.again)sameN++;else{sentN++;pics.set(r.ref,URL.createObjectURL(blob));rows=[{ref:r.ref,at:new Date().toISOString(),state:'reading',items:[]},...(rows||[]).filter(x=>x.ref!==r.ref)];S.sent=rows.length;keep()}
  b.classList.remove('on');sending=false;await next()}
 catch(e){sending=false;b.classList.remove('on');for(const x of mk.querySelectorAll('button'))x.disabled=false;b.textContent='Try again';paint();
  if(e.code==='out'){mk.close();queue=[];gone();sheet(SH.join('You were signed out. Join again, then send the receipt.'));return}
  note(WHY[e.code]||'It did not go through. Your photo is still here. Try again.',true)}}

/* confirming an item */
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
  const line=!LIVE?'This is a copy of the site, so nothing was shared.':kind==='regular'?'Saved with your receipt. Regular prices do not earn points.':g>0?`Shared. You earned ${g} point${g===1?'':'s'}.`:g===0?'Shared. No points this time: it was already reported, or you reached 10 for today.':'Shared. Your points will show on your badge.';tell(line);$('rcsay').textContent=line;
  (left>=0&&host().querySelector(`[data-ref="${CSS.escape(r.ref)}"] .rpi [data-rc=open]`)||host().querySelector(`[data-ref="${CSS.escape(r.ref)}"] [data-rc=open]`))?.focus({preventScroll:true});if(LIVE&&g)myCard()}
 catch(e){b.disabled=false;b.textContent='Try again';if(e.code==='out'){gone();sheet(SH.join('You were signed out. Join again to confirm your items.'));return}no(e.code==='offline'?'No connection. Try again when the signal is back.':e.code==='busy'?'The service is busy. Try again shortly.':/rate limit/.test(e.more||'')?'That is a lot of items in one hour. Try again later.':'That did not save. Check the number and try again.')}}

$('receipts').addEventListener('click',async e=>{const b=e.target.closest('button[data-rc]');if(!b)return;const k=b.dataset.k;
 if(b.dataset.rc==='again'){bad='';if(rows===null)redraw();load()}
 if(b.dataset.rc==='open'){const was=open;open=k;redraw();const f=host().querySelector('.rpf');if(f){f.querySelector('input').focus({preventScroll:true});f.closest('li').scrollIntoView({block:'nearest',behavior:'smooth'})}else [...host().querySelectorAll('[data-rc=open]')].find(n=>n.dataset.k===was)?.focus({preventScroll:true})}
 if(b.dataset.rc==='see'){b.disabled=true;b.textContent='Opening';try{const u=await AC.picture(k);sheet(`<h2 id="dlgh">Your receipt</h2><img src="${esc(u)}" alt="The receipt photo you sent" referrerpolicy="no-referrer" style="max-height:62vh"><p class="mute">Only you can open this photo here.</p>${CL}`)}catch(x){if(x.code==='out')gone();tell('The photo did not open. Try again in a minute.')}b.disabled=false;b.textContent='See photo'}});
$('receipts').addEventListener('change',e=>{const n=e.target;if(n.dataset.rc==='file'){const l=[...n.files];n.value='';take(l)}
 if(n.name==='kind'){const f=n.form;if(n.value==='penny')f.elements.price.value='0.01';else if(f.elements.price.value==='0.01')f.elements.price.value='';f.querySelector('[type=submit]').textContent=n.value==='regular'?'Save with my receipt':'Confirm and share'}});
$('receipts').addEventListener('submit',e=>{e.preventDefault();submit(e.target)});
return {show,take,clear(){rows=null;open='';told={};pics.forEach(u=>URL.revokeObjectURL(u));pics.clear();try{localStorage.removeItem('sfm-told')}catch{}}}
})();
