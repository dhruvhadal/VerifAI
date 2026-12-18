from pathlib import Path
import json,csv
from collections import defaultdict
base=Path(__file__).parent
def rows(name):return list(csv.DictReader((base/name).open()))
def threshold(k):return json.loads((base.parent/'app/models'/k/'threshold.json').read_text())['threshold']
v,t=threshold('video'),threshold('texture')
def measure(data):
    points=[(int(a['y']),float(a['video'])>=v if a['video'] else None,float(a['texture'])>=t if a['texture'] else None) for a in data]
    for name,rule in [('live',lambda a,b: True if a and b else None),('visual agreement',lambda a,b:a if a==b else None),('either',lambda a,b:a or b),('primary',lambda a,b:a),('texture',lambda a,b:b)]:
        out=[(y,rule(a,b) if a!=None and b!=None else None) for y,a,b in points]
        counts=[out.count((y,p)) for y in [0,1] for p in [True,False,None]]
        print(name,counts)
for n in ['6','18']:
    data=[x for x in rows('density.csv') if x['count']==n]
    assert len(data)==180
    print(n,sum(int(a['usable']) for a in data))
    measure(data)
groups=defaultdict(list)
external=[]
for row in rows('external.csv'):
    key='/'.join(row['source'].split('/')[:2])
    if key.startswith(('deepfake/','video/')):
        external.append(dict(y=int(key.startswith('deepfake')),video=row['signal'],texture=row['second']))
    else:groups[key].append(row)
measure(external)
for k,rr in groups.items():
    print(k,len(rr),[(sum(float(x[i])>=.5 for x in rr if x[i]),sum(not x[i] for x in rr)) for i in ['signal','second']])
if (base/'speech_trial.csv').exists():
    for key in ['baseline','candidate']:
        for y in ['False','True']:
            scores=[float(x[key]) for x in rows('speech_trial.csv') if x['split']=='test' and x['fake']==y]
            print(key,y,len(scores),sum(s>=.5 for s in scores))