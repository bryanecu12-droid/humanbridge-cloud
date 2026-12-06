"""Public information-only service. Never imports the local account or financial engines."""
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from catalog import catalogue, MODULES
from humanai import guide, self_check
from integration import snapshot
from compliance import public_status, assert_closed
ROOT = Path(__file__).resolve().parent
HIDDEN = frozenset(x.strip() for x in os.getenv('HB_GLOBAL_HIDE_MODULES','').split(',') if x.strip())
if not HIDDEN.issubset({m[0] for m in MODULES}): raise RuntimeError('Invalid module configuration')
HOST = os.getenv('RENDER_EXTERNAL_HOSTNAME','').strip().lower()
if HOST and (not HOST.endswith('.onrender.com') or any(x in HOST for x in '/:* ')):
    raise RuntimeError('Invalid Render hostname')
app = FastAPI(title='HumanBridge Cloud Preview',version='6.7',docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=['localhost','127.0.0.1','testserver']+([HOST] if HOST else []))
@app.middleware('http')
async def security(request:Request, call_next):
    if request.method not in ('GET','HEAD'):
        response=JSONResponse({'detail':'Read-only demonstration'},405)
    elif request.url.path.startswith('/static/') and Path(request.url.path).suffix.lower() not in ('.css','.js'):
        response=JSONResponse({'detail':'Not found'},404)
    else:
        response=await call_next(request)
    response.headers.update({'X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer','Permissions-Policy':'camera=(), microphone=(), geolocation=(), payment=()','Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'",'Cache-Control':'no-store','X-Robots-Tag':'noindex, nofollow'})
    return response
@app.on_event('startup')
def demo_database_startup():
    assert_closed()
    data=snapshot()
    if data is not None:
        print('HB_DEMO_DATABASE: verified read-only PostgreSQL snapshot; 9 departments; 3 fictional campaigns; 6 fictional partners',flush=True)
    else:
        print('HB_DEMO_DATABASE: unavailable; public demo data remains disabled',flush=True)
@app.get('/')
def home(): return FileResponse(ROOT/'static/index.html')
@app.get('/api/v1/catalog')
def get_catalog(lang:str='es',country:str='ES'):
    try:return catalogue(lang,country,False,HIDDEN)
    except ValueError:raise HTTPException(422,'Unsupported language or country')
@app.get('/api/v1/modules/{module}/entry')
def entry(module:str,lang:str='es',country:str='ES'):
    c=get_catalog(lang,country)
    for m in c['modules']:
        if m['id']==module:
            if not m['information_enabled']:raise HTTPException(403,'Preview disabled')
            return {'module':m,'access':'information_only','operations_enabled':False,'reason':c['text']['why']}
    raise HTTPException(404,'Unknown department')
@app.get('/health')
def health(): return {'status':'ok','version':'6.7','guide_self_checks':self_check(),'external_ai_enabled':False,'financial_operations_enabled':False,'registration_enabled':False,'database_required':False}
@app.get('/assistant')
def assistant_page():
    if 'ai' in HIDDEN: raise HTTPException(403,'Guide disabled')
    return FileResponse(ROOT/'static/guide.html')
@app.get('/api/v1/guide')
def assistant_guide(lang:str='es',topic:str|None=None):
    if 'ai' in HIDDEN: raise HTTPException(403,'Guide disabled')
    try: return guide(lang,topic)
    except ValueError: raise HTTPException(422,'Unsupported selection')
@app.get('/token')
def token_page():
    if 'token' in HIDDEN: raise HTTPException(403,'Token preview disabled')
    return FileResponse(ROOT/'static/token.html')
@app.get('/api/v1/token/status')
def token_status():
    if 'token' in HIDDEN: raise HTTPException(403,'Token preview disabled')
    return {'version':'6.4','symbol':'HUMTEST','decimals':18,'supply_design_units':100000000,'local_deployment_verified':True,'local_deployment_ephemeral':True,'local_chain_id':84532,'public_network_deployed':False,'public_contract_address':None,'public_transaction_hash':None,'price':None,'financial_operations_enabled':False,'evidence_run':'47588287453'}
@app.get('/integration')
def integration_page():
    return FileResponse(ROOT/'static/integration.html')
@app.get('/api/v1/demo/snapshot')
def integration_snapshot():
    data=snapshot()
    if data is None: raise HTTPException(503,'Demo database unavailable')
    return {'source':data['source'],'fictional':True,'financial_operations_enabled':False,'modules':[m for m in data['modules'] if m['id'] not in HIDDEN],'campaigns':[] if 'donate' in HIDDEN else data['campaigns']}
@app.get('/partners')
def partners_page():
    if 'business' in HIDDEN: raise HTTPException(403,'Partner preview disabled')
    return FileResponse(ROOT/'static/partners.html')
@app.get('/api/v1/demo/partners')
def partners_directory():
    if 'business' in HIDDEN: raise HTTPException(403,'Partner preview disabled')
    data=snapshot()
    if data is None: raise HTTPException(503,'Demo directory unavailable')
    return {'fictional':True,'commercial_enabled':False,'partners':data['partners']}
@app.get('/transparency')
def transparency():
    return FileResponse(ROOT/'static/transparency.html')
@app.get('/api/v1/compliance/status')
def compliance_status():
    return public_status()
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
