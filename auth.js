// Sign in with Google, without a password and without an outside script, and a member's receipts.
// Everything that talks to the account service is in this file. If that service ever changes, only this file changes;
// Google keeps sending people back to savingsfor.me/auth/callback either way.
window.Account=(()=>{
const HOME='https://savingsfor.me',BACK=HOME+'/auth/callback',LIVE=location.origin===HOME;
const CLIENT='523802026570-if6q405i9iicpd1nngn1oeq7pf2e05v1.apps.googleusercontent.com';
const API='https://thtliteakxkqkcejncpm.supabase.co',KEY='sb_publishable_pIcfSGKg_X1zUV9zMj4yBw_h--t9LEa';// a public key: it only opens what a visitor may see
const ME='sfm-account',TRY='sfm-signin',MIN=6e4;
const get=k=>{try{return JSON.parse(localStorage.getItem(k))}catch{return null}},put=(k,v)=>localStorage.setItem(k,JSON.stringify(v)),drop=k=>{try{localStorage.removeItem(k)}catch{}};
const b64=b=>btoa(String.fromCharCode(...b)).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,''),rand=()=>b64(crypto.getRandomValues(new Uint8Array(32)));
const sha=async t=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(t)))].map(b=>b.toString(16).padStart(2,'0')).join('');
const claims=t=>JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(t.split('.')[1].replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0))));
const oops=(code,more='')=>Object.assign(new Error(code),{code,more});
async function call(path,body,token,ms=12000){
 let r;try{r=await fetch(API+path,{method:body?'POST':'GET',headers:{apikey:KEY,...(body&&{'Content-Type':'application/json'}),...(token&&{Authorization:'Bearer '+token})},body:body&&JSON.stringify(body),signal:AbortSignal.timeout?.(ms)})}catch{throw oops('offline')}
 const j=await r.json().catch(()=>null);
 if(!r.ok)throw oops(r.status===429||r.status>499?'busy':'refused',String(j?.error_description||j?.msg||j?.message||r.status));
 return j}
