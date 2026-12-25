"""Render the submission PDF directly from outputs and SQL."""
from pathlib import Path
import json, html, math
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Preformatted, KeepTogether
from reportlab.lib.units import mm

ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/"outputs"
A=json.loads((OUT/"audit.json").read_text())
Q=json.loads((OUT/"answers.json").read_text())
E=json.loads((OUT/"experiment.json").read_text())
B=json.loads((OUT/"bonus.json").read_text())
U=pd.read_csv(OUT/"unit_economics.csv")
navy=colors.HexColor("#172B43"); teal=colors.HexColor("#067D77"); ink=colors.HexColor("#273A4C"); muted=colors.HexColor("#526779"); light=colors.HexColor("#E8F0F2")
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name="BodyX",fontName="Helvetica",fontSize=10.1,leading=14,textColor=ink,spaceAfter=7))
styles.add(ParagraphStyle(name="HeadX",fontName="Helvetica-Bold",fontSize=23,leading=27,textColor=navy,spaceAfter=12))
styles.add(ParagraphStyle(name="SubX",fontName="Helvetica-Bold",fontSize=13,leading=17,textColor=teal,spaceBefore=8,spaceAfter=6))
styles.add(ParagraphStyle(name="SmallX",fontName="Helvetica",fontSize=8.8,leading=11.8,textColor=muted,spaceAfter=5))
styles.add(ParagraphStyle(name="TableX",fontName="Helvetica",fontSize=9,leading=12,textColor=ink))
styles.add(ParagraphStyle(name="TableH",fontName="Helvetica-Bold",fontSize=9,leading=12,textColor=colors.white))
styles.add(ParagraphStyle(name="CodeX",fontName="Courier",fontSize=8.0,leading=10.0,textColor=navy))
S=[]
def p(t,style="BodyX"):S.append(Paragraph(t,styles[style]))
def title(t,small=None):
    if small:p(small,"SmallX")
    p(t,"HeadX")
def sub(t):p(t,"SubX")
def table(headers,rows,widths):
    data=[[Paragraph(html.escape(str(v)),styles["TableH"]) for v in headers]]
    for r in rows:data.append([Paragraph(html.escape(str(v)),styles["TableX"]) for v in r])
    t=Table(data,colWidths=[x*mm for x in widths],repeatRows=1,hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),navy),("VALIGN",(0,0),(-1,-1),"TOP"),
                          ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,light]),("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6),("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6)]))
    S.append(t);S.append(Spacer(1,8))
def page():S.append(PageBreak())
def money(v):return f"{v:,.2f}"
def footer(c,d):
    c.setStrokeColor(light);c.line(16*mm,17*mm,194*mm,17*mm)
    c.setFont("Helvetica",8);c.setFillColor(muted);c.drawString(16*mm,11*mm,"ZIPPTO NIGHT OWL | INDIA AI OPEN | ANALYSIS REPORT")
    c.drawRightString(194*mm,11*mm,str(d.page))

