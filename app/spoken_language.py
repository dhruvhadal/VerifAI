"""Optional, local language identification independent of spoof classification."""
from functools import lru_cache
from pathlib import Path
import subprocess
import imageio_ffmpeg
import numpy as np
import torch

ROOT = Path(__file__).resolve().parent / 'language' / 'whisper-tiny'
NAMES = dict(en='English',hi='Hindi',mr='Marathi',gu='Gujarati',bn='Bengali',
             ta='Tamil',te='Telugu',kn='Kannada',ml='Malayalam',pa='Punjabi',
             ur='Urdu',es='Spanish',fr='French',de='German',zh='Chinese',
             ja='Japanese',ko='Korean',ar='Arabic',pt='Portuguese',ru='Russian',
             it='Italian',ne='Nepali',si='Sinhala',sd='Sindhi')
NAMES['as']='Assamese'

@lru_cache(maxsize=1)
def load():
    from transformers import WhisperFeatureExtractor, WhisperForConditionalGeneration
    extractor = WhisperFeatureExtractor.from_pretrained(ROOT,local_files_only=True)
    model = WhisperForConditionalGeneration.from_pretrained(
        ROOT,local_files_only=True,use_safetensors=True).eval()
    return extractor, model

def choose(scores, codes):
    top, index = scores.topk(2)
    if top[0] < .65 or top[0]-top[1] < .25:
        return {'status':'uncertain'}
    code = codes[int(index[0])][2:-2]
    return {'status':'estimated','code':code,'name':NAMES.get(code,code.upper())}

@torch.inference_mode()
def identify(path):
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-v','error',
           '-protocol_whitelist','file','-i',str(path),'-map','0:a:0',
           '-t','30','-ac','1','-ar','16000','-f','f32le','pipe:1']
    result = subprocess.run(cmd,capture_output=True,timeout=15,
                            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if result.returncode or not result.stdout:
        return {'status':'unavailable'}
    audio = np.frombuffer(result.stdout,dtype='<f4')
    seconds = round(len(audio)/16000,2)
    if seconds<2 or not np.isfinite(audio).all() or audio.std()<1e-4:
        return {'status':'uncertain','seconds':seconds}
    extractor, model = load()
    features = extractor(audio.copy(),sampling_rate=16000,return_tensors='pt').input_features
    start = torch.tensor([[model.config.decoder_start_token_id]])
    logits = model(input_features=features,decoder_input_ids=start,use_cache=False).logits[0,0]
    mapping = model.generation_config.lang_to_id
    scores = logits[list(mapping.values())].softmax(0)
    return {**choose(scores,list(mapping)), 'seconds':seconds, 'method':'Whisper Tiny'}
