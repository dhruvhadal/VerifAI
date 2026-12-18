from pathlib import Path
import zipfile,io,torch,torchvision,hashlib
from torchvision.models import efficientnet_b0,EfficientNet_B0_Weights
from torch import nn
from PIL import Image
from safetensors.torch import save_file,load_file
from sklearn.metrics import log_loss
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
import shutil,random
from tqdm.auto import tqdm

def deep_video():
    root=Path('/content/drive/MyDrive/VG_lab')
    out=root/'results'/'video_efficientnet_full_fpr_v2'
    out.mkdir(exist_ok=True,parents=True)
    if (out/'test_h264_metrics.json').exists():
        print('Completed',out)
        for s in ['test','test_h264','test_jpeg45']:print((out/f'{s}_metrics.json').read_text())
        return
    torch.manual_seed(42)
    np.random.seed(42)
    device='cuda' if torch.cuda.is_available() else 'cpu'
    weights=EfficientNet_B0_Weights.IMAGENET1K_V1
    transform=weights.transforms()
    encoder=efficientnet_b0(weights=weights)
    encoder.classifier=nn.Identity()
    encoder=encoder.eval().requires_grad_(False).to(device)
    sources={}
    digests={}
    for key,filename in [('primary','Matched_Video_v2.zip'),('h264','Matched_Video_H264.zip')]:
        local=Path('/content')/filename
        shutil.copyfile(root/'input'/'TIMIT_v2'/filename,local)
        with local.open('rb') as f:digests[key]=hashlib.file_digest(f,'sha256').hexdigest()
        sources[key]=zipfile.ZipFile(local)
    rows={k:pd.DataFrame(json.loads(v.read('manifest.json'))) for k,v in sources.items()}
    for r in rows.values():
        assert len(r)==960 and r.path.is_unique and r.groupby('pair').split.nunique().max()==1 and r.groupby('person').split.nunique().max()==1
        assert r.groupby('split').size().to_dict()==dict(train=600,val=180,test=180)
        assert set(r.y)=={0,1} and (r.y==(r.variant!='original').astype(int)).all()
    assert rows['primary'].drop(columns='frames').sort_index(axis=1).equals(rows['h264'].drop(columns='frames').sort_index(axis=1))
    print(pd.crosstab(rows['primary'].split,rows['primary'].variant))
    @torch.inference_mode()
    def features(sp,version):
        source='h264' if version=='h264' else 'primary'
        table=rows[source]
        eligible=table[(table.split==sp)&(table.frames.str.len()>=3)].copy().reset_index(drop=True)
        cache=out/f'{sp}_{version}_{digests[source][:16]}.npy'
        if cache.exists():
            x=np.load(cache,allow_pickle=False)
        else:
            flat=[p for files in eligible.frames for p in files]
            blocks=[]
            for start in tqdm(range(0,len(flat),96),desc=sp+' '+version):
                batch=[]
                for f in flat[start:start+96]:
                    im=Image.open(io.BytesIO(sources[source].read(f))).convert('RGB')
                    if version.startswith('jpeg'):
                        temp=io.BytesIO()
                        im.save(temp,format='JPEG',quality=int(version[4:]))
                        im=Image.open(io.BytesIO(temp.getvalue())).convert('RGB')
                    batch.append(transform(im))
                blocks.append(encoder(torch.stack(batch).to(device)).cpu().numpy())
            pooled=[]
            idx=0
            vectors=np.concatenate(blocks)
            for files in eligible.frames:
                block=vectors[idx:idx+len(files)]
                idx+=len(files)
                pooled.append(block.mean(axis=0))
            x=np.stack(pooled)
            assert idx==len(vectors)
            temp=cache.with_suffix('.tmp')
            with temp.open('wb') as f: np.save(f,x)
            temp.replace(cache)
        assert x.shape==(len(eligible),1280) and np.isfinite(x).all()
        return x,eligible.drop(columns='frames')
    if not (out/'threshold.json').exists():
        parts=[features('train',v) for v in ['primary','h264','jpeg65']]
        features_train=np.concatenate([p[0] for p in parts])
        labels=pd.concat([p[1] for p in parts],ignore_index=True)
        y=labels.y.values
        scale=StandardScaler().fit(features_train)
        weights_per_clip=1/labels.groupby('path').path.transform('size').values
        weights_per_clip=weights_per_clip/weights_per_clip.mean()
        val_x,dev=features('val','primary')
        candidates=[]
        for C in [.0001,.001,.01,.1,1.]:
            head=LogisticRegression(C=C,class_weight='balanced',max_iter=1500,random_state=42)
            head.fit(scale.transform(features_train),y,sample_weight=weights_per_clip)
            loss=log_loss(dev.y,head.predict_proba(scale.transform(val_x))[:,1])
            candidates.append((loss,C,head))
        loss,C,head=min(candidates,key=lambda t:t[0])
        meta=dict(model='EfficientNet B0, mean pooled 1280 features, balanced logistic regression',C=C,validation_loss=loss,
                  encoder=str(weights),training_clips=int(labels.path.nunique()),training_rows=len(labels),eligible=600,
                  validation_clips=len(dev),minimum_frames=3,seed=42,positive_class='face_swap',digests=digests,
                  preprocess='See Video-Run.md for sampling, face crop and JPEG settings. Apply the torchvision weights transform per crop. Pool by mean before standardization.',torch=str(torch.__version__),torchvision=str(torchvision.__version__))
        np.savez(out/'model.npz',mean=scale.mean_,scale=scale.scale_,coef=head.coef_[0],bias=head.intercept_[0])
        (out/'config.json').write_text(json.dumps(meta,indent=2))
        save_file({k:v.detach().cpu().contiguous() for k,v in encoder.state_dict().items()},str(out/'encoder.safetensors'))
        print(meta)
    assert json.loads((out/'config.json').read_text())['digests']==digests
    def predict(sp,version):
        x,tab=features(sp,version)
        with np.load(out/'model.npz') as m:
            logits=((x-m['mean'])/m['scale'])@m['coef']+m['bias']
        return tab.assign(score=1/(1+np.exp(-np.clip(logits,-80,80))))
    dev=predict('val','primary')
    cutoff=freeze(dev,out,['config.json','model.npz'])
    record(dev,'val',cutoff,180,out)
    for version,name in [('primary','test'),('jpeg45','test_jpeg45'),('h264','test_h264')]:
        if (out/(name+'_metrics.json')).exists():continue
        test=predict('test',version)
        details={v:report(test[test.variant.isin(['original',v])],cutoff,120) for v in ['higher_quality','lower_quality']}
        (out/(name+'_by_quality.json')).write_text(json.dumps(details,indent=2))
        record(test,name,cutoff,180,out)
    for z in sources.values():z.close()
    print('VIDEO COMPLETE',out)
deep_video()
