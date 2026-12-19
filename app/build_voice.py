"""Optional release tool. Render fixed explanations locally, without report data."""
from pathlib import Path
import json, re, subprocess, sys
import torch, numpy as np, imageio_ffmpeg
from transformers import VitsModel, VitsTokenizer

root=Path(__file__).resolve().parent/'static'
lines=json.loads((root/'voice-lines.js').read_text('utf8').split('export const scripts = ')[1])
torch.set_num_threads(4)
def generate(src,lang):
    dest=root/'voice'/lang
    dest.mkdir(exist_ok=True,parents=True)
    tokenizer=VitsTokenizer.from_pretrained(src,local_files_only=True)
    model=VitsModel.from_pretrained(src,local_files_only=True,use_safetensors=True).eval()
    sr=model.config.sampling_rate
    model.speaking_rate=.95
    for i,(key,texts) in enumerate(lines.items()):
        torch.manual_seed(210+i)
        audio=[]
        for sentence in re.split(r'[.।]',texts[lang]):
            if not sentence.strip():continue
            inp=tokenizer(sentence.strip(),return_tensors='pt')
            with torch.inference_mode():
                wav=model(**inp).waveform[0].numpy()
            assert np.isfinite(wav).all() and wav.std()>.0001
            wav[:80]*=np.linspace(0,1,80)
            wav[-80:]*=np.linspace(1,0,80)
            audio.extend([wav,np.zeros(int(.29*sr))])
        data=np.concatenate(audio)
        print(lang,key,round(len(data)/sr,2),flush=True)
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-y','-f','f32le','-ar',str(sr),'-ac','1','-i','pipe:0','-af','loudnorm=I=-17:TP=-2:LRA=9','-ar',str(sr),'-c:a','libmp3lame','-b:a','48k',str(dest/(key+'.mp3'))],input=data.astype('<f4').tobytes(),check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
if __name__=='__main__':
    for lang,code in [('en','eng'),('hi','hin'),('mr','mar')]:
        generate(Path(sys.argv[1])/code,lang)