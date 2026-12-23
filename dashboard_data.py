"""Filter-aware data access shared by the dashboard and verification tests."""
from pathlib import Path
import sqlite3
import gzip
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from contextlib import closing
import pandas as pd

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"outputs"


def database():
    db=OUT/"zippto.sqlite"
    if not db.exists():
        # The bundled model supports offline startup. If contest rules prohibit
        # redistributing processed records, omit it and rebuild from the official ZIP.
        compressed=OUT/"zippto.sqlite.gz"
        if compressed.exists():
            temp=db.with_suffix(".sqlite.tmp")
            with gzip.open(compressed,"rb") as src, temp.open("wb") as dst:
                shutil.copyfileobj(src,dst)
            temp.replace(db)
        else:
            url="https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip"
            names=["orders.csv","stores.csv","customers.csv","riders.csv","experiment_assignment.csv","cost_sheet.json","cost_rider_by_hour.csv"]
            with tempfile.TemporaryDirectory() as folder:
                base=Path(folder)
                with urllib.request.urlopen(url,timeout=60) as response, (base/"source.zip").open("wb") as destination:
                    shutil.copyfileobj(response,destination)
                with zipfile.ZipFile(base/"source.zip") as archive:
                    for name in names:
                        with archive.open(name) as src, (base/name).open("wb") as dst:
                            shutil.copyfileobj(src,dst)
                subprocess.run([sys.executable,str(ROOT/"analysis.py"),"--data",str(base)],check=True)

    return db


def selection(cities,bands,weeks,groups):
    values=[]; predicates=["since_launch=1"]
    for column,selected in [("city",cities),("hour_band",bands),("week",weeks),("experiment_group",groups)]:
        selected=list(selected)
        if not selected:return "0",[]
        predicates.append(f"{column} IN ({','.join('?' for _ in selected)})"); values.extend(selected)
    return " AND ".join(predicates),values


def load_slice(db,cities,bands,weeks,groups):
    where,params=selection(cities,bands,weeks,groups)
    fields="customer_id,city,week,hour,hour_band,experiment_group,gmv,refund,net_gmv,net_revenue,discount,delivery_fee,rider_cost,packaging_cost,store_cost,cm,on_time"
    with closing(sqlite3.connect(db)) as conn, conn:
        orders=pd.read_sql_query("SELECT "+fields+" FROM orders WHERE "+where,conn,params=params)
        # Zero-volume nights are a distinct ledger; no artificial orders in denominator.
        idle=pd.read_sql_query("SELECT city,week,SUM(idle_cost) AS idle_cost FROM store_nights GROUP BY city,week",conn)
        shares=pd.read_sql_query("SELECT experiment_group,COUNT(*) AS n FROM users GROUP BY experiment_group",conn)
    idle=idle.loc[idle.city.isin(cities)&idle.week.isin(weeks)].copy()
    share=shares.loc[shares.experiment_group.isin(groups),"n"].sum()/shares.n.sum()
    idle["idle_cost"]*=share if "Night" in bands else 0
    return orders,idle


def kpis(orders,idle):
    n=len(orders)
    counts=orders.groupby("customer_id").size()
    return {"orders":n,"gmv":float(orders.gmv.sum()),"net_gmv":float(orders.net_gmv.sum()),
            "aov":float(orders.gmv.mean()) if n else None,
            "cm_total":float(orders.cm.sum()-idle.idle_cost.sum()),
            "cm_per_order":float((orders.cm.sum()-idle.idle_cost.sum())/n) if n else None,
            "repeat_pct":float(100*counts.ge(2).mean()) if n else None,
            "on_time_pct":float(100*orders.on_time.mean()) if n else None,
            "refund_pct":float(100*orders.refund.sum()/orders.gmv.sum()) if n else None}


def drill(orders,idle,dimension,second=None):
    keys=[dimension]+([second] if second else [])
    agg=orders.groupby(keys,dropna=False).agg(orders=("gmv","size"),gmv=("gmv","sum"),net_gmv=("net_gmv","sum"),
        revenue=("net_revenue","sum"),rider=("rider_cost","sum"),packaging=("packaging_cost","sum"),
        store=("store_cost","sum"),total_cm=("cm","sum"),on_time=("on_time","mean")).reset_index()
    # For observed dataset there are no idle nights. For hypothetical empty store-nights,
    # use a separate line in the ledger; allocation across individual hours is undefined.
    if idle.idle_cost.sum():
        if set(keys)<={"city","week","hour_band"}:
            x=idle.assign(hour_band="Night").groupby(keys).idle_cost.sum().reset_index()
            agg=agg.merge(x,on=keys,how="outer").fillna(0)
            agg["store"]+=agg.idle_cost;agg["total_cm"]-=agg.idle_cost
    agg["aov"]=agg.gmv/agg.orders.where(agg.orders.ne(0))
    agg["cm_per_order"]=agg.total_cm/agg.orders.where(agg.orders.ne(0))
    agg["on_time_pct"]=100*agg.on_time
    return agg
