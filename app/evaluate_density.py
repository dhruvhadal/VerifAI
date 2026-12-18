"""Run from app. Compare frozen heads using the original matched source frames."""
from pathlib import Path
import tempfile, tarfile, zipfile, json, re, csv
import engine as e
import cv2, numpy as np
base=Path('../VG-video')
raw=base/'lab/input/TIMIT_v2'
def indices(n):
    return [np.unique(np.linspace(.1,.9,k).__mul__(n-1).round().astype(int)) for k in (6,18)]
def getframes(r,tmp):
    if not r['y']:
        with zipfile.ZipFile(raw/(r['person']+'.zip')) as z:
            files=sorted((p for p in z.namelist() if Path(p).parent.name.lower()==r['sentence'] and re.fullmatch(r'\d+(?:\.jpe?g)?',Path(p).name.lower())),key=lambda p:int(Path(p).stem))
            sets=indices(len(files))
            return sets,{i:cv2.imdecode(np.frombuffer(z.read(files[i]),np.uint8),1) for i in np.union1d(*sets)}
    cap=cv2.VideoCapture(str(tmp/(r['path'].replace('/','_')+'.avi')))
    assert cap.isOpened(),r
    sets=indices(int(cap.get(7)))
    wanted=set(np.union1d(*sets))
    frames={}
    for i in range(max(wanted)+1):
        assert cap.grab()
        if i in wanted:frames[i]=cap.retrieve()[1]
    cap.release()
    return sets,frames
def crop(im):
    im=cv2.imdecode(cv2.imencode('.jpg',im,[1,85])[1],1)
    boxes=e.boxes(im)
    if len(boxes)!=1:return
    x,y,w,h=boxes[0]
    face=cv2.resize(im[y:y+h,x:x+w],(128,128),interpolation=cv2.INTER_AREA)
    return cv2.imencode('.jpg',face,[1,94])[1].tobytes()
def run():
    with zipfile.ZipFile(base/'Matched_Video_v2.zip') as z:
        rows=[r for r in json.loads(z.read('manifest.json')) if r['split']=='test']
    assert len(rows)==180
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        keys={r['path'] for r in rows}
        with tarfile.open(raw/'DeepfakeTIMIT.tar.gz') as a:
            for m in a:
                if not m.name.lower().endswith('.avi'):continue
                p=Path(m.name)
                key='/'.join((p.parent.name.lower(),p.stem.lower().split('-video-')[0],p.parent.parent.name))
                if key in keys:(tmp/(key.replace('/','_')+'.avi')).write_bytes(a.extractfile(m).read())
        assert len(list(tmp.glob('*.avi')))==120
        with open(base/'density.csv','w',newline='') as f:
            out=csv.writer(f)
            out.writerow(['path','y','count','usable','video','texture'])
            for j,r in enumerate(rows):
                sets,frames=getframes(r,tmp)
                crops={i:crop(im) for i,im in frames.items()}
                for ids in sets:
                    faces=[crops[i] for i in ids if crops[i]]
                    scores=e.video_scores(faces) if len(faces)>=len(ids)//2 else ('','')
                    out.writerow([r['path'],r['y'],len(ids),len(faces),*scores])
                f.flush()
                if j%30==0:print(j,flush=True)
if __name__=='__main__':run()