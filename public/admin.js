'use strict'
let workspace=null
const titleCase=t=>t[0].toUpperCase()+t.slice(1)
function field(key,label,value='',type='text',attrs=''){
 return '<label>'+esc(label)+'<input id="f-'+key+'" type="'+type+'" value="'+esc(value)+'" '+attrs+'></label>'
}
const fv=k=>$('#f-'+k).value
const choice=(key,label,list,v)=>'<label>'+label+'<select id="f-'+key+'">'+list.map(x=>'<option value="'+x+'" '+(x===v?'selected':'')+'>'+titleCase(x)+'</option>').join('')+'</select></label>'
const command=(name,text,id='',primary=false)=>'<button class="btn '+(primary?'primary':'')+'" data-admin="'+name+'" data-key="'+esc(id)+'">'+esc(text)+'</button>'
const badgeText=l=>l?'<strong class="label'+l.status+'">'+l.status+'</strong>':'No license'
const licenseText=l=>badgeText(l)+(l?'<small>'+l.start+' → '+l.end+(l.allowed?' · '+l.days+' days left':'')+'</small>':'')
const recordRow=(left,right)=>'<div class="adminrow"><div>'+left+'</div><div class="stack">'+right+'</div></div>'
const accountBar=()=>'<div class="panel"><div class="adminhead"><h2>'+esc(workspace.user.name)+'</h2><div class="stack">'+command('password','Change password')+command('logout','Sign out')+'</div></div><p>'+(workspace.user.admin?'Workspace owner':'Client account')+'</p></div>'
function adminNav(){
 const n=workspace.accounts.length
 $('#nav').insertAdjacentHTML('beforeend',nav('licenses','shield')+nav('users','contacts',n)+nav('requests','notes',workspace.tickets.filter(x=>x.status==='Open').length||''))
}
function sideUser(){
 $('.user').innerHTML='<span class="avatar">'+esc(workspace.user.name.slice(0,2).toUpperCase())+'</span><div><strong title="'+esc(workspace.user.name)+'">'+esc(workspace.user.name)+'</strong><small>'+(workspace.user.admin?'Administrator':'Client')+'</small></div><button class="icon" data-admin="logout" aria-label="Sign out" title="Sign out">'+icon('external')+'</button>'
}
function segments(){
 const zone=$('#segments')
 zone.hidden=!['overview','sites','real','demo'].includes(view)
 zone.innerHTML=['sites','real','demo'].map(k=>'<a href="#'+k+'" class="'+(k===view||k==='sites'&&view==='overview'?'on':'')+'">'+({sites:'All',real:'Real websites',demo:'Demo websites'})[k]+'<span>'+sites.filter(s=>k==='sites'||s.profile.kind===k).length+'</span></a>').join('')
}
function profileInfo(s){
 const p=s.profile,l=workspace.licenses[s.id]
 return '<section class="block"><div class="adminhead"><h3>'+titleCase(p.kind)+' website</h3>'+command('profile','Edit details',s.id)+'</div>'+datum('Client',esc(p.client||'Unassigned'))+datum('License',licenseText(l))+datum('Billing',esc(p.billing==='none'?'Untracked':titleCase(p.billing))+(p.amount?' · $'+esc(p.amount)+' / '+p.period:''))+datum('Next invoice',esc(p.renewal||'—'))+'<div class="stack wrap">'+command('license',l?'Manage license':'Issue license',s.id)+command('move','Move to '+(p.kind==='real'?'demo':'real'),s.id)+'</div></section>'
}
function tickets(){
 return '<div class="panel"><div class="adminhead"><h2>Service requests</h2>'+command('refresh','Refresh')+'</div><p>Closing a request updates the record only. No server commands are sent.</p>'+ (workspace.tickets.map(t=>recordRow('<strong>'+esc(site(t.id)?.name||t.id)+' · '+titleCase(t.request)+'</strong><small>'+esc(t.actor)+' · '+dt(t.ts)+'</small>',t.status==='Open'&&workspace.user.admin?command('resolve','Close request',t.seq):t.status)).join('')||'<p class="empty">No requests yet.</p>')+'</div>'
}
function audit(){
 return '<div class="panel"><h2>Administration history</h2>'+[...workspace.audit,...workspace.edits.map(e=>({...e,actor:site(e.id)?.name}))].sort((a,b)=>b.ts-a.ts).slice(0,100).map(e=>recordRow('<strong>'+esc(e.detail)+'</strong><small>'+esc(e.actor)+'</small>',dt(e.ts))).join('')+'</div>'
}
function administration(){
 if(view==='users'){
  $('#other').innerHTML=accountBar()+'<div class="panel"><div class="adminhead"><h2>Users and permissions</h2>'+command('account','Create user','',true)+'</div><p>Clients need an assigned website and an active license. Saving an account signs it out on all devices.</p>'+workspace.accounts.map(a=>recordRow('<strong>'+esc(a.name)+'</strong><small>'+(a.role==='owner'?'Owner · Full access':(a.enabled?'Enabled':'Disabled')+' · '+Object.keys(a.grants).length+' assigned sites')+'</small>',a.role==='owner'?'Owner':command('account','Edit access',a.name))).join('')+'</div>'
 }else if(view==='licenses'){
  const all=Object.values(workspace.licenses)
  $('#other').innerHTML='<div class="panel"><div class="adminhead"><h2>Annual licenses</h2><div class="stack"><input class="recordsearch" id="look" placeholder="Search sites or clients…" aria-label="Search licenses"><select aria-label="License status" id="licenseFilter"><option value="">All statuses</option>'+['Active','Expiring','Expired','Suspended','Scheduled','Unlicensed'].map(x=>'<option>'+x+'</option>').join('')+'</select></div></div><p>'+all.length+' issued · '+all.filter(x=>x.status==='Expiring').length+' expiring in 30 days · '+all.filter(x=>x.status==='Expired').length+' expired</p><div id="licenseRows"></div></div>'
  const show=()=>{$('#licenseRows').innerHTML=sites.filter(s=>[s.name,s.profile.client,s.domain].join(' ').toLowerCase().includes($('#look').value.toLowerCase())&&(!$('#licenseFilter').value||(workspace.licenses[s.id]?.status||'Unlicensed')===$('#licenseFilter').value)).map(s=>{
   const l=workspace.licenses[s.id],p=s.profile
   return recordRow('<strong>'+esc(s.name)+'</strong><small>'+titleCase(p.kind)+' · '+esc(p.client||'Unassigned')+' · '+(p.billing==='none'?'Billing untracked':titleCase(p.billing))+(p.amount?' · $'+p.amount+' / '+p.period:'')+(p.renewal?' · Invoice '+p.renewal:'')+'</small>','<div>'+licenseText(l)+'</div>'+command('profile','Details',s.id)+command('license',l?'Manage':'Issue license',s.id))
  }).join('')||'<p class="empty">No matching websites</p>'}
  $('#look').oninput=show;$('#licenseFilter').onchange=show;show()
 }else $('#other').innerHTML=tickets()
}
function clientPage(){
 $('#nav').innerHTML=nav('overview','globe')+nav('requests','notes')+nav('settings','settings')
 $('#modeinfo').hidden=true
 if(!['settings','requests'].includes(view))view='overview'
 $('#title').textContent=view==='overview'?'My websites':views[view]
 document.title='Web Bloom · '+$('#title').textContent
 elText('#where',views[view]);elText('#subtitle','Access is limited to your assigned websites and license period.')
 $('#actions').innerHTML=command('refresh','Refresh')
 $('#box').hidden=$('#metrics').hidden=$('#segments').hidden=true;$('#other').hidden=false
 $('#other').innerHTML=view==='requests'?tickets():view==='settings'?accountBar():'<div class="panel"><h2>Assigned websites</h2>'+(sites.map(s=>recordRow('<strong>'+esc(s.name)+'</strong><small>'+s.domain+'</small>'+licenseText(workspace.licenses[s.id]),badge(last(s))+(status(s)==='online'?link(url(s),'Open ↗','btn'):'')+(s.rights.includes('check')?btn('check',busy.includes(s.id)?'Checking…':'Check status','refresh','btn','data-id="'+s.id+'"'):'')+(s.rights.includes('requests')?command('ticket','Request change',s.id):''))).join('')||'<p class="empty">No active website access. Ask your administrator to check the assignment and license.</p>')+'</div><div class="panel"><h2>License notices</h2>'+(Object.entries(workspace.licenses).filter(([k,v])=>!v.allowed).map(([k,v])=>recordRow(esc(k),licenseText(v))).join('')||'<p>No outstanding license notices.</p>')+'</div>'
}
function elText(q,v){$(q).textContent=v}
function edit(title,html,active=''){
 if(drawer.contains(toastNode))document.body.append(toastNode)
 opened=''
 drawer.innerHTML='<div class="drawerhead"><h2>'+esc(title)+'</h2>'+iconBtn('close','Close details','x')+'</div><div class="adminform" data-active="'+esc(active)+'">'+html+'<p role="alert" class="bad" id="failure"></p></div>'
 if(!drawer.open)drawer.showModal()
 drawer.scrollTop=0
}
function editAccount(name){
 const a=workspace.accounts.find(a=>a.name===name)
 const check=(what,flag,text)=>'<label><input type="checkbox" data-right="'+what+'" '+(flag?'checked':'')+'>'+text+'</label>'
 edit(a?'Edit user':'Create user',field('user','Username or email',name,'text',a?'disabled':'autocomplete="off"')+field('pass',a?'New password (optional, 8 characters minimum)':'Password · 8 characters minimum','','password','autocomplete="new-password"')+'<label><input type="checkbox" id="enabled" '+(!a||a.enabled?'checked':'')+'> Enabled</label><h3>Website permissions</h3><p>Choose View for each assigned site. Status checks and service requests are optional.</p><input type="search" class="recordsearch" id="findSite" aria-label="Find a website" placeholder="Search websites…"><div class="grants">'+sites.map(s=>{
 const rights=a?.grants[s.id]
 return '<div class="grant" data-site="'+s.id+'"><strong>'+esc(s.name)+'</strong> · '+badgeText(workspace.licenses[s.id])+'<div class="stack">'+check('view',rights,'View')+check('check',rights?.includes('check'),'Check')+check('requests',rights?.includes('requests'),'Requests')+'</div></div>'
 }).join('')+'</div>'+command('saveUser',a?'Save access':'Create user',name,true))
 $('#findSite').oninput=()=>$$('.grant').forEach(row=>row.hidden=!row.textContent.toLowerCase().includes($('#findSite').value.toLowerCase()))
 $$('.grant').forEach(row=>row.onchange=e=>{if(e.target.dataset.right==='view'&&!e.target.checked)row.querySelectorAll('input').forEach(x=>x.checked=false);else if(e.target.checked)row.querySelector('input').checked=true})
}
const day=()=>{const d=new Date();return new Date(+d-d.getTimezoneOffset()*60000).toISOString().slice(0,10)}
document.addEventListener('click',async e=>{
 const b=e.target.closest('[data-admin]')
 if(!b||b.disabled)return
 const a=b.dataset.admin,k=b.dataset.key,s=site(k),p=s?.profile,l=workspace.licenses[k]
 const done=async(path,obj)=>{b.disabled=true;await post(path,obj);drawer.close();await reload();toast('Saved')}
 try{
 if(a==='logout'){await post('logout',{});location.replace('/');return}
 if(a==='refresh'){await reload();return}
 if(a==='profile')edit(s.name,choice('kind','Website type',['demo','real'],p.kind)+field('client','Client or business name',p.client)+field('amount','Subscription amount in USD',p.amount,'number','min="0" step="0.01"')+'<div class="pair">'+choice('period','Billing cycle',['monthly','yearly','once'],p.period)+choice('billing','Payment status',['none','pending','paid','overdue'],p.billing)+'</div>'+field('renewal','Next invoice date',p.renewal,'date')+'<p>Billing is a manual record. It does not charge clients or change license dates.</p>'+command('saveProfile','Save details',k,true),k)
 if(a==='saveProfile'||a==='move'){
  const profile={...p}
  if(a==='move')profile.kind=p.kind==='real'?'demo':'real'
  else for(const key of ['kind','client','amount','period','billing','renewal'])profile[key]=fv(key).trim()
  await done('local',{id:k,profile})
 }
 if(a==='account')editAccount(k)
 if(a==='saveUser'){
  const grants={}
  for(const row of $$('.grant'))if(row.querySelector('input').checked)grants[row.dataset.site]=[...row.querySelectorAll('input:checked')].map(x=>x.dataset.right).filter(x=>x!=='view')
  await done('account',{name:fv('user').trim().toLowerCase(),password:fv('pass'),enabled:$('#enabled').checked,edit:!!k,grants})
 }
 if(a==='license')edit('Annual license','<h3>'+esc(s.name)+'</h3><p>'+licenseText(l)+'</p><p>Access ends at the start of the expiration date on this computer. Expiration and suspension block client dashboard access only. Your public site keeps running.</p>'+(l?(l.status==='Suspended'?command('reinstate','Reinstate access',k,true):'<p>Renewing adds a year from the current expiration date or today, whichever is later.</p><div class="stack">'+command('renew','Renew one year',k,true)+command('suspend','Suspend license',k)+'</div>'):field('start','Start date',day(),'date')+command('issue','Issue for one year',k,true)),k)
 if(['renew','issue','suspend','reinstate'].includes(a))await done('license',{action:a,id:k,expected:l?.end||'',status:l?.status||'',start:a==='issue'?fv('start'):''})
 if(a==='password')edit('Change password',field('current','Current password','','password')+field('new','New password · at least 8 characters','','password')+field('again','Confirm new password','','password')+command('updatePassword','Save and sign out','',true))
 if(a==='updatePassword'){if(fv('again')!==fv('new'))throw Error('Passwords do not match.');await post('password',{current:fv('current'),password:fv('new')});location.replace('/')}
 if(a==='ticket')edit(s.name,'<p>Your administrator will review this request. The public website stays unchanged.</p>'+choice('request','Request type',['pause','resume','renew','support'],'support')+command('sendRequest','Submit request',k,true))
 if(a==='sendRequest')await done('ticket',{id:k,request:fv('request')})
 if(a==='resolve')await done('resolve',{seq:Number(k)})
 }catch(err){b.disabled=false;if($('#failure'))elText('#failure',err.message);else toast(err.message)}
})

