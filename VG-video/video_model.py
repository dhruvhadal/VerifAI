from pathlib import Path
from collections import Counter
import zipfile,json,io,cv2
import numpy as np,pandas as pd
from sklearn.metrics import log_loss
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from metrics import freeze,record,report
cv2.setNumThreads(2)
def descriptor(im):
    gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype('float32')
    y,x=np.ogrid[-64:64,-64:64]
    d=(x/51)**2+(y/57)**2
    zones=[d<.48,(d>=.48)&(d<1),(d>=1)&(d<1.6)]
    layers=[]
    for ch in [gray,*cv2.cvtColor(im,cv2.COLOR_BGR2YCrCb).astype('float32').transpose(2,0,1)[1:]]:
        for sigma in [.75,1.5,3.0]:
            layers.append(ch-cv2.GaussianBlur(ch,(0,0),sigma))
        layers.append(cv2.Laplacian(ch,cv2.CV_32F))
    desc=[]
    for v in layers:
        # Relative texture/edge energy suppresses some global sharpness differences.
        features=[]
        for mask in zones:
            a=v[mask]
            stats=[np.mean(abs(a)),np.std(a),np.mean(abs(a)>3),np.mean(abs(a)>8)]
            for shift in ((0,1),(1,0),(1,1)):
                stats.append(np.mean(abs(a-np.roll(v,shift,(0,1))[mask])))
            features.append(np.log(np.asarray(stats)+.05))
        desc.extend(features[0]-features[2])
        desc.extend(features[1]-features[2])
    return np.array(desc,dtype=np.float64)
def pool(images):
    if len(images)<3:return None
    data=np.stack([descriptor(im) for im in images])
    return np.concatenate((data.mean(0),data.std(0)))
def jpeg(im,q):
    ok,enc=cv2.imencode('.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,q])
    assert ok
    return cv2.imdecode(enc,1)
def vectors(z,rows,q):
    features=[]
    kept=[]
    for row in rows:
        images=[cv2.imdecode(np.frombuffer(z.read(name),np.uint8),1) for name in row['frames']]
        if q: images=[jpeg(im,q) for im in images]
        x=pool(images)
        if x is not None:
            features.append(x)
            kept.append({k:v for k,v in row.items() if k!='frames'})
    return np.stack(features),pd.DataFrame(kept)
def predict(data,out):
    x,tab=data
    with np.load(out/'model.npz',allow_pickle=False) as m:
        logits=((x-m['mean'])/m['scale'])@m['coef']+m['bias']
    return tab.assign(score=1/(1+np.exp(-np.clip(logits,-80,80))))
def audit(z):
    rows=json.loads(z.read('manifest.json'))
    assert len({r['path'] for r in rows})==len(rows)==960
    for col in ('person','pair'):
        assert pd.DataFrame(rows).groupby(col).split.nunique().max()==1
    assert Counter(r['split'] for r in rows)==dict(train=600,val=180,test=180)
    return {s:[r for r in rows if r['split']==s] for s in ('train','val','test')}
def run_video(data,out,codec=None):
    out.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(data) as z:
        parts=audit(z)
        if not (out/'threshold.json').exists():
            x,train=vectors(z,parts['train'],None)
            xa,aug=vectors(z,parts['train'],65)
            assert train.equals(aug)
            features=np.concatenate([x,xa])
            y=np.tile(train.y.values,2)
            if codec:
                with zipfile.ZipFile(codec) as c:
                    extra,ex=vectors(c,[r for r in json.loads(c.read('manifest.json')) if r['split']=='train'],None)
                    assert set(ex.path)<={r['path'] for r in parts['train']}
                    features=np.concatenate([features,extra])
                    y=np.concatenate([y,ex.y])
            sc=StandardScaler().fit(features)
            vx,val=vectors(z,parts['val'],None)
            candidates=[]
            for C in [.0001,.001,.01,.1,1.0]:
                model=LogisticRegression(C=C,class_weight='balanced',max_iter=1500,random_state=42)
                model.fit(sc.transform(features),y)
                losses=log_loss(val.y,model.predict_proba(sc.transform(vx))[:,1])
                candidates.append((losses,C,model))
            loss,c,model=min(candidates,key=lambda v:v[0])
            np.savez(out/'model.npz',mean=sc.mean_,scale=sc.scale_,coef=model.coef_[0],bias=model.intercept_[0])
            meta=dict(model='clip texture logistic regression',C=c,validation_loss=loss,training_clips=len(train),
                      eligible=600,training_rows=len(y),validation_clips=len(val),additional_h264=bool(codec),
                      dimensions=x.shape[1],seed=42,positive_class='face_swap',minimum_frames=3)
            (out/'config.json').write_text(json.dumps(meta,indent=2))
            print(meta)
        dev=predict(vectors(z,parts['val'],None),out)
        cutoff=freeze(dev,out,['model.npz','config.json'])
        record(dev,'val',cutoff,len(parts['val']),out)
        for name,q in [('test',None),('test_jpeg45',45)]:
            if (out/(name+'_metrics.json')).exists():continue
            test=predict(vectors(z,parts['test'],q),out)
            record(test,name,cutoff,len(parts['test']),out)
            details={variant:report(test[test.variant.isin(['original',variant])],cutoff,120) for variant in ['higher_quality','lower_quality']}
            (out/(name+'_by_quality.json')).write_text(json.dumps(details,indent=2))
        if codec and not (out/'test_h264_metrics.json').exists():
            with zipfile.ZipFile(codec) as c:
                rows=[r for r in json.loads(c.read('manifest.json')) if r['split']=='test']
                extra=predict(vectors(c,rows,None),out)
                record(extra,'test_h264',cutoff,len(rows),out)
if __name__=='__main__':
    run_video('Matched_Video_v2.zip',Path('lab/results/video_full_fpr_v2'),Path('Matched_Video_H264.zip') if Path('Matched_Video_H264.zip').exists() else None)
