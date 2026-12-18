from make import prep, notice
exec(prep.split('rows=build()')[0].replace('/content/drive/MyDrive/VG_lab','lab'))
import cv2, numpy as np, io, os, shutil
cv2.setNumThreads(2)
cascade=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
assert not cascade.empty()
pairs,swaps=index_swaps(raw/'DeepfakeTIMIT.tar.gz')
assigned=partition(pairs)
folder=Path('crops')
folder.mkdir(exist_ok=True)
def sample(n):
    return np.linspace(.1,.9,6).__mul__(n-1).round().astype(int)
def decoded(archive,name):
    tmp=folder/'decode.avi'
    tmp.write_bytes(archive.extractfile(name).read())
    cap=cv2.VideoCapture(str(tmp))
    try:
        assert cap.isOpened(),name
        n=int(cap.get(7))
        idx=sample(n)
        images=[]
        for i in range(n):
            assert cap.grab(),(name,i,n)
            if i in idx:
                ok,bgr=cap.retrieve()
                assert ok
                images.append(bgr)
        return images
    finally:
        cap.release()
        tmp.unlink(missing_ok=True)
def compress(bgr,q):
    ok,data=cv2.imencode('.jpg',bgr,[cv2.IMWRITE_JPEG_QUALITY,q])
    assert ok
    return cv2.imdecode(data,1)
def crop(bgr):
    bgr=compress(bgr,85)
    boxes=cascade.detectMultiScale(cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY),1.1,5,minSize=(64,64))
    if not len(boxes): return None
    x,y,w,h=map(int,max(boxes,key=lambda b:b[2]*b[3]))
    face=bgr[y:y+h,x:x+w]
    return cv2.resize(face,(128,128),interpolation=cv2.INTER_AREA)
def pack_person(who,archive):
    dst=folder/(who+'.zip')
    if dst.exists(): return
    rows=[]
    with zipfile.ZipFile(raw/(who+'.zip')) as z,zipfile.ZipFile(dst.with_suffix('.tmp'),'w') as store:
        for (person,sentence),variants in sorted(swaps.items()):
            if person!=who: continue
            members=frames(z,sentence)
            assert len(members)>=6,(who,sentence)
            for version,name in [('original',None)]+sorted(variants.items()):
                bgrs=decoded(archive,name) if name else [cv2.imdecode(np.frombuffer(z.read(members[i]),np.uint8),1) for i in sample(len(members))]
                assert len(bgrs)==6 and all(x is not None for x in bgrs)
                path='/'.join((who,sentence,version))
                files=[]
                for i,x in enumerate(bgrs):
                    face=crop(x)
                    if face is not None:
                        file=path+'/'+str(i)+'.jpg'
                        ok,data=cv2.imencode('.jpg',face,[cv2.IMWRITE_JPEG_QUALITY,94])
                        assert ok
                        store.writestr(file,data.tobytes())
                        files.append(file)
                rows.append(dict(path=path,split=assigned[pairs[who]],pair=pairs[who],person=who,sentence=sentence,variant=version,y=int(name is not None),frames=files))
        assert len(rows)==30
        store.writestr('rows.json',json.dumps(rows))
    dst.with_suffix('.tmp').replace(dst)
    print(who,len(rows),'clips',sum(len(r['frames']) for r in rows),'crops')
def finish():
    rows=[]
    seen={}
    with zipfile.ZipFile('Matched_Video_v2.tmp','w') as dst:
        for who in sorted(pairs):
            with zipfile.ZipFile(folder/(who+'.zip')) as src:
                for row in json.loads(src.read('rows.json')):
                    rows.append(row)
                    for file in row['frames']:
                        data=src.read(file)
                        digest=hashlib.sha256(data).hexdigest()
                        assert seen.setdefault(digest,row['split'])==row['split'],file
                        dst.writestr(file,data)
        assert len(rows)==len({r['path'] for r in rows})==960
        assert Counter(r['split'] for r in rows)=={'train':600,'val':180,'test':180}
        dst.writestr('manifest.json',json.dumps(rows,sort_keys=True))
        dst.writestr('VidTIMIT-notice.txt',notice)
        dst.writestr('README.txt','Private research derivatives. No redistribution. VidTIMIT Sanderson & Lovell 2009 https://conradsanderson.id.au/vidtimit/ and DeepfakeTIMIT Korshunov & Marcel 2018 https://zenodo.org/records/4068245 CC BY-NC-ND 4.0. See Video-Run.md. Six relative samples per matched clip. Do not combine with the pilot.')
    Path('Matched_Video_v2.tmp').replace('Matched_Video_v2.zip')
    print('READY',len(rows),hashlib.sha256(Path('Matched_Video_v2.zip').read_bytes()).hexdigest())
if __name__=='__main__':
    with tarfile.open(raw/'DeepfakeTIMIT.tar.gz') as a:
        for who in sorted(pairs):
            dest=raw/(who+'.zip')
            while not dest.exists(): time.sleep(4)
            assert md5(dest)==sources[dest.name][2]
            pack_person(who,a)
    finish()
