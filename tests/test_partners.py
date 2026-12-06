import os, unittest
from unittest.mock import patch
os.environ.pop("HB_DEMO_DATABASE_URL",None)
from fastapi.testclient import TestClient
import service
import integration
class PartnersTests(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(service.app)
    def test_page(self):
        r=self.client.get("/partners")
        self.assertEqual(r.status_code,200)
        self.assertIn("Directorio de demostración",r.text)
    def test_db_failure(self):
        with patch.object(service,"snapshot",return_value=None):
            self.assertEqual(self.client.get("/api/v1/demo/partners").status_code,503)
    def test_directory(self):
        fixture={"partners":[{"id":"demo","category":"legal","title":"Ficticio","scope":"Example"}]}
        with patch.object(service,"snapshot",return_value=fixture):
            r=self.client.get("/api/v1/demo/partners")
        self.assertEqual(r.status_code,200)
        self.assertTrue(r.json()["fictional"])
        self.assertFalse(r.json()["commercial_enabled"])
        self.assertEqual(r.json()["partners"],fixture["partners"])
    def test_hidden(self):
        with patch.object(service,"HIDDEN",frozenset({"business"})):
            self.assertEqual(self.client.get("/partners").status_code,403)
            self.assertEqual(self.client.get("/api/v1/demo/partners").status_code,403)
    def test_no_write(self):
        self.assertEqual(self.client.post("/api/v1/demo/partners",json={"name":"Test"}).status_code,405)
    def test_unavailable_configuration(self):
        with patch.dict(os.environ,{"HB_DEMO_DATABASE_URL":"postgresql://wrong@evil.invalid/humanbridge"}),patch.object(integration,"_expires",0),patch.object(integration,"_cached",None),patch.object(integration.psycopg,"connect") as connect:
            self.assertIsNone(integration.snapshot())
            connect.assert_not_called()
    def test_existing_health(self):
        self.assertEqual(self.client.get("/health").json()["version"],"6.7")
        self.assertFalse(self.client.get("/health").json()["financial_operations_enabled"])
if __name__=="__main__": unittest.main()
