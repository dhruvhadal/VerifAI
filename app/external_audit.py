"""Private evaluation, no media redistribution."""
from pathlib import Path
import requests, tempfile, tarfile, csv, hashlib, subprocess, imageio_ffmpeg, concurrent.futures
import engine as e
uni='UniDataPro/deepfake-videos-dataset'
mla='mueller91/MLAAD-tiny'
fl='google/fleurs'
rev={uni:'bdbf7fc95c93b5426fac7aae418d4f94cd890e23',mla:'9143e5ea709575ebab6bec52840a1043aada7bb1',fl:'70bb2e84b976b7e960aa89f1c648e09c59f894dd'}
def fetch(n,file):
    return requests.get('https://huggingface.co/datasets/'+n+'/resolve/'+rev[n]+'/'+file,stream=True,timeout=45)
def download(job):
    n,file=job
    try:
        with fetch(n,file) as resp:
            resp.raise_for_status()
            if n==fl:
                resp.raw.decode_content=True
                items=[]
                with tarfile.open(fileobj=resp.raw,mode='r|gz') as z:
                    for member in z:
                        if member.name.endswith('.wav'):
                            items.append((file+'/'+member.name,z.extractfile(member).read()))
                            if len(items)==6:break
                return items
            return [(file,resp.content)]
    except Exception as err:
        print(file,type(err).__name__,flush=True)
        return []
def audit():
    jobs=[(uni,i['rfilename']) for i in requests.get('https://huggingface.co/api/datasets/'+uni).json()['siblings'] if i['rfilename'].startswith(('video/','deepfake/'))]
    jobs.extend((fl,'data/'+lang+'/audio/test.tar.gz') for lang in ['hi_in','mr_in','en_us'])
    files=[i['rfilename'] for i in requests.get('https://huggingface.co/api/datasets/'+mla).json()['siblings']]
    import random
    rng=random.Random(42)
    for lang in ['en','de']:
        for label in ['original','fake']:
            jobs.extend((mla,p) for p in rng.sample([f for f in files if f.startswith(label+'/'+lang+'/') and f.endswith('.wav')],6))
    with tempfile.TemporaryDirectory() as tmp, open('../VG-video/external.csv','w',newline='') as f,concurrent.futures.ThreadPoolExecutor(5) as pool:
        w=csv.writer(f)
        w.writerow(['source','sha256','signal','second','usable'])
        for batch in pool.map(download,jobs):
            for name,b in batch:
                path=Path(tmp)/('item'+Path(name).suffix.lower())
                path.write_bytes(b)
                try:
                    if path.suffix=='.wav':
                        a=e.speech(path)
                        embedded=Path(tmp)/'embedded.mp4'
                        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-f','lavfi','-i','color=size=160x120:rate=10','-i',str(path),'-shortest','-c:v','libx264','-c:a','aac','-b:a','64k',str(embedded)],check=True,timeout=20)
                        second=e.audio_track(embedded)['score']
                        count=''
                    else:
                        result,t=e.video(path)
                        a=result[0]
                        second=result[1]['score'] if len(result)>1 else None
                        count=len(t)
                    w.writerow([name,hashlib.sha256(b).hexdigest(),a['score'],second,count])
                    f.flush()
                except Exception as err:print(name,str(err)[:90],flush=True)
if __name__=='__main__':audit()