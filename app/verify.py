from engine import *
import zipfile,csv

def refs(k):
    return json.loads((ROOT/k/'reference.json').read_text())
def run():
    base=ROOT.parents[1]
    report={}
    def compare(k,pairs):
        t=cutoff(k)
        report[k]=dict(n=len(pairs),max_error=max(abs(v-u) for v,u in pairs),
                       decision_matches=sum((v>=t)==(u>=t) for v,u in pairs))
        print(k,report[k],flush=True)
    for k,name in [('portraits','Portraits_128'),('cifake','CIFAKE')]:
        with zipfile.ZipFile(base/'VG-scale'/(name+'.zip')) as z:
            compare(k,[(image_score(Image.open(io.BytesIO(z.read(r['path']))),k),float(r['score'])) for r in refs(k)])
    with zipfile.ZipFile(base/'VG-video/Matched_Video_v2.zip') as z:
        frames={r['path']:r['frames'] for r in json.loads(z.read('manifest.json'))}
        predictions={r['path']:float(r['score']) for r in csv.DictReader((base/'VG-video/lab/results/video_full_fpr_v2/test_predictions.csv').open())}
        both=[(video_scores([z.read(f) for f in frames[r['path']]]),r) for r in refs('video')]
        compare('video',[(a,float(r['score'])) for (a,b),r in both])
        compare('texture',[(b,predictions[r['path']]) for (a,b),r in both])
    with zipfile.ZipFile(base/'VG-input/LA_pilot.zip') as z:
        ref=ROOT/'speech/pilot_reference.json'
        if not ref.exists():
            with (Path.home()/'Downloads/test_predictions (1).csv').open() as f:
                kept=[r for r in csv.DictReader(f) if r['path'] in z.NameToInfo]
            ref.write_text(json.dumps(kept))
        rows=json.loads(ref.read_text())
        chosen=[r for label in ('0','1') for r in [j for j in rows if j['y']==label][:6]]
        compare('speech',[(speech(io.BytesIO(z.read(r['path'])))['score'],float(r['score'])) for r in chosen])
    Path('parity.json').write_text(json.dumps(report,indent=2))
    assert all(r['n']==r['decision_matches'] and r['max_error']<.02 for r in report.values())
if __name__=='__main__':run()
