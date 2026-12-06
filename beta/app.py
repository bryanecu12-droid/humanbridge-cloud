"""Local-only invited beta. Fictional data; no financial or public account features."""
import os, secrets, hashlib, sqlite3, time, threading
from collections import deque
from contextlib import contextmanager
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from typing import Literal
from beta.finance import Inputs, simulate, PRESETS

ROOT=Path(__file__).resolve().parent
ROLES={"viewer","operator","admin"}
PERMISSIONS={"viewer":["view_demo"],"operator":["view_demo","review_demo","simulate_finance"],"admin":["view_demo","review_demo","inspect_activity","manage_demo","simulate_finance"]}
MODULES=[("HumanDonate","Donaciones condicionadas"),("HumanCredit","Comparación educativa de préstamos"),("HumanEstate","Viviendas y revisión documental"),("HumanSwap","Intercambio experimental"),("HumanToken","HUMTEST: prueba local"),("HumanAI","Guía educativa predefinida"),("HumanWallet","Carteras experimentales"),("HumanBusiness","Organizaciones de ejemplo"),("HumanGlobal","Ecosistema internacional")]
COOKIE="hb_beta_session"
SESSION_SECONDS=3600
ORIGIN="http://127.0.0.1:8765"
def digest(token): return hashlib.sha256(token.encode()).hexdigest()
def default_db(): return Path.home()/".humanbridge-beta"/"beta.sqlite3"
@contextmanager
def connection(path):
    conn=sqlite3.connect(path,timeout=5)
    conn.row_factory=sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally: conn.close()
def initialize(path):
    path=Path(path)
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    # Restrict the newly created local database before opening it.
    if not path.exists():
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        os.close(fd)
    if os.name!="nt": os.chmod(path,0o600)
    with connection(path) as c:
        c.executescript("""CREATE TABLE IF NOT EXISTS invites (code_hash TEXT PRIMARY KEY, alias TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('viewer','operator','admin')), expires INTEGER NOT NULL, used INTEGER NOT NULL DEFAULT 0 CHECK(used IN (0,1)));
        CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, alias TEXT NOT NULL, role TEXT NOT NULL, expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, alias TEXT NOT NULL, action TEXT NOT NULL, created INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS module_visibility (name TEXT PRIMARY KEY, visible INTEGER NOT NULL CHECK(visible IN (0,1)));""")
        c.executemany("INSERT OR IGNORE INTO module_visibility VALUES (?,1)",[(n,) for n,_ in MODULES])
def create_invite(path,role,ttl=900):
    if role not in ROLES or not 1<=ttl<=3600: raise ValueError("Invalid fixture invitation")
    initialize(path)
    token=secrets.token_urlsafe(32)
    alias="demo-"+role+"-"+secrets.token_hex(4)
    with connection(path) as c:
        c.execute("INSERT INTO invites(code_hash,alias,role,expires) VALUES (?,?,?,?)",(digest(token),alias,role,int(time.time())+ttl))
    return token
class Login(BaseModel):
    model_config=ConfigDict(extra="forbid")
    code: str=Field(min_length=43,max_length=64,pattern=r"^[A-Za-z0-9_-]+$")
class InviteRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    role: Literal["viewer","operator"]
class RevokeRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    alias: str=Field(pattern=r"^demo-(viewer|operator)-[0-9a-f]{8}$")
class VisibilityRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    name: str=Field(max_length=32)
    visible: StrictBool