# Page 1: one-page CFO memo
title("Keep nights targeted. Stop the blanket subsidy.","CFO MEMO  /  23 DECEMBER 2026  /  ZIPPTO NIGHT OWL")
p("<b>Decision:</b> Do not expand the current midnight delivery model or blanket free delivery. Keep a tightly monitored pilot in Bengaluru and Mumbai, test narrower hours / store coverage and a targeted fee incentive. Prioritize a pause or redesign in Gurugram and Hyderabad, subject to a pre-agreed pilot evaluation.")
sub("Three pieces of evidence")
night=Q["q06"][0];day=Q["q06"][1]
table(["Evidence","Business implication"],[
 (f"Night margin INR {night['cm_per_order']:.2f}/order vs day INR {day['cm_per_order']:.2f}.","Night variable contribution is positive, but scheduled store overhead turns the channel negative."),
 (f"Night repeat rate {Q['q08'][0]['repeat_pct']:.2f}%; on-time {Q['q05'][0]['on_time_pct']:.2f}%.","Demand and service quality are real. Repeat behavior does not establish incremental daytime demand or long-term retained profit."),
 (f"Free delivery frequency lift {E['lift_pct']:.2f}%; allocated margin/user difference INR {E['metrics']['Allocated CM / assigned user'][2]:.2f}.","More orders do not equal more profit; the initial frequency advantage fades by week 16.")
],[78,100])
sub("Economics and action")
night_total=U.loc[U.hour_band.eq("Night"),"total_cm"].sum()
variable_per_order = (night["net_revenue"] - night["rider_cost"] - night["packaging_cost"]) / night["orders"]
break_even_orders = math.ceil(night["store_cost"] / variable_per_order)
required_growth = 100 * (break_even_orders / night["orders"] - 1)
p(f"Break-even scenario: at the current average variable contribution of INR {variable_per_order:.2f}, approximately {break_even_orders:,} night orders are required to cover scheduled store costs ({required_growth:.1f}% above observed demand). This assumes unchanged prices, cost and order mix.")
p(f"The eight-week night channel lost about <b>INR {abs(night_total):,.0f}</b> in contribution after INR {A['store_cost_total']:,.0f} of store-night expense. Bengaluru is closest to break-even (INR -1.77/order); Hyderabad is worst (INR -52.14/order).")
p("Pilot one city/store configuration at a time. Track contribution per assigned user, refund-adjusted contribution, incremental orders and on-time service. Use randomized or staggered tests of pricing and narrower coverage; stop if contribution remains negative.")
sub("Risks and guardrails")
p("Shared store costs are fixed in this dataset, so changing coverage needs separate operational validation. Eight weeks may not capture seasonality or long-term habit. The experiment measures assigned users, not exposure or checkout attempts. Night user cohorts are self-selected. Monitor customer experience and cross-period demand before shutting stores.")
p("<b>Source:</b> official Zippto Night Owl v1.1 dataset; launch 28 Sep 2026, observed through 22 Nov 2026. All times IST. INR unless noted.","SmallX")
page()

title("Data quality and lineage","M1 / CLEANING AUDIT")
p("The raw table contains order transactions, cancellation events and negative refund events. It is not a delivered-order fact table. Normalization happens before deduplication, ensuring different source representations of the same transaction agree.")
table(["Issue / step","Rows affected / before","Fix and verified after"],[
 ("Raw input",f"{A['raw_rows']:,} rows","Start with all records, preserving raw counts."),
 ("UTC and IST mixture",f"{A['raw_utc_rows']:,} UTC raw rows",f"Z suffix + legacy_pos check; localize app as IST, convert UTC +05:30. {A['raw_utc_night_class_changed']:,} raw UTC rows change night flag."),
 ("City aliases",f"{A['raw_city_spellings']} labels; {A['raw_city_rows_changed']:,} changed","Trim/casefold; Bangalore/BLR -> Bengaluru, Bombay -> Mumbai, Gurgaon -> Gurugram, Hyd -> Hyderabad; 4 canonical cities."),
 ("Duplicate transaction IDs",f"{A['duplicate_rows']:,} ({A['exact_duplicates']:,} exact; {A['non_exact_duplicates']:,} non-exact)",f"Confirm normalized business fields agree; keep one transaction ID. Remaining {A['rows_after_dedup']:,}; 0 duplicate IDs."),
 ("Test orders",f"{A['raw_test_rows']:,} raw; {A['dedup_test_rows']:,} unique",f"Exclude is_test=True after dedup: {A['rows_after_test_exclusion']:,} rows."),
 ("Cancelled transactions",f"{A['cancelled_excluded']:,} unique non-test","Exclude from delivered metrics."),
 ("Refund events",f"{A['refund_rows']:,} unique; INR {A['refund_gmv']:,.2f}",f"Strip -R suffix, aggregate positive refund magnitude by original order; {A['orphan_refunds']} unmatched. {A['refund_events_after_window']} events after end still linked to original orders."),
 ("Delivered fact",f"{A['clean_delivered']:,} rows","One row per order; no negative delivered GMV, no unmatched dimensions; no missing delivery times.")
],[42,46,90])
p("Raw count identity: 340,249 - 3,702 - 900 - 8,661 - 10,005 = 316,981. Refund amounts are retained in their parent orders rather than lost. Raw delivered 321,328; after dedup 317,851; after test exclusion 316,981.","SmallX")
p("Data lineage: orders.csv + stores.csv + customers.csv + riders.csv + experiment_assignment.csv + cost_sheet.json + cost_rider_by_hour.csv. Rebuild: analysis.py; detailed audit: outputs/audit.json.","SmallX")
page()

