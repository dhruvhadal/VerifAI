from video_frames import *
import imageio_ffmpeg,subprocess
ff=imageio_ffmpeg.get_ffmpeg_exe()
def recode(z,a,who,sentence,source):
    tmp=folder/'in.avi'
    out=folder/'out.mp4'
    if source:
        tmp.write_bytes(a.extractfile(source).read())
        inp=['-i',str(tmp)]
        buf=None
    else:
        inp=['-f','image2pipe','-framerate','25','-vcodec','mjpeg','-i','pipe:0']
        buf=b''.join(z.read(n) for n in frames(z,sentence))
    subprocess.run([ff,'-loglevel','error','-y',*inp,'-an','-c:v','libx264','-preset','veryfast','-crf','27','-pix_fmt','yuv420p','-threads','2',str(out)],check=True,input=buf,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    cap=cv2.VideoCapture(str(out))
    try:
        count=int(cap.get(7))
        assert count>6
        idx=sample(count)
        for i in range(count):
            assert cap.grab()
            if i in idx:
                ok,bgr=cap.retrieve()
                assert ok
                yield crop(bgr)
    finally:
        cap.release()
        tmp.unlink(missing_ok=True)
        out.unlink(missing_ok=True)
def pack(who,a):
    dest=folder/('codec_'+who+'.zip')
    if dest.exists():return
    rows=[]
    with zipfile.ZipFile(folder/(who+'.zip')) as base,zipfile.ZipFile(raw/(who+'.zip')) as z,zipfile.ZipFile(dest.with_suffix('.tmp'),'w') as store:
        for row in json.loads(base.read('rows.json')):
            sentence=row['sentence']
            source=swaps[who,sentence].get(row['variant'])
            row['frames']=[]
            for i,face in enumerate(recode(z,a,who,sentence,source)):
                if face is None: continue
                name=row['path']+'/'+str(i)+'.jpg'
                store.writestr(name,cv2.imencode('.jpg',face,[cv2.IMWRITE_JPEG_QUALITY,94])[1].tobytes())
                row['frames'].append(name)
            rows.append(row)
        store.writestr('rows.json',json.dumps(rows))
    dest.with_suffix('.tmp').replace(dest)
    print(who,len(rows))
with tarfile.open(raw/'DeepfakeTIMIT.tar.gz') as a:
    for who in sorted(pairs):
        while not (folder/(who+'.zip')).exists():time.sleep(5)
        pack(who,a)
rows=[]
with zipfile.ZipFile('Matched_Video_H264.tmp','w') as dest:
    for who in sorted(pairs):
        with zipfile.ZipFile(folder/('codec_'+who+'.zip')) as z:
            rows.extend(json.loads(z.read('rows.json')))
            for name in z.namelist():
                if name.endswith('.jpg'):dest.writestr(name,z.read(name))
    dest.writestr('manifest.json',json.dumps(rows))
    dest.writestr('VidTIMIT-notice.txt',notice)
    dest.writestr('README.txt','Paired H264 CRF27 robustness variants of the same clips. Do not count as additional independent files. Private only. VidTIMIT Sanderson and Lovell (2009), DeepfakeTIMIT Korshunov and Marcel (2018), CC BY-NC-ND 4.0.')
Path('Matched_Video_H264.tmp').replace('Matched_Video_H264.zip')
print('READY',len(rows))
