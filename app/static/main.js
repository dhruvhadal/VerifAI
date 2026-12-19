import {esc,btn,title,navItems,side,top,connection,dashboard,dropzone,archive,table,empty,verdict,displayName} from './views.js'
import {report,printView,stage,exportData} from './report.js'
import {settings,about,help,mediaLimits} from './pages.js'
import './i18n.js'
import {mountVoice,releaseVoice,toggleVoice} from './narration.js'
import * as auth from './auth.js'

const $ = q => document.querySelector(q)
const main=$('main'), modal=$('#modal'), picker=$('#picker')
let page, key, selected, status, user, pending, busy=false, save=false, issue='', timer, tab='overview'
let recent=[], cloud=[], cursor, loading=false, epoch=0, listError='', initialized=false
let current, reportOrigin='dashboard'
// The original logo has 30 frames, 100 ms each. Its flare peaks at frame 30.
const reduced=matchMedia('(prefers-reduced-motion: reduce)')
function allowMotion(){
  try{
    const setting=localStorage.getItem('verifai.logoMotion')
    if(setting==='on'||setting==='off')return setting==='on'
  }catch{}
  return !reduced.matches
}
const splash=$('#splash')
let introTimer,removeTimer
function dismissIntro(){
  if(splash.hidden||splash.classList.contains('done'))return
  clearTimeout(introTimer)
  splash.classList.add('done')
  removeTimer=setTimeout(()=>{splash.hidden=true},allowMotion()?460:0)
}
function intro(){
  clearTimeout(removeTimer)
  clearTimeout(introTimer)
  splash.hidden=false
  splash.classList.remove('done')
  introTimer=setTimeout(dismissIntro,allowMotion()?3000:850)
}
function motionPreference(){
  const enabled=allowMotion()
  document.documentElement.dataset.logo=enabled?'on':'off'
  const toggle=$('#logoMotion')
  if(toggle)toggle.checked=enabled
  if(enabled){
    for(const canvas of document.querySelectorAll('canvas[data-brand]')){
      const image=new Image()
      image.src='/static/verifai.gif'
      image.alt=canvas.getAttribute('aria-label')||''
      canvas.replaceWith(image)
    }
    return
  }
  for(const image of document.querySelectorAll('.lens img,.identity img,.metal img')){
    const draw=()=>{
      if(!image.isConnected||!image.naturalWidth||allowMotion())return
      const canvas=document.createElement('canvas')
      canvas.dataset.brand=''
      canvas.width=image.naturalWidth
      canvas.height=image.naturalHeight
      canvas.getContext('2d').drawImage(image,0,0)
      if(image.alt){canvas.role='img';canvas.setAttribute('aria-label',image.alt)}
      image.replaceWith(canvas)
    }
    if(image.complete)draw()
    else image.addEventListener('load',draw,{once:true})
  }
}
reduced.addEventListener('change',motionPreference)
splash.addEventListener('click',dismissIntro)
document.addEventListener('keydown',ev=>{
  if(splash.hidden||splash.classList.contains('done'))return
  if(['Escape','Enter',' '].includes(ev.key))ev.preventDefault()
  dismissIntro()
})
window.addEventListener('hashchange',dismissIntro)
const destinations=new Set([...Object.keys(navItems),'saved','pipeline','health','report','print'])
function route(){
  const [path,id,...extra]=(location.hash.slice(1)||'dashboard').split('/')
  if(!destinations.has(path)||extra.length)return 'missing'
  if(['report','print'].includes(path))return /^(?:[a-f0-9]{32}|[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12})$/.test(id||'')?path:'missing'
  return id===undefined?path:'missing'
}
const errText = e => e.code?.startsWith('auth/')?auth.message(e):e.message||'Please try again.'
function toast(text){
  const el=$('#toast')
  el.textContent=text
  el.hidden=false
  clearTimeout(timer)
  timer=setTimeout(()=>el.hidden=true,4000)
}
function go(path){
  if(location.hash==='#'+path)render()
  else location.hash=path
}
function menu(open){
  document.body.classList.toggle('nav',open)
  $('#shade').hidden=!open
  $('#shell').inert=open
  if(open)$('#rail .brand').focus()
}
function panels(){
  const parent=({saved:'history',pipeline:'about',health:'settings',print:'history',report:reportOrigin==='dashboard'?'analyse':'history'})[page]||page
  $('#rail').innerHTML=side(parent,user)
  const head={missing:'Page not found.',saved:'Saved Summaries',pipeline:'Technology Pipeline',health:'Service Health',report:'Verification Report',print:'Print Preview'}
  $('#top').innerHTML=top(head[page]||navItems[page]?.[1]||'VerifAI',status,busy)
  document.title=($('#top strong')?.textContent||'VerifAI')+' · VerifAI'
  motionPreference()
}
async function health(manual=false){
  try{status=await request('/api/status',{signal:AbortSignal.timeout(8000)})}
  catch{status={offline:true}}
  if($('#status'))$('#status').innerHTML=connection(status)
  if(page==='health')main.innerHTML=settings(page,status,user,busy)
  if(manual)toast(status.offline?'Local server unavailable.':'Connection successful.')
}
async function request(url,opts={},account=null){
  const headers=new Headers(opts.headers)
  if(account){
    const token=await account.getIdToken()
    if(account!==user)throw Error('Your session changed. Please retry.')
    headers.set('Authorization','Bearer '+token)
  }
  let res
  try{res=await fetch(url,{...opts,headers})}
  catch{throw Error('Could not reach the local server. Check Service Health and retry.')}
  if(res.status===204)return
  const data=await res.json().catch(()=>null)
  if(!res.ok){
    const fallback={401:'Please sign in again.',403:'Access denied.',409:'Another scan is running. Try again shortly.',413:'Choose a file up to 64 MB.',415:'Unsupported file format.',422:'Check your file and try again.'}
    throw Error(typeof data?.detail==='string'?data.detail:fallback[res.status]||'The request could not be completed.')
  }
  if(!data)throw Error('Unexpected response. Check Service Health.')
  return data
}
function release(r){
  if(r?.url?.startsWith('blob:'))URL.revokeObjectURL(r.url)
  if(r){delete r.url;delete r.framePreviews}
}
function discard(){
  release(selected)
  selected=null;pending=null;save=false;issue='';picker.value=''
}
function clearLocal(){
  discard()
  recent.forEach(release)
  recent=[];current=null
}
function resetCloud(){
  epoch++;cloud=[];cursor=null;loading=false;listError='';initialized=false
}
async function loadSaved(more=false){
  if(!user||loading)return
  const id=epoch
  loading=true;listError='';refreshRows()
  try{
    const data=await request('/api/history?limit=20'+(more&&cursor?'&cursor='+encodeURIComponent(cursor):''),{},user)
    if(epoch!==id)return
    cloud=[...(more?cloud:[]),...data.items.map(r=>({...r,cloud:true}))]
    cursor=data.nextCursor;initialized=true
  }catch(e){if(id===epoch)listError=errText(e)}
  finally{if(epoch===id){loading=false;refreshRows()}}
}
function refreshRows(){
  if(!$('#rows'))return
  const saved=page==='saved'
  const query=$('#find').value.toLowerCase().trim(),kind=$('#kind').value,finding=$('#verdict').value
  const list=saved?cloud:recent
  const items=list.filter(r=>(!query||displayName(r).toLowerCase().includes(query)||r.id.includes(query))&&(!kind||r.kind===kind)&&(!finding||verdict(r)===finding))
  $('#rows').innerHTML=saved&&!cloud.length&&(loading||listError)?'':table(items,Boolean(query||kind||finding))
  $('#more').innerHTML=!saved?'':loading?'<p role="status">Loading saved summaries…</p>':listError?`<p class="error">${esc(listError)}</p>${btn('reload-history','Retry','refresh-cw')}`:cursor?btn('more','Load more','chevron-down'):''
}
function render(){
  releaseVoice()
  menu(false)
  const old=page,previousKey=key
  page=route();key=location.hash.split('/')[1]
  if(page==='report'&&old!=='print'&&old!=='report')reportOrigin=['history','saved'].includes(old)?old:'dashboard'
  if(old!==page||previousKey!==key)tab='overview'
  if(page==='missing')main.innerHTML=empty('404','Page not found.')+'<a href="#dashboard" class="primary">Back to Dashboard</a>' 
  panels()
  document.body.classList.toggle('printing',page==='print')
  if(page==='dashboard')main.innerHTML=dashboard(recent)
  if(page==='analyse')main.innerHTML=selected?stage(selected,busy,!!pending,user,save,issue):
    title('Analyse Media','Choose a single file to preview and check on this device.')+dropzone()+
    '<p class="hint">Use a close-up portrait, a short single-face video or clear speech.</p>'+mediaLimits
  if(page==='saved'||page==='history'){
    main.innerHTML=archive(page==='saved',user)
    refreshRows()
    if(page==='saved'&&!initialized&&!loading&&user)loadSaved()
  }
  if(page==='about'||page==='pipeline')main.innerHTML=about(page)
  if(page==='settings'||page==='health')main.innerHTML=settings(page,status,user,busy)
  if(page==='help')main.innerHTML=help()
  if(page==='report'||page==='print'){
    current=recent.find(r=>r.id===key)||cloud.find(r=>r.id===key)||(current?.id===key?current:null)
    if(current)main.innerHTML=page==='print'?printView(current):report(current,tab,current.cloud?'saved':reportOrigin)
    else if(user&&/^[a-f0-9]{32}$/.test(key)){
      main.innerHTML=empty('Loading report','Checking your saved summaries…')
      const target=key,account=user
      request('/api/history/'+key,{},user).then(r=>{
        if(target===key&&account===user){current={...r,cloud:true};render()}
      }).catch(()=>{if(target===key&&account===user)missing()})
    }else missing()
  }
  window.scrollTo(0,0)
  main.focus({preventScroll:true})
  if(page==='history' && $('#verdict') && history.state?.filter){
    $('#verdict').value=history.state.filter
    refreshRows()
  }
  if(page==='about'||page==='settings')motionPreference()
  if(page==='report')mountVoice()
}
function missing(){
  main.innerHTML=empty('Report unavailable','Local reports expire when you reload. Sign in to access saved summaries.')+'<a class="primary" href="#history">Go to History</a>'
}
function inputError(message){
  if($('#pickError')){
    $('#pickError').textContent=message;$('#pickError').hidden=false
  }else if(selected&&page==='analyse'){issue=message;render()}
  else toast(message)
}
async function select(file){
  if(!file||busy)return
  const ext=file.name.toLowerCase().split('.').pop()
  const kind=['jpg','jpeg','webp','png'].includes(ext)?'image':['wav','mp3','flac','m4a'].includes(ext)?'audio':['avi','mp4','mov','webm'].includes(ext)?'video':null
  if(!kind||!file.name.includes('.'))return inputError('Choose a supported image, video or audio file. See Service Health for the full list.')
  if(!file.size||file.size>67108864)return inputError('Choose a nonempty file up to 64 MB.')
  discard()
  const fileState={name:file.name,kind,size:file.size,file,url:URL.createObjectURL(file)}
  selected=fileState;pending=file
  go('analyse')
  try{
    const hash=await crypto.subtle.digest('SHA-256',await file.arrayBuffer())
    fileState.hash=Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')
  }catch{/* Fallback to the server fingerprint. */}
  if(selected===fileState){pending=null;if(page==='analyse')render()}
}
async function run(){
  if(busy||!selected||pending)return
  const account=save?user:null
  if(save&&!account)return openAuth('signin')
  const startPage=page
  const source=selected
  busy=true;issue=''
  try{
    render()
    const form=new FormData();form.append('file',source.file)
    const params=new URLSearchParams()
    if(account)params.set('save','true')
    if(source.kind==='video')params.set('frames','true')
    const data=await request('/api/analyze'+(params.size?'?'+params:''),{method:'POST',body:form,headers:source.hash?{'X-Content-SHA256':source.hash}:{}},account)
    if(account&&account!==user)return
    const {file,...meta}=source
    const completed={...meta,...data,id:crypto.randomUUID(),createdAt:data.analysedAt||new Date().toISOString()}
    recent.forEach(release)
    recent.unshift(completed)
    selected=null;save=false;pending=null
    if(account)resetCloud()
    $('#toast').hidden=true
    busy=false
    if(page===startPage){
      go('report/'+completed.id)
    }
    else {
      if(['dashboard','history','saved','analyse'].includes(page))render()
      toast('Analysis complete. Open History to view the report.')
    }
  }catch(e){
    busy=false
    issue=errText(e)
    if(page===startPage||page==='analyse')render()
    if(page!=='analyse')inputError(issue)
  }finally{
    busy=false
    panels();health()
  }
}
function show(content){
  modal.innerHTML=btn('close','','x','bare close','aria-label="Close dialog"')+content
  if(!modal.open)modal.showModal()
  modal.querySelector('input,button.primary,button.danger')?.focus()
}
function openAuth(mode){
  const label={signin:'Sign in',register:'Create account',reset:'Reset password'}[mode]
  show(`<h2 id="modalTitle">${label}</h2>
    <p>${mode==='reset'?'Request a password reset email.':'Save private summaries and review them across devices.'}</p>
    <form id="auth" novalidate data-mode="${mode}">
      <label>Email<input name="email" type="email" required autocomplete="email" placeholder="you@example.com"></label>
      ${mode==='reset'?'':`<label>Password<input type="password" name="password" required minlength="6" autocomplete="${mode==='register'?'new-password':'current-password'}" placeholder="At least 6 characters"></label>`}
      <p id="authError" role="alert" hidden></p>
      <button class="primary" type="submit">${label}</button>
    </form><div class="row between wrap">${mode==='signin'?btn('register','Create account','','link')+btn('reset','Forgot password?','','link'):btn('signin','Back to sign in','arrow-left','link')}</div>`)
}
let ready
function startAuth(){
  ready=auth.connect(account=>{
    const leaving=user&&user.uid!==account?.uid
    user=account
    resetCloud()
    if(leaving){clearLocal();if(['report','print'].includes(page))go('history')}
    if(!busy&&['history','saved','settings','analyse','report','print'].includes(page))render()
    else panels()
  }).catch(()=>{ready=null})
}
modal.addEventListener('submit',async ev=>{
  ev.preventDefault()
  const form=ev.target
  const mode=form.dataset.mode,button=form.querySelector('button'),error=form.querySelector('p')
  if(!form.email.value||!form.email.validity.valid||form.password&&form.password.value.length<6){
    error.hidden=false
    error.textContent=!form.email.value||!form.email.validity.valid?'Enter a valid email address.':'At least 6 characters'
    return
  }
  button.disabled=true;error.hidden=true
  try{
    if(!ready)startAuth()
    await ready
    if(!ready)throw Error('Cannot connect to Firebase.')
    await auth.submit(mode,form.email.value.trim(),form.password?.value)
    if(form.isConnected)modal.close()
    toast(mode==='reset'?'If an account exists, check your inbox.':'Signed in successfully.')
  }catch(e){error.hidden=false;error.textContent=auth.message(e)}
  finally{button.disabled=false}
})
function confirmAction(action,heading,message,label){
  show(`<h2 id="modalTitle">${heading}</h2><p>${message}</p><div class="actions">${btn('close','Cancel')}${btn(action,label,'','danger')}</div>`)
}
function download(){
  const link=document.createElement('a')
  link.href=URL.createObjectURL(new Blob([JSON.stringify(exportData(current),null,2)],{type:'application/json'}))
  link.download='VerifAI-'+current.id.slice(0,8)+'.json'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),3000)
}
const actions={
  narrate:toggleVoice,
  replay:intro,
  filter:b=>{
    history.pushState({filter:b.dataset.filter},'','#history')
    render()
  },
  menu:()=>menu(true),'close-menu':()=>menu(false),close:()=>modal.close(),
  new:()=>{if(!busy){discard();go('analyse')}},
  pick:()=>{if(!busy){picker.value='';picker.click()}},
  cancel:()=>{discard();go('dashboard')},
  run,
  settings:()=>go('settings'),refresh:()=>health(true),
  signin:()=>openAuth('signin'),register:()=>openAuth('register'),reset:()=>openAuth('reset'),
  logout:async()=>{if(!busy){await auth.logout();toast('Signed out. Local results cleared.')}},
  more:()=>loadSaved(true),'reload-history':()=>loadSaved(),
  clear:()=>confirmAction('do-clear','Clear this session?','This removes local results and previews from this tab. Your saved summaries will remain.','Clear session'),
  'do-clear':()=>{if(busy)return;modal.close();clearLocal();render();toast('Session cleared.')},
  remove:()=>confirmAction('do-remove','Delete saved summary?','This permanently deletes this summary from your account.','Delete summary'),
  'do-remove':async b=>{
    if(!current?.cloud||!user)return
    b.disabled=true
    try{
      await request('/api/history/'+current.id,{method:'DELETE'},user)
      current=null;resetCloud();modal.close();go('saved');toast('Summary deleted.')
    }catch(e){b.disabled=false;modal.close();throw e}
  },
  copy:async()=>{await navigator.clipboard.writeText(page==='analyse'?selected.hash:current.sha256);toast('SHA-256 copied.')},
  json:download,print:()=>window.print(),
  tab:b=>{
    tab=b.dataset.tab
    const next=document.createElement('div')
    next.innerHTML=report(current,tab,reportOrigin)
    main.lastElementChild.replaceWith(next.lastElementChild)
    main.querySelector('.tabs .active')?.focus({preventScroll:true})
  },
  seek:b=>{
    const video=$('video')
    if(video&&!video.error){
      video.currentTime=Number(b.dataset.time)
      video.pause()
    }else if(current.framePreviews?.[b.dataset.index]){
      $('.player').innerHTML=`<img src="data:image/jpeg;base64,${current.framePreviews[b.dataset.index]}" alt="Inspected frame at ${b.dataset.time} seconds">`
    }else return toast('Preview unavailable. Inspect this time in the original file.')
    document.querySelectorAll('.markers button').forEach(x=>x.classList.toggle('active',x===b))
  }
}
document.addEventListener('click',async ev=>{
  const button=ev.target.closest('[data-do]')
  if(ev.target===$('#shade')||ev.target.closest('#rail a'))menu(false)
  if(page==='history'&&ev.target.closest('a[href="#history"]')&&!ev.ctrlKey&&!ev.metaKey&&!ev.shiftKey){
    ev.preventDefault()
    history.replaceState(null,'','#history')
    render()
    return
  }
  if(ev.target.closest('.skip')){ev.preventDefault();main.focus();return}
  if(button){
    ev.stopPropagation()
    if(button.closest('#rail')&&button.dataset.do!=='close-menu')menu(false)
    try{await actions[button.dataset.do]?.(button)}catch(e){toast(button.dataset.do==='copy'?'Copy failed.':errText(e))}
  }
})
document.addEventListener('keydown',ev=>{if(ev.key==='Escape'&&document.body.classList.contains('nav'))menu(false)})
document.addEventListener('input',ev=>{if(['find','kind','verdict'].includes(ev.target.id))refreshRows()})
document.addEventListener('change',ev=>{
  if(ev.target.id==='logoMotion'){
    try{localStorage.setItem('verifai.logoMotion',ev.target.checked?'on':'off')}catch{}
    motionPreference()
  }
  if(ev.target===picker)select(picker.files[0])
  if(ev.target.id==='saveChoice')save=ev.target.checked
})
main.addEventListener('error',ev=>{
  const wrap=ev.target.closest?.('.player')
  if(wrap&&ev.target.tagName==='VIDEO'&&page==='report'&&current?.framePreviews?.length){
    wrap.innerHTML=`<img src="data:image/jpeg;base64,${current.framePreviews[0]}" alt="Inspected frame at ${current.sampled_seconds[0]} seconds">`
    wrap.insertAdjacentHTML('afterend','<p class="hint">Playback is unavailable for this format. Select a sampled frame to inspect it.</p>')
    $('.markers button')?.classList.add('active')
    return
  }
  if(wrap)wrap.innerHTML='<p>Preview unavailable in this browser. You can still check the file.</p>'
},true)
for(const kind of ['dragover','dragleave','drop'])window.addEventListener(kind,ev=>{
  ev.preventDefault()
  const box=$('#drop')
  if(!box)return
  box.classList.toggle('drag',kind==='dragover'&&box.contains(ev.target))
  if(kind==='drop'&&box.contains(ev.target)){
    const files=ev.dataTransfer.files
    if(files.length!==1)inputError('Drop one file at a time.')
    else select(files[0])
  }
})
window.addEventListener('hashchange',()=>{modal.close();render();if(page==='health')health()})
window.addEventListener('online',()=>health())
window.addEventListener('focus',()=>{if(!busy)health()})
setInterval(()=>{if(!busy&&!document.hidden&&page!=='health')health()},30000)
window.addEventListener('resize',()=>{if(window.innerWidth>860)menu(false)})
render()
if(page==='dashboard')intro()
else splash.hidden=true
health()
startAuth()