title("Night margin is negative in every city","M2 / UNIT ECONOMICS")
p("Net revenue = 0.22 x (gross GMV - discounts) + delivery fee, exactly as the cost sheet specifies. Contribution = net revenue - IST hourly rider cost - INR 7 packaging - allocated night store cost.")
p("A full calendar of 16 enabled stores x 56 nights = 896 scheduled store-nights, each INR 2,300, creates INR 2,060,800 of cost. Allocate each active store-night across its delivered orders; retain idle-night cost in a separate ledger. In this dataset all 896 have orders (0 idle), and the allocation reconciles to the full calendar.")
table(["City / band","Orders","Revenue","Rider","Pack.","Store","CM/order"],[
 (f"{r.city} / {r.hour_band}",f"{r.orders:,}",f"{r.net_revenue:,.0f}",f"{r.rider:,.0f}",f"{r.packaging:,.0f}",f"{r.store:,.0f}",f"{r.cm_per_order:,.2f}") for r in U.itertuples()
],[38,18,28,25,21,25,23])
sub("All cities: night operating bridge")
table(["Measure","Night","Day"],[
 ("Gross GMV",money(U.query("hour_band=='Night'").gmv.sum()),money(U.query("hour_band=='Day'").gmv.sum())),
 ("Discounts",money(U.query("hour_band=='Night'").discounts.sum()),money(U.query("hour_band=='Day'").discounts.sum())),
 ("Delivery fee",money(U.query("hour_band=='Night'").fees.sum()),money(U.query("hour_band=='Day'").fees.sum())),
 ("Net revenue",money(night["net_revenue"]),money(day["net_revenue"])),
 ("Rider + packaging",money(night["rider_cost"]+night["packaging_cost"]),money(day["rider_cost"]+day["packaging_cost"])),
 ("Store cost",money(night["store_cost"]),money(day["store_cost"])),
 ("Contribution / order",money(night["cm_per_order"]),money(day["cm_per_order"]))
],[60,59,59])
p(f"Refund sensitivity: treating refund GMV as also reducing goods-margin revenue produces INR {night['cm_refund_adjusted']:.2f}/night order and INR {day['cm_refund_adjusted']:.2f}/day order. Primary results follow the explicit cost-sheet formula; the decision is robust to either convention.","SmallX")
page()

questions=[
 ("Delivered orders, all 16 weeks",f"{Q['q01'][0]['delivered_orders']:,}"),
 ("Ranked net GMV by city","; ".join(f"{r['rank']}. {r['city']} INR {r['net_gmv_inr']:,.2f}" for r in Q['q02'])),
 ("Night share since launch",f"{Q['q03'][0]['night_share_pct']:.4f}% ({Q['q03'][0]['night_orders']:,}/{Q['q03'][0]['all_orders']:,})"),
 ("Average order value (GMV)",f"Night INR {Q['q04'][0]['aov_inr']:.2f}; day INR {Q['q04'][1]['aov_inr']:.2f}"),
 ("On-time delivery",f"Night {Q['q05'][0]['on_time_pct']:.4f}%; day {Q['q05'][1]['on_time_pct']:.4f}%"),
 ("Contribution / order incl. idle nights",f"Night INR {night['cm_per_order']:.2f}; day INR {day['cm_per_order']:.2f}"),
 ("Most negative city margin",f"{Q['q07'][0]['city']}: INR {Q['q07'][0]['cm_per_night_order']:.2f}/night order"),
 ("Night repeat rate",f"{Q['q08'][0]['repeat_pct']:.4f}% ({Q['q08'][0]['repeat_customers']:,}/{Q['q08'][0]['night_customers']:,})"),
 ("GMV refund rate",f"Night {Q['q09'][0]['refund_pct']:.4f}%; day {Q['q09'][1]['refund_pct']:.4f}%"),
 ("Duplicate rows removed",f"{Q['q10'][0]['duplicate_rows_removed']:,}"),
 ("Raw UTC-stamped rows",f"{Q['q11'][0]['raw_utc_rows']:,}"),
 ("Experiment orders per assigned user",f"Free delivery {Q['q12'][0]['orders_per_user']:.6f} ({Q['q12'][0]['night_orders']:,}/{Q['q12'][0]['assigned_users']:,}); control {Q['q12'][1]['orders_per_user']:.6f} ({Q['q12'][1]['night_orders']:,}/{Q['q12'][1]['assigned_users']:,}); lift {Q['q12'][0]['lift_pct']:.4f}%")
]
import textwrap
for start,stop in [(1,4),(5,8),(9,12)]:
    title(f"Answers {start}-{stop} | SQL evidence","M3 / OFFICIAL BUSINESS QUESTIONS")
    p("SQLite queries run against the cleaned model. Results are from the checked-in output files. Monetary values are INR.","SmallX")
    data=[[Paragraph("Question &amp; answer",styles["TableH"]),Paragraph("Exact SQL query",styles["TableH"])]]
    for i in range(start,stop+1):
        label,ans=questions[i-1]
        query=(ROOT/"sql"/f"q{i:02}.sql").read_text().strip()
        lines=[]
        for line in query.splitlines():lines.extend(textwrap.wrap(line,width=60, subsequent_indent="  ",break_long_words=False,break_on_hyphens=False) or [""])
        data.append([Paragraph(f"<b>{i}. {html.escape(label)}</b><br/>{html.escape(ans)}",styles["TableX"]),Preformatted("\n".join(lines),styles["CodeX"])])
    t=Table(data,colWidths=[69*mm,109*mm],repeatRows=1,hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),navy),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,light]),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6),("TOPPADDING",(0,0),(-1,-1),8),("BOTTOMPADDING",(0,0),(-1,-1),8)]))
    S.append(t)
    page()

