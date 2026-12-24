// Sign in with Google, without a password and without an outside script.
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
 const t=await pass(),s=user(),n=v=>v==null||!isFinite(v)?null:Number(v),ask=f=>call('/rest/v1/rpc/'+f,{},t).catch(()=>null);
 const [p,x,w]=await Promise.all([call('/rest/v1/contributors?select=handle,onboarding_completed&id=eq.'+encodeURIComponent(s.id),null,t).catch(()=>null),ask('get_my_reputation_summary'),ask('get_my_reward_points')]);
 return {handle:p?.[0]?.onboarding_completed?p[0].handle:'',xp:n(x?.lifetime_xp),finds:n(x?.finds),checks:n(x?.independent_checks),points:n(w?.balance)}}
async function out(){const s=user();drop(ME);if(s)await call('/auth/v1/logout?scope=local',{},s.token,5000).catch(()=>{})}
return {LIVE,user,start,finish,card,out}
})();
