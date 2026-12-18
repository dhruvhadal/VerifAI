"""Offline, task-specific research indicators. No remote inference or model downloads."""
from pathlib import Path
from functools import lru_cache
import io, json, hashlib, math, subprocess, tempfile, base64
import cv2, torch, numpy as np, soundfile as sf, imageio_ffmpeg
from PIL import Image, ImageOps
from scipy.signal import resample_poly
from safetensors.torch import load_file
from torchvision.models import efficientnet_b0, EfficientNet_B0_Weights
from torch import nn
from texture import pool

ROOT=Path(__file__).resolve().parent/'models'
DEVICE='cuda' if torch.cuda.is_available() else 'cpu'
torch.set_num_threads(4)
cv2.setNumThreads(2)
FILES={'portraits':'best.safetensors','cifake':'best.safetensors','video':'model.npz','texture':'model.npz','speech':'head.safetensors'}
def available(name):
    extra={'speech':['speech/encoder/model.safetensors','speech/scaler.npz'],'texture':[]}
    return (ROOT/name/FILES[name]).is_file() and all((ROOT/p).is_file() for p in extra.get(name,['video/encoder.safetensors']))

@lru_cache(None)
def cutoff(name):
    data=json.loads((ROOT/name/'threshold.json').read_text())
    for filename,digest in data['models'].items():
        if hashlib.sha256((ROOT/name/filename).read_bytes()).hexdigest()!=digest:
            raise ValueError('Checkpoint integrity check failed')
    return float(data['threshold'])

def outcome(name,score,detail='',domain=True):
    t=cutoff(name)
    if not math.isfinite(score): raise ValueError('Invalid score')
    status=('Flagged' if score>=t else 'Below cutoff') if domain else 'Inconclusive'
    return dict(model=name,score=float(score),threshold=t,status=status,detail=detail)

def skip(name,why):
    return dict(model=name,score=None,threshold=None,status='Inconclusive',detail=why)

@lru_cache(None)
def encoder():
    net=efficientnet_b0(weights=None)
    net.classifier=nn.Identity()
    net.load_state_dict(load_file(str(ROOT/'video/encoder.safetensors')))
    return net.eval().to(DEVICE)

@lru_cache(None)
def head(name):
    cutoff(name)
    model=nn.Sequential(nn.Linear(1536,128),nn.ReLU(),nn.Dropout(.3),nn.Linear(128,1)) if name=='speech' else nn.Linear(1280,1)
    model.load_state_dict(load_file(str(ROOT/name/FILES[name])))
    return model.eval()

@torch.inference_mode()
def image_score(im,name):
    x=torch.from_numpy(np.array(im.convert('RGB'))).permute(2,0,1)[None].float().to(DEVICE)/255
    x=nn.functional.interpolate(x,(224,224),mode='bilinear',align_corners=False)
    x=(x-x.new_tensor([.485,.456,.406])[None,:,None,None])/x.new_tensor([.229,.224,.225])[None,:,None,None]
    with torch.autocast('cuda',enabled=DEVICE=='cuda'):
        v=encoder()(x)
    return head(name)(v.cpu().half().float()).sigmoid().item()

@lru_cache(None)
def detector():
    d=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
    if d.empty():raise RuntimeError('Face detector missing')
    return d

def boxes(bgr,minimum=64):
    gray=cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY)
    return detector().detectMultiScale(gray,1.1,5,minSize=(minimum,minimum))

def still(path,mode):
    with Image.open(path) as source:
        if source.width*source.height>16000000 or getattr(source,'n_frames',1)>1:raise ValueError('Use a single still image up to 16 megapixels.')
        im=ImageOps.exif_transpose(source).convert('RGB')
    tiny=im.size==(32,32)
    if mode=='auto':mode='cifake' if tiny else 'portraits'
    if mode=='cifake' and not tiny:return [skip(mode,'CIFAKE was trained on 32 × 32 images only.')]
    if mode=='portraits':
        thumb=im.copy()
        thumb.thumbnail((720,720))
        faces=boxes(cv2.cvtColor(np.array(thumb),cv2.COLOR_RGB2BGR),36)
        if len(faces)!=1 or min(im.size)<96:return [skip(mode,'Requires one clear, close frontal portrait.')]
        x,y,w,h=map(int,faces[0])
        if w/min(thumb.size)<.35:return [skip(mode,'Face too small for the portrait benchmark.')]
    return [outcome(mode,image_score(im,mode),'CIFAKE benchmark only.' if tiny else 'FFHQ vs StyleGAN portraits only.')]

def logistic(name,x):
    cutoff(name)
    with np.load(ROOT/name/'model.npz',allow_pickle=False) as m:
        v=((x-m['mean'])/m['scale'])@m['coef']+m['bias']
    return float(1/(1+np.exp(-np.clip(v,-80,80))))

@torch.inference_mode()
def video_scores(crops):
    imgs=[Image.open(io.BytesIO(c)).convert('RGB') for c in crops]
    pixels=torch.stack([EfficientNet_B0_Weights.IMAGENET1K_V1.transforms()(im) for im in imgs])
    features=encoder()(pixels.to(DEVICE)).cpu().numpy().mean(0)
    tex=pool([cv2.imdecode(np.frombuffer(c,np.uint8),1) for c in crops])
    return logistic('video',features),logistic('texture',tex)

