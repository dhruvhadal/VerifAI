export const esc = value => String(value ?? '').replace(/[&<>"']/g, c =>
  ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c])
export const icon = (name,size=18) => `<svg class="icon" width="${size}" height="${size}" aria-hidden="true"><use href="/static/vendor/icons.svg#${name}"></use></svg>`
export const btn = (action,text,symbol='',css='secondary',extra='') =>
  `<button type="button" data-do="${action}" class="${css}" ${extra}>${symbol?icon(symbol):''}${text}</button>`
export const title = (headline,subtitle='') => `<div class="title"><h1>${headline}</h1>${subtitle?`<p>${subtitle}</p>`:''}</div>`
export const tabs = (items,active) => `<nav class="tabs">${Object.entries(items).map(([key,label])=>`<a href="#${key}" ${key===active?'aria-current="page"':''}>${label}</a>`).join('')}</nav>`
export const models = {portraits:'Synthetic portrait',cifake:'CIFAKE · 32 × 32',video:'Face swap · EfficientNet',texture:'Face texture',speech:'Synthetic speech'}
export const typeName = {image:'Image',audio:'Audio',video:'Video'}
export const mediaIcon = {image:'image',audio:'audio-lines',video:'film'}
export const sizeText = n => n<1024*1024 ? (n/1024).toFixed(1)+' KB' : (n/1048576).toFixed(2)+' MB'
export const dateText = t => `<time datetime="${new Date(t).toISOString()}">${new Date(t).toLocaleString()}</time>`
export const displayName = r => r.name || (typeName[r.kind]+' · '+r.id.slice(0,8))
export const findings = {'Below cutoff':['circle-check','green'],'Flagged':['triangle-alert','amber'],'Inconclusive':['circle-help','blue']}
export function verdict(r){
  const rows=r.results
  if(rows.some(a=>a.status==='Flagged' && !(r.kind==='video' && a.model==='speech')))return 'Flagged'
  if(!rows.length || rows.some(a=>a.status!=='Below cutoff') ||
    (r.kind==='video' && (!rows.some(a=>a.model==='speech') || !rows.some(a=>a.model==='texture'))))return 'Inconclusive'
  return 'Below cutoff'
}
export function badge(status){
  const [symbol,color]=findings[status]||findings.Inconclusive
  return `<span class="badge ${color}">${icon(symbol,15)}${esc(status)}</span>`
}
export const navItems={dashboard:['layout-dashboard','Dashboard'],analyse:['scan-face','Analyse Media'],history:['history','History'],about:['cpu','About Technology'],settings:['settings','Settings'],help:['shield-check','CyberHelp & Reporting']}
export function side(page,user){
  const link = route => `<a href="#${route}" ${page===route?'aria-current="page"':''}>${icon(navItems[route][0],19)}${navItems[route][1]}</a>`
  return `<div class="brandrow"><a class="brand" href="#dashboard" aria-label="VerifAI home"><span class="lens"><img src="/static/verifai.gif" alt=""></span><span>Verif<span>AI</span><small>Media Forensics</small></span></a>${btn('close-menu','','x','bare mobile','aria-label="Close menu"')}</div>
  <nav aria-label="Primary">${Object.keys(navItems).slice(0,5).map(link).join('')}</nav>
  <div class="sidefoot"><nav>${link('help')}</nav>
  <button class="profile" data-do="${user?'settings':'signin'}"><span class="avatar">${user?esc(user.email.slice(0,1).toUpperCase()):icon('user-round',20)}</span>
  <span><strong>${esc(user?.email||'Guest session')}</strong><small>${user?'Manage account':'Sign in to save reports'}</small></span>${icon('chevron-right',16)}</button></div>`
}
export function connection(s){
  if(!s)return 'Checking…'
  const off=s.offline,limited=!off && !Object.values(s.models).every(Boolean)
  return `<span class="dot ${off?'red':limited||s.busy?'amber':''}"></span>${off?'Offline':limited?'Limited checks':s.busy?'Analysing':'System online'}`
}
export function top(page,status,busy){
  return `<div class="row">${btn('menu','','menu','bare mobile','aria-label="Open menu" aria-controls="rail"')}${page==='Dashboard'?'<a class="mobile mobileLogo" href="#dashboard" aria-label="VerifAI dashboard"><span class="lens"><img src="/static/verifai.gif" alt=""></span>Verif<span>AI</span></a>':''}<strong class="${page==='Dashboard'?'desktop':''}">${page}</strong></div>
    <div class="row"><label class="locale">${icon('globe',16)}<select id="locale" aria-label="Language"><option value="en">English</option><option value="hi">हिन्दी</option><option value="mr">मराठी</option></select></label><a href="#health" id="status">${connection(status)}</a>
    ${page==='Analyse Media'?'':busy?'<a class="primary" href="#analyse">View progress</a>':btn('new','New Analysis','plus','primary')}</div>`
}

