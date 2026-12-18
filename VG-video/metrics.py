import numpy as np, pandas as pd, json, hashlib
from sklearn.metrics import roc_auc_score, confusion_matrix, average_precision_score
def freeze(dev,out,model_files,cap=.05):
    y=dev.y.to_numpy()
    p=dev.score.to_numpy(dtype=float)
    assert set(y)=={0,1} and np.isfinite(p).all() and (0<=p).all() and (p<=1).all()
    negatives=np.sort(p[y==0])[::-1]
    allowed=int(np.floor(cap*len(negatives)))
    cutoff=max(.5,float(np.nextafter(negatives[allowed],np.inf)))
    signature={name:hashlib.sha256((out/name).read_bytes()).hexdigest() for name in model_files}
    lock=dict(threshold=cutoff,validation_target_fpr=cap,validation_genuine=len(negatives),allowed_fp=allowed,models=signature,
              rule='Only raise 0.5 when validation exceeds target. Reject ties at boundary. Score >= cutoff is positive. All-negative operating points are unusable.')
    dest=out/'threshold.json'
    if dest.exists():
        assert json.loads(dest.read_text())==lock,'Mismatch with saved lock. Do not overwrite the earlier run.'
    else:
        assert not (out/'test_metrics.json').exists()
        temp=dest.with_suffix('.tmp')
        temp.write_text(json.dumps(lock,indent=2))
        temp.replace(dest)
    return cutoff
def report(tab,threshold,total):
    y=tab.y.to_numpy()
    p=tab.score.to_numpy(float)
    assert set(y)=={0,1} and np.isfinite(p).all() and tab.path.is_unique
    def at(t):
        tn,fp,fn,tp=map(int,confusion_matrix(y,p>=t,labels=[0,1]).ravel())
        return dict(threshold=t,tn=tn,fp=fp,fn=fn,tp=tp,false_positive_rate=fp/(tn+fp),miss_rate=fn/(tp+fn),
                    recall=tp/(tp+fn),precision=tp/max(tp+fp,1),accuracy=(tp+tn)/len(y),f1=2*tp/(2*tp+fp+fn),
                    balanced_accuracy=(tp/(tp+fn)+tn/(tn+fp))/2,no_detections=(tp==0))
    return dict(eligible=int(total),scored=len(y),coverage=len(y)/total,roc_auc=float(roc_auc_score(y,p)),average_precision=float(average_precision_score(y,p)),baseline=at(.5),locked=at(threshold))
def record(tab,sp,cutoff,total,out):
    dest=out/(sp+'_metrics.json')
    if dest.exists():
        print('Existing report',dest,json.loads(dest.read_text()))
        return
    result=report(tab,cutoff,total)
    print(sp,json.dumps(result,indent=2))
    tab=tab.assign(predicted=(tab.score.to_numpy(float)>=cutoff).astype(int))
    tab.to_csv(out/(sp+'_predictions.csv'),index=False)
    tab[tab.y!=tab.predicted].to_csv(out/(sp+'_errors.csv'),index=False)
    temp=dest.with_suffix('.tmp')
    temp.write_text(json.dumps(result,indent=2))
    temp.replace(dest)
