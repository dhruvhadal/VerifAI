import struct,zlib,time,cv2,hashlib,json,zipfile,numpy as np
from pathlib import Path
def get(n):
 data=src.read(n)
 start=time.monotonic()
 while len(data)<n:
  if time.monotonic()-start>180:raise TimeoutError()
  time.sleep(1)
  data+=src.read(n-len(data))
 return data
counts={}; cv2.setNumThreads(1)
with open('Faces140k.zip','rb') as src,zipfile.ZipFile('Portraits_128.zip','w') as dst:
 while True:
  head=get(30)
  if head.startswith(b'PK\x01\x02'):break
  assert head[:4]==b'PK\x03\x04',src.tell()
  flags,method=struct.unpack_from('<HH',head,6)
  crc,size,raw,m,k=struct.unpack_from('<IIIHH',head,14)
  name=get(m).decode()
  extra=get(k)
  if size==4294967295:raw,size=struct.unpack_from('<QQ',extra,4)
  data=get(size)
  if method==8:data=zlib.decompress(data,-15)
  assert zlib.crc32(data)==crc
  if not name.lower().endswith(('.jpg','.jpeg','.png')):continue
  split,cls,fn=name.split('/')[-3:]
  key=split+'/'+cls
  counts[key]=counts.get(key,0)+1
  img=cv2.imdecode(np.frombuffer(data,np.uint8),1)
  assert img is not None
  img=cv2.resize(img,(128,128),interpolation=cv2.INTER_AREA)
  ok,encoded=cv2.imencode('.jpg',img,[cv2.IMWRITE_JPEG_QUALITY,90])
  assert ok
  dst.writestr(key+'/'+fn,encoded.tobytes())
  if sum(counts.values())%10000==0:Path('progress.json').write_text(json.dumps(counts))
 dst.writestr('SOURCE.txt','Private research working copy. https://www.kaggle.com/datasets/xhlulu/140k-real-and-fake-faces by xhlulu. Genuine FFHQ source photos and credits https://github.com/NVlabs/ffhq-dataset . Synthetic samples from the StyleGAN 1 Million Fake Faces collection by Bojan. Preserve source and per-image licenses. Images resized to 128px and JPEG quality 90. No public redistribution or display without rights checks. Original split names and filenames retained.')
print(counts)
assert sum(counts.values())==140000
