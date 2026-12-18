import json,zipfile,hashlib,random,sys
from pathlib import Path
import pandas as pd,numpy as np
from sklearn.model_selection import train_test_split
from tqdm.auto import tqdm as progress
from collections import Counter
import cv2
def tqdm(x):return x
task=sys.argv[1]
nb=json.loads(Path('M1_'+task+'.ipynb').read_text())
local=Path('CIFAKE.zip' if task.startswith('CIF') else 'Portraits_128.zip')
z=zipfile.ZipFile(local)
out=Path('audit-'+task);out.mkdir(exist_ok=True)
SEED=42
TASK='cifake' if task.startswith('CIF') else 'portraits'
for MODE in ('check','full'):
 exec(''.join(nb['cells'][4]['source']))
 print('Total unique',len(df))
print('Expected splits verified')
if TASK=='portraits':
 for f in z.namelist():
  if f.endswith('.jpg'):
   assert cv2.imdecode(np.frombuffer(z.read(f),np.uint8),1).shape==(128,128,3)
print('All passed')
