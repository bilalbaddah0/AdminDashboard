'use strict'
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)]
const icons={
trash:'M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7',
panel:'M4 3h16q2 0 2 2v14q0 2-2 2H4q-2 0-2-2V5q0-2 2-2ZM9 3v18',
overview:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
sites:'M3 4h18v16H3zM3 9h18M6 6.5h.1m2.9 0h.1',
globe:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM2 12h20M12 2c-5 5-5 15 0 20 5-5 5-15 0-20Z',
activity:'M3 11a9 9 0 1 1 2 7M3 4v7h6m3-4v5l3 2',
contacts:'M3 5h18v14H3zM3 5l9 8 9-8',
server:'M3 4h18v6H3zM3 14h18v6H3zM6 7h.1M6 17h.1M10 7h7m-7 10h7',
chart:'M2 12h5l3-9 4 18 3-9h5',
check:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM7.5 12l3 3 6-6',
alert:'M12 8v5m0 4h.01M10.2 4a2 2 0 0 1 3.6 0l8 14c.6 1.4-.2 3-1.8 3H4c-1.6 0-2.4-1.6-1.8-3z',
layers:'M12 3 2 8l10 5 10-5ZM2 12l10 5 10-5M2 16l10 5 10-5',
settings:'M10 2h4l.6 2.5 2.4 1.4 2.4-.6 2 3.5-1.8 1.7v3l1.8 1.7-2 3.5-2.4-.6-2.4 1.4L14 22h-4l-.6-2.5L7 18.1l-2.4.6-2-3.5 1.8-1.7v-3L2.6 8.8l2-3.5 2.4.6 2.4-1.4ZM15.5 12a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0Z',
laptop:'M4 5h16v12H4zM2 19h20',moon:'M20.8 14.5A9 9 0 0 1 9.5 3.2 9 9 0 1 0 20.8 14.5Z',
sun:'M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0ZM12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M19 5l-1 1M6 18l-1 1',
bell:'M4 17h16c-2-2-2-4-2-7a6 6 0 0 0-12 0c0 3 0 5-2 7ZM10 20q2 3 4 0M12 2v2',
right:'m9 6 6 6-6 6',left:'m15 6-6 6 6 6',x:'m6 6 12 12M6 18 18 6',
export:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
refresh:'M20.5 9A9 9 0 0 0 4 8M21 3v6h-6M3.5 15A9 9 0 0 0 20 16M3 21v-6h6',
search:'M17 10A7 7 0 1 1 3 10a7 7 0 0 1 14 0ZM15 15l6 6',
filter:'M3 7h3m4 0h11M3 17h11m4 0h3M10 7a2 2 0 1 1-4 0 2 2 0 0 1 4 0ZM18 17a2 2 0 1 1-4 0 2 2 0 0 1 4 0Z',
sort:'M8 20V4L4 8m12-4v16l4-4',up:'M12 20V4l-6 6m6-6 6 6',down:'M12 4v16l6-6m-6 6-6-6',
external:'M14 4h6v6M20 4 10 14M10 5H5q-2 0-2 2v12q0 2 2 2h12q2 0 2-2v-5',
more:'M5 12h.05M12 12h.05M19 12h.05',code:'m7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16',
notes:'M5 3h14v13l-5 5H5ZM14 21v-5h5M9 8h6m-6 4h5',clock:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM12 6v6l4 2',
shield:'M12 2l8 3v6q0 7-8 11-8-4-8-11V5ZM8 11l3 3 5-5',
pause:'M8 5v14m8-14v14',play:'M6 4v16l14-8z',pin:'M7 3h10l-1 8 4 4H4l4-4zM12 15v7'
}
function icon(k,size=18,cls=''){return '<svg aria-hidden="true" class="'+cls+'" width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="'+(k==='more'?3.5:1.8)+'"><path d="'+icons[k]+'"/></svg>'}
$$('[data-icon]').forEach(e=>e.innerHTML=icon(e.dataset.icon))
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'","&#39;")
let sites=[],busy=[],events=[],page=1,view='',sort='name',desc=false,opened='',action='',timer,toastTimer,loading=false,clock=0
const last=s=>s.history[0]||{status:'pending',detail:'No check recorded yet'}
const status=s=>last(s).status
const labels={online:'Online',attention:'Check failed',planned:'Preview',pending:'Unchecked'}
const modes={normal:'Normal',maintenance:'Maintenance',suspended:'Suspended'}
const views={overview:'Overview',real:'Real websites',demo:'Demo websites',licenses:'Licenses',users:'Users',requests:'Requests',sites:'Websites',monitor:'Monitoring',contacts:'Contacts',activity:'Activity',settings:'Settings'}
const names={overview:'Website overview',real:'Real websites',demo:'Demo websites',licenses:'Licenses and billing',users:'Users and permissions',requests:'Requests',sites:'All websites',monitor:'Monitoring',contacts:'Business contacts',activity:'Activity',settings:'Settings'}
const drawer=$('#drawer'),confirmBox=$('#confirm'),ids=['status','platform','contact']
const speed=r=>r.ms?r.ms<1000?r.ms+' ms':(r.ms/1000).toFixed(2)+' s':'—'
const dt=t=>t?new Date(t*1000).toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}):'—'
const age=t=>{if(!t)return '—';const s=Math.max(0,Date.now()/1000-t);return s<60?'Just now':s<3600?Math.floor(s/60)+' min ago':s<86400?Math.floor(s/3600)+' hr ago':dt(t)}
const url=s=>'https://'+s.domain+'/'
const github=s=>'https://github.com/bilalbaddah23/'+s.id
const site=k=>sites.find(s=>s.id===k)
function link(h,t,cls='url'){return '<a target="_blank" rel="noopener noreferrer" class="'+cls+'" href="'+esc(h)+'">'+t+'</a>'}
function btn(a,t,k,cls='btn',extra=''){return '<button class="'+cls+'" data-act="'+a+'" '+extra+'>'+(k?icon(k,16):'')+t+'</button>'}
function iconBtn(a,title,k,id=''){return btn(a,'',k,'icon','title="'+esc(title)+'" aria-label="'+esc(title)+'" data-id="'+id+'"')}
const toastNode=$('#toast')
function toast(t){
 const d=$('dialog[open]')||document.body
 d.append(toastNode);toastNode.textContent=t;toastNode.hidden=false
 clearTimeout(toastTimer);toastTimer=setTimeout(()=>toastNode.hidden=true,3200)
}
function badge(r){return '<span class="status '+r.status+'" title="'+esc(r.detail)+'"><b class="dot"></b>'+labels[r.status]+'</span>'}
function nav(k,ico,num=''){return '<a href="#'+k+'" class="'+(view===k?'active':'')+'" '+(view===k?'aria-current="page"':'')+'>'+icon(ico,19)+views[k]+(num?'<span>'+num+'</span>':'')+'</a>'}
function theme(v){localStorage.setItem('wb-theme',v);document.body.classList.toggle('dark',v==='dark');$('#theme').innerHTML=icon(v==='dark'?'sun':'moon')}
theme(localStorage.getItem('wb-theme')||'light')
function managerLink(text,ico,cls='',hash=''){
 return '<a class="'+cls+'" href="http://127.0.0.1:8741/'+hash+'">'+icon(ico,17)+text+'</a>'
}
function head(){
 if(!workspace)return
 sideUser()
 if(!workspace.user.admin){$('#controller')?.remove();return clientPage()}
 segments();renderConnection()

 $('#nav').innerHTML='<div class="eyebrow">Workspace</div>'+nav('overview','overview')+nav('sites','globe',sites.length)+nav('monitor','chart')+nav('contacts','contacts')+'<div class="line"></div><div class="eyebrow">Administration</div>'+managerLink('Website manager','server')+nav('activity','activity')+nav('settings','settings')
 adminNav()
 $('#title').textContent=names[view];$('#where').textContent=views[view];document.title='Web Bloom · '+views[view]
 const latest=Math.min(...sites.map(s=>last(s).checked||0))
 $('#subtitle').textContent=({overview:'Manage and monitor your '+sites.length+' websites.',sites:'Organize your websites by client and project type.',demo:'Sales previews and test projects. A demo can also be online.',real:'Websites you marked as active client projects.',licenses:'Manage client access and renewal dates.',users:'Manage accounts and assign individual sites.',requests:'Review client requests.',monitor:'HTTPS reachability and homepage identity from this computer.',contacts:'Verified business details from the reviewed source files.',activity:'Recent website checks and local management previews.',settings:'Preferences for this computer.'})[view]
 if(view==='overview'||view==='monitor')$('#subtitle').textContent=$('#subtitle').textContent.replace(/\.$/,'')+(busy.length?'  ·  Checking '+busy.length+' sites…':latest?'  ·  Full check '+age(latest).toLowerCase():'')
 $('#actions').innerHTML=(view==='settings'?'':view==='activity'?btn('refresh','Refresh','refresh'):btn('export','Export','export')+btn('refresh',busy.length?'Checking…':'Check status','refresh',view==='overview'||view==='sites'?'btn':'btn primary',busy.length?'disabled':''))
 if(['overview','sites'].includes(view))$('#actions').insertAdjacentHTML('beforeend',managerLink('Create website','sites','btn primary','#create'))
 if(busy.length)$('#actions [data-act="refresh"] svg')?.classList.add('spin')
 const show=['overview','sites','real','demo','monitor','contacts'].includes(view)
 if(['users','licenses','requests'].includes(view))$('#actions').innerHTML=command('refresh','Refresh')
 $('#box').hidden=!show;$('#other').hidden=show;$('#metrics').hidden=view!=='overview'
 if(!show)return other()
 $('#listTitle').textContent=({overview:'Websites',sites:'Directory',real:'Client websites',demo:'Demo websites',monitor:'Latest checks',contacts:'Contact directory'})[view]
 stats();render()
}
function stats(){
 if(view!=='overview')return
 const count=k=>sites.filter(s=>status(s)===k).length
 const graphic='<svg class="graphic" viewBox="0 0 110 120" preserveAspectRatio="xMaxYMid slice" aria-hidden="true"><g transform="rotate(-26 95 80)" fill="none" stroke="white" stroke-width=".9" opacity=".42"><circle cx="93" cy="82" r="58"/>'+[15,32,47].map(r=>'<ellipse cx="93" cy="82" rx="'+r+'" ry="58"/>').join('')+'<path d="M35 82h116M39 60q54-14 108 0M39 104q54 14 108 0M51 42q42-18 84 0M51 122q42 18 84 0M93 24v116"/></g></svg>'
 $('#metrics').innerHTML=[['total','Total websites',sites.length,'Across all projects'],['online','Online',count('online'),'Verified homepages','check'],['attention','Needs attention',count('attention'),'Failed site checks','alert'],['pending','Unchecked',count('pending'),'No check history','layers']].map(([k,title,num,caption,ico])=>'<button data-act="metric" data-id="'+k+'" class="metric '+(k==='total'?'total':'')+(k===$('#status').value?' selected':'')+'">'+(ico?'<i class="art '+k+'">'+icon(ico)+'</i>':graphic)+'<span>'+title+'</span><strong>'+num+'</strong><small>'+caption+'</small></button>').join('')
}
function filtered(){
 const q=$('#search').value.trim().toLowerCase(),[st,p,c]=ids.map(k=>$('#'+k).value)
 return sites.filter(s=>
  (!['real','demo'].includes(view)||s.profile.kind===view)&&[s.name,s.profile.client,s.domain,s.category,s.ig,s.direct,s.iis].join(' ').toLowerCase().includes(q)
  &&(!st||status(s)===st)&&(!p||s.planned===(p==='static'))
  &&(!c||(c==='noig'?!s.ig:(s.direct==='Unavailable')===(c==='missing')))
 ).sort((a,b)=>{
  const key=s=>({name:s.name,status:status(s),platform:s.planned?'Static':'ASP.NET',speed:last(s).ms||0,checked:last(s).checked||0,expires:last(s).expires||0,ig:s.ig,direct:s.direct})[sort]
  return (desc?-1:1)*(typeof key(a)==='string'?key(a).localeCompare(key(b)):key(a)-key(b))
 })
}
function cell(k,t){return '<th scope="col" '+(sort===k?'aria-sort="'+(desc?'descending':'ascending')+'"':'')+'><button data-act="sort" data-id="'+k+'">'+t+icon(k===sort?desc?'down':'up':'sort',13)+'</button></th>'}
const channel=x=>x.startsWith('tel:')?'Phone':x.startsWith('mailto:')?'Email':x.includes('wa.me/')?'WhatsApp':x.includes('ig.me/')?'Instagram DM':'Unavailable'
const channels=s=>s.direct.split(' ').map(channel).filter((i,k,a)=>a.indexOf(i)===k).join(', ')
const exp=r=>r.expires?new Date(r.expires*1000).toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'}):'—'
function render(){
 const data=filtered(),per=Number(localStorage.getItem('wb-size'))||10, pages=Math.max(1,Math.ceil(data.length/per))
 page=Math.min(page,pages);const start=(page-1)*per
 const controls=prepareControls(data,data.slice(start,start+per))
 $('#count').textContent=data.length
 const cnt=ids.filter(k=>$('#'+k).value).length
 $('#fcount').textContent=cnt?' ('+cnt+')':''
 if(!data.length&&view==='real'&&!sites.some(s=>s.profile.kind==='real')){$('#rows').innerHTML='<div class="empty"><h3>No real websites assigned yet</h3><p>Open a demo and select Move to real when a client confirms.</p><br><a class="btn primary" href="#demo">Browse demo websites</a></div>';return}
 if(!data.length){$('#rows').innerHTML='<div class="empty"><h3>No matching websites</h3>Try another search or change the filters.<br>'+btn('clear','Clear search and filters','','link')+'</div>';return}
 const contact=view==='contacts',monitor=view==='monitor'
 let html='<table class="'+view+(controls?' controllable':'')+'"><thead><tr>'+cell('name','Website')+cell('status','Status')+(contact?cell('platform','Platform')+cell('ig','Instagram')+cell('direct','Contact'): (monitor?cell('expires','TLS expiry'):cell('platform','Platform'))+cell('speed','Response')+cell('checked','Last check'))+'<th aria-label="Actions"></th></tr></thead><tbody>'
 for(const s of data.slice(start,start+per)){
  const r=last(s),id=s.id,checking=busy.includes(id)
  const platform='<span class="platform">'+icon(s.planned?'code':'server',15)+(s.planned?'Static HTML':'ASP.NET')+'</span>'
  html+='<tr><td><div class="siteCell">'+(controls?selectRow(s):'')+'<button class="site"  data-act="detail" data-id="'+id+'"><img width="40" height="40" src="'+s.image+'" alt=""><span><strong>'+esc(s.name)+'</strong><small>'+s.domain+'</small>' +(availableState(id)?'<span class="previewtag">IIS · '+esc(availableState(id))+'</span>':'')+'</span></button></div></td><td>'+badge(r)+'</td><td>'+(monitor?exp(r):platform)+'</td>'
  if(contact)html+='<td>'+(s.ig?link(s.ig,'@'+esc(s.ig.split('/').at(-2))):'Unavailable')+'</td><td>'+esc(channels(s))+'</td>'
  else html+='<td><span class="num" title="Time to first response">'+(r.ms?icon('chart',16):'')+speed(r)+'</span></td><td class="time" title="'+dt(r.checked)+'">'+(checking?'Checking…':age(r.checked))+'</td>'
  html+='<td><div class="toolsRight">'+(controls?rowActions(s):'')+(r.status==='online'?link(url(s),icon('external',16)+'<span class="sr">Open '+esc(s.name)+'</span>','icon'):iconBtn('check','Retry '+s.name,'refresh',id))+iconBtn('detail','Manage '+s.name,'more',id)+'</div></td></tr>'
 }
 html+='</tbody></table><div class="pagination"><span>Showing '+(start+1)+'–'+Math.min(data.length,start+per)+' of '+data.length+'</span><div class="stack">'
 html+=btn('prev','','left','icon','aria-label="Previous page" '+(page===1?'disabled':''))
 for(let i=1;i<=pages;i++)html+=btn('page',i,'','icon '+(i===page?'active':''),'data-id="'+i+'" '+(i===page?'aria-current="page"':''))
 html+=btn('next','','right','icon','aria-label="Next page" '+(page===pages?'disabled':''))+'</div></div>'
 $('#rows').innerHTML=html;syncSelection()
}
function other(){
 let dest=$('#other')
 if(['users','licenses','requests'].includes(view))return administration()
 if(view==='activity'){
 const all=[...events,...sites.flatMap(s=>s.history)].sort((a,b)=>(b.ts||b.checked)-(a.ts||a.checked))
 const item=a=>{const s=site(a.id);return '<button class="act" data-act="detail" data-id="'+s.id+'"><img class="thumb" src="'+s.image+'" alt=""><div><strong>'+esc(s.name)+'</strong><small>'+esc(a.mode?'Local simulation · '+modes[a.mode]:a.detail+' · '+speed(a))+'</small></div><time>'+dt(a.ts||a.checked)+'</time></button>'}
 dest.innerHTML=audit()+'<div class="panel"><h2>Management previews</h2>'+(events.length?events.map(item).join(''):'<p class="empty">No local changes yet.</p>')+'</div><div class="panel"><h2>Latest check history</h2>'+all.filter(x=>x.checked).slice(0,100).map(item).join('')+'</div>'
 }else{
 const setting=(a,b,control)=>'<div class="settingsrow"><div><h3>'+a+'</h3><p>'+b+'</p></div>'+control+'</div>'
 const select=(id,opts,value)=>'<select id="'+id+'" aria-label="'+id+'">'+opts.map(([k,v])=>'<option value="'+k+'" '+(k==value?'selected':'')+'>'+v+'</option>').join('')+'</select>'
 dest.innerHTML=accountBar()+'<div class="panel"><div class="grouphead"><h2>Workspace preferences</h2></div>'+setting('Appearance','Saved in this browser.',btn('theme',document.body.classList.contains('dark')?'Light mode':'Dark mode','moon'))+setting('Websites per page','Choose the directory page size.',select('size',[[10,10],[20,20],[sites.length,'All '+sites.length]],localStorage.getItem('wb-size')||10))+setting('Automatic checks','Checks run while this dashboard is open.',select('interval',[[0,'Manual'],[5,'Every 5 minutes'],[15,'Every 15 minutes'],[60,'Hourly']],localStorage.getItem('wb-interval')||0))+'</div><div class="panel"><div class="grouphead"><h2>Local workspace</h2></div>'+setting('Server connection','Create and manage test sites here. Live site operations require the private IIS manager on the VPS.',managerLink('Website manager','server','btn'))+setting('Status checks','The monitor checks HTTPS, the response code and the shop name in the homepage title. Response time includes DNS and TLS. A failed check is an observation from this computer.',icon('chart',22))+setting('Local data','The last 100 checks per website, simulation history and notes are saved on this computer. The latest 12 checks per site appear in details.',btn('export','Export CSV','export'))+'</div>'
 }
}
function datum(title,value){return '<div class="row"><span>'+title+'</span><span>'+value+'</span></div>'}
function detail(id,keep=false){
 const s=site(id);if(!s)return
 const r=last(s),top=keep?drawer.scrollTop:0
 if(drawer.contains(toastNode))document.body.append(toastNode)
 const note=keep&&$('#note')?$('#note').value:s.note
 opened=id
 const title='<div class="drawerhead"><h2>Website details</h2>'+iconBtn('close','Close details','x')+'</div>'
 const hero='<div class="detailhead"><img src="'+s.image+'" alt=""><div><h2>'+esc(s.name)+'</h2>'+(status(s)==='online'?link(url(s),s.domain+' ↗'):'<small>'+s.domain+(s.planned?' · Proposed':'')+'</small>')+'<small>'+esc(s.category)+' · '+s.count+' products</small></div></div>'
 const check='<section class="block"><div class="record"><h3>Last check result</h3>'+badge(r)+'</div><p>'+esc(r.detail)+'</p>'+datum('Last check',dt(r.checked))+datum('HTTP response',(r.code||'—')+' · '+speed(r))+datum('TLS certificate expires',exp(r))+datum('Hosting',s.planned?'Static HTML':esc(s.iis))+'<div class="stack wrap">'+btn('check',busy.includes(id)?'Checking…':'Check again','refresh','btn','data-id="'+id+'" '+(busy.includes(id)?'disabled':''))+link(github(s),'GitHub ↗','btn')+link(github(s)+'/commit/'+s.ref,'Reviewed commit ↗','btn')+'</div></section>'
 const manage=shopControls(s)
 const direct=s.direct==='Unavailable'?datum('Direct contact','Unavailable'):s.direct.split(' ').map(d=>datum(channel(d),link(d,esc(d.replace(/^(tel:|mailto:|https:\/\/wa.me\/|https:\/\/ig.me\/m\/)/,''))+' ↗'))).join('')
 const contacts='<section class="block data"><h3>Business contacts</h3><p>Details from the reviewed files. The live site may differ.</p>'+datum('Instagram',s.ig?link(s.ig,'@'+esc(s.ig.split('/').at(-2))+' ↗'):'Unavailable')+direct+'</section>'
 const notes='<section class="block"><h3><label for="note">Private notes</label></h3><textarea id="note" maxlength="1000" rows="3" placeholder="Add a note for this shop…">'+esc(note)+'</textarea><div class="stack">'+btn('save','Save note','notes')+'<small id="saved"></small></div></section>'
 const history='<section class="block"><h3>Recent checks</h3>'+s.history.map(h=>'<div class="row"><span>'+dt(h.checked)+'<small>'+esc(h.detail)+'</small></span><span>'+speed(h)+'</span></div>').join('')+'</section>'
 drawer.innerHTML=title+hero+manage+profileInfo(s)+check+contacts+notes+history
 if(!drawer.open)drawer.showModal()
 drawer.scrollTop=top
}
function clear(){ids.forEach(k=>$('#'+k).value='');$('#search').value='';page=1}
function menuAccess(){
 const small=innerWidth<=1050
 const closed=small?!document.body.classList.contains('menu'):document.body.classList.contains('collapsed')
 $('#side').inert=closed
 $('.workspace').inert=small&&!closed
 $('[aria-label="Toggle navigation"]').setAttribute('aria-expanded',String(!closed))
}
addEventListener('resize',menuAccess)
function route(){
 view=location.hash.slice(1)
 selectedSites.clear()
 if(view.startsWith('controls/'))view='sites' 
 if(!Object.hasOwn(views,view))view='overview'
 clear()
 if(location.hash.startsWith('#controls/'))$('#search').value=location.hash.slice(10)
 desc=false;sort='name';$('#filters').hidden=true;$('#filterbtn').setAttribute('aria-expanded',false)
 drawer.close();document.body.classList.remove('menu');menuAccess();head();window.scrollTo(0,0)
}
function exportCSV(){
 const rows=[['Website','Hostname','Status','Last check','Result','HTTP','Response ms','TLS expiry','Source','Local simulation','GitHub','Instagram','Contact','Type','License','Expiry']]
 const list=['activity','settings'].includes(view)?sites:filtered()
 for(const s of list){const r=last(s);rows.push([s.name,s.domain,labels[r.status],r.checked?new Date(r.checked*1000).toISOString():'',r.detail,r.code,r.ms,exp(r),s.planned?'Static HTML':'IIS',modes[s.mode],github(s),s.ig,s.direct,s.profile.kind,workspace.licenses[s.id]?.status,workspace.licenses[s.id]?.end])}
 const csv=rows.map(row=>row.map(x=>'"'+String(x??'').replaceAll('"','""')+'"').join(',')).join('\r\n')
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv'}));a.download='web-bloom-sites.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
async function post(path,data){
 const r=await fetch('/api/'+path,{method:'POST',referrerPolicy:'same-origin',headers:{'Content-Type':'application/json','X-WebBloom':'local'},body:JSON.stringify(data)})
 if(r.status===401){location.replace('/');throw Error('Sign in again.')}
 if(!r.ok)throw Error((await r.json().catch(()=>null))?.error||'Update failed')
 return r.json()
}
async function reload(){
 clearTimeout(timer)
 try{
  const resp=await fetch('/api/sites');if(resp.status===401){location.replace('/');return}if(!resp.ok)throw Error()
  const data=await resp.json()
  workspace=data;sites=data.items;busy=data.busy;events=data.events
  if(workspace.user.admin&&!controlsBusy)await readController()
  $('#connection').innerHTML='<b class="dot"></b>Local server';$('#connection').classList.remove('offline')
  head()
  if(opened&&drawer.open&&!confirmBox.open&&document.activeElement!==$('#note'))detail(opened,true)
  if(busy.length)timer=setTimeout(reload,1800)
 }catch(e){$('#connection').classList.add('offline');$('#connection').innerHTML='<b class="dot"></b>Disconnected';$('#subtitle').textContent='Local server unavailable. Reconnecting…';timer=setTimeout(reload,4500);console.error(e)}
}
async function run(id){
 if(loading)return
 loading=true
 try{
  const r=await post('check',id?{id}:{})
  if(!r.started)toast('Already checked recently. Try again in a few seconds.')
  await reload()
 }finally{loading=false}
}
function schedule(){
 clearInterval(clock)
 const mins=Number(localStorage.getItem('wb-interval'))
 if(workspace?.user.admin&&[5,15,60].includes(mins))clock=setInterval(()=>run().catch(()=>toast('Cannot reach the monitor')),mins*60000)
}
$('.skip').addEventListener('click',e=>{e.preventDefault();$('#main').focus()})
document.addEventListener('click',async e=>{
 const button=e.target.closest('[data-act]')
 if(!button)return
 const {act,id}=button.dataset
 try{
 switch(act){
 case 'menu':document.body.classList.toggle(innerWidth<=1050?'menu':'collapsed');menuAccess();break
 case 'theme':theme(document.body.classList.contains('dark')?'light':'dark');if(view==='settings')other();break
 case 'settings':case 'activity':document.body.classList.remove('menu');menuAccess();location.hash=act;break
 case 'metric':clear();$('#status').value=id==='total'?'':id;$('#filters').hidden=id==='total';$('#filterbtn').setAttribute('aria-expanded',!$('#filters').hidden);stats();render();break
 case 'filters':$('#filters').hidden=!$('#filters').hidden;button.setAttribute('aria-expanded',!$('#filters').hidden);break
 case 'clear':clear();stats();render();break
 case 'page':case 'next':case 'prev':page=act==='page'?Number(id):page+(act==='next'?1:-1);render();$('#box').scrollIntoView({block:'start'});break
 case 'sort':desc=sort===id?!desc:false;sort=id;page=1;render();break
 case 'detail':detail(id);break
 case 'close':drawer.close();break
 case 'export':exportCSV();break
 case 'refresh':if(view==='activity')await reload();else await run();break
 case 'check':await run(id);break
 case 'save':await post('local',{id:opened,note:$('#note').value});site(opened).note=$('#note').value.trim();$('#saved').textContent='Saved locally';break
 case 'mode':
  action=id
  confirmBox.innerHTML='<h2>Preview '+modes[id].toLowerCase()+' mode?</h2><p>Only the local flag for <strong>'+esc(site(opened).name)+'</strong> will change. The public website will continue running.</p><div class="stack">'+btn('cancel','Cancel')+btn('apply','Apply preview','','btn primary')+'</div>'
  confirmBox.showModal();break
 case 'cancel':confirmBox.close();break
 case 'apply':button.disabled=true;await post('local',{id:opened,mode:action});confirmBox.close();await reload();if(drawer.open)detail(opened,true);toast('Local preview saved. Live website unchanged.');break
 }
 }catch(err){button.disabled=false;toast('Could not complete that action. Check the local server.')}
})
document.addEventListener('change',e=>{
 const id=e.target.id
 if(ids.includes(id)){page=1;stats();render()}
 if(id==='size'||id==='interval'){localStorage.setItem('wb-'+id,e.target.value);schedule();toast('Preferences saved')}
})
$('#search').addEventListener('input',()=>{page=1;render()})
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'){document.body.classList.remove('menu');menuAccess()}
 if(e.key==='/'&&!drawer.open&&!$('#box').hidden&&!['INPUT','SELECT','TEXTAREA'].includes(e.target.tagName)){e.preventDefault();$('#search').focus()}
})
drawer.addEventListener('close',()=>{opened=''})
drawer.addEventListener('click',e=>{if(e.target===drawer&&e.clientX<drawer.getBoundingClientRect().left)drawer.close()})
$('#nav').addEventListener('click',()=>{document.body.classList.remove('menu');menuAccess()})
window.addEventListener('hashchange',route)
route();reload().then(schedule)
setInterval(()=>{if(!drawer.open&&!$('#operation').open&&!busy.length&&!['INPUT','SELECT','TEXTAREA'].includes(document.activeElement.tagName))reload()},60000)
