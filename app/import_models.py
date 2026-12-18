from pathlib import Path
import hashlib, json, zipfile, sys, shutil
base=Path(__file__).resolve().parent
root=Path.home()/'Downloads'
hashes=dict(portraits='fe548a2ec2887b009c2e3f0067d0027f238a20987f8b4dfc4a44b3471c864d22',cifake='edcfefa667c25bb9bdd394c1a13e573c052b43cbcb92f5fbca4db971c55e59d8',video='5092cf000c633f73e58557518e97f1ab0cfeea05a2f5cbe0e8d4aa92af81936c',speech='b3cdebea6e0ffb1c9458cc99c864a1026716433214d28a1772c6d366960ef3f6')
for k in sys.argv[1:] or hashes:
    path=root/f'VG_{k}_v2.zip'
    with path.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=hashes[k]:raise ValueError(path)
    with zipfile.ZipFile(path) as z:
        z.extractall(base/'models')
    d=base/'models'/k
    for file,digest in json.loads((d/'threshold.json').read_text())['models'].items():
        assert hashlib.sha256((d/file).read_bytes()).hexdigest()==digest
    print(k,(d/'reference.json').read_text()[:125])
src=base.parent/'VG-video/lab/results/video_full_fpr_v2'
dst=base/'models/texture'
dst.mkdir(exist_ok=True)
for f in ('model.npz','threshold.json','test_metrics.json','config.json'):shutil.copyfile(src/f,dst/f)
