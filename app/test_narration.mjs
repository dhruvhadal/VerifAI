// Developer-only, run with a current Node.js runtime. No packages required.
import {narrationKey} from './static/narration.js'
import {scripts} from './static/voice-lines.js'
import {strict as assert} from 'node:assert'
import {statSync} from 'node:fs'

const reached=new Set()
const row=(model,score,detail='')=>({
  model, score, threshold:0.5, detail,
  status:score==null?'Inconclusive':score>=.5?'Flagged':'Below cutoff'
})
function check(kind,results,expected){
  const key=narrationKey({kind,results})
  assert.equal(key,expected)
  reached.add(key)
  for(const lang of ['en','hi','mr']){
    assert.ok(scripts[key][lang].length>15)
    assert.ok(statSync(new URL('./static/voice/'+lang+'/'+key+'.mp3',import.meta.url)).size>10000)
  }
}
for(const model of ['portraits','cifake','speech']){
  for(const [score,end] of [[.5,'Flag'],[.2,'Low'],[null,'Unknown']]){
    const prefix=model==='speech'?'speech':score===null?'image':model==='portraits'?'portrait':'tiny'
    check(model==='speech'?'audio':'image',[row(model,score)],prefix+end)
  }
}
check('image',[row('portraits',null,'Face too small for the portrait benchmark.')],'portraitSmall')
for(const [a,b,key] of [[.8,.6,'Flag'],[.1,.9,'Texture'],[.9,.1,'Face'],[.2,.1,'Low']]){
  const visual=[row('video',a),row('texture',b)]
  if((a>=.5)!==(b>=.5))for(const item of visual)item.status='Inconclusive'
  check('video',[...visual,{...row('speech',.99),status:'Inconclusive'}],'video'+key)
}
check('video',[row('video',null,'Only 2 of 6 samples contained one clear face.')],'videoFew')
check('video',[row('video',null)],'videoUnknown')
assert.equal(reached.size,Object.keys(scripts).length)
export const tested=reached.size