title("The subsidy increases frequency, not profit","M4 / RANDOMIZED EXPERIMENT")
p("Intent-to-treat (ITT): every assigned user, including those who placed zero night orders. Assignment unit = customer. Post-launch only; conversion means at least one delivered night order, not checkout conversion (no exposure/visit data).")
table(["Randomization check","Result","Interpretation"],[
 ("Assigned users","Free 21,098; control 20,902",f"50/50 binomial test p={E['sample_ratio_p']:.3f}; no detected sample-ratio mismatch"),
 ("Customer city mix",f"Chi-square p={E['city_balance_p']:.3f}","No detected imbalance"),
 ("Prelaunch orders/user",f"Free {E['pre_order_balance'][0]:.3f}; control {E['pre_order_balance'][1]:.3f}; p={E['pre_order_balance'][5]:.3f}","Comparable pre-period activity; balance tests do not prove randomization.")
],[49,64,65])
sub("Effect estimates (free minus control)")
low, high = E["frequency_lift_ci_pct"]
p(f"Relative frequency lift: {E['lift_pct']:.2f}% (95% CI {low:.2f}% to {high:.2f}%, customer-level log-ratio delta method).")
rows=[]
for metric,v in E["metrics"].items():
    scale=100 if metric.startswith("Conversion") else 1
    label="Conversion (%)" if scale==100 else metric
    rows.append((label,f"{v[0]*scale:.3f}",f"{v[1]*scale:.3f}",f"{v[2]*scale:+.3f}",f"[{v[3]*scale:+.3f}, {v[4]*scale:+.3f}]",f"{v[5]:.2g}"))
table(["Metric","Free","Control","Diff.","95% CI","p"],rows,[48,22,22,23,43,20])
p("Absolute conversion difference is in percentage points. Frequency is the primary outcome; confidence intervals are approximate normal intervals for independent assignment-unit means. Order-weighted AOV and margin/order use customer-level delta-method standard errors, not independent-order tests. Secondary outcomes and weekly estimates are exploratory, unadjusted for multiple comparisons.")
p("Allocated margin/user reflects realized shared-cost allocation; variable contribution/user is a cleaner measure of the subsidy effect before fixed-cost changes. These significant negative economics are not offset by observed conversion or AOV changes.")
p("Fee adherence: "+ "; ".join(f"{r['experiment_group']}: {r['zero_fee_share']*100:.1f}% zero-fee nights, mean fee INR {r['mean_fee']:.2f}" for r in E["delivery_fee_check"])+".","SmallX")
page()

