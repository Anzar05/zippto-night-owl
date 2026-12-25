"""Reconciliation tests using the generated model, run from repository root."""
import json, sqlite3, unittest
from pathlib import Path
from contextlib import closing
import pandas as pd
from dashboard_data import database,load_slice,kpis,drill

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"outputs"
CITIES=["Bengaluru","Mumbai","Gurugram","Hyderabad"]
GROUPS=["free_delivery","control"]

class TestProject(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=database()
        cls.audit=json.loads((OUT/"audit.json").read_text())
        cls.answers=json.loads((OUT/"answers.json").read_text())
        cls.o,cls.idle=load_slice(cls.db,CITIES,["Night","Day"],range(9,17),GROUPS)
        cls.n=cls.o.query("hour_band=='Night'")
        cls.d=cls.o.query("hour_band=='Day'")

    def test_cleaning_reconciles(self):
        a=self.audit
        self.assertEqual(a["raw_rows"]-a["duplicate_rows"],a["rows_after_dedup"])
        self.assertEqual(a["rows_after_dedup"]-a["dedup_test_rows"],a["rows_after_test_exclusion"])
        self.assertEqual(a["rows_after_test_exclusion"]-a["cancelled_excluded"]-a["refund_rows"],a["clean_delivered"])
        self.assertEqual(a["duplicates_after"],0)
        self.assertEqual(a["orphan_refunds"],0)

    def test_01_and_02(self):
        with closing(sqlite3.connect(self.db)) as c, c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM orders").fetchone()[0],self.answers["q01"][0]["delivered_orders"])
        results=self.o.groupby("city").net_gmv.sum().sort_values(ascending=False)
        self.assertEqual(list(results.index),[r["city"] for r in self.answers["q02"]])
        for r in self.answers["q02"]:self.assertAlmostEqual(results[r["city"]],r["net_gmv_inr"],places=2)

    def test_03_04_05_06_09(self):
        self.assertAlmostEqual(100*len(self.n)/len(self.o),self.answers["q03"][0]["night_share_pct"],places=4)
        for i,f in enumerate([self.n,self.d]):
            self.assertAlmostEqual(f.gmv.mean(),self.answers["q04"][i]["aov_inr"],delta=.0051)
            self.assertAlmostEqual(100*f.on_time.mean(),self.answers["q05"][i]["on_time_pct"],places=4)
            # Independent recomputation from cost primitives, using IST hourly rates.
            rider=f.hour.map(lambda h:58 if h<4 else 42 if h<6 or h>=22 else 34)
            cm=.22*(f.gmv-f.discount)+f.delivery_fee-rider-7-f.store_cost
            self.assertAlmostEqual((cm.sum()-(self.idle.idle_cost.sum() if i==0 else 0))/len(f),self.answers["q06"][i]["cm_per_order"],delta=.0051)
            self.assertAlmostEqual(100*f.refund.sum()/f.gmv.sum(),self.answers["q09"][i]["refund_pct"],places=4)

    def test_07_08(self):
        self.assertEqual(self.n.groupby("city").cm.mean().idxmin(),self.answers["q07"][0]["city"])
        counts=self.n.groupby("customer_id").size()
        self.assertAlmostEqual(100*counts.ge(2).mean(),self.answers["q08"][0]["repeat_pct"],places=4)

    def test_10_11_12(self):
        self.assertEqual(self.audit["duplicate_rows"],self.answers["q10"][0]["duplicate_rows_removed"])
        self.assertEqual(self.audit["raw_utc_rows"],self.answers["q11"][0]["raw_utc_rows"])
        with closing(sqlite3.connect(self.db)) as c, c:users=pd.read_sql_query("SELECT customer_id,experiment_group FROM users",c)
        for r in self.answers["q12"]:
            g=r["experiment_group"]; assigned=len(users.query("experiment_group==@g"))
            self.assertEqual(assigned,r["assigned_users"])
            self.assertEqual(len(self.n.query("experiment_group==@g")),r["night_orders"])
            self.assertAlmostEqual(r["night_orders"]/assigned,r["orders_per_user"],places=6)

    def test_calendar_reconciles_and_zero_cost(self):
        with closing(sqlite3.connect(self.db)) as c, c:ledger=pd.read_sql_query("SELECT * FROM store_nights",c)
        self.assertEqual(len(ledger),16*56)
        self.assertAlmostEqual(ledger.store_cost.sum(),self.o.store_cost.sum()+ledger.idle_cost.sum(),places=4)
        self.assertAlmostEqual(ledger.store_cost.sum(),16*56*2300)
        artificial=self.idle.copy();artificial.loc[artificial.index[0],"idle_cost"]=2300
        self.assertAlmostEqual(kpis(self.o,artificial)["cm_total"],kpis(self.o,self.idle)["cm_total"]-2300,places=4)

    def test_filter_and_drill(self):
        o,idle=load_slice(self.db,["Hyderabad"],["Night"],[9],["control"])
        self.assertTrue(o.city.eq("Hyderabad").all() and o.hour_band.eq("Night").all() and o.week.eq(9).all() and o.experiment_group.eq("control").all())
        self.assertGreater(len(o),0)
        self.assertAlmostEqual(drill(o,idle,"hour").total_cm.sum(),kpis(o,idle)["cm_total"],places=5)
        empty,ledger=load_slice(self.db,[],["Night"],[9],["control"])
        self.assertEqual(kpis(empty,ledger)["orders"],0)
        self.assertIsNone(kpis(empty,ledger)["cm_per_order"])

    def test_experiment_and_forecast(self):
        e=json.loads((OUT/"experiment.json").read_text())
        self.assertAlmostEqual(e["lift_pct"],self.answers["q12"][0]["lift_pct"],places=4)
        self.assertEqual(sum(e["assigned"].values()),42000)
        self.assertEqual(len(e["weekly"]),8)
        self.assertEqual(len(json.loads((OUT/"bonus.json").read_text())["forecast"]),4)

    def test_frequency_lift_interval(self):
        import math

        with closing(sqlite3.connect(self.db)) as conn:
            users = pd.read_sql_query(
                "SELECT customer_id, experiment_group FROM users", conn
            )

        users["orders"] = users.customer_id.map(
            self.n.groupby("customer_id").size()
        ).fillna(0)

        f = users.loc[users.experiment_group.eq("free_delivery"), "orders"]
        c = users.loc[users.experiment_group.eq("control"), "orders"]

        ratio = f.mean() / c.mean()
        se = math.sqrt(
            f.var(ddof=1) / (len(f) * f.mean()**2)
            + c.var(ddof=1) / (len(c) * c.mean()**2)
        )

        e = json.loads((OUT/"experiment.json").read_text())
        low, high = e["frequency_lift_ci_pct"]

        self.assertAlmostEqual(low, 100*(ratio*math.exp(-1.96*se)-1), places=6)
        self.assertAlmostEqual(high, 100*(ratio*math.exp(1.96*se)-1), places=6)
        self.assertTrue(low < e["lift_pct"] < high)

if __name__=="__main__": unittest.main()
