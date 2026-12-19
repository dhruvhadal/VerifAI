import {voicePanel} from './narration.js'
import {esc,icon,btn,badge,displayName,models,typeName,verdict,sizeText,dateText} from './views.js'

export function media(r) {
  const src=esc(r.url)
  if(!src)return '<p class="notice">Preview released. The detailed results are still available for this session.</p>'
  const player=r.kind==='image'?`<img src="${src}" alt="Selected image preview">`:
    `<${r.kind} controls preload="metadata" src="${src}" playsinline></${r.kind}>`
  return `<div class="player ${r.kind}">${r.kind==='audio'?icon('audio-lines',60):''}${player}</div>`
}
export const fingerprint = sha => sha?`<div class="hash"><span>${icon('fingerprint',18)} SHA-256</span><code>${esc(sha)}</code>${btn('copy','','copy','bare','aria-label="Copy SHA-256"')}</div>`:''
export function stage(file,busy,hashing,user,save,problem){
  return `<a class="back" href="#dashboard">${icon('arrow-left',16)} Back to Dashboard</a>
    <section class="panel"><h1>${busy?'Analysing Media':'Ready to Verify'}</h1><p>${busy?'Keep this tab open while the local server checks your file.':'Check your file before starting the analysis.'}</p>
    <div class="split stage"><div>${media(file)}</div><div><dl><dt>Filename</dt><dd translate="no">${esc(file.name)}</dd><dt>File size</dt><dd>${sizeText(file.size)}</dd><dt>Media type</dt><dd>${typeName[file.kind]}</dd></dl>
    ${hashing?'<p>Calculating SHA-256…</p>':file.hash?`<details><summary>View SHA-256 fingerprint</summary>${fingerprint(file.hash)}</details>`:'<p>Fingerprint available after analysis.</p>'}
    ${busy?`<div class="progress" role="status"><span></span><strong id="phase">Running local checks…</strong><p>Processing time depends on the file and device.</p></div>`:
      `${user?`<label class="save"><input id="saveChoice" type="checkbox" ${save?'checked':''}> Save a private summary to my account</label>`:`<p class="privacy">${icon('lock-keyhole',16)} Local session · ${btn('signin','Sign in to save','', 'link')}</p>`}
      <div class="actions">${btn('run','Start Analysis','play','primary',hashing?'disabled':'')}${btn('pick','Replace','replace')}${btn('cancel','Cancel','','bare')}</div>`}
    </div></div>${problem?`<div role="alert" class="error">${esc(problem)}</div>`:''}
    <p class="hint">Temporary copies are removed after processing. Clear the session to remove the browser preview.</p></section>`
}
function explain(r){
  const v=verdict(r)
  if(v==='Flagged') return 'A supported check reached its cutoff. Request the original and verify the source before sharing.'
  if(v==='Below cutoff') return 'The model did not flag this sample. That does not establish authenticity. Check the original source and context.'
  if(r.cloud)return 'The saved readings do not support a firm conclusion. Detailed coverage was not retained.'
  if(r.kind==='video'){
    const visual=r.results.find(a=>a.model==='video')
    const message=visual?.score==null?'Too few usable face samples.':visual.status==='Inconclusive'?'The visual models disagree.':'The visual checks were below cutoff.'
    return message+' Audio could not be verified. Review the original recording.'
  }
  return r.kind==='image'?'This image could not be assessed reliably. Try an original, clear, close-up portrait with one face.':'There is insufficient evidence for a speech assessment. Try a clear recording of one person speaking.'
}
const advice={
  image:[['scan-face','Benchmark scope','Portrait checks compare FFHQ photos with StyleGAN portraits. The separate CIFAKE check covers 32 × 32 images only.'],['image','Image quality','Cropping or recompression can obscure cues. Use the highest quality source available.']],
  audio:[['audio-lines','Speech coverage','The speech model checks a central window up to four seconds long. It cannot identify who is speaking.'],['mic','Check the source','For an unexpected voice message, contact the speaker through a known channel.']],
  video:[['film','Visual coverage','The two visual models use sampled faces. A score applies to the clip, not a particular frame.'],['audio-lines','Embedded audio','The speech benchmark covers standalone speech. An extracted track cannot establish whether a video was dubbed.']]
}
function visualSignal(a){
  if(!['video','texture'].includes(a.model)||a.score==null||a.threshold==null)return null
  return a.score>=a.threshold?'At or above cutoff':'Below cutoff'
}
function evidence(r){
  const signals=['video','texture'].map(id=>r.results.find(a=>a.model===id)).map(a=>a&&visualSignal(a))
  const conflict=signals[0]!==signals[1]
  const heading=conflict?'Visual signals disagree':signals[0]==='Below cutoff'?'Both visual signals are below cutoff':'Both visual signals reached their cutoffs'
  const visual=r.kind==='video'&&signals.every(Boolean)?`<div class="note"><h3>${heading}</h3><p>${conflict?'One visual model crossed its cutoff. The other did not. Compression can change texture readings. Check the original recording before drawing conclusions.':'These are visual signals only. Embedded audio cannot confirm or rule out manipulation.'}</p></div>`:''
  const audio=r.results.some(a=>a.model==='speech'&&a.score!=null)?'<div class="note"><h3>Speech reliability warning</h3><p>Genuine Hindi and Marathi recordings triggered false alarms in a small test. Confirm with the speaker through a trusted channel.</p></div>':''
  return visual+audio
}
function readings(r,rows){
  return rows.map(a=>{
    const signal=visualSignal(a)
    const supported=signal || (a.status!=='Inconclusive' && a.score!=null)
    const score=a.score==null?'':`<div class="scale"><div style="width:${100*a.score}%"></div><i style="left:${100*a.threshold}%"></i></div>
      <code>Score ${a.score.toFixed(4)} &nbsp; / &nbsp; Cutoff ${a.threshold.toFixed(4)}</code>`
    return `<article class="reading"><div class="row between"><strong>${models[a.model]}</strong>${signal?`<strong class="${signal==='Below cutoff'?'':'amber'}">${signal}</strong>`:badge(a.status)}</div>
      ${supported?score:a.score==null?'<small>Not assessed</small>':`<details><summary>Technical reading · excluded from decision</summary>${score}</details>`}
      ${a.detail?`<p>${esc(a.detail)}</p>`:''}
      ${a.window_seconds?`<p>Audio sampled from ${a.window_seconds[0]} to ${a.window_seconds[1]} seconds.</p>`:''}</article>`
  }).join('')
}
function languageNote(r){
  const lang=r.language
  if(!lang)return ''
  const label=lang.status==='estimated'?esc(lang.name):lang.status==='uncertain'?'Uncertain':'Unavailable'
  const scope=lang.seconds?`First ${lang.seconds} seconds. `:''
  return `<div class="note"><h3>${icon('globe',17)} Likely spoken language · ${label}</h3>
    <p>${scope}${lang.status==='unavailable'?'No readable audio or language check unavailable.':'Mixed speech such as Hinglish may be labelled as one language.'} This separate check does not affect the verdict. Accuracy by language is unverified.</p></div>`
}
function saveNote(r){
  if(r.cloud)return 'Saved summary · No original media or fingerprint retained'
  if(!r.history)return 'Local session'
  return r.history.saved?'Private summary saved':r.history.saved===false?'Summary could not be saved. Local results are available.':'Save unconfirmed. Check your saved summaries before retrying.'
}
export function exportData(r){
  const {url,hash,framePreviews,...data}=r
  return {...data,visualSignals:r.results.filter(visualSignal).map(a=>({model:a.model,signal:visualSignal(a)})),assessment:verdict(r),summary:explain(r),mode:r.cloud?'saved summary':'local analysis',
    limitation:'Model scores are not probabilities or proof of authenticity.'}
}
function metadata(r){
  return `<dl><dt>Media type</dt><dd>${typeName[r.kind]}</dd>
    ${r.size?`<dt>Size</dt><dd>${sizeText(r.size)}</dd>`:''}
    <dt>${r.cloud?'Saved':'Analysed'} (UTC)</dt><dd>${new Date(r.createdAt).toISOString()}</dd><dt>Report ID</dt><dd>${esc(r.id)}</dd>
    ${r.device?`<dt>Processing</dt><dd>Local · ${esc(r.device.toUpperCase())}</dd>`:''}</dl>
    ${fingerprint(r.sha256)}<p class="hint">A fingerprint identifies the file bytes. Source credentials, captions, location and event date remain unverified.</p>`
}
export function report(r,tab,back){
  const v=verdict(r), hints=advice[r.kind]
  const sections={overview:'Overview',...(r.kind==='video'?{visual:'Visual',audio:'Audio & Voice'}:{}),file:'File details'}
  const rows=r.results.filter(a=>tab==='audio'?a.model==='speech':tab==='visual'?a.model!=='speech':true)
  return `<a class="back" href="#${back}">${icon('arrow-left',16)} Back to ${back==='dashboard'?'Dashboard':'History'}</a>
    <section class="panel summary"><div class="row between wrap"><div class="row wrap">${badge(v)}<h1 ${r.name?'translate="no"':''}>${esc(displayName(r))}</h1></div><small>${icon('circle-check',15)} Complete</small></div><p>${explain(r)}</p>
    ${voicePanel(r)}<small class="saveNote">${saveNote(r)} · ${dateText(r.createdAt)}</small>${languageNote(r)}${evidence(r)}</section>
    <div class="actions tools">${btn('json','Download JSON','download')}<a class="secondary" href="#print/${r.id}">${icon('printer')} Print / PDF</a><a class="secondary" href="#help">${icon('shield-check')} Get Cyber Help</a>${r.cloud?btn('remove','Delete','trash-2','danger'):''}</div>
    <div class="split inspection">
      <div class="panel"><h2>${r.cloud?'Saved summary':'Media Inspection'}</h2>
        ${r.cloud?'<p>For privacy, media, sample times and detailed findings were omitted. Only the recorded model readings are available.</p>':media(r)}
        ${r.sampled_seconds?.length?`<h3>Face samples · ${r.sampled_seconds.length} / 6</h3>
          <div class="markers">${r.sampled_seconds.map((t,i)=>r.framePreviews?.[i]?btn('seek',`<img src="data:image/jpeg;base64,${r.framePreviews[i]}" alt="">${t.toFixed(2)}s`,'','chip',`data-index="${i}" data-time="${t}"`):`<code>${t.toFixed(2)}s</code>`).join('')}</div><p class="hint">These are inspected positions, not flagged intervals.</p>`:''}
      </div>
      <div class="panel"><h2>Key Findings</h2>${hints.map(([i,h,p])=>`<div class="note"><h3>${icon(i,17)}${h}</h3><p>${esc(p)}</p></div>`).join('')}</div>
    </div>
    <section class="panel"><nav class="tabs" aria-label="Report sections">${Object.entries(sections).map(([key,label])=>btn('tab',label,'',key===tab?'active':'',`data-tab="${key}" aria-pressed="${key===tab}"`)).join('')}</nav>
      ${tab==='file'?metadata(r):`<h2>Model Threshold Breakdown</h2>${readings(r,rows)}${fingerprint(r.sha256)}
      <p class="hint">Scores are model indicators. They cannot prove authenticity. Each cutoff is specific to its benchmark.</p>`}</section>`
}
export function printView(r){
  return `<div class="row between tools"><a href="#report/${r.id}" class="link">${icon('arrow-left')} Back to report</a>${btn('print','Print / Save PDF','printer','primary')}</div>
  <article class="paper"><div class="row between wrap"><strong>VerifAI · Media analysis report</strong>${badge(verdict(r))}</div>
  <h1 ${r.name?'translate="no"':''}>${esc(displayName(r))}</h1><strong>${saveNote(r)}</strong><h2>Summary & next action</h2><p>${explain(r)}</p><h2>Media details</h2>${metadata(r)}
  ${languageNote(r)}${evidence(r)}<h2>Per-model readings</h2>${readings(r,r.results)}
  ${r.sampled_seconds?.length?`<p>Usable face samples (seconds) · ${r.sampled_seconds.join(', ')}</p>`:''}
  <footer>Media previews are omitted. Scores are uncalibrated indicators. This report cannot prove authenticity or establish chain of custody.</footer></article>`
}