title("Novelty fades over eight weeks","M4 / TIME DYNAMICS & BONUS")
table(["Study week","Free orders/user","Control orders/user","Lift %","Difference 95% CI"],[
 (r["week"],f"{r['free']:.4f}",f"{r['control']:.4f}",f"{r['lift_pct']:.2f}",f"[{r['ci_low']:.4f}, {r['ci_high']:.4f}]") for r in E["weekly"]
],[25,36,36,28,53])
p(f"Week 9 vs 16: lift falls from {E['weekly'][0]['lift_pct']:.2f}% to {E['weekly'][-1]['lift_pct']:.2f}%. Compare each user's week 16 minus week 9 count across arms: change difference {E['novelty_change'][2]:.4f} orders/user, 95% CI [{E['novelty_change'][3]:.4f}, {E['novelty_change'][4]:.4f}], p={E['novelty_change'][5]:.2g}. This is consistent with novelty decay, but does not identify a mechanism.")
sub("Bonus: do night users also order more during the day?")
table(["Postlaunch cohort","Assigned users","Pre day/user","Post day/user","Change"],[
 ("Night user" if r["night_user"] else "No night order",r["users"],f"{r['pre_day_orders']:.3f}",f"{r['post_day_orders']:.3f}",f"{r['change']:+.3f}") for r in B["daytime_cohorts"]
],[45,28,35,35,35])
p("The night-user cohort does not meaningfully increase daytime frequency vs its own prelaunch period. Cohort membership is post-treatment and self-selected; this is descriptive, not a causal estimate.")
sub("Bonus: four-week night demand forecast")
p(f"Weekly demand history is short. Compare last-week and four-week trailing-mean baselines using four rolling-origin one-step forecasts (weeks 13-16): MAE {B['backtest_mae']['last_week']:.1f} vs {B['backtest_mae']['mean_last_4']:.1f}. Select last-week baseline: {B['forecast'][0]['forecast']:,.0f} orders/week for weeks 17-20 (23 Nov-20 Dec). No reliable prediction interval from four errors; forecast is directional.")
page()

title("Reproducibility, AI judgment and risks","M5-M7 / IMPLEMENTATION NOTES")
sub("Dashboard")
p("The Streamlit dashboard provides city, hour band, week, and assignment filters; order volume, gross/net GMV, AOV, contribution/order, repeat and on-time KPIs; weekly/hourly demand; city/hour economics; drill-down and export. A fixed-cohort experiment tab and official 12-answer table preserve comparable denominators.")
sub("AI assistance and checks")
p("AI helped inspect the schema, draft the cleaning and SQL queries, suggest statistical methods and construct a dashboard/report. This version is AI-assisted, and the contestant should personally rerun and explain it before claiming their own analysis.")
p("<b>Specific correction:</b> An initial exact-row duplicate count returned 1,133. That would miss duplicates differing only in city alias or timestamp representation. Comparing transaction IDs after canonicalizing timestamps/cities revealed 2,569 additional duplicates; 3,702 are removed. The cleaning code asserts that normalized financial and operational fields agree for each duplicate ID.")
p("Verification is not just reading generated text: tests compare saved SQL answers against independent Pandas aggregations and dashboard calculations, reconcile calendar costs, verify the assignment denominator, and exercise combined filters. See tests/test_project.py and outputs/test_results.txt. Run python -m unittest discover -s tests -v.")
sub("Limitations and analytical decisions")
p("1. The night window is half-open, 00:00 inclusive / 04:00 exclusive. The 16-week order window ends 23 Nov 00:00 IST. Refund events are attributed to their original delivered orders even if the refund posts later.<br/>2. The cost sheet defines gross-GMV based net revenue; net-GMV sensitivity is shown rather than silently changing the formula.<br/>3. Retention and cohort comparisons do not establish causal habit. User conversion includes only delivered orders, because exposure and checkout attempts are missing.<br/>4. Common store costs complicate attribution across groups. No causal store-closure estimate is claimed. Forecast history is short, and the ask-data assistant uses deterministic query routing, not a generative model.")
sub("Repository structure and sources")
p("analysis.py (cleaning and analysis); sql/q01.sql to q12.sql (exact answers); sql/unit_economics.sql; app.py and dashboard_data.py (dashboard); report/build_report.py (this PDF); outputs/ (audit, results and compressed model). Source: official Zippto Night Owl v1.1 archive, README.md, questions.md and included cost files.")
p("Before submission: deploy publicly, validate the dashboard in an incognito browser, review the code and explain all analytical decisions yourself.","SmallX")

dest=ROOT/"report"/"Zippto_Night_Owl_Report.pdf"
doc=SimpleDocTemplate(str(dest),pagesize=A4,rightMargin=16*mm,leftMargin=16*mm,topMargin=15*mm,bottomMargin=23*mm,title="Zippto Night Owl | Analysis Report",author="Round 2 analysis project")
doc.build(S,onFirstPage=footer,onLaterPages=footer)
print(dest)
