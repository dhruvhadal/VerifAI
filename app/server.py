import tempfile,threading,logging,json
from datetime import UTC, datetime
from pathlib import Path
from fastapi import FastAPI, UploadFile, HTTPException, Request
from fastapi.responses import FileResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
import engine
import spoken_language
import firebase_backend as firebase

app=FastAPI(title='VerifAI',docs_url=None,redoc_url=None,openapi_url=None)
app.include_router(firebase.router)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['localhost','127.0.0.1'])
static=Path(__file__).resolve().parent/'static'
app.mount('/static',StaticFiles(directory=static))
lock=threading.Lock()
limit=64*1024**2

@app.middleware('http')
async def local_only(req:Request,call_next):
    if req.method in ('POST','DELETE'):
        if req.headers.get('origin') not in (None,'http://'+req.headers.get('host','')):
            return JSONResponse({'detail':'Local requests only.'},403)
    if req.method=='POST':
        length=req.headers.get('content-length','')
        if not length.isdigit() or int(length)>limit+65536:
            return JSONResponse({'detail':'Choose a file up to 64 MB.'},413)
    response=await call_next(req)
    response.headers['Cache-Control']='no-store'
    response.headers['Content-Security-Policy']=("default-src 'self'; media-src 'self' blob:; img-src 'self' blob: data:; "
        "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; "
        "connect-src 'self' https://identitytoolkit.googleapis.com https://securetoken.googleapis.com")
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['X-Content-Type-Options']='nosniff'
    return response

@app.get('/')
def home():return FileResponse(static/'index.html')

@app.get('/api/status')
def status():
    return {'device':engine.DEVICE,'models':{k:engine.available(k) for k in engine.FILES},
            'busy':lock.locked(),'maxBytes':limit}

@app.get('/api/client-config')
def client_config():
    # Return only the registered Firebase public web client fields.
    try:
        data=json.loads((static.parent/'firebase.web.local.json').read_text(encoding='utf8'))
        if data['projectId'] != firebase.PROJECT:
            raise ValueError()
        return {key:data[key] for key in ('projectId','authDomain','appId','apiKey')}
    except (ValueError,KeyError,OSError,TypeError):
        raise HTTPException(503,'Sign-in unavailable. Local analysis is available.') from None

@app.post('/api/analyze')
def analyze(file:UploadFile,request:Request,save:bool=False,frames:bool=False):
    user=firebase.identity(request) if save else None
    ext=Path(file.filename or '').suffix.lower()
    if ext not in engine.IMAGES|engine.AUDIO|engine.VIDEO:raise HTTPException(415,'Unsupported file type.')
    if not lock.acquire(blocking=False):raise HTTPException(409,'Another analysis is running. Try again shortly.')
    try:
        with tempfile.TemporaryDirectory(prefix='vg-local-') as folder:
            path=Path(folder)/('media'+ext)
            with path.open('wb') as stream:
                while chunk:=file.file.read(1048576):
                    if stream.tell()+len(chunk)>limit:raise HTTPException(413,'File exceeds 64 MB.')
                    stream.write(chunk)
            if not path.stat().st_size:raise HTTPException(422,'File is empty.')
            previews=[] if frames and ext in engine.VIDEO else None
            report=engine.analyze(path,previews=previews)
            if previews:
                report['framePreviews']=previews
            expected=request.headers.get('x-content-sha256')
            if expected and expected!=report['sha256']:
                raise HTTPException(422,'File fingerprint mismatch. Select the original file again.')
            if ext in engine.AUDIO|engine.VIDEO:
                try:
                    report['language']=spoken_language.identify(path)
                except Exception:
                    logging.warning('Optional language check unavailable',exc_info=True)
                    report['language']={'status':'unavailable'}
            report['analysedAt']=datetime.now(UTC).isoformat()
    except HTTPException:raise
    except ValueError as err:raise HTTPException(422,str(err)) from err
    except Exception as err:
        logging.exception('Media analysis failed')
        raise HTTPException(422,'Analysis failed. Check that the media is readable and supported.') from err
    finally:
        lock.release()
    if user:
        kind='image' if ext in engine.IMAGES else 'audio' if ext in engine.AUDIO else 'video'
        try:
            record=firebase.save_summary(user,kind,report['results'])
            report['history']={'saved':True,'id':record}
        except HTTPException as err:
            # A timeout can occur after a successful write. Avoid automatic duplicate saves.
            report['history']={'saved':None if err.status_code==503 else False,'detail':err.detail}
    return report