def create_app(path=None):
    path=Path(path or default_db())
    initialize(path)
    app=FastAPI(title="HumanBridge local invited beta",docs_url=None,redoc_url=None,openapi_url=None)
    attempts=deque()
    attempt_lock=threading.Lock()
    @app.middleware("http")
    async def guard(req:Request,next):
        host=req.headers.get("host","")
        if not req.client or req.client.host!="127.0.0.1" or host!="127.0.0.1:8765":
            res=JSONResponse({"detail":"Local beta only"},403)
        elif req.method not in ("GET","POST"):
            res=JSONResponse({"detail":"Method not allowed"},405)
        elif req.method=="POST" and req.headers.get("origin")!=ORIGIN:
            res=JSONResponse({"detail":"Origin rejected"},403)
        elif req.method=="POST" and req.url.path not in ("/api/login","/api/logout","/api/admin/invitations","/api/admin/revoke","/api/admin/visibility","/api/finance/simulate"):
            res=JSONResponse({"detail":"Not found"},404)
        else:
            res=await next(req)
        res.headers.update({"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","X-Frame-Options":"DENY","Referrer-Policy":"no-referrer","X-Robots-Tag":"noindex, nofollow","Content-Security-Policy":"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'","Permissions-Policy":"camera=(), microphone=(), geolocation=(), payment=()"})
        return res
    def session(req):
        token=req.cookies.get(COOKIE,"")
        if not 43<=len(token)<=64: raise HTTPException(401,"Invitation required")
        with connection(path) as c:
            r=c.execute("SELECT alias,role FROM sessions WHERE token_hash=? AND expires>?",(digest(token),int(time.time()))).fetchone()
        if r is None or r["role"] not in ROLES: raise HTTPException(401,"Invitation required")
        return dict(r)
    def admin_in_transaction(req,c):
        token=req.cookies.get(COOKIE,"")
        if not 43<=len(token)<=64: raise HTTPException(401,"Invitation required")
        row=c.execute("SELECT alias,role FROM sessions WHERE token_hash=? AND expires>?",(digest(token),int(time.time()))).fetchone()
        if row is None: raise HTTPException(401,"Invitation required")
        if row["role"]!="admin": raise HTTPException(403,"Permission denied")
        return row["alias"]
    def record(c,actor,action):
        c.execute("INSERT INTO events(alias,action,created) VALUES (?,?,?)",(actor,action,int(time.time())))
    @app.get("/")
    def index(): return FileResponse(ROOT/"index.html")
    @app.get("/assets/beta.css")
    def style(): return FileResponse(ROOT/"beta.css")
    @app.get("/assets/beta.js")
    def script(): return FileResponse(ROOT/"beta.js")
    @app.post("/api/login")
    def login(data:Login):
        now=int(time.time())
        with attempt_lock:
            while attempts and attempts[0]<=now-60: attempts.popleft()
            if len(attempts)>=10: raise HTTPException(429,"Try again later")
            attempts.append(now)
        token=secrets.token_urlsafe(32)
        with connection(path) as c:
            c.execute("BEGIN IMMEDIATE")
            row=c.execute("SELECT alias,role FROM invites WHERE code_hash=? AND used=0 AND expires>?",(digest(data.code),now)).fetchone()
            if row is None: raise HTTPException(401,"Invalid or expired invitation")
            c.execute("UPDATE invites SET used=1 WHERE code_hash=?",(digest(data.code),))
            c.execute("INSERT INTO sessions VALUES (?,?,?,?)",(digest(token),row["alias"],row["role"],now+SESSION_SECONDS))
            c.execute("INSERT INTO events(alias,action,created) VALUES (?,?,?)",(row["alias"],"login",now))
        response=JSONResponse({"ok":True})
        # Loopback HTTP only. Never reuse this cookie policy on a public HTTPS host.
        response.set_cookie(COOKIE,token,max_age=SESSION_SECONDS,httponly=True,samesite="strict",path="/",secure=False)
        return response
    @app.post("/api/logout")
    def logout(req:Request):
        who=session(req)
        with connection(path) as c:
            c.execute("DELETE FROM sessions WHERE token_hash=?",(digest(req.cookies[COOKIE]),))
            c.execute("INSERT INTO events(alias,action,created) VALUES (?,?,?)",(who["alias"],"logout",int(time.time())))
        res=JSONResponse({"ok":True})
        res.delete_cookie(COOKIE,path="/",httponly=True,samesite="strict")
        return res
    @app.get("/api/me")
    def me(req:Request):
        who=session(req)
        return {**who,"permissions":PERMISSIONS[who["role"]],"fictional":True,"financial_operations_enabled":False}
    @app.get("/api/modules")
    def modules(req:Request):
        session(req)
        with connection(path) as c:
            visible={row["name"] for row in c.execute("SELECT name FROM module_visibility WHERE visible=1")}
        return {"fictional":True,"modules":[{"name":n,"description":d,"operations_enabled":False} for n,d in MODULES if n in visible]}
    @app.get("/api/review")
    def review(req:Request):
        who=session(req)
        if "review_demo" not in PERMISSIONS[who["role"]]: raise HTTPException(403,"Permission denied")
        return {"fictional":True,"review":["Identidad ficticia","Sin operaciones reales","Auditoría independiente pendiente"],"commercial_enabled":False}
    @app.get("/api/admin/activity")
    def activity(req:Request):
        who=session(req)
        if "inspect_activity" not in PERMISSIONS[who["role"]]: raise HTTPException(403,"Permission denied")
        with connection(path) as c:
            rows=c.execute("SELECT alias,action,created FROM events ORDER BY id DESC LIMIT 50").fetchall()
        return {"fictional":True,"events":[dict(row) for row in rows]}
    @app.get("/api/admin/overview")
    def overview(req:Request):
        with connection(path) as c:
            admin_in_transaction(req,c)
            now=int(time.time())
            members=c.execute("""SELECT i.alias,i.role,i.expires,i.used,
                EXISTS(SELECT 1 FROM sessions s WHERE s.alias=i.alias AND s.expires>?) AS active
                FROM invites i WHERE i.role IN ('viewer','operator') ORDER BY i.expires DESC LIMIT 100""",(now,)).fetchall()
            states=c.execute("SELECT name,visible FROM module_visibility ORDER BY name").fetchall()
        return {"fictional":True,"financial_operations_enabled":False,
                "members":[{"alias":m["alias"],"role":m["role"],"active":bool(m["active"]),
                            "pending":not m["used"] and m["expires"]>now} for m in members],
                "modules":[{"name":m["name"],"visible":bool(m["visible"]),"operations_enabled":False} for m in states]}
    @app.post("/api/admin/invitations")
    def invite(req:Request,data:InviteRequest):
        now=int(time.time())
        with connection(path) as c:
            c.execute("BEGIN IMMEDIATE")
            actor=admin_in_transaction(req,c)
            if c.execute("SELECT count(*) FROM invites WHERE used=0 AND expires>?",(now,)).fetchone()[0]>=30:
                raise HTTPException(429,"Pending invitation limit")
            token=secrets.token_urlsafe(32)
            alias="demo-"+data.role+"-"+secrets.token_hex(4)
            c.execute("INSERT INTO invites(code_hash,alias,role,expires) VALUES (?,?,?,?)",(digest(token),alias,data.role,now+900))
            record(c,actor,"invite_created:"+alias)
        return {"code":token,"alias":alias,"expires_in":900}
    @app.post("/api/admin/revoke")
    def revoke(req:Request,data:RevokeRequest):
        with connection(path) as c:
            c.execute("BEGIN IMMEDIATE")
            actor=admin_in_transaction(req,c)
            if c.execute("SELECT 1 FROM invites WHERE alias=? AND role IN ('viewer','operator')",(data.alias,)).fetchone() is None:
                raise HTTPException(404,"Unknown test alias")
            c.execute("UPDATE invites SET used=1 WHERE alias=?",(data.alias,))
            c.execute("DELETE FROM sessions WHERE alias=? AND role IN ('viewer','operator')",(data.alias,))
            record(c,actor,"access_revoked:"+data.alias)
        return {"ok":True}
    @app.post("/api/admin/visibility")
    def visibility(req:Request,data:VisibilityRequest):
        with connection(path) as c:
            c.execute("BEGIN IMMEDIATE")
            actor=admin_in_transaction(req,c)
            if data.name not in {n for n,_ in MODULES}: raise HTTPException(422,"Unknown department")
            c.execute("UPDATE module_visibility SET visible=? WHERE name=?",(int(data.visible),data.name))
            record(c,actor,"visibility:"+data.name+":"+str(data.visible))
        return {"ok":True,"operations_enabled":False}
    @app.get("/api/finance/presets")
    def finance_presets(req:Request):
        who=session(req)
        if "simulate_finance" not in PERMISSIONS[who["role"]]: raise HTTPException(403,"Permission denied")
        return {"fictional":True,"presets":{k:v.model_dump() for k,v in PRESETS.items()}}
    @app.post("/api/finance/simulate")
    def finance_simulate(req:Request,data:Inputs):
        who=session(req)
        if "simulate_finance" not in PERMISSIONS[who["role"]]: raise HTTPException(403,"Permission denied")
        return simulate(data)
    return app
if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description="Local fictional beta")
    parser.add_argument("command",choices=["serve","invite"])
    parser.add_argument("--role",choices=sorted(ROLES),default="viewer")
    parser.add_argument("--db",type=Path,default=default_db())
    args=parser.parse_args()
    if args.command=="invite":
        print(create_invite(args.db,args.role))
    else:
        import uvicorn
        uvicorn.run(create_app(args.db),host="127.0.0.1",port=8765,proxy_headers=False,access_log=False)