// Decorative audio motif. It never appears inside report evidence.
function signal(){
  let bars=''
  for(let i=0;i<86;i++){
    const peak=(x,w)=>Math.exp(-(((i-x)/w)**2))
    const h=2+(peak(19,7)*31+peak(35,5)*58+peak(48,8)*23+peak(62,6)*9+4)*(.37+.63*Math.cos(i*13.65)**2)
    bars+=`<path d="M${i*4} ${70-h}v${h*2}" opacity="${.42+.42*Math.sin(i*.72)**2}"/>`
  }
  return `<svg viewBox="0 0 344 140" aria-hidden="true" preserveAspectRatio="none">${bars}</svg>`
}
const wave=signal()
export function dropzone(){
  return `<section id="drop" aria-label="Upload media">
    <div class="waves">${wave}${wave}</div>
    <div class="uploadIcon">${icon('cloud-upload',33)}</div>
    <h2>Drop an image, video, or audio file here</h2>
    <p>Files are hashed locally before analysis. Up to 64 MB per file.</p>
    <div class="actions">${btn('pick','Choose File','folder-open','primary')}</div>
    <div class="formats"><span>${icon('image',16)} JPG, PNG, WebP</span><span>${icon('film',16)} MP4, MOV, AVI</span><span>${icon('audio-lines',16)} MP3, WAV, FLAC</span></div>
    <p class="error" role="alert" id="pickError" hidden></p></section>`
}
export function dashboard(items){
  const cards=[['Total analyses','layers','teal',items.length], ...Object.entries(findings).map(([name,[symbol,color]])=>
    [name,symbol,color,items.filter(r=>verdict(r)===name).length])]
  return `${title('Digital Media Verification','Upload an image, video, or audio clip to check for signs of synthetic manipulation.')}
    ${dropzone()}
    <div class="sectionhead"><h2>Verification Overview</h2><small>${icon('clock-3',14)} This session</small></div>
    <div class="stats">${cards.map(([name,symbol,color,count])=>`<button type="button" data-do="filter" data-filter="${symbol==='layers'?'':name}" class="panel stat ${color}"><div><span>${name}</span><strong>${count}</strong></div><span class="statIcon">${icon(symbol,21)}</span></button>`).join('')}</div>
    <section class="panel recent"><div class="row between"><h2>Recent Analyses</h2><a class="link" href="#history">View all history ${icon('arrow-right',16)}</a></div>
    ${table(items.slice(0,4))}</section>`
}
export function empty(head,sub,symbol='inbox'){
  return `<div class="empty">${icon(symbol,28)}<div><strong>${head}</strong><p>${sub}</p></div></div>`
}
export function table(items,filtered=false){
  if(!items.length)return filtered?empty('No matches','Try changing the filters.','search'):empty('No analyses yet','Completed checks will appear here.','folder-clock')
  return `<div class="records"><div class="tableHead"><span>File / ID</span><span>Type</span><span>Finding</span><span>Analysed</span><span></span></div>
    ${items.map(r=>`<a href="#report/${r.id}" class="record">
      <strong>${icon(mediaIcon[r.kind])}<span ${r.name?'translate="no"':''}>${esc(displayName(r))}</span></strong><span>${typeName[r.kind]}</span>
      <div>${badge(verdict(r))}</div><small>${dateText(r.createdAt)}</small><span class="link">View report ${icon('chevron-right',15)}</span></a>`).join('')}</div>`
}
export function archive(cloud,user){
  return `${title('Verification History',cloud?'Private summaries omit filenames, media and fingerprints.':'Review files analysed in this tab. Session history clears on reload.')}
    ${tabs({history:'This session',saved:'Saved summaries'},cloud?'saved':'history')}
    <div class="panel">${cloud&&!user?empty('Sign in to see saved summaries','You can still analyse files without an account.','lock-keyhole')+btn('signin','Sign in','log-in','primary'):
      `<div class="filters"><label>${icon('search',17)}<input type="search" id="find" aria-label="Search reports" placeholder="${cloud?'Search loaded IDs…':'Search by filename…'}"></label>
      <select id="kind" aria-label="Filter by media type"><option value="">All types</option>${Object.entries(typeName).map(([k,v])=>`<option value="${k}">${v}</option>`).join('')}</select>
      <select id="verdict" aria-label="Filter by finding"><option value="">All findings</option>${Object.keys(findings).map(v=>`<option value="${v}">${v}</option>`).join('')}</select></div>
      <div id="rows"></div><div id="more"></div>`}</div>`
}
