"""Private noncommercial experiment only. Does not export to app/models."""
from external_audit import mla,rev,download
from pathlib import Path
import engine as e, csv, requests, tempfile, random, concurrent.futures
import numpy as np, torch
def train():
    excluded={Path(row['source']).name for row in csv.DictReader(open('../VG-video/external.csv'))}
    items=[i['rfilename'] for i in requests.get('https://huggingface.co/api/datasets/'+mla+'/revision/'+rev[mla]).json()['siblings']]
    rng=random.Random(2026)
    jobs=[]
    used=set(excluded)
    for split,n in [('train',20),('test',6)]:
        for lang in ['de','en']:
            for label in ['fake','original']:
                files=[p for p in items if p.startswith(label+'/'+lang+'/') and p.endswith('.wav')]
                rng.shuffle(files)
                chosen=[]
                for p in files:
                    if Path(p).name in used:continue
                    used.add(Path(p).name)
                    chosen.append((p,label=='fake',split))
                    if len(chosen)==n:break
                jobs.extend(chosen)
    features=[]
    handle=e.head('speech').register_forward_pre_hook(lambda m,x:features.append(x[0].detach().cpu().numpy().copy()))
    records=[]
    with tempfile.TemporaryDirectory() as d,concurrent.futures.ThreadPoolExecutor(6) as pool:
        path=Path(d)/'clip.wav'
        for (name,y,split),batch in zip(jobs,pool.map(download,[(mla,p) for p,_,_ in jobs])):
            if not batch:continue
            path.write_bytes(batch[0][1])
            a=e.speech(path)
            if a['score'] is not None:records.append((name,y,split,a['score']))
    handle.remove()
    assert len(records)==len(features)
    x=torch.tensor(np.stack(features),dtype=torch.float32)
    y=torch.tensor([float(r[1]) for r in records])
    mask=torch.tensor([r[2]=='train' for r in records])
    assert min(mask.sum(),(~mask).sum())>=12
    torch.manual_seed(42)
    head=torch.nn.Linear(x.shape[1],1)
    opt=torch.optim.AdamW(head.parameters(),lr=.002)
    for _ in range(30):
        opt.zero_grad()
        loss=torch.nn.functional.binary_cross_entropy_with_logits(head(x[mask]).flatten(),y[mask])
        loss.backward()
        opt.step()
    pred=head(x).flatten().sigmoid().detach().numpy()
    np.savez('../VG-video/candidate_speech.npz',coef=head.weight.detach().numpy(),bias=head.bias.detach().numpy())
    with open('../VG-video/speech_trial.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['source','fake','split','baseline','candidate'])
        for r,s in zip(records,pred):w.writerow([*r,s])
    print('training',mask.sum().item(),'test',(~mask).sum().item())
if __name__=='__main__':train()