import tempfile,unittest,time
from pathlib import Path
from fastapi.testclient import TestClient
from beta.app import create_app,create_invite,connection,digest,COOKIE,ORIGIN
class BetaTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/"test.sqlite"
        self.app=create_app(self.path)
        self.client=TestClient(self.app,base_url=ORIGIN,client=("127.0.0.1",12345))
    def tearDown(self):
        self.client.close()
        self.temp.cleanup()
    def login(self,role):
        code=create_invite(self.path,role)
        r=self.client.post("/api/login",json={"code":code},headers={"origin":ORIGIN})
        self.assertEqual(r.status_code,200)
        return code,r
    def test_guest(self):
        self.assertEqual(self.client.get("/").status_code,200)
        for p in ("/api/me","/api/modules","/api/review","/api/admin/activity"):
            self.assertEqual(self.client.get(p).status_code,401)
    def test_viewer(self):
        self.login("viewer")
        self.assertEqual(len(self.client.get("/api/modules").json()["modules"]),9)
        self.assertEqual(self.client.get("/api/review").status_code,403)
        self.assertEqual(self.client.get("/api/admin/activity").status_code,403)
    def test_operator(self):
        self.login("operator")
        self.assertEqual(self.client.get("/api/review").status_code,200)
        self.assertEqual(self.client.get("/api/admin/activity").status_code,403)
    def test_admin(self):
        self.login("admin")
        self.assertEqual(self.client.get("/api/admin/activity").status_code,200)
        self.assertEqual(self.client.get("/api/admin/activity").json()["events"][0]["action"],"login")
    def test_single_use_and_cookie(self):
        code,r=self.login("viewer")
        self.assertIn("HttpOnly",r.headers["set-cookie"])
        self.assertIn("SameSite=strict",r.headers["set-cookie"])
        self.assertEqual(self.client.post("/api/login",json={"code":code},headers={"origin":ORIGIN}).status_code,401)
        with connection(self.path) as c:
            self.assertIsNotNone(c.execute("SELECT 1 FROM invites WHERE code_hash=? AND used=1",(digest(code),)).fetchone())
            self.assertIsNone(c.execute("SELECT 1 FROM invites WHERE code_hash=?",(code,)).fetchone())
    def test_logout(self):
        self.login("admin")
        token=self.client.cookies.get(COOKIE)
        self.assertEqual(self.client.post("/api/logout",headers={"origin":ORIGIN}).status_code,200)
        self.client.cookies.set(COOKIE,token)
        self.assertEqual(self.client.get("/api/me").status_code,401)
    def test_expired_invite(self):
        code=create_invite(self.path,"viewer")
        with connection(self.path) as c:c.execute("UPDATE invites SET expires=0")
        self.assertEqual(self.client.post("/api/login",json={"code":code},headers={"origin":ORIGIN}).status_code,401)
    def test_expired_session(self):
        self.login("viewer")
        with connection(self.path) as c:c.execute("UPDATE sessions SET expires=0")
        self.assertEqual(self.client.get("/api/me").status_code,401)
    def test_csrf(self):
        code=create_invite(self.path,"admin")
        self.assertEqual(self.client.post("/api/login",json={"code":code},headers={"origin":"http://evil.invalid"}).status_code,403)
        self.assertEqual(self.client.post("/api/login",json={"code":code}).status_code,403)
        self.assertEqual(self.client.post("/api/login",json={"code":code},headers={"origin":ORIGIN}).status_code,200)
    def test_remote_and_host(self):
        self.assertEqual(self.client.get("/",headers={"host":"evil.invalid"}).status_code,403)
        remote=TestClient(self.app,base_url=ORIGIN,client=("203.0.113.1",12345))
        self.assertEqual(remote.get("/").status_code,403)
        remote.close()
    def test_finance_closed(self):
        self.login("admin")
        self.assertFalse(self.client.get("/api/me").json()["financial_operations_enabled"])
        self.assertTrue(all(not m["operations_enabled"] for m in self.client.get("/api/modules").json()["modules"]))
        for p in ("/api/payments","/api/register","/api/wallet","/api/admin/invite"):
            self.assertEqual(self.client.post(p,headers={"origin":ORIGIN}).status_code,404)
    def test_rate_limit(self):
        for i in range(10):
            self.assertEqual(self.client.post("/api/login",json={"code":"A"*43},headers={"origin":ORIGIN}).status_code,401)
        self.assertEqual(self.client.post("/api/login",json={"code":"A"*43},headers={"origin":ORIGIN}).status_code,429)
    def test_headers(self):
        r=self.client.get("/")
        self.assertEqual(r.headers["cache-control"],"no-store")
        self.assertEqual(r.headers["x-frame-options"],"DENY")
if __name__=="__main__":unittest.main()