def video(path,previews=None):
    cap=cv2.VideoCapture(str(path),cv2.CAP_FFMPEG)
    crops=[]
    samples=[]
    try:
        n=int(cap.get(7))
        fps=cap.get(5)
        if not cap.isOpened() or n<6 or not 0<fps<=240 or n>5400 or n/fps>90 or cap.get(3)*cap.get(4)>9000000:
            raise ValueError('Use a decodable video of 6–5,400 frames, up to 90 seconds and 9 MP.')
        indices=np.linspace(.1,.9,6).__mul__(n-1).round().astype(int)
        if len(set(indices))<6:
            indices=np.linspace(0,n-1,6).round().astype(int)
        for i in range(n):
            if not cap.grab():raise ValueError('Incomplete video.')
            if i not in indices:continue
            ok,frame=cap.retrieve()
            if not ok:continue
            frame=cv2.imdecode(cv2.imencode('.jpg',frame,[1,85])[1],1)
            bounds=boxes(frame)
            if len(bounds)!=1:continue
            x,y,w,h=map(int,bounds[0])
            face=cv2.resize(frame[y:y+h,x:x+w],(128,128),interpolation=cv2.INTER_AREA)
            crops.append(cv2.imencode('.jpg',face,[1,94])[1].tobytes())
            samples.append(round(i/fps,2))
            # Optional local previews come from the same decoded frames as the detector.
            if previews is not None:
                scale=min(1,640/max(frame.shape[:2]))
                dims=tuple(max(1,round(d*scale)) for d in frame.shape[:2][::-1])
                thumb=cv2.resize(frame,dims,interpolation=cv2.INTER_AREA)
                jpeg=cv2.imencode('.jpg',thumb,[cv2.IMWRITE_JPEG_QUALITY,80])[1]
                previews.append(base64.b64encode(jpeg).decode('ascii'))
    finally:cap.release()
    if len(crops)<3:return [skip('video',f'Only {len(crops)} of 6 samples contained one clear face.')],samples
    primary,secondary=video_scores(crops)
    same=(primary>=cutoff('video'))==(secondary>=cutoff('texture'))
    note=f'{len(crops)}/6 face samples. '+('Models agree.' if same else 'Models disagree. Review manually.')
    return [outcome('video',primary,note,same),outcome('texture',secondary,'Compression-sensitive comparison.',same)],samples

@lru_cache(None)
def speech_encoder():
    from transformers import Wav2Vec2Model
    return Wav2Vec2Model.from_pretrained(str(ROOT/'speech/encoder'),local_files_only=True,use_safetensors=True).to(DEVICE).eval()

@torch.inference_mode()
def speech(path):
    if not available('speech'):return skip('speech','Speech checkpoint unavailable.')
    with sf.SoundFile(path) as stream:
        sr=stream.samplerate
        if not 8000<=sr<=192000 or stream.channels>8:raise ValueError('Unsupported audio format.')
        stream.seek(max(0,(len(stream)-sr*4)//2))
        start=stream.tell()/sr
        x=stream.read(sr*4,dtype='float32',always_2d=True).mean(1)
        end=start+len(x)/sr
    if sr!=16000:
        g=math.gcd(sr,16000)
        x=resample_poly(x,16000//g,sr//g)[:64000]
    if len(x)<16000 or not np.isfinite(x).all() or x.std()<1e-4:return skip('speech','Need at least one second of audible speech.')
    n=len(x)
    x=np.pad((x-x.mean())/(x.std()+1e-7),(0,64000-n))
    enc=speech_encoder()
    for k,s in zip(enc.config.conv_kernel,enc.config.conv_stride):n=(n-k)//s+1
    with torch.autocast('cuda',enabled=DEVICE=='cuda'):
        h=enc(torch.from_numpy(x)[None].to(DEVICE)).last_hidden_state[0,:n].float()
    v=torch.cat([h.mean(0),h.std(0,unbiased=False)]).cpu().numpy()
    with np.load(ROOT/'speech/scaler.npz') as a:v=(v-a['mu'])/a['scale']
    reading=outcome('speech',head('speech')(torch.tensor(v,dtype=torch.float32)).sigmoid().item(),'Center window up to 4 s. Applies to speech only.')
    reading['window_seconds']=[round(start,3),round(end,3)]
    return reading

def audio_track(path):
    with tempfile.TemporaryDirectory() as tmp:
        wave=Path(tmp)/'audio.wav'
        cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-v','error','-protocol_whitelist','file','-i',str(path),'-map','0:a:0','-t','90','-ac','1','-ar','16000',str(wave)]
        result=subprocess.run(cmd,capture_output=True,timeout=35,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if result.returncode:return skip('speech','No readable audio track.')
        return speech(wave)

IMAGES={'.jpg','.jpeg','.png','.webp'}
AUDIO={'.wav','.flac','.mp3','.m4a'}
VIDEO={'.mp4','.mov','.avi','.webm'}
def analyze(path,mode='auto',previews=None):
    path=Path(path)
    if mode not in ('auto','portraits','cifake'):raise ValueError('Unknown image profile.')
    ext=path.suffix.lower()
    samples=[]
    if ext in IMAGES:results=still(path,mode)
    elif ext in AUDIO:results=[audio_track(path) if ext=='.m4a' else speech(path)]
    elif ext in VIDEO:
        results,samples=video(path,previews)
        try:
            audio=audio_track(path)
        except (subprocess.TimeoutExpired,OSError,RuntimeError,ValueError):
            audio=skip('speech','Audio check unavailable. Visual results are still available.')
        if audio['score'] is not None:
            audio['status']='Inconclusive'
            audio['detail']='Embedded audio is outside the speech benchmark. Review manually.'
        results.append(audio)
    else:raise ValueError('Unsupported file format.')
    with path.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(sha256=digest,device=DEVICE,results=results,sampled_seconds=samples,
        notice='Research indicators only. Scores are not probabilities or proof of authenticity.')