const hold=(r,old={})=>{const u=r.user||{},m=u.user_metadata||{},s={id:u.id||old.id,email:u.email||old.email||'',name:old.name||m.given_name||m.full_name||m.name||'',token:r.access_token,again:r.refresh_token,until:Date.now()+(r.expires_in||3600)*1000};put(ME,s);return s};
const user=()=>{const s=get(ME);return s?.id&&s.again?s:null};
// Leaves for Google. The two random values prove that the answer belongs to this visit.
async function start(){
 const raw=rand(),state=rand();
 put(TRY,{raw,state,at:Date.now(),to:/^#\/[\w/-]*$/.test(location.hash)?location.hash:'#/me'});
 location.assign('https://accounts.google.com/o/oauth2/v2/auth?'+new URLSearchParams({client_id:CLIENT,redirect_uri:BACK,response_type:'id_token',scope:'openid email profile',nonce:await sha(raw),state,prompt:'select_account'}))}
// Runs on /auth/callback. Gives back the page to return to.
async function finish(){
 const q=new URLSearchParams(location.hash.slice(1)||location.search),t=q.get('id_token'),p=get(TRY);
 history.replaceState(null,'',location.pathname);drop(TRY);
 if(q.get('error'))throw oops(q.get('error')==='access_denied'?'cancelled':'google',q.get('error'));
 if(!t||!p||p.state!==q.get('state')||Date.now()-p.at>15*MIN){if(!t&&user())return '#/me';throw oops('stale')}
 let c;try{c=claims(t)}catch{throw oops('stale')}
 if(c.aud!==CLIENT||c.nonce!==await sha(p.raw))throw oops('stale');
 const r=await call('/auth/v1/token?grant_type=id_token',{provider:'google',id_token:t,nonce:p.raw}).catch(e=>{throw /audience/i.test(e.more)?oops('notyet',e.more):e});
 hold(r,{name:c.given_name||c.name||''});return p.to}
// A pass lasts about an hour. One tab renews it while the others wait. It keeps its turn a moment longer,
// because browsers show other tabs what was saved a few milliseconds late.
async function pass(){
 const ok=()=>{const s=user();if(!s)throw oops('out');return s.until-Date.now()>MIN?s.token:''};
 const renew=async()=>{const t=ok();if(t)return t;const s=user();
  try{const n=hold(await call('/auth/v1/token?grant_type=refresh_token',{refresh_token:s.again}),s);await new Promise(r=>setTimeout(r,120));return n.token}catch(e){if(e.code==='refused'){drop(ME);throw oops('out')}throw e}};
 return ok()||(navigator.locks?navigator.locks.request('sfm-account',renew):renew())}
// The member's own username, XP and counts. Anything that does not answer comes back as null, never as zero.
async function card(){
 const t=await pass(),s=user(),n=v=>v==null||!isFinite(v)?null:Number(v),rpc=f=>call('/rest/v1/rpc/'+f,{},t).catch(()=>null);
 const [p,x,w]=await Promise.all([call('/rest/v1/contributors?select=handle,onboarding_completed&id=eq.'+encodeURIComponent(s.id),null,t).catch(()=>null),rpc('get_my_reputation_summary'),rpc('get_my_reward_points')]);
 return {handle:p?.[0]?.onboarding_completed?p[0].handle:'',xp:n(x?.lifetime_xp),finds:n(x?.finds),checks:n(x?.independent_checks),points:n(w?.balance)}}
// Receipts. Each photo goes into the member's own private folder, and is read there by our own computer.
const BOX='penny-proof-images',ask=async(f,b)=>call('/rest/v1/rpc/'+f,b,await pass());
const lift=(path,blob,t,tell)=>new Promise((ok,no)=>{const x=new XMLHttpRequest();x.open('POST',API+'/storage/v1/object/'+BOX+'/'+path);x.timeout=12e4;for(const [k,v] of [['apikey',KEY],['Authorization','Bearer '+t],['Content-Type','image/jpeg'],['x-upsert','false']])x.setRequestHeader(k,v);
 x.upload.onprogress=e=>e.lengthComputable&&tell?.(e.loaded/e.total);x.onload=()=>x.status<300?ok():no(oops(x.status===429||x.status>499?'busy':'refused',x.responseText.slice(0,200)));x.onerror=x.ontimeout=()=>no(oops('offline'));x.send(blob)});
async function send(blob,tell){
 const t=await pass(),me=user().id,path=`${me}/camera/${Date.now()}-${rand().replace(/[^a-z0-9]/gi,'').slice(0,8)}.jpg`,sum=[...new Uint8Array(await crypto.subtle.digest('SHA-256',await blob.arrayBuffer()))].map(b=>b.toString(16).padStart(2,'0')).join('');
 const toss=()=>fetch(API+'/storage/v1/object/'+BOX,{method:'DELETE',headers:{apikey:KEY,Authorization:'Bearer '+t,'Content-Type':'application/json'},body:JSON.stringify({prefixes:[path]})}).catch(()=>{});
 await lift(path,blob,t,tell);
 const tie=()=>ask('submit_member_photo_v1',{p_path:path,p_sha256:sum,p_kind:'receipt',p_scanned_code:null});
 let r,twice=false;try{r=await tie()}catch(e){if(e.code==='out')throw e;twice=true;r=await tie()}
 if(!r?.ok){toss();throw oops(r?.reason_code==='slow_down'?'slow':'refused',r?.reason_code)}
 const again=r.reason_code==='photo_already_sent';if(again&&!twice)toss();// the same picture is already there; after a second try it may be this very one, so that one stays
 return {ref:r.photo_ref,again:again&&!twice}}
// Every photo the member sent, with the items found on it.
async function sent(){
 const [p,c]=await Promise.all([ask('get_my_photos_v1',{p_limit:40}),ask('get_my_photo_cards_v1',{p_limit:40}).catch(e=>{if(e.code==='out')throw e;return null})]);
 return (p||[]).map(x=>({ref:x.photo_ref,at:x.created_at,state:x.status,lost:!c,items:(c||[]).filter(i=>i.photo_ref===x.photo_ref).map(i=>({key:i.card_key,type:i.identifier_type,value:i.identifier_value,name:i.product_name,store:i.owner_store_code||'',cents:i.owner_price_cents,done:i.review_state==='confirmed'}))}))}
const waiting=async()=>(await ask('get_my_photo_cards_v1',{p_limit:40})||[]).filter(i=>i.review_state!=='confirmed').length;
async function picture(ref){
 const p=(await ask('get_my_photo_preview_paths_v1',{p_photo_refs:[ref]}))?.[0]?.storage_path;if(!p)throw oops('refused');
 const u=(await call('/storage/v1/object/sign/'+BOX,{expiresIn:120,paths:[p]},await pass()))?.[0]?.signedURL;if(!u)throw oops('refused');return API+'/storage/v1'+u}
// The member confirms an item. Clearance and penny items are shared with other members, and the account service decides the points.
const purse=()=>ask('get_my_reward_points',{}).then(w=>w?.balance==null?null:Number(w.balance),()=>null);
async function share(i){
 const had=await purse();
 await ask('submit_community_lead_v2',{p_retailer_slug:'home-depot',p_identifier_type:i.type,p_identifier_value:i.value,p_observed_label:i.name||null,p_store_code:i.store?i.store.padStart(4,'0'):null,p_region:null,p_reported_price_cents:i.cents,p_deal_kind:i.kind,p_source_observed_at:new Date(Math.min(Date.now(),Date.parse(i.date+'T12:00:00'))).toISOString(),p_aisle:null,p_bay:null});
 const now=await purse();return had==null||now==null?null:now-had}
const settle=(ref,i)=>i.key?ask('confirm_my_photo_card_v1',{p_photo_ref:ref,p_card_key:i.key,p_identifier:null,p_store_code:i.store||null,p_price_cents:i.cents}).then(r=>{if(!r?.ok)throw oops('refused',r?.reason_code)}):ask('add_member_photo_details_v1',{p_photo_ref:ref,p_identifier:i.value,p_store_code:i.store||null,p_price_cents:i.cents,p_note:null}).catch(()=>{});
async function out(){const s=user();drop(ME);if(s)await call('/auth/v1/logout?scope=local',{},s.token,5000).catch(()=>{})}
// The penny shelf: items with their small picture, and one large picture at a time. Only a signed-in member gets an answer.
const finds=(n,from)=>ask('penny_proof_shelf_v1',{p_limit:n,p_offset:from}),proof=id=>ask('penny_proof_picture_v1',{p_evidence_id:id});
return {LIVE,user,start,finish,card,out,send,sent,waiting,picture,share,settle,finds,proof}
})();
