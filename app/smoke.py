from pathlib import Path
import requests,zipfile,json,io,wave,hashlib
root='http://127.0.0.1:8787'
print(requests.get(root+'/api/status').json())
def post(name,data,code=200):
    r=requests.post(root+'/api/analyze',files={'file':(name,data)},timeout=100)
    print(name,r.status_code,[(i['model'],i['status']) for i in r.json().get('results',[])],r.json().get('detail',''))
    assert r.status_code==code
    if code==200:assert r.json()['sha256']==hashlib.sha256(data).hexdigest()
    return r.json()
post('invalid.exe',b'x',415)
post('corrupt.jpg',b'unreadable',422)
post('empty.mp4',b'',422)
for k,src in [('portraits','VG-scale/Portraits_128.zip'),('cifake','VG-scale/CIFAKE.zip'),('speech','VG-input/LA_pilot.zip')]:
    refs=json.loads((Path('models')/k/('pilot_reference.json' if k=='speech' else 'reference.json')).read_text())
    with zipfile.ZipFile('../'+src) as z:
        for r in refs:
            item=post(Path(r['path']).name,z.read(r['path']))['results'][0]
            if item['score'] is not None:
                assert abs(item['score']-float(r['score']))<.02
                break
        else:raise AssertionError(k)
buf=io.BytesIO()
with wave.open(buf,'wb') as audio:
    audio.setparams((1,2,16000,0,'NONE',''))
    audio.writeframes(bytes(64000))
assert post('quiet.wav',buf.getvalue())['results'][0]['score'] is None
res=post('clip.avi',Path('../VG-video/example.avi').read_bytes())
assert len(res['results'])==3 and len(res['sampled_seconds'])==6
assert res['results'][2]['status']=='Inconclusive'
print('Passed')
