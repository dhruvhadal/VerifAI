from pathlib import Path
from collections import defaultdict,Counter
import hashlib, requests, time, json, tarfile, zipfile, re, random
from tqdm.auto import tqdm
root=Path('/content/drive/MyDrive/VG_lab')
raw=root/'input'/'TIMIT_v2'
raw.mkdir(parents=True,exist_ok=True)
sources=SOURCE_TABLE
def md5(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'md5').hexdigest()
def get(name):
    rec,n,checksum=sources[name]
    dest=raw/name
    if dest.exists():
        assert dest.stat().st_size==n and md5(dest)==checksum, f'Inspect existing {name} checksum'
        return dest
    part=raw/(name+'.part')
    urls=[f'https://zenodo.org/records/{rec}/files/{name}',f'https://zenodo.org/api/records/{rec}/files/{name}/content']
    with tqdm(total=n,unit='B',unit_scale=True,desc=name) as bar:
        for attempt in range(7):
            start=part.stat().st_size if part.exists() else 0
            bar.update(start-bar.n)
            if start==n: break
            assert start<n
            try:
                with requests.get(urls[attempt%2],headers={'Range':f'bytes={start}-{n-1}','Accept-Encoding':'identity'},timeout=(30,100),stream=True) as r:
                    r.raise_for_status()
                    if r.status_code==206:
                        assert r.headers['Content-Range']==f'bytes {start}-{n-1}/{n}'
                    elif r.status_code==200:
                        start=0
                        bar.reset()
                    else: raise ValueError(r.status_code)
                    with part.open('ab' if start else 'wb') as f:
                        for block in r.iter_content(1024**2):
                            f.write(block)
                            bar.update(len(block))
                if part.stat().st_size==n: break
            except requests.RequestException as err:
                print(name,str(err)[:140])
                if attempt==6: raise
                time.sleep(min(90,3*2**attempt))
    assert part.stat().st_size==n, 'Rerun to resume'
    if md5(part)!=checksum:
        part.rename(raw/(name+f'.bad-{time.time_ns()}'))
        raise ValueError('Checksum failed. Rerun to retry '+name)
    part.rename(dest)
    return dest

def index_swaps(path):
    pairs={}
    swaps=defaultdict(dict)
    with tarfile.open(path,'r:*') as archive:
        for file in archive:
            if not file.isfile() or not file.name.lower().endswith('.avi'): continue
            p=Path(file.name)
            who=p.parent.name.lower()
            if who+'.zip' not in sources: continue
            sentence,other=p.stem.lower().split('-video-')
            assert other+'.zip' in sources and who!=other,(who,other)
            pair='_'.join(sorted((who,other)))
            for person in (who,other):
                assert pairs.setdefault(person,pair)==pair,(person,pair)
            q=p.parent.parent.name
            assert q not in swaps[who,sentence]
            swaps[who,sentence][q]=file.name
    assert len(pairs)==32 and len(set(pairs.values()))==16, pairs
    print('Source people',len(pairs),'recordings with swaps',len(swaps),'variants',Counter(q for g in swaps.values() for q in g))
    return pairs,swaps

def partition(pairs):
    assigned={'fadg0_fram1':'test','faks0_fedw0':'test','fcft0_fdrd1':'val','fcmh0_fjre0':'val',
              'fdac1_felc0':'train','fjas0_fjwb0':'train','fjem0_fkms0':'train'}
    groups=set(pairs.values())
    assert set(assigned)<=groups,'Source pairs differ from the pilot'
    remaining=sorted(groups-set(assigned))
    random.Random(902).shuffle(remaining)
    assigned.update(zip(remaining,['test','val']+['train']*7))
    assert Counter(assigned.values())==dict(train=10,val=3,test=3)
    return assigned
def frames(z,sentence):
    members=[n for n in z.namelist() if not n.endswith('/') and Path(n).parent.name.lower()==sentence and re.fullmatch(r'\d+(?:\.jpe?g)?',Path(n).name.lower())]
    return sorted(members,key=lambda n:int(Path(n).stem))

def build():
    pairs,swaps=index_swaps(get('DeepfakeTIMIT.tar.gz'))
    assigned=partition(pairs)
    rows=[]
    for who in sorted(pairs):
        pair=pairs[who]
        with zipfile.ZipFile(get(who+'.zip')) as z:
            for (person,sentence),variants in sorted(swaps.items()):
                if person!=who: continue
                members=frames(z,sentence)
                assert members,(who,sentence,z.namelist()[:8])
                for version,path in [('original',who+'.zip')]+sorted(variants.items()):
                    rows.append(dict(split=assigned[pair],pair=pair,person=who,sentence=sentence,
                                     variant=version,source=path,y=int(version!='original')))
    assert len({(r['person'],r['sentence'],r['variant']) for r in rows})==len(rows)
    assert len(rows)==len(swaps)+sum(map(len,swaps.values()))
    assert set(pairs)=={r['person'] for r in rows}
    return rows

rows=build()
for sp in ['train','val','test']:
    print(sp,Counter(r['variant'] for r in rows if r['split']==sp))
print('Matched clips',len(rows))
payload=json.dumps(rows,indent=1,sort_keys=True)
manifest=raw/'video_manifest.json'
if manifest.exists(): assert manifest.read_text()==payload
else:
    temp=manifest.with_suffix('.tmp')
    temp.write_text(payload)
    temp.replace(manifest)
print('VIDEO INVENTORY READY',manifest)
