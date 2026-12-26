"""Create the cleaned SQLite analytical model and auditable results.
Run: python analysis.py --data path/to/extracted_zip
"""
from pathlib import Path
from datetime import timedelta
import argparse, json, sqlite3, gzip, shutil
import numpy as np
from contextlib import closing
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent
START = pd.Timestamp("2026-08-03")
LAUNCH = pd.Timestamp("2026-09-28")
END = pd.Timestamp("2026-11-23")
CITIES = {"bengaluru":"Bengaluru","bangalore":"Bengaluru","blr":"Bengaluru",
          "mumbai":"Mumbai","bombay":"Mumbai","gurugram":"Gurugram","gurgaon":"Gurugram",
          "hyderabad":"Hyderabad","hyd":"Hyderabad"}


def clean(data):
    raw = pd.read_csv(data / "orders.csv")
    stores = pd.read_csv(data / "stores.csv")
    customers = pd.read_csv(data / "customers.csv")
    assignment = pd.read_csv(data / "experiment_assignment.csv")
    riders = pd.read_csv(data / "riders.csv")
    costs = json.loads((data / "cost_sheet.json").read_text())
    rider = pd.read_csv(data / "cost_rider_by_hour.csv")
    audit = {"raw_rows":len(raw), "raw_utc_rows":int(raw.created_at.str.endswith("Z").sum()),
             "exact_duplicates":int(raw.duplicated().sum()), "duplicate_rows":int(raw.duplicated("order_id").sum()),
             "raw_test_rows":int(raw.is_test.sum()), "raw_city_spellings":int(raw.city.nunique())}
    d = raw.copy()
    d["raw_city"] = d.city
    d["city"] = d.city.str.strip().str.lower().map(CITIES)
    assert d.city.notna().all()
    audit["raw_city_rows_changed"] = int((d.raw_city != d.city).sum())
    utc = d.created_at.str.endswith("Z")
    assert (utc == d.source_system.eq("legacy_pos")).all()
    # Parse naive app strings as IST; parse explicit Z strings as UTC and shift to IST.
    d["ist"] = pd.to_datetime(d.created_at.where(~utc), format="%Y-%m-%d %H:%M:%S")
    d.loc[utc,"ist"] = pd.to_datetime(d.loc[utc,"created_at"], utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
    assert d.ist.notna().all()
    naive = pd.to_datetime(d.loc[utc,"created_at"], utc=True).dt.tz_localize(None)
    audit["raw_utc_night_class_changed"] = int(((naive.dt.hour < 4) != (d.loc[utc,"ist"].dt.hour < 4)).sum())
    # After city/time normalization, duplicates must agree on all business fields.
    business = [c for c in raw.columns if c not in ("created_at","source_system","city")] + ["city","ist"]
    canonical = d[business].drop_duplicates()
    conflicts = canonical.duplicated("order_id",keep=False)
    assert not conflicts.any(), "Conflicting transactions: investigate rather than keeping an arbitrary record"
    x = d.drop_duplicates("order_id").copy()
    audit["non_exact_duplicates"] = audit["duplicate_rows"] - audit["exact_duplicates"]
    audit["rows_after_dedup"] = len(x)
    audit["dedup_test_rows"] = int(x.is_test.sum())
    audit["dedup_city_spellings"] = int(x.city.nunique())
    x = x.loc[~x.is_test].copy()
    audit["rows_after_test_exclusion"] = len(x)
    audit["cancelled_excluded"] = int(x.status.eq("CANCELLED").sum())
    refunds = x.loc[x.status.eq("REFUNDED")].copy()
    orders = x.loc[x.status.eq("DELIVERED")].copy()
    audit["refund_rows"] = len(refunds)
    assert len(x) == len(orders)+len(refunds)+audit["cancelled_excluded"]
    assert refunds.gmv.lt(0).all()
    assert refunds.order_id.str.endswith("-R").all()
    refunds["parent_id"] = refunds.order_id.str.removesuffix("-R")
    audit["orphan_refunds"] = int((~refunds.parent_id.isin(orders.order_id)).sum())
    assert audit["orphan_refunds"] == 0
    # Attribute refunds to ORIGINAL order city, week and hour, not to event timestamp.
    refund_amount = -refunds.groupby("parent_id").gmv.sum()
    orders["refund"] = orders.order_id.map(refund_amount).fillna(0)
    assert (orders.refund <= orders.gmv + 0.001).all()
    audit["clean_delivered"] = len(orders)
    audit["unallocated_refund_gmv"] = round(float(-refunds.gmv.sum()-orders.refund.sum()), 2)
    assert abs(audit["unallocated_refund_gmv"]) < .01
    assert orders.order_id.is_unique and orders.gmv.gt(0).all()
    assert orders.ist.between(START, END, inclusive="left").all()
    assert orders.delivered_minutes.notna().all()
    assert customers.customer_id.is_unique and assignment.customer_id.is_unique and stores.store_id.is_unique and riders.rider_id.is_unique
    assert set(assignment.customer_id) == set(customers.customer_id)
    assert set(assignment.experiment_group)=={"free_delivery","control"}
    assert pd.to_datetime(assignment.assigned_at).eq(LAUNCH).all()
    assert set(orders.customer_id) <= set(customers.customer_id)
    assert set(orders.rider_id) <= set(riders.rider_id)
    assert orders.city.eq(orders.store_id.map(stores.set_index("store_id").city)).all()
    orders = orders.merge(stores[["store_id","night_enabled"]],on="store_id",validate="many_to_one")
    orders = orders.merge(assignment[["customer_id","experiment_group"]],on="customer_id",validate="many_to_one")
    assert orders.experiment_group.notna().all()
    orders["hour"] = orders.ist.dt.hour
    orders["night"] = orders.hour.lt(4).astype(int)
    orders["hour_band"] = np.where(orders.night.eq(1),"Night","Day")
    orders["date"] = orders.ist.dt.strftime("%Y-%m-%d")
    orders["week"] = ((orders.ist-START).dt.days//7+1).astype(int)
    orders["since_launch"] = orders.ist.ge(LAUNCH).astype(int)
    orders["on_time"] = orders.delivered_minutes.le(orders.promised_minutes).astype(int)
    orders["net_gmv"] = orders.gmv-orders.refund
    orders["net_revenue"] = costs["gross_margin_on_goods"] * (orders.gmv-orders.discount) + orders.delivery_fee
    orders["rider_cost"] = orders.hour.map(rider.set_index("hour").rider_cost_per_order)
    orders["packaging_cost"] = costs["packaging_cost_per_order"]
    orders["variable_cm"] = orders.net_revenue-orders.rider_cost-orders.packaging_cost
    # Calendar scaffold, rather than only observed nights; idle store nights remain a ledger expense.
    enabled = stores.loc[stores.night_enabled,["store_id","city"]]
    dates = pd.DataFrame({"date":[(LAUNCH.date() + timedelta(days=i)).isoformat() for i in range((END.date() - LAUNCH.date()).days)]})
    ledger = enabled.merge(dates,how="cross")
    ledger["week"] = ((pd.to_datetime(ledger.date)-START).dt.days//7+1).astype(int)
    active = orders.loc[orders.night.eq(1)&orders.since_launch.eq(1)]
    assert active.night_enabled.all()
    counts = active.groupby(["store_id","date"]).size().rename("night_orders")
    ledger = ledger.merge(counts,on=["store_id","date"],how="left")
    ledger["night_orders"] = ledger.night_orders.fillna(0).astype(int)
    ledger["store_cost"] = costs["night_store_cost_per_store_per_night_inr"]
    ledger["idle_cost"] = ledger.store_cost.where(ledger.night_orders.eq(0),0)
    allocations = ledger.set_index(["store_id","date"])
    key = pd.MultiIndex.from_frame(orders[["store_id","date"]])
    per_order = allocations.store_cost.div(allocations.night_orders.replace(0,np.nan))
    orders["store_cost"] = per_order.reindex(key).to_numpy()
    orders["store_cost"] = orders.store_cost.where(orders.night.eq(1)&orders.since_launch.eq(1),0).fillna(0)
    orders["cm"] = orders.variable_cm-orders.store_cost
    orders["cm_refund_sensitivity"] = orders.cm - costs["gross_margin_on_goods"]*orders.refund
    assert np.isclose(orders.store_cost.sum()+ledger.idle_cost.sum(),ledger.store_cost.sum())
    audit["enabled_stores"] = len(enabled)
    audit["scheduled_store_nights"] = len(ledger)
    audit["zero_order_store_nights"] = int(ledger.night_orders.eq(0).sum())
    audit["store_cost_total"] = float(ledger.store_cost.sum())
    audit["night_orders_before_launch"] = int((orders.night.eq(1)&orders.since_launch.eq(0)).sum())
    audit["negative_gmv_delivered_after"] = int(orders.gmv.lt(0).sum())
    audit["duplicates_after"] = int(orders.order_id.duplicated().sum())
    audit["unmatched_dimensions"] = 0
    audit["raw_status_counts"] = raw.status.value_counts().to_dict()
    audit["clean_city_counts"] = orders.city.value_counts().to_dict()
    audit["raw_city_counts"] = raw.city.value_counts().to_dict()
    audit["dedup_status_counts"] = d.drop_duplicates("order_id").status.value_counts().to_dict()
    audit["refund_gmv"] = round(float(orders.refund.sum()),2)
    # App calendar UTC boundary is preserved; refund-only events outside END are still linked.
    audit["refund_events_after_window"] = int(refunds.ist.ge(END).sum())
    audit["first_order_ist"] = str(orders.ist.min())
    audit["last_order_ist"] = str(orders.ist.max())
    # Keep the compact analytical columns needed for queries/dashboard (no redundant raw fields).
    keep=["order_id","customer_id","store_id","city","date","week","hour","hour_band","night",
          "since_launch","experiment_group","gmv","discount","delivery_fee","refund","net_gmv",
          "net_revenue","rider_cost","packaging_cost","store_cost","variable_cm","cm","cm_refund_sensitivity","on_time"]
    return orders[keep], ledger, customers.merge(assignment,on="customer_id",validate="one_to_one"), audit


def mean_effect(f,c):
    """Independent assignment-unit means; asymptotic Welch comparison."""
    f=np.asarray(f,dtype=float); c=np.asarray(c,dtype=float)
    diff=f.mean()-c.mean()
    se=np.sqrt(f.var(ddof=1)/len(f)+c.var(ddof=1)/len(c))
    if se==0: return [float(f.mean()),float(c.mean()),float(diff),float(diff),float(diff),1.0 if diff==0 else 0.0]
    p=2*stats.norm.sf(abs(diff/se))
    return [float(f.mean()),float(c.mean()),float(diff),float(diff-1.96*se),float(diff+1.96*se),float(p)]


def ratio_effect(f,c,numer,denom):
    """Cluster delta method for ratio-of-sums; one row per randomized customer."""
    ratios=[]; variances=[]
    for g in (f,c):
        a,b=g[numer].to_numpy(),g[denom].to_numpy()
        r=a.sum()/b.sum()
        influence=(a-r*b)/b.mean()
        ratios.append(float(r));variances.append(influence.var(ddof=1)/len(g))
    diff=ratios[0]-ratios[1]; se=np.sqrt(sum(variances))
    p=2*stats.norm.sf(abs(diff/se)) if se else float(diff==0)
    return [*ratios,diff,diff-1.96*se,diff+1.96*se,float(p)]


def experiment(o, users):
    out={}
    launch=o.query("since_launch==1")
    n=launch.query("night==1")
    agg=n.groupby("customer_id").agg(orders=("order_id","size"),gmv=("gmv","sum"),
                                      cm=("cm","sum"),variable_cm=("variable_cm","sum"))
    u=users[["customer_id","city","experiment_group"]].merge(agg,how="left",on="customer_id").fillna({"orders":0,"gmv":0,"cm":0,"variable_cm":0})
    u["converted"]=u.orders.gt(0).astype(int)
    pre=o.query("since_launch==0").groupby("customer_id").size()
    u["pre_orders"]=u.customer_id.map(pre).fillna(0)
    f=u.query("experiment_group=='free_delivery'");c=u.query("experiment_group=='control'")
    out["assigned"]={"free_delivery":len(f),"control":len(c)}
    out["delivery_fee_check"]=n.groupby("experiment_group").agg(orders=("order_id","size"),mean_fee=("delivery_fee","mean"),zero_fee_share=("delivery_fee", lambda x: float(x.eq(0).mean()))).reset_index().to_dict(orient="records")
    out["sample_ratio_p"]=float(stats.binomtest(len(f),len(u),.5).pvalue)
    tab=pd.crosstab(u.city,u.experiment_group)
    out["city_balance_p"]=float(stats.chi2_contingency(tab)[1])
    out["city_balance"]=tab.to_dict()
    out["pre_order_balance"]=mean_effect(f.pre_orders,c.pre_orders)
    out["metrics"]={}
    for label,field in [("Conversion (fraction)","converted"),("Night orders / assigned user","orders"),("Allocated CM / assigned user","cm"),("Variable CM / assigned user","variable_cm")]:
        out["metrics"][label]=mean_effect(f[field],c[field])
    for label,field in [("AOV (INR)","gmv"),("CM / night order (INR)","cm")]:
        out["metrics"][label]=ratio_effect(f,c,field,"orders")
    out["lift_pct"]=100*(f.orders.mean()/c.orders.mean()-1)

    log_ratio = np.log(f.orders.mean() / c.orders.mean())
    log_se = np.sqrt(
        f.orders.var(ddof=1) / (len(f) * f.orders.mean()**2)
        + c.orders.var(ddof=1) / (len(c) * c.orders.mean()**2)
    )
    out["frequency_lift_ci_pct"] = [
        float(100 * (np.exp(log_ratio - 1.96 * log_se) - 1)),
        float(100 * (np.exp(log_ratio + 1.96 * log_se) - 1))
    ]
    out["weekly"]=[]
    weekly_matrix=n.groupby(["customer_id","week"]).size().unstack(fill_value=0).reindex(index=u.customer_id,columns=range(9,17),fill_value=0).fillna(0)
    groups=u.experiment_group.to_numpy()
    for w in range(9,17):
        effect=mean_effect(weekly_matrix.loc[groups=="free_delivery",w],weekly_matrix.loc[groups=="control",w])
        out["weekly"].append({"week":w,"free":effect[0],"control":effect[1],"difference":effect[2],"ci_low":effect[3],"ci_high":effect[4],"p":effect[5],"lift_pct":100*(effect[0]/effect[1]-1)})
    change=weekly_matrix[16]-weekly_matrix[9]
    out["novelty_change"]=mean_effect(change.loc[groups=="free_delivery"],change.loc[groups=="control"])
    return out


def bonus(o,users):
    p=o.query("since_launch==0 and night==0").groupby("customer_id").size()
    d=o.query("since_launch==1 and night==0").groupby("customer_id").size()
    n=o.query("since_launch==1 and night==1").groupby("customer_id").size()
    u=users[["customer_id"]].copy()
    u["pre_day"]=u.customer_id.map(p).fillna(0)
    u["post_day"]=u.customer_id.map(d).fillna(0)
    u["night_user"]=u.customer_id.isin(n.index)
    u["day_change"]=u.post_day-u.pre_day
    cohort=u.groupby("night_user").agg(users=("customer_id","size"),pre_day_orders=("pre_day","mean"),post_day_orders=("post_day","mean"),change=("day_change","mean")).reset_index()
    # Weekly night demand forecast: compare last-week and trailing-four-week mean using rolling origins.
    y=o.query("since_launch==1 and night==1").groupby("week").size().reindex(range(9,17),fill_value=0).to_numpy()
    methods={"last_week":lambda z: z[-1], "mean_last_4":lambda z: z[-4:].mean()}
    errors={k:np.array([y[i]-fn(y[:i]) for i in range(4,len(y))]) for k,fn in methods.items()}
    maes={k:float(np.abs(v).mean()) for k,v in errors.items()}
    chosen=min(maes,key=maes.get); history=list(y); forecast=[]
    for w in range(17,21):
        prediction=float(methods[chosen](np.asarray(history)))
        forecast.append({"week":w,"forecast":round(prediction,1)})
        history.append(prediction)
    return {"daytime_cohorts":cohort.to_dict(orient="records"),"weekly_actual":[{"week":w,"orders":int(y[w-9])} for w in range(9,17)],
            "backtest_mae":maes,"selected_method":chosen,"forecast":forecast,
            "forecast_warning":"Only eight launch weeks and four rolling-origin errors; forecasts are directional, not reliable prediction intervals."}



def write_database_archive(db, archive):
    """Compress identical database contents reproducibly."""
    with db.open("rb") as src, archive.open("wb") as raw:
        with gzip.GzipFile(
            filename="",
            mode="wb",
            fileobj=raw,
            compresslevel=6,
            mtime=0
        ) as dst:
            shutil.copyfileobj(src, dst)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--data",type=Path,required=True)
    args=parser.parse_args()
    out=ROOT/"outputs";out.mkdir(exist_ok=True)
    o,ledger,u,audit=clean(args.data)
    db=out/"zippto.sqlite"
    if db.exists(): db.unlink()
    with closing(sqlite3.connect(db)) as conn, conn:
        o.to_sql("orders",conn,index=False); ledger.to_sql("store_nights",conn,index=False);u.to_sql("users",conn,index=False)
        pd.DataFrame([{"metric":k,"value":float(v)} for k,v in audit.items() if isinstance(v,(int,float))]).to_sql("audit",conn,index=False)
        conn.executescript("CREATE UNIQUE INDEX idx_order_id ON orders(order_id); CREATE INDEX idx_filter ON orders(since_launch,city,week,night,experiment_group); CREATE INDEX idx_customer ON orders(customer_id);")
        answers={}
        for file in sorted((ROOT/"sql").glob("q*.sql")):
            answer=pd.read_sql_query(file.read_text(),conn)
            answer.to_csv(out/(file.stem+".csv"),index=False)
            answers[file.stem]=answer.astype(object).where(pd.notna(answer),None).to_dict(orient="records")
        city_hour=pd.read_sql_query((ROOT/"sql"/"unit_economics.sql").read_text(),conn)
        city_hour.to_csv(out/"unit_economics.csv",index=False)
    for name,obj in [("audit",audit),("answers",answers),("experiment",experiment(o,u)),("bonus",bonus(o,u))]:
        (out/(name+".json")).write_text(json.dumps(obj,indent=2,allow_nan=False,default=lambda x:x.item() if hasattr(x,"item") else str(x)))
    write_database_archive(db, out/"zippto.sqlite.gz")
    print(json.dumps(audit,indent=2,default=str))
    print("Answers:",json.dumps(answers,indent=2,default=str))

if __name__=="__main__":main()
