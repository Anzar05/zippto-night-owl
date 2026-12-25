"""Zippto Night Owl | Streamlit dashboard."""
import json
from pathlib import Path
import sqlite3
import pandas as pd
from dashboard_charts import city_chart, weekly_chart, hourly_chart
import streamlit as st
from dashboard_data import database,load_slice,kpis,drill

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"outputs"
st.set_page_config(page_title="Zippto Night Owl",page_icon="🌙",layout="wide",initial_sidebar_state="expanded")
st.title("Zippto Night Owl")
st.caption("Night delivery • 28 Sep–22 Nov 2026 • IST • delivered orders only")

@st.cache_resource
def db_file(): return database()
@st.cache_data
def cached_slice(cities,bands,weeks,groups): return load_slice(db_file(),cities,bands,weeks,groups)
@st.cache_data
def get_json(name): return json.loads((OUT/f"{name}.json").read_text())
def money(v): return "—" if v is None else f"₹{v:,.2f}"
def pct(v): return "—" if v is None else f"{v:.2f}%"

with st.sidebar:
    st.header("Filters")
    cities=st.multiselect("City",["Bengaluru","Mumbai","Gurugram","Hyderabad"],default=["Bengaluru","Mumbai","Gurugram","Hyderabad"])
    bands=st.multiselect("Hour band",["Night","Day"],default=["Night","Day"])
    weeks=st.slider("Study week",(9),(16),(9,16))
    groups=st.multiselect("Assigned group",["free_delivery","control"],default=["free_delivery","control"])
    st.info("Night: 00:00–03:59 IST. Week 9 begins 28 Sep. Repeat: customers with 2+ selected orders / customers with ≥1 selected order.")
orders,idle=cached_slice(tuple(cities),tuple(bands),tuple(range(weeks[0],weeks[1]+1)),tuple(groups))
k=kpis(orders,idle)
tabs=st.tabs(["Overview","Unit economics","Experiment","12 answers","Data quality","Bonus / Ask data"])

with tabs[0]:
    if not k["orders"]: st.warning("No delivered orders match the filters. Change your selection.")
    for cols,items in [(st.columns(4),[("Orders",f'{k["orders"]:,}'),("Gross GMV",money(k["gmv"])),("Average order value",money(k["aov"])),("Contribution / order",money(k["cm_per_order"]))]),(st.columns(3),[("Repeat rate",pct(k["repeat_pct"])),("On-time delivery",pct(k["on_time_pct"])),("Net GMV",money(k["net_gmv"]))])]:
        for c,(label,val) in zip(cols,items):c.metric(label,val)
    if k["orders"]:
        a,b=st.columns(2)
        with a:
            st.subheader("Orders by city")
            st.altair_chart(city_chart(orders), width="stretch")
        with b:
            st.subheader("Orders by week")
            st.altair_chart(weekly_chart(orders, weeks, bands), width="stretch")
        st.subheader("Hourly demand (IST)")
        st.altair_chart(hourly_chart(orders), width="stretch")
        dimension=st.selectbox("Drill-down",["city","week","hour","experiment_group","hour_band"])
        second=st.selectbox("Secondary breakdown",["None"]+[x for x in ["city","week","hour","experiment_group","hour_band"] if x!=dimension])
        detail=drill(orders,idle,dimension,None if second=="None" else second)
        st.dataframe(detail,hide_index=True,width="stretch")
        st.download_button("Export filtered breakdown",detail.to_csv(index=False),"zippto_filtered.csv","text/csv")
    st.caption("KPIs and drill-down respond to all sidebar filters. On-time = delivered minutes ≤ promised minutes.")

with tabs[1]:
    st.subheader("Contribution margin build-up")
    if k["orders"]:
        build=pd.DataFrame({"Component":["Goods margin after discount","Delivery fee","Rider cost","Packaging","Night store cost","Contribution"],
            "INR":[orders.net_revenue.sum()-orders.delivery_fee.sum(),orders.delivery_fee.sum(),-orders.rider_cost.sum(),-orders.packaging_cost.sum(),-orders.store_cost.sum()-idle.idle_cost.sum(),k["cm_total"]]})
        st.bar_chart(build.set_index("Component"))
        st.dataframe(build,hide_index=True,width="stretch")
        st.dataframe(drill(orders,idle,"city","hour_band"),hide_index=True,width="stretch")
    st.caption("Cost sheet: revenue = 22% × (GMV − discount) + delivery fee. Rider rates depend on IST hour. All enabled store-nights appear in the calendar ledger; idle costs are not divided by zero. For a hypothetical idle night, group shares allocate common cost proportionally to assigned users; individual-hour allocation is undefined. Actual dataset: no idle store-nights.")

