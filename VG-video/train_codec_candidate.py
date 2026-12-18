"""Offline candidate only. No writes to the app."""
from video_model import audit,vectors,StandardScaler,LogisticRegression,np,zipfile,json
def load(name):
    with zipfile.ZipFile(name) as z:
        parts=audit(z)
        return {k:vectors(z,rows,None) for k,rows in parts.items()}
sets=[load(f'Matched_Video_{name}.zip') for name in ['v2','H264']]
for split in ['train','val','test']:
    assert set(sets[0][split][1].path)==set(sets[1][split][1].path)
x=np.vstack([s['train'][0] for s in sets])
y=np.concatenate([s['train'][1].y for s in sets])
sc=StandardScaler().fit(x)
clf=LogisticRegression(C=.01,class_weight='balanced',max_iter=1500,random_state=42).fit(sc.transform(x),y)
def scores(s,part):
    a,t=s[part]
    return clf.predict_proba(sc.transform(a))[:,1],t.y.to_numpy()
def limit(s):
    v,l=scores(s,'val')
    return np.nextafter(np.sort(v[l==0])[-4],1.)
cutoff=max(.5,*map(limit,sets))
np.savez('candidate_texture.npz',mean=sc.mean_,scale=sc.scale_,coef=clf.coef_[0],bias=clf.intercept_[0],cutoff=cutoff)
for s in sets:
    p,l=scores(s,'test')
    print(cutoff,'FP',sum((p>=cutoff)&(l==0)),'TP',sum((p>=cutoff)&(l==1)))