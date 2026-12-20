'use strict'
const form=document.querySelector('form'),button=form.querySelector('button'),error=document.querySelector('#problem')
let first=false
fetch('/api/session').then(r=>r.json()).then(s=>{
 if(s.authenticated){location.replace('/');return}
 first=s.setup
 document.querySelector('#welcome').textContent=first?'Set up your admin account':'Welcome back'
 document.querySelector('#copy').textContent=first?'You’ll be the owner of this workspace. Choose a unique password of at least 8 characters.':'Sign in to your Web Bloom workspace.'
 document.querySelector('#repeat').hidden=!first
 document.querySelector('#tip').textContent=first?'Save your password securely. There is no email recovery.':'Need access? Ask the workspace owner for an account.'
 if(first){form.elements.password.minLength=8;form.elements.password.autocomplete='new-password';form.elements.repeat.required=true}
 button.textContent=first?'Create admin account →':'Sign in →';button.disabled=false
}).catch(()=>error.textContent='Could not connect to the dashboard. Please reload.')
form.onsubmit=async e=>{
 e.preventDefault()
 const {name,password,repeat}=Object.fromEntries(new FormData(form))
 if(first&&password!==repeat){error.textContent='The passwords do not match.';return}
 button.disabled=true;error.textContent=''
 try{
  const res=await fetch('/api/'+(first?'setup':'login'),{method:'POST',referrerPolicy:'same-origin',headers:{'X-WebBloom':'local','Content-Type':'application/json'},body:JSON.stringify({name,password})})
  if(res.ok){location.replace('/');return}
  error.textContent=(await res.json()).error
 }catch{error.textContent='Unable to reach the local workspace.'}
 button.disabled=false
}
