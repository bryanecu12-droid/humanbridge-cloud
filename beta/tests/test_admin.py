import tempfile,unittest
from pathlib import Path
from fastapi.testclient import TestClient
from beta.app import create_app,create_invite,ORIGIN,connection
class AdminTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/"db.sqlite"
        self.app=create_app(self.path)
        self.clients=[]
        self.admin=self.client()
        self.login(self.admin,create_invite(self.path,"admin"))
    def tearDown(self):
        for c in self.clients:c.close()
        self.temp.cleanup()
    def client(self):
        c=TestClient(self.app,base_url=ORIGIN,client=("127.0.0.1",12345))
        self.clients.append(c)
        return c
    def post(self,c,path,data):
        return c.post(path,json=data,headers={"origin":ORIGIN})
    def login(self,c,code):
        self.assertEqual(self.post(c,"/api/login",{"code":code}).status_code,200)
    def invite(self,role="viewer"):
        r=self.post(self.admin,"/api/admin/invitations",{"role":role})
        self.assertEqual(r.status_code,200)
        return r.json()
    def test_invite_and_login(self):
        d=self.invite("operator")
        c=self.client(); self.login(c,d["code"])
        self.assertEqual(c.get("/api/me").json()["role"],"operator")
        overview=self.admin.get("/api/admin/overview").json()
        self.assertTrue(any(x["alias"]==d["alias"] and x["active"] for x in overview["members"]))
        self.assertNotIn(d["code"],str(overview))
    def test_revoke_active(self):
        d=self.invite(); c=self.client(); self.login(c,d["code"])
        self.assertEqual(self.post(self.admin,"/api/admin/revoke",{"alias":d["alias"]}).status_code,200)
        self.assertEqual(c.get("/api/me").status_code,401)
        self.assertEqual(self.admin.get("/api/me").status_code,200)
    def test_revoke_pending(self):
        d=self.invite()
        self.assertEqual(self.post(self.admin,"/api/admin/revoke",{"alias":d["alias"]}).status_code,200)
        self.assertEqual(self.post(self.client(),"/api/login",{"code":d["code"]}).status_code,401)
    def test_no_admin_escalation(self):
        self.assertEqual(self.post(self.admin,"/api/admin/invitations",{"role":"admin"}).status_code,422)
        self.assertEqual(self.post(self.admin,"/api/admin/revoke",{"alias":self.admin.get("/api/me").json()["alias"]}).status_code,422)
    def test_role_boundaries(self):
        for role in ("viewer","operator"):
            c=self.client();self.login(c,self.invite(role)["code"])
            self.assertEqual(c.get("/api/admin/overview").status_code,403)
            for path,data in [("/api/admin/invitations",{"role":"viewer"}),("/api/admin/revoke",{"alias":"demo-viewer-12345678"}),("/api/admin/visibility",{"name":"HumanAI","visible":False})]:
                self.assertEqual(self.post(c,path,data).status_code,403)
    def test_visibility(self):
        d=self.invite();c=self.client();self.login(c,d["code"])
        self.assertEqual(len(c.get("/api/modules").json()["modules"]),9)
        self.assertEqual(self.post(self.admin,"/api/admin/visibility",{"name":"HumanAI","visible":False}).status_code,200)
        self.assertEqual(len(c.get("/api/modules").json()["modules"]),8)
        self.assertEqual(self.post(self.admin,"/api/admin/visibility",{"name":"HumanAI","visible":True}).status_code,200)
        self.assertEqual(len(c.get("/api/modules").json()["modules"]),9)
        self.assertTrue(all(not x["operations_enabled"] for x in c.get("/api/modules").json()["modules"]))
    def test_strict_input_and_origin(self):
        for data in ({"name":"HumanAI","visible":"true"},{"name":"HumanAI","visible":True,"operations_enabled":True},{"name":"unknown","visible":True}):
            self.assertEqual(self.post(self.admin,"/api/admin/visibility",data).status_code,422)
        self.assertEqual(self.admin.post("/api/admin/invitations",json={"role":"viewer"},headers={"origin":"http://evil.invalid"}).status_code,403)
    def test_audit_no_secrets(self):
        d=self.invite()
        events=self.admin.get("/api/admin/activity").json()["events"]
        self.assertTrue(any(e["action"]=="invite_created:"+d["alias"] for e in events))
        self.assertNotIn(d["code"],str(events))
    def test_persistence(self):
        self.post(self.admin,"/api/admin/visibility",{"name":"HumanAI","visible":False})
        create_app(self.path)
        self.assertFalse(any(m["name"]=="HumanAI" for m in self.admin.get("/api/modules").json()["modules"]))
    def test_guest(self):
        c=self.client()
        self.assertEqual(c.get("/api/admin/overview").status_code,401)
        self.assertEqual(self.post(c,"/api/admin/invitations",{"role":"viewer"}).status_code,401)
if __name__=="__main__":unittest.main()
