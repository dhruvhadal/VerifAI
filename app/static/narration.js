import {icon, verdict} from './views.js'
import {scripts} from './voice-lines.js'

// Select only known local recordings. Never use user text as a media URL.
export function narrationKey(report){
  const row = model => report.results.find(a=>a.model===model)
  const outcome = verdict(report)
  if(report.kind==='image'){
    if(row('portraits')?.detail==='Face too small for the portrait benchmark.')return 'portraitSmall'
    if(outcome==='Inconclusive')return 'imageUnknown'
    const task=row('cifake')?'tiny':'portrait'
    return task+(outcome==='Flagged'?'Flag':'Low')
  }
  if(report.kind==='audio'){
    return outcome==='Flagged'?'speechFlag':outcome==='Below cutoff'?'speechLow':'speechUnknown'
  }
  const face=row('video'), texture=row('texture')
  if(![face,texture].every(a=>Number.isFinite(a?.score)&&Number.isFinite(a?.threshold))){
    return face?.detail?.startsWith('Only ')?'videoFew':'videoUnknown'
  }
  const highFace=face.score>=face.threshold
  const highTexture=texture.score>=texture.threshold
  if(highFace!==highTexture)return highFace?'videoFace':'videoTexture'
  if(!highFace)return 'videoLow'
  return outcome==='Flagged'?'videoFlag':'videoUnknown'
}

export function voicePanel(report){
  const key=narrationKey(report)
  return `<div class="voicePanel" data-recording="${key}">
    <div class="voiceRow">
      <button class="voicePlay primary" type="button" data-do="narrate">
        <span class="listen">${icon('audio-lines',18)} Listen to report</span>
        <span class="pause"><i aria-hidden="true"></i> Pause</span>
      </button>
      <div class="voiceTrack">
        <input type="range" min="0" max="1" value="0" step="0.1" aria-label="Narration position" disabled>
        <time translate="no">0:00</time>
      </div>
      <select class="voiceLang" aria-label="Narration language" translate="no">
        <option value="en">English</option><option value="hi">हिन्दी</option><option value="mr">मराठी</option>
      </select>
    </div>
    <audio hidden preload="metadata"></audio>
    <p class="error" role="alert" hidden>Audio unavailable. Read the transcript below.</p>
    <details><summary>Read transcript</summary><p class="voiceText" translate="no"></p></details>
  </div>`
}

let active
export function releaseVoice(){
  if(!active)return
  const {audio,events}=active
  events.abort()
  active=null
  audio.pause()
  audio.removeAttribute('src')
  audio.load()
}
export function toggleVoice(){
  if(!active)return
  const {audio,fail}=active
  if(!audio.paused){audio.pause();return}
  if(audio.ended)audio.currentTime=0
  audio.play().catch(err=>{if(err.name!=='AbortError')fail()})
}
const clock = t=>Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0')

export function mountVoice(){
  const panel=document.querySelector('.voicePanel')
  if(!panel)return
  const get=q=>panel.querySelector(q)
  const audio=get('audio'), range=get('input'), lang=get('select')
  const key=panel.dataset.recording
  const events=new AbortController()
  const on=(target,name,handler,capture=false)=>target.addEventListener(name,handler,{signal:events.signal,capture})
  function fail(){
    get('.error').hidden=false
    get('details').open=true
    panel.classList.remove('playing')
  }
  function load(code){
    audio.pause()
    panel.classList.remove('playing')
    lang.value=code
    get('.error').hidden=true
    const transcript=get('.voiceText')
    transcript.lang=code
    transcript.textContent=scripts[key][code]
    range.value=0
    range.disabled=true
    get('time').textContent='0:00'
    audio.lang=code
    audio.src='/static/voice/'+code+'/'+key+'.mp3'
  }
  function progress(){
    if(!Number.isFinite(audio.duration))return
    range.max=audio.duration
    range.disabled=false
    range.value=audio.currentTime
    get('time').textContent=clock(audio.currentTime)+' / '+clock(audio.duration)
  }
  active={audio,events,fail}
  on(audio,'durationchange',progress)
  on(audio,'timeupdate',progress)
  on(audio,'play',()=>panel.classList.add('playing'))
  on(audio,'pause',()=>panel.classList.remove('playing'))
  on(audio,'ended',()=>panel.classList.remove('playing'))
  on(audio,'error',fail)
  on(range,'input',()=>{audio.currentTime=Number(range.value)})
  on(lang,'change',()=>load(lang.value))
  on(document,'change',ev=>{if(ev.target.id==='locale')load(ev.target.value)})
  on(document,'play',ev=>{
    if(ev.target===audio)document.querySelectorAll('.player audio,.player video').forEach(el=>el.pause())
    else if(ev.target.closest?.('.player'))audio.pause()
  },true)
  on(window,'pagehide',()=>audio.pause())
  load(document.documentElement.lang)
}