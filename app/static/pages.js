import {esc,btn,icon,models,tabs,title,empty} from './views.js'

function notes(list){
  return list.map(([i,h,p])=>`<div class="note"><h3>${icon(i,18)}${h}</h3><p>${p}</p></div>`).join('')
}
export function about(route){
  const pipeline=route==='pipeline'
  return `${tabs({about:'Overview',pipeline:'Pipeline & Roadmap'},route)}
    ${title(pipeline?'Technology Pipeline':'How VerifAI Works',pipeline?'From a local file to a reviewable report.':'Five specialised model checks help you decide what to investigate.')}
    ${pipeline?`<div class="panel">${notes([
      ['fingerprint','1. Local staging and fingerprinting','The browser reads the chosen file. Where available, Web Crypto calculates SHA-256 before upload. The server hashes the bytes it receives for comparison.'],
      ['layers','2. Media-specific checks','Images use one benchmark. Video uses two face checks and an exploratory speech check. Standalone recordings use the speech model. Each reading has its own cutoff.'],
      ['file-text','3. Report and cleanup','Temporary server files are removed after the request. Export a local report or opt in before analysis to store a private summary.']
    ])}</div>
    <div class="panel"><h2>Validation roadmap</h2><p>Next steps include testing unseen generators, denser video sampling, multiple speech windows and performance by language. No language-specific accuracy is claimed.</p><p>Heatmaps, signed provenance checks and lip-sync measurements are outside the current release.</p></div>`:
    `<div class="split about"><div class="panel">${notes([
      ['image','Image forensics','EfficientNet-B0 features feed separate classifiers for close frontal portraits and 32 × 32 CIFAKE images. General scenes and other edits fall outside those benchmarks.'],
      ['film','Video inspection','Six positions are sampled. At least three frames must contain a single usable face. EfficientNet and texture checks must agree, or the result is inconclusive.'],
      ['audio-lines','Speech analysis','Wav2Vec2 processes up to four central seconds of speech. Short or quiet signals can be skipped. Audio extracted from video is outside the validated benchmark.'],
      ['globe','Spoken language','Whisper Tiny estimates one language from up to 30 seconds locally. This is separate from deepfake detection. Mixed languages, music and noise can mislead it.']
    ])}</div><div class="panel identity"><div class="aboutLogo"><img src="/static/verifai.gif" alt="VerifAI"></div>${btn('replay','Replay intro','play','link replayIntro')}<h2>Understanding uncertainty</h2><p>A low reading cannot confirm an event. A flag is a reason to inspect the original, not an accusation.</p></div></div>
    <details class="panel"><summary>Model benchmarks and limitations</summary><p>Locked-cutoff test accuracy on each model’s own benchmark</p>
      <dl><dt>FFHQ vs StyleGAN portraits</dt><dd>76.37%</dd><dt>CIFAKE</dt><dd>92.49%</dd><dt>ASVspoof 2019 LA · scored files</dt><dd>94.60%</dd><dt>Matched video · EfficientNet</dt><dd>59.44%</dd><dt>Matched video · texture</dt><dd>95.56%</dd></dl>
      <p>The image models scored around 49% when their datasets were swapped. Video testing used only 180 held-out clips. Texture accuracy dropped to 82.22% after H.264 recompression. These tests do not establish overall app accuracy.</p></details>`}`
}
export function settings(page,s,user,busy){
  return `<div class="narrow">${tabs({settings:'Preferences',health:'Service Health'},page)}
    ${page==='health'?`${title('Service Health','Local inference server and model availability.')}
    <section class="panel"><div class="row between wrap"><h2>Local server</h2>${btn('refresh','Test connection','refresh-cw')}</div>
    ${!s||s.offline?empty('Service unavailable','Start VerifAI and retry.','server'):`<dl><dt>Device</dt><dd>${esc(s.device.toUpperCase())}</dd>
      <dt>Processor</dt><dd>${s.busy||busy?'Busy':'Ready'} · 1 scan at a time</dd><dt>Upload limit</dt><dd>64 MB</dd><dt>Temporary files</dt><dd>Removed after processing</dd></dl>
      <h3>Model files</h3><dl>${Object.entries(s.models).map(([id,ok])=>`<dt>${models[id]}</dt><dd class="${ok?'green':'amber'}">${ok?'Available':'Missing'}</dd>`).join('')}</dl><small>File availability is checked here. Inference runs when you start a scan.</small>`}</section>
    `:
    `${title('Settings','Manage your account, privacy and local session.')}
    <section class="panel"><h2>${icon('user-round')} Account</h2><p>${user?esc(user.email):'You’re using a guest session. Sign in to save private summaries across devices.'}</p>
    <div class="actions">${user?btn('logout','Sign out','log-out','secondary',busy?'disabled':''):btn('signin','Sign in','log-in','primary')+btn('register','Create account')}</div></section>
    <section class="panel"><h2>${icon('shield-check')} Privacy and history</h2><p>Files are analysed on this computer. Saving is off by default for every scan. If you choose to save, only media type, time and model readings go to Firestore.</p><a href="#saved" class="link">Saved summaries ${icon('arrow-right',16)}</a></section>
    <section class="panel"><h2>${icon('activity')} Logo animation</h2><label class="save"><input type="checkbox" id="logoMotion"> Animate the lens and opening zoom</label></section>
    <section class="panel"><h2>${icon('trash-2')} Session cleanup</h2><p>Clear local previews and results. Saved summaries and downloaded reports will remain.</p>${btn('clear','Clear session','','danger',busy?'disabled':'')}</section>`}</div>`
}
export function help(){
  return `${title('CyberHelp & Reporting','Preserve the original, check the source and use official reporting channels in India.')}
    <div class="split help"><div class="panel"><h2>${icon('phone')} Financial cyber fraud</h2><p>For immediate reporting of financial cyber fraud in India, call the national helpline.</p><a href="tel:1930" class="secondary">${icon('phone')} Dial 1930</a></div>
    <div class="panel"><h2>${icon('globe')} National Cyber Crime Reporting Portal</h2><p>Report impersonation, harassment or other suspected cybercrime through the official portal.</p><a href="https://cybercrime.gov.in/" target="_blank" rel="noopener noreferrer" class="primary">Visit cybercrime.gov.in ${icon('external-link',16)}</a></div></div>
    <section class="panel"><h2>Preserve digital evidence</h2>${notes([
      ['file-text','Keep the original file','Preserve the received bytes. Avoid editing, forwarding or recompressing the file.'],
      ['download','Save a copy of your report','Keep the report and its file fingerprint together. A model score cannot prove who made the media or what happened.'],
      ['clock-3','Record the context','Keep relevant links, sender details and timestamps private. Verify any urgent request through a trusted independent contact.']])}</section>
    <p class="hint">VerifAI does not submit complaints or send your media to these services. Avoid sharing sensitive material publicly.</p>`
}

export const mediaLimits = `<section class="panel"><h2>Media Limits</h2><p>Single-frame JPG, PNG or WebP up to 16 MP. MP4, MOV, AVI or WebM video up to 90 seconds, 9 MP, 240 fps and 6–5,400 frames. MP3, WAV, FLAC and M4A audio. M4A uses the first 90 seconds for window selection.</p></section>`
