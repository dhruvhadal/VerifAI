import hi from './locales/hi.js'
import mr from './locales/mr.js'

// English source phrases are the canonical message IDs. Keep the original
// nodes so changing the locale never resets a form, player or upload.
const dictionaries={en:{},hi,mr}
let language='en'
try{
  const saved=localStorage.getItem('verifai.locale')
  if(Object.hasOwn(dictionaries,saved))language=saved
}catch{}
const originals=new WeakMap()
const languageCodes={English:'en',Hindi:'hi',Marathi:'mr',Tamil:'ta',Bengali:'bn',Gujarati:'gu',Kannada:'kn',Punjabi:'pa',Malayalam:'ml',Telugu:'te',Urdu:'ur',Spanish:'es',French:'fr',German:'de',Chinese:'zh',Japanese:'ja',Korean:'ko',Arabic:'ar',Portuguese:'pt',Russian:'ru',Italian:'it',Nepali:'ne',Sinhala:'si',Assamese:'as',Sindhi:'sd'}
const sourcePatterns=Object.keys(hi).filter(k=>k.includes('{0}')).map(k=>[k,new RegExp(k.replaceAll('.','\\.').replace(/\{\d\}/g,'([0-9.]+)'))])
const compound=['Audio could not be verified.', 'Models agree.', 'Models disagree.', 'First ', 'Mixed speech', 'No readable audio or', 'This separate check', 'Score ']
const parts=Object.keys(hi).filter(k=>k.length>3&&!k.includes('{')).sort((a,b)=>b.length-a.length)
function translate(value){
  if(language==='en')return value
  const dict=dictionaries[language]
  if(Object.hasOwn(dict,value))return dict[value]
  if(value.endsWith(' ·'))return translate(value.slice(0,-2))+' ·'
  if(value.includes(' · ')){
    const i=value.lastIndexOf(' · '), left=value.slice(0,i),right=value.slice(i+3)
    if(left==='Likely spoken language'){
      const code=languageCodes[right] || (/^[A-Z]{2,3}$/.test(right)?right.toLowerCase():null)
      return dict[left]+' · '+(code?new Intl.DisplayNames([language],{type:'language'}).of(code):translate(right))
    }
    return translate(left)+' · '+translate(right)
  }
  if(value.endsWith(' (UTC)'))return translate(value.slice(0,-6))+' (UTC)'
  for(const [id,pattern] of sourcePatterns){
    const m=value.match(pattern)
    if(m?.index===0)return dict[id].replace(/\{(\d)\}/g,(_,n)=>m[+n+1])+translateTail(value.slice(m[0].length))
  }
  if(compound.some(x=>value.includes(x))){
    for(const k of parts)if(value.startsWith(k+' '))return dict[k]+translateTail(value.slice(k.length))
    return value.replace(/^Score /,dict.Score+' ').replace('Cutoff ',dict.Cutoff+' ')
  }
  return value
}
function translateTail(s){return s?' '+translate(s.trim()):''}
function apply(node){
  if(node.nodeType===3){
    if(!node.data.trim()||node.parentElement?.closest('[translate=no],script,style,svg,#locale, time'))return
    if(!originals.has(node))originals.set(node,node.data)
    const raw=originals.get(node)
    const text=raw.replace(/\S(?:[\s\S]*\S)?/,s=>translate(s.replace(/\s+/g,' ')))
    if(node.data!==text)node.data=text
    return
  }
  if(node.nodeType!==1||node.matches('svg,script,style'))return
  if(node.id==='locale')node.value=language
  for(const attr of ['aria-label','alt','placeholder']){
    if(!node.hasAttribute(attr))continue
    if(!originals.has(node))originals.set(node,{})
    const saved=originals.get(node)
    saved[attr]??=node.getAttribute(attr)
    node.setAttribute(attr,translate(saved[attr]))
  }
  if(node.matches('time[datetime]')){
    node.textContent=new Date(node.dateTime).toLocaleString(language+'-IN',{month:'short',day:'numeric',year:'numeric',hour:'2-digit',minute:'2-digit'})
    return
  }
  for(const child of node.childNodes)apply(child)
}
function syncTitle(){
  const heading=document.querySelector('#top strong')?.textContent
  if(heading)document.title=heading+' · VerifAI'
}
function switchTo(code){
  language=code
  document.documentElement.lang=code
  apply(document.body)
  syncTitle()
}
document.addEventListener('change',event=>{
  if(event.target.id!=='locale')return
  switchTo(event.target.value)
  try{localStorage.setItem('verifai.locale',language)}catch{}
})
switchTo(language)
new MutationObserver(records=>{
  for(const r of records)for(const child of r.addedNodes)apply(child)
  syncTitle()
}).observe(document.body,{childList:true,subtree:true})