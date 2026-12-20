'use strict'
const selectedSites=new Set()
const actionText={pause:'Pause',resume:'Start',delete:'Delete',restore:'Restore'}
let connection={mode:'offline',entries:{}},controlsBusy=false,matching=[],onPage=[],operation=null
const availableState=k=>connection.entries[k]?.state
const accessible=(s,op)=>connection.mode==='live'&&availableState(s.id)===({resume:'paused',pause:'running',delete:'paused',restore:'deleted'})[op]
async function readController(){
 try{
  const response=await fetch('/api/controls')
  if(!response.ok)throw Error()
  connection=await response.json()
 }catch{connection={mode:'offline',entries:{}}}
}
function renderConnection(){
 const text={offline:'Connect IIS',review:'IIS read only',live:'IIS connected'}[connection.mode]
 if(!document.querySelector('#controller'))$('#segments').insertAdjacentHTML('afterend','<div id="controller"></div>')
 const el=$('#controller')
 el.hidden=$('#segments').hidden
 el.innerHTML='<span>'+({offline:'Monitoring only. Live changes require a private IIS connection.',review:'IIS is in read-only mode. Changes are disabled.',live:'Live controls affect public access. Delete requires a paused site.'})[connection.mode]+'</span><button class="link" data-control="connect">'+text+'</button>'
}
function prepareControls(list,rows){
 const show=['overview','sites','real','demo'].includes(view)
 matching=show?list:[];onPage=show?rows:[]
 for(const k of selectedSites)if(!matching.some(s=>s.id===k))selectedSites.delete(k)
 $('#selection').hidden=!show||!matching.length
 if(show)syncSelection()
 return show
}
function selectRow(s){
 return '<input type="checkbox" data-pick="'+esc(s.id)+'" aria-label="Select '+esc(s.name)+'" '+(selectedSites.has(s.id)?'checked':'')+'>'
}
function controlBtn(op,id='',disabled=false){
 const title=actionText[op]
 return '<button class="life '+op+'" data-control="'+op+'" data-site="'+esc(id)+'" '+(disabled?'disabled ':'')+'title="'+esc(title+(id?' '+site(id).name:' selected websites'))+'">'+icon(({pause:'pause',resume:'play',restore:'activity',delete:'trash'})[op],14)+title+'</button>'
}
function rowActions(s){
 const st=availableState(s.id)
 const actions=st==='deleted'?['restore']:st==='paused'?['resume','delete']:['pause','delete']
 return '<div class="rowOps">'+actions.map(op=>controlBtn(op,s.id,connection.mode!=='offline'&&!accessible(s,op))).join('')+'</div>'
}
function shopControls(s){
 return '<section class="block"><div class="grouphead"><h3>Website controls</h3><span class="pill">'+esc(availableState(s.id)||'Monitoring only')+'</span></div><div class="rowOps">'+Object.keys(actionText).map(k=>controlBtn(k,s.id,!accessible(s,k))).join('')+'</div><p>'+(connection.mode==='live'?'Pause before deleting. Restore keeps the website paused.':'Connect the private IIS controller to change public access.')+'</p><button class="link" data-control="connect">IIS connection</button>'+datum('DuckDNS hostname','<strong>'+esc(s.domain)+'</strong>')+link('https://www.duckdns.org/domains','Open DuckDNS ↗','btn')+'</section>'
}
function syncSelection(){
 const count=selectedSites.size,total=onPage.filter(s=>selectedSites.has(s.id)).length
 $('#selection').innerHTML='<label><input type="checkbox" id="pickPage" '+(total===onPage.length&&total?'checked':'')+'> Select page</label>'+(count?'<strong>'+count+' selected</strong>'+(count<matching.length?'<button class="link" data-control="all">Select all '+matching.length+' matching</button>':'')+'<button class="link" data-control="clear">Clear</button><div class="rowOps">'+['resume','pause','delete','restore'].map(k=>controlBtn(k,'',connection.mode!=='offline'&&![...selectedSites].some(id=>accessible(site(id),k)))).join('')+'</div>':'<small>Choose websites for bulk actions</small>')
 $('#pickPage').indeterminate=total>0&&total<onPage.length
 $$('[data-pick]').forEach(x=>{x.checked=selectedSites.has(x.dataset.pick);x.closest('tr').classList.toggle('picked',x.checked)})
}
function controlDialog(title,html){
 const d=$('#operation')
 d.innerHTML='<h2 id="operationTitle">'+esc(title)+'</h2>'+html+'<p id="opError" role="alert"></p>'
 if(!d.open)d.showModal()
}
const dismiss='<button data-control="cancel" class="btn">Close</button>'
function connectDialog(){
 controlDialog('Private IIS connection','<p>On the VPS, keep the Web Bloom IIS controller running in its own window. A private tunnel to port 8742 is only needed when using the dashboard from another computer. Keep this port private.</p><p>Enter the temporary code shown by the controller. This is separate from the DuckDNS token and your Windows password.</p><label>Controller session code<input type="password" id="iisKey" autocomplete="off" maxlength="96"></label><div class="opFooter">'+dismiss+(connection.mode==='offline'?'':'<button class="btn" data-control="disconnect">Disconnect</button>')+'<button class="btn primary" data-control="pair">Connect</button></div>')
}
function review(op,id){
 const targets=id?[site(id)]:matching.filter(s=>selectedSites.has(s.id))
 if(!targets.length)return
 const batch=targets.filter(s=>accessible(s,op)).map(s=>({id:s.id,version:connection.entries[s.id].version,action:op,confirm:s.id}))
 const summary=targets.map(s=>'<li><b>'+esc(s.name)+'</b><small>'+esc(s.domain)+' · '+(accessible(s,op)?actionText[op]:connection.mode==='offline'?'VPS disconnected':'Skipped — '+esc(availableState(s.id)))+'</small></li>').join('')
 if(!batch.length){
  controlDialog(actionText[op]+' unavailable','<p>'+(connection.mode!=='live'?'No live changes can run until you connect a writable IIS controller. Your websites remain unchanged.':'No eligible sites. Pause before deleting. Restore a deleted site before starting it.')+'</p><ul>'+summary+'</ul><div class="opFooter">'+dismiss+'<button class="btn primary" data-control="connect">IIS connection</button></div>')
  return
 }
 const challenge=actionText[op].toUpperCase()+' '+batch.length
 operation={batch,challenge}
 if(op==='pause'||op==='resume'){applyBatch(true);return}
 const why={resume:'Visitors will regain access. IIS automatic startup will be enabled.',pause:'IIS will stop serving these sites and automatic startup will be disabled.',delete:'Save ZIP backups and move paused websites to Trash. Files, IIS bindings and DuckDNS records stay in place.',restore:'Move sites out of Trash. They remain paused until you select Start.'}[op]
 controlDialog(actionText[op]+' '+batch.length+' website'+(batch.length===1?'':'s')+'?', '<p>'+why+'</p><ul>'+summary+'</ul><label>Type <b>'+challenge+'</b> to confirm<input id="opConfirm" autocomplete="off"></label><div class="opFooter">'+dismiss+'<button class="btn primary" data-control="apply">'+actionText[op]+' '+batch.length+'</button></div>')
}
async function applyBatch(quick){
 if(!operation||!quick&&$('#opConfirm').value.trim()!==operation.challenge){elText('#opError','Enter the confirmation exactly as shown.');return}
 const {batch}=operation
 operation=null
 const results=[]
 for(const body of batch){
  controlDialog('Updating websites','<p>'+esc(site(body.id).name)+' · '+(results.length+1)+' of '+batch.length+'</p>')
  try{
   connection=await post('controls',body)
   results.push([body.id,'Confirmed · '+connection.entries[body.id].state])
   selectedSites.delete(body.id)
  }catch(e){
   results.push([body.id,'Unconfirmed · '+e.message])
   for(const item of batch.slice(results.length))results.push([item.id,'Skipped after an error'])
   break
  }
 }
 await readController()
 head()
 if(opened&&drawer.open)detail(opened,true)
 controlDialog('Website results','<ul>'+results.map(([k,msg])=>'<li><b>'+esc(site(k).name)+'</b><small>'+esc(msg)+'</small></li>').join('')+'</ul><p>HTTP checks show the last recorded result. Use Check status to refresh them.</p>'+dismiss)
}
document.addEventListener('change',e=>{
 const t=e.target
 if(t.id==='pickPage')onPage.forEach(s=>t.checked?selectedSites.add(s.id):selectedSites.delete(s.id))
 else if(t.dataset.pick)t.checked?selectedSites.add(t.dataset.pick):selectedSites.delete(t.dataset.pick)
 else return
 syncSelection()
})
document.addEventListener('click',async e=>{
 const b=e.target.closest('[data-control]')
 if(!b||controlsBusy||!workspace?.user.admin)return
 const op=b.dataset.control
 if(op==='all'||op==='clear'){
  selectedSites.clear()
  if(op==='all')matching.forEach(s=>selectedSites.add(s.id))
  syncSelection();return
 }
 if(op==='cancel'){$('#operation').close();operation=null;return}
 if(op==='connect'){connectDialog();return}
 if(Object.hasOwn(actionText,op)){review(op,b.dataset.site);return}
 controlsBusy=true
 try{
  if(op==='apply')await applyBatch()
  if(op==='pair'||op==='disconnect'){
   connection=await post('connect',op==='pair'?{code:$('#iisKey').value.replace(/\s/g,'').toUpperCase()}:{disconnect:true})
   $('#operation').close();head()
   if(opened&&drawer.open)detail(opened,true)
  }
 }catch(err){elText('#opError',err.message)}
 finally{controlsBusy=false}
})
document.addEventListener('DOMContentLoaded',()=>{
 $('#operation').oncancel=e=>{if(controlsBusy)e.preventDefault();else operation=null}
})

