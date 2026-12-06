import os,unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
import service
from compliance import GATES,public_status
class ComplianceTests(unittest.TestCase):
    def setUp(self): self.client=TestClient(service.app)
    def test_all_closed(self):
        self.assertEqual(len(GATES),12)
        self.assertTrue(all(v is False for v in GATES.values()))
        with patch.dict(os.environ,{"ENABLE_PAYMENTS":"true","ENABLE_REGISTRATION":"true","ENABLE_TRADING":"true"}):
            self.assertTrue(all(v is False for v in public_status()["gates"].values()))
    def test_immutable(self):
        with self.assertRaises(TypeError): GATES["payments"]=True
    def test_public_status(self):
        r=self.client.get("/api/v1/compliance/status")
        self.assertEqual(r.status_code,200)
        self.assertFalse(r.json()["legal_approval"])
        self.assertFalse(r.json()["independent_audit_completed"])
        self.assertNotIn("risk_register",r.text)
        self.assertNotIn("hb_internal",r.text)
    def test_page(self):
        r=self.client.get("/transparency")
        self.assertEqual(r.status_code,200)
        self.assertIn("Confianza desde el",r.text)
    def test_write_methods(self):
        for method in ("POST","PUT","PATCH","DELETE","OPTIONS"):
            self.assertEqual(self.client.request(method,"/api/v1/compliance/status").status_code,405)
    def test_sensitive_routes_absent(self):
        for path in ("/admin","/register","/api/v1/payments","/api/v1/wallet","/api/v1/internal","/docs","/openapi.json"):
            self.assertEqual(self.client.get(path).status_code,404)
    def test_direct_html_blocked(self):
        for path in ("/static/partners.html","/static/guide.html","/static/token.html","/static/transparency.html"):
            self.assertEqual(self.client.get(path).status_code,404)
        self.assertEqual(self.client.get("/static/transparency.js").status_code,200)
    def test_host_rejected(self):
        self.assertEqual(self.client.get("/health",headers={"host":"untrusted.invalid"}).status_code,400)
    def test_security_headers(self):
        r=self.client.get("/transparency")
        self.assertIn("form-action 'none'",r.headers["content-security-policy"])
        self.assertEqual(r.headers["x-frame-options"],"DENY")
        self.assertEqual(r.headers["cache-control"],"no-store")
    def test_catalogue_stays_informational(self):
        r=self.client.get("/api/v1/catalog")
        self.assertFalse(r.json()["financial_operations_enabled"])
        for m in r.json()["modules"]: self.assertFalse(m["operations_enabled"])
if __name__=="__main__": unittest.main()
