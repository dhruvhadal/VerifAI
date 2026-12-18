import zipfile, json, ast, hashlib, time
from pathlib import Path
for f in Path('.').glob('*.ipynb'):
 n=json.loads(f.read_text())
 for c in n['cells']:
  s=''.join(c['source'])
  if c['cell_type']=='code' and not s.startswith('!'):ast.parse(s)
 print(f.name,'syntax OK',len(n['cells']),flush=True)
for name in ('CIFAKE','Portraits_128'):
 path=Path(name+'.zip')
 for i in range(110):
  if zipfile.is_zipfile(path):break
  time.sleep(6)
 with path.open('rb') as f: print(name,hashlib.file_digest(f,'sha256').hexdigest(),flush=True)
 if name=='Portraits_128':
  with zipfile.ZipFile('Faces140k.zip') as src:
   assert len([i for i in src.namelist() if i.endswith('.jpg')])==140000
  import sys
  sys.argv=['verify.py','Portraits_140K']
  exec(Path('verify.py').read_text())
