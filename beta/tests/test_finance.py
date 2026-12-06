import unittest,tempfile,random
from pathlib import Path
from pydantic import ValidationError
from fastapi.testclient import TestClient
from beta.finance import Inputs,simulate,PRESETS
from beta.app import create_app,create_invite,ORIGIN
class FinanceTests(unittest.TestCase):
    def test_base_conservation(self):
        for p in PRESETS.values():
            r=simulate(p)
            for m in r["months"]:
                self.assertEqual(m["client_open"]+m["volume"],m["client_end"]+m["refunds"]+m["payouts"]+m["fee_revenue"])
                self.assertEqual(m["closing_cash"],m["opening_cash"]+m["income"]-m["costs"])
            self.assertEqual(r["summary"]["final_cash"],p.initial_cash+r["summary"]["total_income"]-r["summary"]["total_costs"])
    def test_first_month_settlement(self):
        r=simulate(Inputs(months=2,monthly_volume=10000,fee_bps=400,refund_bps=1000,growth_bps=0))
        self.assertEqual(r["months"][0]["fee_revenue"],0)
        self.assertEqual(r["months"][1]["fee_revenue"],360)
        self.assertEqual(r["months"][1]["payouts"],8640)
    def test_customer_funds_never_cover_losses(self):
        r=simulate(Inputs(initial_cash=0,monthly_volume=100000000,fixed_costs=1000,monthly_subscriptions=0,fee_bps=0,processor_bps=0,months=2))
        self.assertEqual(r["summary"]["final_cash"],-2000)
        self.assertEqual(r["summary"]["first_negative_month"],1)
        self.assertEqual(r["summary"]["peak_funding_gap"],2000)
    def test_full_refund(self):
        r=simulate(Inputs(months=2,monthly_volume=10000,growth_bps=0,refund_bps=10000))
        self.assertEqual(r["months"][1]["refunds"],10000)
        self.assertEqual(r["months"][1]["fee_revenue"],0)
    def test_unpaid_subscriptions(self):
        r=simulate(Inputs(months=1,monthly_subscriptions=4900,subscription_default_bps=10000))
        self.assertEqual(r["months"][0]["subscription_cash"],0)
        self.assertEqual(r["months"][0]["unpaid_subscriptions"],4900)
    def test_reserve_initial_gap(self):
        r=simulate(Inputs(initial_cash=0,fixed_costs=100,reserve_months=3,months=1))
        self.assertEqual(r["summary"]["first_below_reserve"],0)
        self.assertEqual(r["summary"]["reserve_target"],300)
    def test_invalid_inputs(self):
        for kwargs in ({"months":37},{"initial_cash":-1},{"fee_bps":10001},{"fee_bps":"400"},{"growth_bps":-5001},{"real_money":True}):
            with self.assertRaises(ValidationError): Inputs(**kwargs)
    def test_stress_invariants(self):
        rng=random.Random(73)
        for i in range(1000):
            p=Inputs(initial_cash=rng.randrange(10000000),monthly_volume=rng.randrange(10000000),growth_bps=rng.randrange(-5000,5001),fee_bps=rng.randrange(10001),refund_bps=rng.randrange(10001),processor_bps=rng.randrange(10001),monthly_subscriptions=rng.randrange(100000),subscription_default_bps=rng.randrange(10001),fixed_costs=rng.randrange(1000000),months=rng.randrange(1,37))
            r=simulate(p)
            self.assertFalse(r["financial_operations_enabled"])
            for m in r["months"]:
                self.assertEqual(m["client_open"]+m["volume"],m["client_end"]+m["refunds"]+m["payouts"]+m["fee_revenue"])
                self.assertEqual(m["closing_cash"],m["opening_cash"]+m["income"]-m["costs"])
                self.assertGreaterEqual(m["client_end"],0)
            self.assertEqual(r["summary"]["final_cash"],p.initial_cash+r["summary"]["total_income"]-r["summary"]["total_costs"])
    def test_scenarios(self):
        self.assertGreater(simulate(PRESETS["optimistic"])["summary"]["final_cash"],simulate(PRESETS["base"])["summary"]["final_cash"])
        self.assertLess(simulate(PRESETS["adverse"])["summary"]["final_cash"],simulate(PRESETS["base"])["summary"]["final_cash"])
    def test_api_permissions(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"db.sqlite"
            app=create_app(path)
            for role,expected in [(None,401),("viewer",403),("operator",200),("admin",200)]:
                with TestClient(app,base_url=ORIGIN,client=("127.0.0.1",12345)) as c:
                    if role:self.assertEqual(c.post("/api/login",json={"code":create_invite(path,role)},headers={"origin":ORIGIN}).status_code,200)
                    self.assertEqual(c.get("/api/finance/presets").status_code,expected)
                    r=c.post("/api/finance/simulate",json={},headers={"origin":ORIGIN})
                    self.assertEqual(r.status_code,expected)
                    if expected==200:
                        self.assertTrue(r.json()["fictional"])
                        self.assertFalse(r.json()["financial_operations_enabled"])
                        self.assertEqual(c.post("/api/finance/simulate",json={},headers={"origin":"http://evil.invalid"}).status_code,403)
if __name__=="__main__":unittest.main()
