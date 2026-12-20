/* Private workspace connector. Public Supabase key only; authorization is enforced by database policies/RPCs. */
'use strict';
const CLOUD_ROW_KEYS=['group','email','name','phone','status','lives','state','carrier','effective','termination','consent','erAllowance','erApplied','fullPremium','age','tier'];
const Cloud={session:null,member:null,members:[],invitations:[],revision:null,epoch:0,busy:false,snapshotDate:'',refreshing:null,authEmail:'',lastCodeAt:0,lastRequestAt:0};
function storedFieldAudit(rows){
 if(rows===null||rows===undefined)return {uploaded:false,rows:0,unexpectedFields:[],invalidRows:0};
 if(!Array.isArray(rows))return {uploaded:true,rows:0,unexpectedFields:[],invalidRows:1};
 const unexpected=new Set();let invalidRows=0;const observed=new Set();
 for(const row of rows){if(!row||typeof row!=='object'||Array.isArray(row)){invalidRows++;continue}for(const key of Object.keys(row)){observed.add(key);if(!CLOUD_ROW_KEYS.includes(key))unexpected.add(key)}}
 const numericCoverage={};for(const field of ['erAllowance','fullPremium','erApplied','age']){numericCoverage[field]={numeric:0,text:0,missing:0};for(const r of rows){const v=r?.[field];if(typeof v==='number'&&Number.isFinite(v))numericCoverage[field].numeric++;else if(typeof v==='string'&&v.trim())numericCoverage[field].text++;else numericCoverage[field].missing++}}return {uploaded:true,rows:rows.length,observedFields:[...observed].sort(),unexpectedFields:[...unexpected].sort(),invalidRows,numericCoverage};
}
function storedAuditPanel(){const audit=Cloud.fieldAudit;if(!audit)return '';const row=(name,r)=>`<tr><td>${name}</td><td>${r.uploaded?fmt(r.rows):'Not uploaded'}</td><td>${!r.uploaded?'Not checked':r.invalidRows||r.unexpectedFields.length?'Unexpected fields or format found':'Passed · no fields outside the allowlist'}</td><td>${r.unexpectedFields.length?esc(r.unexpectedFields.join(', ')):'None'}</td></tr>`;return `<div class="panel-head"><div><h2>Stored report field audit</h2><div class="sub">Checks the latest baseline and current report returned by shared storage, before the browser filters any fields.</div></div><button id="recheck-fields">Recheck stored fields</button></div><div class="scroll"><table><thead><tr><th>Report</th><th>Rows checked</th><th>Result</th><th>Unexpected field names</th></tr></thead><tbody>${row('2026 baseline',audit.baseline)}${row('2027 current',audit.current)}</tbody></table></div><h3 style="margin-top:22px">Saved cost values</h3><div class="scroll"><table><thead><tr><th>Report</th><th>Numeric allowance rows</th><th>Numeric premium rows</th><th>Values stored as text</th></tr></thead><tbody>${['baseline','current'].map(kind=>{const r=audit[kind],n=r.numericCoverage;return `<tr><td>${kind==='baseline'?'2026 baseline':'2027 current'}</td><td>${r.uploaded?fmt(n?.erAllowance.numeric||0)+' / '+fmt(r.rows):'Not uploaded'}</td><td>${r.uploaded?fmt(n?.fullPremium.numeric||0)+' / '+fmt(r.rows):'Not uploaded'}</td><td>${r.uploaded?fmt((n?.erAllowance.text||0)+(n?.fullPremium.text||0)):'—'}</td></tr>`}).join('')}</tbody></table></div><p class="sub" style="margin-top:14px">Checked ${esc(new Date(audit.checkedAt).toLocaleString())}. Only the latest loaded reports are checked here, not every historical snapshot. This verifies field names, not that all PHI has been removed.</p><details><summary>Retained fields and privacy scope</summary><p class="sub">${CLOUD_ROW_KEYS.map(esc).join(', ')}.</p><p class="sub">Names, emails, phone numbers, medical enrollment/carrier details, premiums, numeric age and covered-life counts are still sensitive. SSNs, dependent records, full addresses, birth dates and unused source columns are excluded. The original file remains on your device; it is not stored as a raw CSV by this app.</p></details>`}
const SESSION_KEY='big-plan-workspace-session';
const ROLE_LABEL={viewer:'Viewer',account_manager:'Account manager',admin:'Admin'};
function cloudConfig(){
 const c=window.BIG_PLAN_CONFIG||{};
 try{const u=new URL(c.supabaseUrl);if(u.protocol!=='https:'||u.username||u.password||u.search||u.hash||u.pathname!=='/'||!u.hostname.endsWith('.supabase.co')||u.hostname.includes('YOUR_'))return null;
 const key=String(c.publishableKey||'');if(key.startsWith('sb_secret_'))return null;
 if(key.startsWith('eyJ')){const p=JSON.parse(atob(key.split('.')[1].replace(/-/g,'+').replace(/_/g,'/')));if(p.role!=='anon')return null}else if(!key.startsWith('sb_publishable_'))return null;
 return {url:u.origin,key};}catch{return null}
}
function cloudRedirectURL(){const u=new URL(window.BIG_PLAN_CONFIG?.siteUrl||'https://israelmamann.github.io/dashboard/');if(u.protocol!=='https:'||u.username||u.password)throw Error('The website sign-in return address is invalid.');u.hash='';u.search='';return u.href}
function cloudMessage(message){let e=$('#cloud-message');if(!e){e=document.createElement('div');e.id='cloud-message';e.className='banner';e.setAttribute('role','status');$('main').prepend(e)}e.textContent=message}
// Celebrate the 2027 enrollment goal once on arrival, independently of page renders.
function celebrateEnrollmentGoal(){
 const motion=matchMedia('(prefers-reduced-motion: reduce)');
 if(motion.matches)return;
 const canvas=document.createElement('canvas');
 canvas.id='goal-celebration';
 canvas.setAttribute('aria-hidden','true');
 const ctx=canvas.getContext('2d');
 if(!ctx)return;
 document.body.append(canvas);
 const palette=['#e32973','#009f98','#ffb214','#8052db','#1787ee','#ff6745'];
 const random=(min,max)=>min+Math.random()*(max-min);
 const turn=2*Math.PI,seconds=10;
 let width,height,frame,timer;
 function resize(){
  width=window.innerWidth;
  height=window.innerHeight;
  const scale=Math.min(devicePixelRatio||1,1.5);
  canvas.width=Math.round(width*scale);
  canvas.height=Math.round(height*scale);
  ctx.setTransform(scale,0,0,scale,0,0);
  ctx.lineCap='round';
 }
 resize();
 // Use elapsed time for both effects so slow frames never extend the show.
 const confetti=Array.from({length:Math.min(300,Math.max(80,Math.round(width*height/5400)))},(_,i)=>({
  x:Math.random(),y:Math.random(),speed:random(.16,.36),phase:random(0,turn),
  spin:random(3,8),size:random(6,13),drift:random(12,48),color:palette[i%palette.length]
 }));
 const fireworks=Array.from({length:19},(_,i)=>({
  time:i===0?-.26:(i-1)*.51-.07,x:((i*2)%3+random(.32,.68))/3,y:random(.16,.75),
  radius:random(.18,.29),color:palette[i%palette.length],accent:palette[(i+2)%palette.length],
  sparks:Array.from({length:62},(_,j)=>{
   const angle=turn*(j/62+random(-.005,.005));
   const distance=j%3?random(.76,1):random(.32,.62);
   return {x:Math.cos(angle)*distance,y:Math.sin(angle)*distance,life:random(.94,1.52),size:random(1.6,3.4)};
  })
 }));
 function drawFirework(burst,age){
  if(age<-.46||age>1.52)return;
  const x=burst.x*width,y=burst.y*height,r=burst.radius*Math.min(width,height,880);
  ctx.save();
  ctx.translate(x,y);
  if(age<0){
   // A rising trail slows as it reaches the burst.
   const h=height-y;
   ctx.strokeStyle=burst.color;
   ctx.lineWidth=3;
   ctx.beginPath();
   ctx.moveTo(0,h*(age/.46)**2);
   ctx.lineTo(0,h*((age-.018)/.46)**2);
   ctx.stroke();
  }else{
   const radius=t=>r*(1-Math.exp(-3*t));
   const trailAge=Math.max(0,age-.135);
   const head=radius(age),tail=radius(trailAge);
   for(const [i,s] of burst.sparks.entries()){
    if(age>=s.life)continue;
    const fade=1-(age/s.life)**2;
    ctx.globalAlpha=fade;
    ctx.strokeStyle=i%3?burst.color:burst.accent;
    ctx.lineWidth=s.size*fade;
    ctx.beginPath();
    ctx.moveTo(s.x*tail,s.y*tail+42*trailAge**2);
    const tipX=s.x*head,tipY=s.y*head+42*age**2;
    ctx.lineTo(tipX,tipY);
    ctx.stroke();
    if(i%2===0){
     const size=s.size*fade*1.6;
     ctx.fillStyle=ctx.strokeStyle;
     ctx.fillRect(tipX-size/2,tipY-size/2,size,size);
    }
   }
  }
  ctx.restore();
 }
 function draw(){
  const t=(performance.now()-start)/1000;
  if(t>=seconds){stop();return}
  ctx.clearRect(0,0,width,height);
  canvas.style.opacity=Math.min(1,(seconds-t)/.8);
  for(const burst of fireworks)drawFirework(burst,t-burst.time);
  for(const piece of confetti){
   const angle=t*piece.spin+piece.phase;
   const x=piece.x*width+piece.drift*Math.sin(angle*.55);
   const y=((piece.y+t*piece.speed)%1)*(height+36)-18;
   ctx.save();
   ctx.translate(x,y);
   ctx.rotate(angle*.63);
   ctx.scale(1,Math.cos(angle));
   ctx.fillStyle=piece.color;
   ctx.globalAlpha=.88;
   ctx.fillRect(-piece.size/2,-piece.size/4,piece.size,piece.size/2);
   ctx.restore();
  }
  frame=requestAnimationFrame(draw);
 }
 function dismiss(event){if(event.key==='Escape')stop()}
 function stop(){
  cancelAnimationFrame(frame);
  clearTimeout(timer);
  window.removeEventListener('resize',resize);
  window.removeEventListener('keydown',dismiss);
  motion.removeEventListener('change',stop);
  canvas.remove();
  Cloud.stopCelebration=null;
 }
 Cloud.stopCelebration=stop;
 window.addEventListener('resize',resize);
 window.addEventListener('keydown',dismiss);
 motion.addEventListener('change',stop);
 const start=performance.now();
 timer=setTimeout(stop,seconds*1000);
 draw();
}
function cloudOpening(message='Checking your saved sign-in and loading shared reports…',retry=false){
 Cloud.stopCelebration?.();
 const logo=$('.brand img')?.src;
 $('#auth-gate').innerHTML=`<div class="auth-box" aria-busy="${!retry}"><img class="auth-logo" alt="The Big Plan" src="${logo}"><div class="eyebrow">YOUR ENROLLMENT WORKSPACE</div><h1>Opening your dashboard.</h1><p id="auth-message" role="status">${esc(message)}</p>${retry?'<button id="cloud-retry" class="primary">Try again</button>':''}</div>`;
 document.body.classList.remove('authenticated');$('#auth-gate').hidden=false;
 if($('#cloud-retry'))$('#cloud-retry').onclick=()=>Cloud.resume();
}
function cloudTokenSubject(token){try{const part=token.split('.')[1].replace(/-/g,'+').replace(/_/g,'/');return JSON.parse(atob(part.padEnd(Math.ceil(part.length/4)*4,'='))).sub||null}catch{return null}}
function cloudLogin(message=''){
 const c=cloudConfig(),logo=$('.brand img')?.src;
 $('#auth-gate').innerHTML=`<div class="auth-box"><img class="auth-logo" alt="The Big Plan" src="${logo}"><div class="eyebrow">PRIVATE ENROLLMENT WORKSPACE</div><h1>Sign in. Get the big picture.</h1><p>Verify your email to access your team's shared reports. This browser will keep you signed in until you sign out.</p>${!c?'<div class="banner">The private workspace is prepared, but the Supabase connection has not been configured yet.</div><a href="./demo/">Return to the fictional preview</a>':`<form id="cloud-login-form"><label>Email address<input id="cloud-email" type="email" autocomplete="email" required placeholder="you@thebigplan.com" value="${esc(Cloud.authEmail)}"></label><button class="primary">Send sign-in email</button></form>${Cloud.lastCodeAt?`<form id="cloud-verify-form"><label>Verification code<input id="cloud-code" type="text" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]{6,10}" minlength="6" maxlength="10" required placeholder="Code from your email"></label><button class="primary">Verify and sign in</button></form><div class="sub">Sign-in email requested for ${esc(Cloud.authEmail)}. Enter its code above, or follow its secure sign-in link. Check your inbox and spam folder.</div>`:''}<p class="sub">Verified @thebigplan.com users join as viewers. Other addresses require an administrator invitation. Never enter a database password here.</p>`}<div id="auth-message" class="banner" role="status" ${message?'':'hidden'}>${esc(message)}</div></div>`;
 document.body.classList.remove('authenticated');$('#auth-gate').hidden=false;
 if($('#cloud-login-form'))$('#cloud-login-form').onsubmit=async e=>{e.preventDefault();const mail=$('#cloud-email').value.trim().toLowerCase();if(Cloud.lastRequestAt&&Date.now()-Cloud.lastRequestAt<60000&&Cloud.authEmail===mail){cloudAuthMessage('Please wait a minute before requesting another code.');return}Cloud.authEmail=mail;Cloud.lastRequestAt=Date.now();$('#cloud-verify-form')?.remove();await cloudAuthAction(e.target,async()=>{await cloudAuth('/otp?redirect_to='+encodeURIComponent(cloudRedirectURL()),{email:mail,create_user:true});Cloud.lastCodeAt=Date.now();cloudLogin('If this email is approved, a sign-in email has been sent. Use the code or secure link in that message.');$('#cloud-code')?.focus()})};
 if($('#cloud-verify-form'))$('#cloud-verify-form').onsubmit=async e=>{e.preventDefault();await cloudAuthAction(e.target,async()=>{const data=await cloudAuth('/verify',{email:Cloud.authEmail,token:$('#cloud-code').value.trim(),type:'email'});Cloud.acceptSession(data);await Cloud.resume()})};
}
function cloudAuthMessage(message){const e=$('#auth-message');if(e){e.hidden=false;e.textContent=message}}
async function cloudAuthAction(form,fn){form.querySelectorAll('button,input').forEach(e=>e.disabled=true);try{await fn()}catch(e){cloudAuthMessage(e.message)}finally{form.querySelectorAll('button,input').forEach(e=>e.disabled=false)}}
async function cloudAuth(path,body,accessToken){const c=cloudConfig();if(!c)throw Error('The workspace connection is not configured.');const headers={apikey:c.key,'Content-Type':'application/json'};if(accessToken)headers.Authorization='Bearer '+accessToken;const response=await fetch(c.url+'/auth/v1'+path,{method:body===undefined?'GET':'POST',headers,body:body===undefined?undefined:JSON.stringify(body),cache:'no-store'});const data=await response.json().catch(()=>({}));if(!response.ok){const message=data.msg||data.message||data.error_description||'Email verification could not be completed.';if(response.status===429||/email rate limit/i.test(message))throw Error('Email delivery is currently rate-limited by the email provider. Please stop resending. An administrator needs to check the email sender, or wait for the sending limit to reset.');const error=Error(message);error.status=response.status;throw error;}return data}
// Persist authentication only; employee reports remain in memory and are fetched after verification.
Cloud.readSession=function(){
 let raw=localStorage.getItem(SESSION_KEY);
 if(!raw){raw=sessionStorage.getItem(SESSION_KEY);if(raw){localStorage.setItem(SESSION_KEY,raw);sessionStorage.removeItem(SESSION_KEY)}}
 if(!raw)return null;
 const saved=JSON.parse(raw);
 return saved?.accessToken&&saved?.refreshToken&&Number.isFinite(saved.expiresAt)?saved:null;
};
Cloud.acceptSession=function(data){
 if(!data.access_token||!data.refresh_token)throw Error('No authenticated session was returned.');
 const session={accessToken:data.access_token,refreshToken:data.refresh_token,expiresAt:data.expires_at?data.expires_at*1000:Date.now()+(Number(data.expires_in)||3600)*1000};
 localStorage.setItem(SESSION_KEY,JSON.stringify(session));sessionStorage.removeItem(SESSION_KEY);Cloud.session=session;
};
Cloud.freshToken=async function(){
 if(!Cloud.session)throw Error('Sign in to continue.');
 const saved=Cloud.readSession();if(!saved){Cloud.lock();throw Error('Please sign in again.')}
 Cloud.session=saved;if(Date.now()<saved.expiresAt-60000)return saved.accessToken;
 if(!Cloud.refreshing){
  const refresh=async()=>{
   const latest=Cloud.readSession();if(!latest)throw Error('Please sign in again.');
   Cloud.session=latest;if(Date.now()<latest.expiresAt-60000)return latest.accessToken;
   try{
    const data=await cloudAuth('/token?grant_type=refresh_token',{refresh_token:latest.refreshToken});
    const current=Cloud.readSession();if(!current)throw Error('Please sign in again.');
    // A sign-out or a newer login while the request was in flight must win.
    if(current.refreshToken!==latest.refreshToken){Cloud.session=current;return current.accessToken}
    Cloud.acceptSession(data);return Cloud.session.accessToken;
   }catch(e){if([400,401,403].includes(e.status)){Cloud.lock('Your session expired. Please verify your email again.');throw Error('Please sign in again.')}throw e}
  };
  // Serialize rotating refresh tokens across tabs on browsers supporting Web Locks.
  Cloud.refreshing=(navigator.locks?navigator.locks.request(SESSION_KEY+'-refresh',refresh):refresh()).finally(()=>{Cloud.refreshing=null});
 }
 return Cloud.refreshing;
};
Cloud.rpc=async function(name,args={}){const c=cloudConfig(),token=await Cloud.freshToken();const response=await fetch(c.url+'/rest/v1/rpc/'+encodeURIComponent(name),{method:'POST',headers:{apikey:c.key,Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify(args),cache:'no-store'});const data=await response.json().catch(()=>null);if(!response.ok){if(response.status===401){Cloud.lock('Please sign in again.');throw Error('Your session is no longer valid.')}const error=Error(data?.message||'The shared workspace request failed.');error.status=response.status;throw error}return data};
Cloud.lock=function(message=''){Cloud.stopCelebration?.();Cloud.epoch++;resetAssignmentEdits();Cloud.authEmail='';Cloud.lastCodeAt=0;Cloud.lastRequestAt=0;if(tvActive)tvStop();Cloud.session=null;Cloud.member=null;Cloud.members=[];Cloud.invitations=[];Cloud.revision=null;Cloud.fieldAudit=null;Cloud.snapshotDate='';Cloud.refreshing=null;Cloud.loading=null;localStorage.removeItem(SESSION_KEY);sessionStorage.removeItem(SESSION_KEY);uploads={base:null,current:null};history=[];assignment={};parents={};nonRenewals={};priorAccountByGroup.clear();parentAliases.clear();accountLocations.clear();users=[];admins=[];role='Viewer';mode='uploads';$('#app').innerHTML='';$('#modal').classList.add('hidden');$('#modal').innerHTML='';$('#cloud-toolbar')?.remove();cloudLogin(message)};
Cloud.load=function(initial=false,background=false){
 const epoch=Cloud.epoch;
 if(initial&&Cloud.loading?.initial&&Cloud.loading.epoch===epoch)return Cloud.loading.promise;
 const pending={epoch,initial,background};
 pending.promise=Cloud.loadData(initial,epoch,pending).finally(()=>{if(Cloud.loading===pending)Cloud.loading=null});
 Cloud.loading=pending;return pending.promise;
};
Cloud.loadData=async function(initial,epoch,pending){
 let d,user;
 if(initial){
  const token=await Cloud.freshToken();
  const read=async()=>{try{return await Cloud.rpc('load_dashboard')}catch(e){if(e.status!==403)throw e;await Cloud.rpc('ensure_membership');return Cloud.rpc('load_dashboard')}};
  // Both endpoints enforce auth. Keep the gate closed until identity and workspace checks pass.
  [user,d]=await Promise.all([cloudAuth('/user',undefined,token),read()]);
 }else{
  await Cloud.assignmentTail;
  if(epoch!==Cloud.epoch||Cloud.loading!==pending)return;
  const tail=Cloud.assignmentTail;
  d=await Cloud.rpc('load_dashboard');
  if(d?.member?.role===Cloud.member?.role&&(tail!==Cloud.assignmentTail||
     (pending.background&&editingAssignments())))return;
 }
 if(epoch!==Cloud.epoch||Cloud.loading!==pending)return;
 if(!d?.member||!ROLE_LABEL[d.member.role]||(user?.id&&user.id!==d.member.id)||(user?.email&&user.email.toLowerCase()!==d.member.email.toLowerCase())){const error=Error('Your verified email does not have access to this workspace.');error.status=403;throw error}
 if(d.member.role!=='admin')resetAssignmentEdits();
 Cloud.fieldAudit={checkedAt:new Date().toISOString(),baseline:storedFieldAudit(d.baseline),current:storedFieldAudit(d.current)};
 // A December report was accidentally uploaded under November 19.
 // A corrected November 19 snapshot with a different count remains visible.
 const safeRows=rows=>rows===null?null:rows.map(r=>Object.fromEntries(CLOUD_ROW_KEYS.map(k=>[k,r[k]??null])));
 uploads={base:safeRows(d.baseline),current:safeRows(d.current)};history=(d.history||[]).filter(entry=>!(entry.date==='2026-11-19'&&entry.n===8919));assignment=d.assignments||{};parents=d.parents||{};nonRenewals=d.nonRenewals||{};Cloud.supportsNonRenewals=Object.hasOwn(d,'nonRenewals');Cloud.member=d.member;Cloud.members=d.members||[];Cloud.invitations=d.invitations||[];Cloud.revision=d.revision;
 mode='uploads';role=ROLE_LABEL[Cloud.member.role];users=Cloud.members.map(m=>({id:m.id,email:m.email,role:ROLE_LABEL[m.role]}));admins=Cloud.members.filter(m=>m.role==='admin').map(m=>m.email);
 const arriving=initial&&!document.body.classList.contains('authenticated');
 $('#auth-gate').hidden=true;document.body.classList.add('authenticated');render();if(tvActive)tvPaint();
 if(arriving)celebrateEnrollmentGoal();
};
async function cloudOperation(fn,success=()=> 'Saved to the shared workspace.'){if(Cloud.busy)return;Cloud.busy=true;document.querySelectorAll('main input,main select,main form button').forEach(e=>e.disabled=true);try{await Cloud.assignmentTail;await fn();await Cloud.load();cloudMessage(success())}catch(e){cloudMessage(e.message);if(Cloud.session)await Cloud.load().catch(()=>{});cloudMessage(e.message)}finally{Cloud.busy=false;document.querySelectorAll('main input,main select,main form button').forEach(e=>e.disabled=false);$('#role')?.setAttribute('disabled','');$('#mode')?.setAttribute('disabled','');if(!Cloud.supportsNonRenewals)document.querySelectorAll('[data-nonrenew]').forEach(e=>e.disabled=true)}}
function cloudPeoplePanel(){return `<h2>People & permissions</h2><p>Verified company-domain signups become viewers. Admin invitations grant access after the recipient verifies their email.</p><form id="real-invite"><input id="real-invite-email" type="email" required placeholder="Email to invite" aria-label="Invite email"><select id="real-invite-role" aria-label="Invited role"><option value="admin">Admin</option><option value="account_manager">Account manager</option><option value="viewer">Viewer</option></select><button class="primary">Create invitation</button></form><p class="sub" style="margin-top:10px">After creating an invitation, share this website link with the recipient. They request their own email code. Invitations expire after seven days.</p><h3>Members</h3>${Cloud.members.map(m=>`<div class="row"><span style="flex:1">${esc(m.email)}</span><select data-real-member="${esc(m.id)}" aria-label="Role for ${esc(m.email)}">${Object.entries(ROLE_LABEL).map(([value,label])=>`<option value="${value}" ${m.role===value?'selected':''}>${label}</option>`).join('')}</select></div>`).join('')}<h3>Pending invitations</h3>${Cloud.invitations.map(i=>`<div class="row"><span style="flex:1">${esc(i.email)} · ${esc(ROLE_LABEL[i.role])}</span><button data-revoke-invite="${esc(i.email)}">Revoke</button></div>`).join('')||'<div class="sub">No pending invitations.</div>'}<div class="sub" style="margin-top:15px">All approved users can view employee details. Exports require account manager or admin access. Only admins can upload, assign accounts, or manage roles.</div>`}
Cloud.bind=function(){
 if(!Cloud.member)return;
 const modeControl=$('#mode');modeControl.value='uploads';modeControl.disabled=true;$('#role').value=role;$('#role').disabled=true;
 if(!$('#cloud-toolbar')){const t=document.createElement('div');t.id='cloud-toolbar';t.className='controls';$('.top').append(t)}
 $('#cloud-toolbar').innerHTML=`<span class="sub">${esc(Cloud.member.email)} · ${esc(role)}</span><button id="cloud-refresh">Refresh shared data</button><button id="cloud-signout">Sign out</button>`;
 $('#cloud-refresh').onclick=()=>Cloud.load().catch(e=>cloudMessage(e.message));$('#cloud-signout').onclick=()=>{const token=Cloud.session?.accessToken;Cloud.lock();if(token)cloudAuth('/logout',{},token).catch(()=>{})};
 if(page!=='admin'||Cloud.member.role!=='admin')return;
 const auditPanel=document.createElement('section');auditPanel.className='panel';auditPanel.id='stored-field-audit';auditPanel.innerHTML=storedAuditPanel();$('#app').append(auditPanel);$('#recheck-fields').onclick=()=>Cloud.load().catch(e=>cloudMessage(e.message));
 const section=[...document.querySelectorAll('#app section')].find(s=>s.querySelector('h2')?.textContent==='People & permissions');if(section)section.innerHTML=cloudPeoplePanel();
 const latestDate=history.reduce((latest,h)=>h.date>latest?h.date:latest,'');
 const status=$('#upload-status');if(status)status.textContent=`Shared baseline: ${uploads.base===null?'not uploaded':fmt(uploads.base.length)+' rows'}. Current report: ${uploads.current===null?'not uploaded':fmt(uploads.current.length)+' rows'}. Reports are saved across users and sessions.`+(latestDate?` Showing the newest report by snapshot date: ${latestDate}. ${fmt((uploads.current||[]).filter(r=>r.status==='ENROLLED').length)} rows marked Enrolled.`:'');
 const snapshotDate=$('#snapshot-date');
 if(snapshotDate){
  if(Cloud.snapshotDate)snapshotDate.value=Cloud.snapshotDate;
  const hint=document.createElement('p');
  hint.className='sub';hint.id='snapshot-date-hint';hint.setAttribute('role','status');
  snapshotDate.setAttribute('aria-describedby',hint.id);
  snapshotDate.closest('label').after(hint);
  const updateHint=()=>{
   const selected=snapshotDate.value||todayNY();
   hint.textContent=!latestDate?`This upload will appear on the dashboard as the ${selected} snapshot.`
    :selected<latestDate?`History only: ${selected} is older than ${latestDate}, the snapshot shown on the dashboard.`
    :selected===latestDate?`This upload will replace the ${latestDate} snapshot shown on the dashboard.`
    :`This upload will become the latest snapshot (${selected}), replacing ${latestDate} on the dashboard.`;
  };
  snapshotDate.onchange=()=>{Cloud.snapshotDate=snapshotDate.value;updateHint()};
  updateHint();
 }
 document.querySelectorAll('[data-upload]').forEach(input=>input.onchange=async()=>{
  const file=input.files[0];
  if(!file||Cloud.busy)return;
  const baseline=input.dataset.upload==='base',date=baseline?'2026-01-01':(snapshotDate?.value||todayNY());
  input.value='';
  await cloudOperation(async()=>{
   cloudMessage('Reading '+file.name+'…');
   const rows=parseCSV(await file.text()).map(normalize);
   cloudMessage('Saving '+fmt(rows.length)+' rows to the shared workspace…');
   await Cloud.rpc('save_report',{p_kind:baseline?'baseline':'current',p_snapshot_date:date,p_rows:rows});
   if(!baseline)Cloud.snapshotDate='';
  },()=>{
   const latest=history.reduce((newest,entry)=>entry.date>newest?entry.date:newest,'');
   if(!baseline&&latest>date)return `Saved the ${date} snapshot to history. The dashboard still shows ${latest}, the newest snapshot date.`;
   return 'Saved to the shared workspace.';
  });
 });
 if($('#real-invite'))$('#real-invite').onsubmit=e=>{e.preventDefault();const email=$('#real-invite-email').value.trim().toLowerCase(),memberRole=$('#real-invite-role').value;cloudOperation(()=>Cloud.rpc('invite_member',{p_email:email,p_role:memberRole}))};
 document.querySelectorAll('[data-real-member]').forEach(s=>s.onchange=()=>cloudOperation(()=>Cloud.rpc('set_member_role',{p_member_id:s.dataset.realMember,p_role:s.value})));
 document.querySelectorAll('[data-revoke-invite]').forEach(b=>b.onclick=()=>cloudOperation(()=>Cloud.rpc('revoke_invitation',{p_email:b.dataset.revokeInvite})));
 if($('#upload-assignments'))$('#upload-assignments').onchange=async e=>{const file=e.target.files[0];if(!file)return;try{const text=await file.text(),oldAssignments=assignment,oldParents=parents;try{importAssignments(text,model())}finally{assignment=oldAssignments;parents=oldParents}const entries=parseCSV(text,['employer_account','account_manager','parent_account']);await cloudOperation(()=>Cloud.rpc('save_assignments',{p_assignments:entries.map(row=>({...row,employer_account:settingsEmployer(row.employer_account.trim())}))}))}catch(error){$('#assignment-status').textContent=error.message}};
 if($('#assignment-status'))$('#assignment-status').textContent='Changes save automatically when you leave a field.';
 Cloud.bindInlineAssignments();
 // Filter the existing controls without rebuilding the enrollment model on each keystroke.
 if($('#assignment-search'))$('#assignment-search').oninput=e=>{
  const query=e.target.value.toLowerCase();
  for(const row of document.querySelectorAll('#assignments tbody tr')){
   const group=row.querySelector('[data-assign]').dataset.assign;
   row.hidden=![group,parentOf(group),row.querySelector('[data-parent-assign]').value].some(name=>name.toLowerCase().includes(query));
  }
 };
 if(!Cloud.supportsNonRenewals){document.querySelectorAll('[data-nonrenew]').forEach(e=>e.disabled=true);const notice=document.createElement('div');notice.className='banner';notice.innerHTML='A one-time database update enables shared renewal decisions. <a href="./renewal-setup/" target="_blank" rel="noopener">Open the copy-and-run setup page</a>.';$('#assignments').before(notice)}
};
// Inline edits share one ordered write queue. Each assignment RPC replaces both
// fields, so capture the whole row on blur and never re-render it on completion.
resetAssignmentEdits();
function resetAssignmentEdits(){
 Cloud.assignmentEdits=new Map();
 Cloud.assignmentTail=Promise.resolve();
}
function assignmentStatus(){
 const status=$('#assignment-status');
 if(!status)return;
 const edits=[...Cloud.assignmentEdits.values()],failures=edits.filter(edit=>edit.error);
 status.textContent=edits.length>failures.length?'Saving changes…':'Changes saved to the shared workspace.';
 status.classList.toggle('save-error',failures.length>0);
 if(failures.length){
  status.textContent=failures.map(edit=>edit.group+' was not saved. '+edit.error).join(' ');
  const retry=document.createElement('button');
  retry.type='button';retry.textContent='Retry failed saves';
  retry.onclick=()=>failures.forEach(edit=>queueAssignment({...edit,error:null}));
  status.append(' ',retry);
 }
}
function markAssignmentEdit(edit){
 const row=edit.row;
 if(!row?.isConnected)return;
 const fields=row.querySelectorAll(edit.renewal?'[data-nonrenew]':'[data-assign],[data-parent-assign]');
 for(const field of fields){
  if(edit.error)field.setAttribute('aria-invalid','true');
  else field.removeAttribute('aria-invalid');
 }
}
function queueAssignment(edit){
 const epoch=Cloud.epoch;
 Cloud.assignmentEdits.set(edit.key,edit);
 markAssignmentEdit(edit);
 assignmentStatus();
 Cloud.assignmentTail=Cloud.assignmentTail.then(async()=>{
  if(epoch!==Cloud.epoch||Cloud.member?.role!=='admin')return;
  try{
   if(edit.renewal)await Cloud.rpc('set_nonrenewal',{p_employer:edit.employer,p_not_renewing:edit.checked});
   else await Cloud.rpc('save_assignments',{p_assignments:[{employer_account:edit.employer,account_manager:edit.manager,parent_account:edit.parent}]});
   if(epoch!==Cloud.epoch||Cloud.member?.role!=='admin')return;
   if(edit.renewal)nonRenewals[edit.employer]=edit.checked;
   else{
    assignment[edit.employer]=edit.manager;
    parents[edit.employer]=edit.parent;
   }
  }catch(error){
   edit.error=error.message||'Please retry.';
  }
  // Keep a newer draft intact if the user has already edited this row again.
  if(Cloud.assignmentEdits.get(edit.key)!==edit)return;
  if(!edit.error)Cloud.assignmentEdits.delete(edit.key);
  markAssignmentEdit(edit);
  assignmentStatus();
 });
}
Cloud.bindInlineAssignments=function(){
 for(const row of document.querySelectorAll('#assignments tbody tr')){
  const manager=row.querySelector('[data-assign]'),parent=row.querySelector('[data-parent-assign]'),renewal=row.querySelector('[data-nonrenew]');
  const group=manager.dataset.assign,employer=settingsEmployer(group);
  const key='assignment:'+employer,renewalKey='renewal:'+employer;
  const draft=Cloud.assignmentEdits.get(key),decision=Cloud.assignmentEdits.get(renewalKey);
  if(draft){
   manager.value=draft.manager;parent.value=draft.parent;
   draft.row=row;markAssignmentEdit(draft);
  }
  if(decision){
   renewal.checked=decision.checked;decision.row=row;markAssignmentEdit(decision);
  }
  manager.onchange=parent.onchange=()=>{
   const label=parent.value.trim();
   parent.value=label===employer||label===group?'':label;
   manager.value=manager.value.trim();
   queueAssignment({key,row,group,employer,manager:manager.value,parent:parent.value});
  };
  renewal.disabled=!Cloud.supportsNonRenewals;
  renewal.onchange=()=>{
   if(Cloud.supportsNonRenewals)queueAssignment({key:renewalKey,row,group,employer,renewal:true,checked:renewal.checked});
  };
 }
 if(Cloud.assignmentEdits.size)assignmentStatus();
};
window.addEventListener('beforeunload',event=>{
 if(Cloud.assignmentEdits.size){event.preventDefault();event.returnValue=true}
});
const prototypeRender=render;render=function(){if(!Cloud.member)return;mode='uploads';role=ROLE_LABEL[Cloud.member.role];prototypeRender();Cloud.bind()};
const browserDownloadCSV=downloadCSV;downloadCSV=async function(rows,name,sourceGroups=[]){try{if(!Cloud.member)throw Error('Sign in to export.');if(rows.length&&Object.hasOwn(rows[0],'employer_account')){if(Cloud.member.role!=='admin')throw Error('Only admins can export assignment templates.');return browserDownloadCSV(rows,name)}const result=await Cloud.rpc('export_contacts',{p_selections:rows.map((r,i)=>({group:sourceGroups[i]||r.Group,email:r.Email}))});browserDownloadCSV(result,name)}catch(e){cloudMessage(e.message)}};
function editingAssignments(){
 return $('#employer-settings')?.open||[...Cloud.assignmentEdits.values()].some(edit=>!edit.error);
}
Cloud.poll=async function(){
 if(!Cloud.member||Cloud.busy||document.hidden)return;
 const epoch=Cloud.epoch;
 try{
  const state=await Cloud.rpc('dashboard_revision');
  if(epoch!==Cloud.epoch||!Cloud.member)return;
  if(state.role===Cloud.member.role){
   if(state.revision===Cloud.revision||Cloud.busy||editingAssignments()||['INPUT','SELECT','TEXTAREA'].includes(document.activeElement?.tagName))return;
  }
  await Cloud.load(false,true);
 }catch(e){if(Cloud.session)cloudMessage('Shared data could not be refreshed: '+e.message)}
};
setInterval(()=>Cloud.poll(),60000);
window.addEventListener('focus',()=>Cloud.poll());
document.addEventListener('visibilitychange',()=>{if(!document.hidden)Cloud.poll()});
Cloud.resume=async()=>{
 const epoch=++Cloud.epoch;resetAssignmentEdits();
 try{
  if(!cloudConfig()){cloudLogin();return}
  const callback=new URLSearchParams(window.location.hash.slice(1));
  if(callback.has('access_token')||callback.has('error_description')){
   window.history.replaceState(null,'',window.location.pathname+window.location.search);
   if(callback.has('error_description'))throw Error(callback.get('error_description'));
   Cloud.acceptSession({access_token:callback.get('access_token'),refresh_token:callback.get('refresh_token'),expires_in:Number(callback.get('expires_in'))||3600,expires_at:Number(callback.get('expires_at'))||undefined});
   cloudOpening();await Cloud.load(true);return;
  }
  const stored=Cloud.readSession();
  if(stored){Cloud.session=stored;cloudOpening();await Cloud.load(true)}else cloudLogin();
 }catch(e){
  if(epoch!==Cloud.epoch)return;
  if([400,401,403].includes(e.status)||e instanceof SyntaxError||!Cloud.session)Cloud.lock(e.message);
  else cloudOpening('Could not reconnect. Your sign-in is saved; try again to load your reports.',true);
 }
};
// A same-user token rotation updates auth in place. It must not reopen the login gate or reload reports.
// The JWT subject only chooses whether to reuse an already verified screen; server role/data checks still run.
Cloud.syncSession=function(){
 let saved;try{saved=Cloud.readSession()}catch{return Cloud.resume()}
 if(!saved){if(Cloud.session)Cloud.lock('You signed out in another tab.');return}
 if(Cloud.member&&document.body.classList.contains('authenticated')&&cloudTokenSubject(saved.accessToken)===Cloud.member.id){Cloud.session=saved;return Cloud.poll()}
 return Cloud.resume();
};
window.addEventListener('storage',e=>{if(e.storageArea===localStorage&&(e.key===SESSION_KEY||e.key===null))Cloud.syncSession()});
window.addEventListener('hashchange',()=>{if(window.location.hash.includes('access_token=')||window.location.hash.includes('error_description='))Cloud.resume()});
Cloud.resume();