with tabs[2]:
    st.subheader("Free delivery experiment · fixed full launch cohort")
    e=get_json("experiment")
    st.caption("Full randomized assignment cohort, not sidebar-filtered. User-level ITT estimates, including zero-order users.")
    st.metric("Night orders / assigned user lift",f'{e["lift_pct"]:.2f}%')
    low, high = e["frequency_lift_ci_pct"]
    st.caption(f"Relative frequency lift 95% CI: {low:.2f}% to {high:.2f}% (customer-level delta method).")
    st.write("Sample-ratio p-value:",round(e["sample_ratio_p"],4)," | City balance p-value:",round(e["city_balance_p"],4))
    metric=pd.DataFrame.from_dict(e["metrics"],orient="index",columns=["Free delivery","Control","Difference","95% CI low","95% CI high","p-value"])
    st.dataframe(metric, width="stretch")
    weekly=pd.DataFrame(e["weekly"]).set_index("week")
    st.line_chart(weekly[["free","control"]])
    st.line_chart(weekly[["difference","ci_low","ci_high"]])
    st.dataframe(weekly,width="stretch")
    st.write("Delivery-fee implementation check",pd.DataFrame(e["delivery_fee_check"]))
    st.caption("Conversion is at least one delivered night order per assigned user. AOV and CM/order use a customer-clustered ratio delta method; margin/user includes realized allocation of common costs and is not a direct estimate of changing the network's fixed cost.")

with tabs[3]:
    st.subheader("Official answer table · full study")
    answers=get_json("answers")
    questions=["Clean delivered orders","Ranked net GMV by city","Night share","AOV night vs day","On-time delivery","Contribution margin per order","Worst city night margin","Night repeat rate","Refund rate","Duplicate rows removed","Raw UTC timestamp rows","Experiment lift"]
    for i,label in enumerate(questions,1):
        q=f"q{i:02}"
        with st.expander(f"{i}. {label}",expanded=i in (1,6,12)):
            st.dataframe(pd.DataFrame(answers[q]),hide_index=True,width="stretch")
            st.code((ROOT/"sql"/f"{q}.sql").read_text(),language="sql")

with tabs[4]:
    st.subheader("Cleaning audit")
    audit=get_json("audit")
    flow=pd.DataFrame({"Stage":["Raw rows","Unique transaction IDs","After test exclusion","Delivered orders"],"Rows":[audit["raw_rows"],audit["rows_after_dedup"],audit["rows_after_test_exclusion"],audit["clean_delivered"]]})
    st.bar_chart(flow.set_index("Stage"))
    st.dataframe(pd.DataFrame([(key,str(val)) for key,val in audit.items() if not isinstance(val,dict)],columns=["Check","Value"]),hide_index=True,width="stretch")
    st.caption("Refund events are linked back to delivered parents; cancelled and test transactions do not enter delivered-order KPIs.")

with tabs[5]:
    st.subheader("Bonus analysis")
    b=get_json("bonus")
    st.dataframe(pd.DataFrame(b["daytime_cohorts"]),hide_index=True,width="stretch")
    st.caption("Night vs non-night user comparison is descriptive, not causal: cohorts are defined after launch.")
    forecast=pd.concat([pd.DataFrame(b["weekly_actual"]).set_index("week"),pd.DataFrame(b["forecast"]).set_index("week")]).sort_index()
    st.line_chart(forecast)
    st.write(b["forecast_warning"])
    st.write("Backtest MAE",b["backtest_mae"])
    st.subheader("Ask the data")
    st.caption("Deterministic query assistant covering the 12 official questions. No external AI API; unsupported questions are not guessed.")
    question=st.chat_input("Ask about night share, margin, repeat rate, experiment...")
    lookup={"clean":"q01","delivered orders":"q01","net gmv":"q02","share":"q03","aov":"q04","average order":"q04","on-time":"q05","on time":"q05","worst city":"q07","negative city":"q07","margin":"q06","repeat":"q08","refund":"q09","duplicate":"q10","utc":"q11","experiment":"q12","lift":"q12"}
    if question:
        with st.chat_message("user"):st.write(question)
        with st.chat_message("assistant"):
            match=next((v for word,v in lookup.items() if word in question.lower()),None)
            if match:
                st.dataframe(pd.DataFrame(get_json("answers")[match]),hide_index=True)
                st.code((ROOT/"sql"/f"{match}.sql").read_text(),language="sql")
            else:st.write("I can answer the 12 official questions. Try “refund rate”, “worst city”, or “experiment lift”.")
