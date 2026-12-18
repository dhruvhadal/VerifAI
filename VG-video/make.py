from pathlib import Path
import ast,json,zipfile
def read(path): return Path(path).read_text(encoding='utf8')
def write(name,items,gpu=False):
 cells=[]
 for i,c in enumerate(items):
  c=c.strip()+'\n'
  md=c.startswith('# ')
  if not md:ast.parse('\n'.join(l for l in c.splitlines() if not l.startswith(('!','%'))))
  cells.append(dict(id=f'vg-v2-{i}',cell_type='markdown' if md else 'code',metadata={},source=c.splitlines(keepends=True),**({} if md else dict(outputs=[],execution_count=None))))
 meta={'kernelspec':{'name':'python3','display_name':'Python 3'}}
 if gpu:meta.update(accelerator='GPU',colab={'gpuType':'T4'})
 Path(name+'.ipynb').write_text(json.dumps(dict(nbformat=4,nbformat_minor=5,metadata=meta,cells=cells),indent=1),encoding='utf8')
table={i['key']:('158963',i['size'],i['checksum'][4:]) for i in json.loads(read('vid.json'))['files'] if i['key'].endswith('.zip')}
table['DeepfakeTIMIT.tar.gz']=('4068245',226611200,'79b5dcee896ab825db43f1dfbdc8fdb5')
prep=read('prepare.py').replace('SOURCE_TABLE',repr(table))
mount="""from google.colab import drive
drive.mount('/content/drive')"""
notice=zipfile.ZipFile('../VG-input/Vision_Pilot.zip').read('VidTIMIT-notice.txt').decode()
write('V1_Video_Expand_CPU',["""# 1 · Expand the matched video collection
Run all on CPU. Allow about 3 GB in your own Drive for the source archives. The final line should say **VIDEO INVENTORY READY**. Rerun if disconnected. Downloads run one at a time and are checked against publisher MD5 values. Pilot data stays untouched. Counts come from matched recordings in the archives. Variants share their original and its split. Holdout labels are inventoried only.

Private research. Keep original notices. Do not publish or distribute modified media. [VidTIMIT](https://conradsanderson.id.au/vidtimit/) by Sanderson and Lovell (2009), Multi-Region Probabilistic Histograms for Robust and Scalable Identity Inference. [DeepfakeTIMIT](https://zenodo.org/records/4068245) by Korshunov and Marcel (2018), DeepFakes: a New Threat to Face Recognition? Assessment and Detection. CC BY-NC-ND 4.0. See source terms for details.
""",mount,prep,"# VidTIMIT source notice\n\n"+notice])
