// Penny Deals: the real shelf for members who turned it on. index.html draws the shelf and its sign; this file fills it.
// Every picture is made from a photo a member sent in, with private details cut away. Signed-out visitors get none of this:
// the account service only answers a signed-in member.
window.Finds=(()=>{
const $=i=>document.getElementById(i),esc=t=>String(t??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';'),PAGE=24,TILT=[-2,1.5,-1,2,-1.5];
const HOW={receipt:'From a store receipt',screen:'From a store price scanner',lookup:'From a store screen',register:'From the register screen',online:'From an online order',photo:'From a store photo'};
let items=[],total=0,busy=null,who='',err='',open=null;const full=new Map();
document.head.insertAdjacentHTML('beforeend',`<style>
.pf .it{min-width:0;flex:0 0 auto;width:calc(var(--h) - 6px)}.pf .stand{padding:0 5px;width:100%}.pf .stand img{display:block;width:100%;height:auto;aspect-ratio:1;border-radius:7px;box-shadow:0 2px 8px rgba(20,25,30,.35)}
.pf .stand:hover img{translate:0 -4px}.pf .cent{pointer-events:none}.pf .more{display:grid;place-items:center;height:var(--h)}.pf .wait{display:block;width:100%;aspect-ratio:1;border-radius:7px;background:rgba(28,33,38,.12)}
.sheet .proof{display:block;width:100%;height:auto;max-height:none;aspect-ratio:1;border-radius:10px;background:#1C2126}.sheet .two{display:grid;grid-template-columns:1fr 1fr;gap:10px}.sheet .two .btn{padding:0 8px}.sheet .btn[aria-pressed=true]{background:var(--blk);color:#fff}
</style>`);
const day=d=>{const t=new Date(d+'T12:00:00');return isNaN(t)?'':t.toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric'})};
const src=b=>'data:image/webp;base64,'+b;
function get(){
 return busy||=(async()=>{err='';try{const r=await Account.finds(PAGE,items.length);total=r?.total||0;items=items.concat((r?.items||[]).filter(n=>!items.some(x=>x.product_id===n.product_id)))}catch(e){err=e.code||'busy'}busy=null})()}
const card=(x,i)=>{const p=x.pictures.find(q=>q.thumb)||x.pictures[0],n=esc(x.name);
 return `<div class="it"><button class="stand" data-find="${i}" tabindex="-1" aria-hidden="true"><img alt="" width="360" height="360" loading="lazy" src="${src(p.thumb)}"></button><span class="lab">${n}</span><div class="hang"><button class="tag solo" data-find="${i}" style="--t:${TILT[i%5]}deg"><span class="vh">${n}, </span><span class="cent">1¢</span><em>See proof</em></button></div>${onA(x.name,' sm')}</div>`};
function paint(focus){
 const box=$('finds'),row=box?.querySelector('.row'),cap=box?.querySelector('.cap2');if(!row||box.dataset.on!=='yes')return;
 const x=row.scrollLeft;row.classList.add('pf');row.setAttribute('aria-label','Penny shelf');
 row.innerHTML=items.map(card).join('')+(busy?`<div class="it"><span class="stand"><span class="wait"></span></span><span class="lab" role="status">Loading</span></div>`.repeat(items.length?1:3)
  :err?'<div class="it"><div class="more"><button class="btn" data-find="again">Try again</button></div><span class="lab">Did not load</span></div>'
  :items.length<total?`<div class="it"><div class="more"><button class="btn" data-find="more">More</button></div><span class="lab">${total-items.length} more</span></div>`:'');
 row.scrollLeft=x;if(focus!=null)row.querySelectorAll('.tag')[focus]?.focus({preventScroll:true});
 cap.textContent=err==='offline'?'No signal. The shelf will load when you are back online.':err?'The shelf did not load. Try again in a minute.':busy&&!items.length?'Getting the shelf.'
  :total?`${total} items a member showed ringing up for a penny. A penny price can be gone the same day, so check before you drive.`:'Nothing on the shelf right now.'}
async function show(){
 const me=Account.user()?.id||'';if(me!==who){who=me;items=[];total=0;err='';full.clear()}
 if(!items.length&&!err)get();paint();if(busy){await busy;paint()}}
function sheet(){
 const {x,k}=open,p=x.pictures[k],b=full.get(p.id);
 $('sheet').innerHTML=`<h2 id="dlgh">${esc(x.name)}</h2><img class="proof" width="900" height="900" alt="${esc(HOW[p.style]||'Proof')}: ${esc(x.name)} at 1 cent"${b?` src="${src(b)}"`:p.thumb?` src="${src(p.thumb)}"`:''}>
 ${x.pictures.length>1?`<div class="two">${x.pictures.map((q,i)=>`<button class="btn o" data-find="p${i}" aria-pressed="${i===k}">Picture ${i+1}</button>`).join('')}</div>`:''}
 <p>${HOW[p.style]||'From a member'}. Last seen ${day(x.day)}. Stores often pull these, so it is a lead, not a promise.</p><p role="status">${open.bad?'The large picture did not load.':''}</p><button class="btn k" data-do="close">Close</button>`}
async function load(){
 const o=open,p=o.x.pictures[o.k];if(full.has(p.id))return;
 try{const b=await Account.proof(p.id);if(!b)throw 0;full.set(p.id,b);o.bad=false}catch{o.bad=true}
 if(open===o&&$('dlg').open&&o.x.pictures[o.k]===p){const had=document.activeElement?.dataset?.find;sheet();if(had)$('sheet').querySelector(`[data-find="${had}"]`)?.focus({preventScroll:true})}}
$('finds').addEventListener('click',async e=>{const v=e.target.closest('[data-find]')?.dataset.find;if(v==null)return;
 if(v==='again'||v==='more'){const n=items.length;get();paint();await busy;paint(n);return}
 open={x:items[v],k:0};sheet();$('dlg').showModal();$('dlg').scrollTop=0;load()});
$('sheet').addEventListener('click',e=>{const v=e.target.closest('[data-find]')?.dataset.find;if(!open||!/^p\d$/.test(v||''))return;open.k=+v[1];open.bad=false;sheet();$('sheet').querySelector(`[data-find="${v}"]`).focus({preventScroll:true});load()});
addEventListener('online',()=>{if(err){err='';show()}});
return {show}})();
