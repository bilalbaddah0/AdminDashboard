'use strict'
const $=s=>document.querySelector(s), esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const qs=new URLSearchParams(location.hash.slice(1))
let key=qs.get('session')||sessionStorage.getItem('session')||''
history.replaceState(null,'','/')
let data,tab='Sites',submit,timeout,pending=false
const modal=$('#task')
const labels={pause:'Pause',resume:'Start',delete:'Delete',restore:'Restore',create:'Create website'}
const result={pause:'Paused',resume:'Started',delete:'Moved to Trash',restore:'Restored to Paused',create:'Created'}
const el=(q,t)=>$(q).textContent=t
const value=id=>$('#'+id).value.trim()
const button=(op,i)=>'<button class="btn '+(op==='delete'?'danger':op==='resume'?'primary':'')+'" data-op="'+op+'" data-i="'+i+'">'+labels[op]+'</button>'
async function api(payload){
 const res=await fetch('/api/manager',{method:payload?'POST':'GET',headers:{'Content-Type':'application/json','X-WebBloom':'manager','X-Session':key},body:payload?JSON.stringify(payload):null})
 if((res.status===401||res.status===403)&&location.port==='8741'){location.replace('http://127.0.0.1:8740/');throw Error('Owner login required.')}
 if(res.status===403){$('#signin').hidden=false;$('#content').hidden=true;$('#add').disabled=true;throw Error('Use the current session code from the server window.')}
 const msg=await res.json().catch(()=>null)
 if(!res.ok||!msg)throw Error(msg?.error||'Check your input and refresh the manager.')
 return msg
}
function render(){
 const items=[...data.items,...(data.monitored||[])]
 const groups={Sites:items.filter(s=>s.state!=='deleted'),Paused:items.filter(s=>s.state==='paused'),Trash:items.filter(s=>s.state==='deleted')}
 if(data.iis)delete groups.Trash
 if(!data.iis){
  groups.Monitored=data.monitored||[]
  groups.Local=data.items.filter(s=>s.state!=='deleted')
 }
 const shown=groups[tab].filter(s=>(s.name+' '+s.id+' '+s.domain).toLowerCase().includes(value('query').toLowerCase()))
 $('#tabs').innerHTML=Object.entries(groups).map(([name,list])=>'<button aria-pressed="'+(name===tab)+'" data-tab="'+name+'">'+name+' '+list.length+'</button>').join('')
 const empty=tab==='Sites'&&!items.length
 $('#list').innerHTML=shown.map(s=>{
  if(s.state==='monitored'){
   const info=({'online':'Online','pending':'Unchecked','attention':'Check failed'})[s.health]||'Unchecked'
   return '<div class="listing"><div><strong>'+esc(s.name)+'</strong><a class="url" href="https://'+esc(s.domain)+'/" target="_blank" rel="noopener noreferrer">'+esc(s.domain)+' ↗</a><small>'+(s.kind==='real'?'Real website':'Demo website')+' · '+(s.checkedAt?'Checked '+new Date(s.checkedAt*1000).toLocaleString():'No checks yet')+'</small></div><span class="status '+(info==='Online'?'online':'unmatched')+'">'+info+'</span><div class="stack"><a class="btn" href="https://www.duckdns.org/domains" target="_blank" rel="noopener noreferrer">Open DuckDNS ↗</a><a class="btn" href="http://127.0.0.1:8740/#controls/'+esc(s.id)+'">Site controls →</a></div></div>'
  }
  const i=data.items.indexOf(s)
  const address=data.iis?(s.domain.endsWith('.localhost')?'http://':'https://')+s.domain:s.domain
  const target=s.state==='running'?'<a href="'+esc(address)+'" target="_blank" rel="noopener noreferrer" class="url">'+esc(s.domain)+' ↗</a>':esc(s.domain)
  const actions=data.iis?{running:button('pause',i),paused:button('resume',i),deleted:'<small>In Trash</small>',unmatched:'<small>Check IIS bindings and folder</small>'}:{running:button('pause',i)+button('delete',i),paused:button('resume',i)+button('delete',i),deleted:button('restore',i),unmatched:'<small>Check IIS bindings and folder</small>'}
  return '<div class="listing"><div><strong>'+esc(s.name)+'</strong>'+target+(s.backup?'<small>Backup saved · '+esc(s.backup)+'</small>':'')+'</div><span class="status '+(s.state==='running'?'online':s.state)+'">'+({running:'Running',paused:'Paused',deleted:'In Trash',unmatched:'Unverified'})[s.state]+'</span><div class="stack">'+ (data.readOnly?(s.state==='unmatched'?'Unverified binding':'Read only'):actions[s.state])+'</div></div>'
 }).join('')||'<div class="empty">'+(empty?'<svg width="62" height="62" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="M2 9h20M5 6.5h2M12 11v7M8.5 14.5h7"/></svg><h3>Create your first local website</h3><p>Choose a theme, add a headline and open the page in a new tab. Try pausing and restoring it here.</p><button class="btn primary" data-new>＋ Create website</button>':tab==='Trash'?'Trash is empty.':tab==='Local'&&!data.items.length?'No local websites yet. Your monitored shops are under Sites.':'No matching websites.')+'</div>'
 $('#log').innerHTML=data.events.slice(0,12).map(e=>'<div class="log"><span>'+result[e.action]+' · <strong>'+esc(e.name)+'</strong></span><time>'+new Date(e.time).toLocaleString()+'</time></div>').join('')||'<p>Website changes will appear here.</p>'
}
async function refresh(){
 $('#warning').hidden=true
 try{
  data=await api()
  if(key)sessionStorage.setItem('session',key)
  $('#session').value=''
  $('#signin').hidden=true;$('#content').hidden=false;$('#add').disabled=!!data.readOnly;$('#add').hidden=!!data.iis;$('#back').hidden=data.iis
  el('#scope',data.readOnly?'IIS review':data.iis?'Live IIS':'Workspace')
  el('#info',data.readOnly?'Read-only IIS preview. All changes are disabled.':data.iis?'Click Pause to take a website offline, Start to bring it back.':'Monitor '+data.monitored.length+' shops here. Use the dashboard for live IIS and bulk actions.')
  el('#add',data.iis?'＋ Create staging site':'＋ Create local website')
  $('#bulk').innerHTML=data.iis?'':'<a class="url" href="http://127.0.0.1:8740/#sites">Select multiple shops in the dashboard →</a>'
  render()
 }catch(e){$('#warning').hidden=false;el('#warning',e.message);el('#info','Refresh to reconnect before making changes.');$('#content').hidden=true;$('#add').disabled=true}
}
function dialog(op,s){
 const create=op==='create',live=data.iis
 el('#heading',create?(live?'Create IIS staging website':'Create local website'):labels[op]+' · '+s.name)
 el('#error','');el('#go',labels[op]);$('#go').classList.toggle('danger',op==='delete')
 if(create){
  el('#hint',live?'Creates a new static page in IIS on loopback port 80. No public DNS changes.':'Your page will be available while the local manager runs.')
  $('#fields').innerHTML='<label>Website name<input id="name" maxlength="70" placeholder="Cedar Bakery"></label><label>Site ID<input id="slug" maxlength="40" placeholder="cedar-bakery"><small id="address"></small></label><label>Welcome message<textarea id="message" maxlength="280">We’re getting ready to open. See you soon!</textarea></label><label>Theme<select id="style"><option value="ocean">Ocean blue</option><option value="orchid">Wild orchid</option><option value="forest">Cedar green</option></select></label>'+(live?'<label>Type the proposed hostname to confirm<input id="confirmText" autocomplete="off"></label>':'')
  let edited=false
  const address=()=>el('#address',live?'wb-'+(value('slug')||'cedar-bakery')+'.localhost':'/preview/'+(value('slug')||'cedar-bakery'))
  $('#slug').oninput=()=>{edited=true;address()}
  $('#name').oninput=()=>{if(!edited)$('#slug').value=value('name').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,40);address()}
  address()
  submit=()=>({action:op,id:value('slug'),name:value('name'),message:value('message'),style:value('style'),confirm:live?value('confirmText'):null})
 }else{
  const hints={pause:live?'Stop this IIS site now and disable automatic startup. Visitors will lose access.':'The local page will return HTTP 503 until resumed.',resume:live?'Start this IIS site and enable automatic startup.':'The local page will be available again.',delete:live?'Save a ZIP backup and move this stopped site to Trash. IIS keeps the binding and files for recovery.':'Save a ZIP backup and remove this page from its local address. You can recover it from Trash.',restore:'Restore this site in paused mode. Resume it separately when ready.'}
  el('#hint',hints[op]+' '+s.domain)
  $('#fields').innerHTML='<label>Type <strong>'+esc(s.id)+'</strong> to confirm<input id="confirmText" autocomplete="off" spellcheck="false"></label>'
  submit=()=>({action:op,id:s.id,version:s.version,confirm:value('confirmText')})
 }
 modal.showModal()
}
$('#go').onclick=async()=>{
 if(pending)return
 pending=true;$('#go').disabled=true;$('#cancel').disabled=true
 const body=submit()
 try{
  await api(body);modal.close()
  tab=body.action==='delete'?'Trash':body.action==='pause'||body.action==='restore'?'Paused':'Sites';$('#query').value=''
  await refresh()
  el('#toast',result[body.action]+' · '+body.id);$('#toast').hidden=false;clearTimeout(timeout);timeout=setTimeout(()=>$('#toast').hidden=true,3200)
 }catch(e){el('#error',e.message)}
 finally{pending=false;$('#go').disabled=false;$('#cancel').disabled=false}
}
async function quick(b,op,s){
 pending=true;b.disabled=true;b.textContent=op==='pause'?'Pausing…':'Starting…'
 let err=''
 try{await api({action:op,id:s.id,version:s.version})}catch(e){err=e.message}
 pending=false
 await refresh()
 if(err){$('#warning').hidden=false;el('#warning',s.name+': '+err)}
 else{el('#toast',result[op]+' · '+s.name);$('#toast').hidden=false;clearTimeout(timeout);timeout=setTimeout(()=>$('#toast').hidden=true,3200)}
}
modal.oncancel=e=>{if(pending)e.preventDefault()}
$('#cancel').onclick=()=>modal.close()
$('#unlock').onclick=()=>{key=value('session');refresh()}
$('#refresh').onclick=refresh
$('#query').oninput=render
document.addEventListener('click',e=>{
 const b=e.target.closest('button')
 if(!b||pending||!data)return
 if(b.id==='add'||b.hasAttribute('data-new'))dialog('create')
 if(b.dataset.op&&data.iis&&(b.dataset.op==='pause'||b.dataset.op==='resume'))return quick(b,b.dataset.op,data.items[Number(b.dataset.i)])
 if(b.dataset.op)dialog(b.dataset.op,data.items[Number(b.dataset.i)])
 if(b.dataset.tab){tab=b.dataset.tab;$('#query').value='';render()}
})
refresh().then(()=>{if(data&&!data.readOnly&&qs.has('create'))dialog('create')})
