from pathlib import Path
import json,ast,textwrap
def write(name,items):
 cells=[]
 for i,c in enumerate(items):
  c=textwrap.dedent(c).strip()+'\n'
  md=c.startswith('# ')
  if not md and not c.startswith('!'):ast.parse(c)
  cells.append(dict(id=f'vg-{i}',cell_type='markdown' if md else 'code',metadata={},source=c.splitlines(keepends=True),**({} if md else dict(outputs=[],execution_count=None))))
 Path(name+'.ipynb').write_text(json.dumps(dict(nbformat=4,nbformat_minor=5,metadata={'kernelspec':{'name':'python3','display_name':'Python 3'}},cells=cells),indent=1),encoding='utf8')
def images(task,name):
 face=task=='portraits'
 filename='Portraits_128.zip' if face else 'CIFAKE.zip'
 info=('140,000 cropped portraits, resized to 128 × 128. FFHQ photographs versus StyleGAN portraits. [Source and rights](https://www.kaggle.com/datasets/xhlulu/140k-real-and-fake-faces). This does not validate face swaps, speech or motion.' if face else '120,000 images at 32 × 32. CIFAR-10 versus Stable Diffusion 1.4. [Bird and Lotfi, CIFAKE](https://www.kaggle.com/datasets/birdy654/cifake-real-and-ai-generated-synthetic-images). This does not establish performance on modern generators or large photos.')
 write(name,[
f"""# VeriGuard lab · {task}

{info}

Private study only. Keep the original competition rules and attribution requirements in mind. This file reads **VG_lab/input/{filename}**. It never changes the source archive.

**1 · Setup.** Select a T4 in Colab and run cells in order. Leave MODE set to check for a quick test. Then switch MODE to full and rerun from the setup cell to use all eligible training images. No changes to the pilot notebooks are required. Test images are held back. Outputs go into a separate results folder. Data preparation reads each JPEG to exclude exact duplicates. Same identities or visually similar images can still occur across splits.
""",
"""!nvidia-smi
%pip -q install safetensors""",
f"""from google.colab import drive
drive.mount('/content/drive')
from pathlib import Path
import json, zipfile, io, shutil, hashlib, random, platform
import numpy as np, pandas as pd, torch, torchvision
from torch import nn
from torchvision.models import efficientnet_b0, EfficientNet_B0_Weights
from torchvision.transforms import Compose, Resize, ToTensor, Normalize
from safetensors.torch import save_file,load_file
from sklearn.metrics import accuracy_score, roc_auc_score, confusion_matrix, log_loss, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from PIL import Image
from tqdm.auto import tqdm
MODE = 'check'  # 'check' or 'full'
RUN = 'v1'
TASK = '{task}'
ARCHIVE = '{filename}'
BATCH = 64
SEED = 42
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)
assert MODE in ['check','full']
device = 'cuda' if torch.cuda.is_available() else 'cpu'
assert device=='cuda' or MODE=='check','Select a GPU for full training'
root=Path('/content/drive/MyDrive/VG_lab')
out=root/'results'/f'{{TASK}}_{{MODE}}_{{RUN}}'
out.mkdir(exist_ok=True,parents=True)
src=root/'input'/ARCHIVE
assert src.is_file(), str(src)
local=Path('/content')/ARCHIVE
shutil.copyfile(src,local)
with local.open('rb') as f:
    digest=hashlib.file_digest(f,'sha256').hexdigest()
z=zipfile.ZipFile(local)
print(device, out, digest)""",
"""# 2 · Verify labels and partitions

Genuine = 0. Synthetic = 1. Test takes precedence over validation and training when identical bytes occur. Exclude contradictory labels. Keep the published portrait validation split. CIFAKE gets a stratified validation split drawn only from its training files. No training on evaluation data.""",
"""records=[]
for n in tqdm(z.namelist()):
    if not n.lower().endswith(('.jpg','.jpeg','.png')): continue
    sp,cls,_=n.split('/')[-3:]
    sp={'valid':'val','validation':'val'}.get(sp,sp)
    assert sp in ('train','val','test') and cls.lower() in ('real','fake'), n
    records.append((sp,n,int(cls.lower()=='fake'),hashlib.sha256(z.read(n)).hexdigest()))
df=pd.DataFrame(records,columns=['split','path','y','sha'])
assert len(df)==(140000 if TASK=='portraits' else 120000)
print('Raw counts',pd.crosstab(df.split,df.y))
df=df[df.groupby('sha').y.transform('nunique')==1].copy()
df['rank']=df.split.map({'test':0,'val':1,'train':2})
df=df.sort_values(['rank','path']).drop_duplicates('sha').copy()
if TASK=='cifake':
    pool=df[df.split=='train']
    _,v=train_test_split(pool.index,test_size=.1,random_state=SEED,stratify=pool.y)
    df.loc[v,'split']='val'
assert df.sha.is_unique and df.path.is_unique and set(df.split)=={'train','val','test'}
if MODE=='check':
    df=pd.concat([g.sample(32,random_state=SEED) for _,g in df.groupby(['split','y'])])
df=df.reset_index(drop=True)
assert (pd.crosstab(df.split,df.y)>0).all().all()
print('Selected counts',pd.crosstab(df.split,df.y))
df.to_csv(out/'manifest.csv',index=False)""",
"""# 3 · Extract features and save resumable chunks

Use a frozen ImageNet encoder and a new binary head. Keep the full frame. The encoder resize does not add detail to tiny originals. After interruption, repeat the setup with the same settings. Lower BATCH to 16 on GPU memory errors. Increment RUN if changing preprocessing.""",
"""weights=EfficientNet_B0_Weights.DEFAULT
encoder=efficientnet_b0(weights=weights)
encoder.classifier=nn.Identity()
encoder=encoder.to(device).eval().requires_grad_(False)
transform=Compose([Resize((224,224),antialias=True),ToTensor(),Normalize([.485,.456,.406],[.229,.224,.225])])
def pixels(n):
    with Image.open(io.BytesIO(z.read(n))) as im:
        return transform(im.convert('RGB'))
@torch.inference_mode()
def extract(sp):
    rows=df[df.split==sp]
    paths=rows.path.tolist()
    key=hashlib.sha256((digest+str(weights)+rows.to_csv(index=False)).encode()).hexdigest()[:16]
    pieces=[]
    for start in tqdm(range(0,len(paths),2048),desc=sp):
        cache=out/f'{sp}_{key}_{start}.npy'
        names=paths[start:start+2048]
        if not cache.exists():
            blocks=[]
            for j in range(0,len(names),BATCH):
                batch=torch.stack([pixels(n) for n in names[j:j+BATCH]]).to(device)
                blocks.append(encoder(batch).cpu().numpy().astype('float16'))
            temp=cache.with_suffix('.tmp')
            with temp.open('wb') as f: np.save(f,np.concatenate(blocks))
            temp.replace(cache)
        arr=np.load(cache,allow_pickle=False)
        assert arr.shape==(len(names),1280) and np.isfinite(arr).all(),cache
        pieces.append(arr)
    return torch.from_numpy(np.concatenate(pieces).astype('float32')), torch.tensor(rows.y.values,dtype=torch.float32)
train_x,train_y=extract('train')
val_x,val_y=extract('val')""",
"""# 4 · Fit a classification head

Training saves the best validation checkpoint. To avoid overwriting it, use a new RUN for each changed recipe. If the runtime has restarted after fitting, skip this cell and proceed to reload after feature extraction.""",
"""from torch.utils.data import TensorDataset,DataLoader
head=nn.Linear(1280,1).to(device)
opt=torch.optim.AdamW(head.parameters(),lr=.002,weight_decay=.01)
loader=DataLoader(TensorDataset(train_x,train_y),batch_size=512,shuffle=True)
best=float('inf')
history=[]
for epoch in range(2 if MODE=='check' else 10):
    head.train()
    for x,y in loader:
        opt.zero_grad(set_to_none=True)
        loss=nn.functional.binary_cross_entropy_with_logits(head(x.to(device)).flatten(),y.to(device))
        loss.backward()
        opt.step()
    head.eval()
    with torch.no_grad():
        prob=head(val_x.to(device)).flatten().sigmoid().cpu().numpy()
    score=float(log_loss(val_y.numpy(),prob))
    history.append({'epoch':epoch+1,'validation_loss':score})
    print(history[-1])
    if score<best:
        best=score
        save_file({k:v.detach().cpu() for k,v in head.state_dict().items()},str(out/'best.safetensors'))
        meta=dict(task=TASK,mode=MODE,archive=ARCHIVE,sha256=digest,weights=str(weights),torch=str(torch.__version__),torchvision=torchvision.__version__,epoch=epoch+1,transform='RGB resize 224x224 PIL bilinear, ToTensor, ImageNet normalization',head='Linear(1280,1), sigmoid',positive_class='synthetic',seed=SEED)
        (out/'config.json').write_text(json.dumps(meta,indent=2))
    pd.DataFrame(history).to_csv(out/'history.csv',index=False)""",
"""# 5 · Reload, evaluate and export

Start with validation. After freezing your recipe in full mode, set FINAL to True once for test evaluation. Report the confusion matrix and coverage alongside accuracy. The 0.5 threshold is a baseline. Scores are not calibrated probabilities. To save an offline copy of the frozen encoder as well, enable EXPORT.""",
"""FINAL=False
EXPORT=False
meta=json.loads((out/'config.json').read_text())
assert meta['sha256']==digest and meta['weights']==str(weights)
head=nn.Linear(1280,1)
head.load_state_dict(load_file(str(out/'best.safetensors')))
head.eval()
if FINAL:
    assert MODE=='full' and not (out/'test_metrics.json').exists()
    sp='test'
    x,y=extract(sp)
else:
    sp='val'
    x,y=val_x,val_y
with torch.no_grad():
    p=head(x).flatten().sigmoid().numpy()
target=y.numpy()
pred=(p>=.5).astype(int)
pr,rc,f1,_=precision_recall_fscore_support(target,pred,average='binary',zero_division=0)
metrics=dict(files=len(p),accuracy=float(accuracy_score(target,pred)),auc=float(roc_auc_score(target,p)),precision=float(pr),recall=float(rc),f1=float(f1),confusion=confusion_matrix(target,pred).tolist())
print(sp,metrics)
(out/f'{sp}_metrics.json').write_text(json.dumps(metrics,indent=2))
df[df.split==sp].assign(indicator=p).to_csv(out/f'{sp}_predictions.csv',index=False)
if EXPORT:
    save_file({k:v.detach().cpu().contiguous() for k,v in encoder.state_dict().items()},str(out/'encoder.safetensors'))
print(out)"""])
images('cifake','M1_CIFAKE_120K')
images('portraits','M1_Portraits_140K')
a=json.loads(Path('../VG-input/M2_Speech_Pilot.ipynb').read_text(encoding='utf8'))
old=lambda i: ''.join(a['cells'][i]['source'])
fetch="""from pathlib import Path
import hashlib,requests,zipfile,time,shutil
from tqdm.auto import tqdm
dest=Path('/content/drive/MyDrive/VG_lab/input')
dest.mkdir(parents=True,exist_ok=True)
src=dest/'LA.zip'
part=dest/'ASV2019_LA.incomplete'
url='https://datashare.ed.ac.uk/server/api/core/bitstreams/a9f87c35-f055-4015-80e2-2fdff0d46269/content'
expected=7640952520
checksum='30c98f11d8b2bc21f2c257bfd78bb5c5'
def verify(path):
    assert path.stat().st_size==expected,'Check size. Existing archive will not be overwritten.'
    with path.open('rb') as f:
        md=hashlib.md5()
        for block in iter(lambda:f.read(2**22),b''):md.update(block)
    assert md.hexdigest()==checksum,'Checksum failed. Inspect your partial copy before trying again.'
    with zipfile.ZipFile(path) as archive:
        names=archive.namelist()
        for split,letter,total in [('train','T',25380),('dev','D',24844),('eval','E',71237)]:
            prefix='ASVspoof2019.LA.cm.'+split+'.'
            matches=[n for n in names if Path(n).name.startswith(prefix) and n.endswith('.txt')]
            assert len(matches)==1, (split,'Missing or duplicate protocol')
            rows=[s.split() for s in archive.read(matches[0]).decode().splitlines() if s.strip()]
            assert all(len(r)==5 and r[-1] in ('bonafide','spoof') for r in rows), split
            ids={r[1] for r in rows}
            assert len(rows)==len(ids)==total,(split,'Check protocol labels')
            files={Path(n).stem for n in names if '/LA_'+letter+'_' in n and n.endswith('.flac')}
            assert not ids-files,(split,'Missing labeled files',len(ids-files))
            print(split,len(ids),'labeled recordings,',len(files-ids),'extra FLACs ignored')
if not src.exists():
    assert not part.exists() or part.stat().st_size<=expected
    offset=part.stat().st_size if part.exists() else 0
    with tqdm(total=expected,initial=offset,unit='B',unit_scale=True) as bar:
        failures=0
        while offset<expected:
            end=min(expected-1,offset+128*1024**2-1)
            try:
                with requests.get(url,headers={'Range':f'bytes={offset}-{end}','Accept-Encoding':'identity'},timeout=(25,120),stream=True) as resp:
                    resp.raise_for_status()
                    if resp.status_code!=206 or resp.headers.get('Content-Range')!=f'bytes {offset}-{end}/{expected}':
                        raise RuntimeError('Source did not return the expected byte range. Stop and inspect the source.')
                    with part.open('ab') as f:
                        for block in resp.iter_content(2**20):
                            if offset==0 and not block.startswith(b'PK'):
                                raise RuntimeError('Unexpected response instead of ZIP')
                            f.write(block)
                            offset+=len(block)
                            bar.update(len(block))
                if offset!=end+1:raise requests.ConnectionError('Short read')
                failures=0
            except requests.RequestException:
                failures+=1
                if failures>4:raise
                time.sleep(2**failures)
                offset=part.stat().st_size if part.exists() else 0
    verify(part)
    assert not src.exists()
    part.rename(src)
else:
    verify(src)
print('Verified',src)"""
write('M2_01_Get_ASVspoof_LA_CPU',[
"""# ASVspoof 2019 LA · download and verify

Use a **CPU** runtime. Run both cells once. This transfers 7,640,952,520 bytes to VG_lab/input/LA.zip. It checks the publisher’s file size and MD5 before renaming. If interrupted, rerun both cells to resume. An existing LA.zip is checked and never replaced. Keep your original LA_pilot.zip. Review [source terms, licenses and citations](https://datashare.ed.ac.uk/handle/10283/3336) before use. Official split counts are 25,380 training, 24,844 development and 71,237 evaluation. Never add these to the pilot counts, which overlap.""",
"""from google.colab import drive
drive.mount('/content/drive')""",fetch])
write('M2_02_Speech_LA_Full',[
"""# Speech · ASVspoof 2019 LA

First complete the CPU download notebook. This notebook expects the original verified LA.zip and keeps official train, development and evaluation speakers separate. Run a quick check first, then change SMOKE to False and re-run. The full run uses **all training files**, not evaluation files. The frozen encoder runs on one center window at a time. This can take hours. The feature cache is private. Do not publish the audio, manifests or embeddings. Review the [source terms](https://datashare.ed.ac.uk/handle/10283/3336).""",
"""!nvidia-smi
%pip -q install soundfile safetensors""",
old(3).replace('pilot_subset01','asv2019_all_v1').replace('_pilot_', '_full_'),
old(5).replace('LA_pilot.zip','LA.zip').replace("assert src.is_file(), str(src)","assert src.is_file() and src.stat().st_size==7640952520, 'Run the CPU download notebook first'"),
old(7).replace("k = 8 if SMOKE else (600 if split=='train' else 200)","assert all(v[1] in files and v[-1] in ('bonafide','spoof') for v in lines), part\n        print(part,len(lines),'official CM labels, ignoring unlisted files')\n        k = 8 if SMOKE else len(lines)").replace('assert set(part.y)',"if not SMOKE: assert len(part)=={'train':25380,'val':24844,'test':71237}[sp]\n    assert set(part.y)"),
old(9),old(11),
old(13).replace('len(subset),32','len(subset),512').replace('start+32','start+512').replace('shutil.copyfile(tmp,cache)','shutil.copyfile(tmp,cache.with_suffix(".part"))\n            cache.with_suffix(".part").replace(cache)'),
old(15),
"""# Fit the speech head

Skip the next cell if you are only reloading an existing checkpoint or scoring the final evaluation split. Freeze the threshold on development data. Report missed spoofs, false alarms and coverage. Most recordings in this dataset are spoofs.""",
old(16),old(18),
"""# Final evaluation and export

Leave FINAL false until your configuration is frozen. To evaluate, change FINAL to True with SMOKE False, rerun from the settings cell, skip the head fit and run the reload cell. The final evaluation cell below runs once per experiment. Set EXPORT to True in the last cell to include the frozen encoder.""",old(20),old(24)])

