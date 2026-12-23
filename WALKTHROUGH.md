# Interview preparation — 20 minutes

Read analysis.py, the official SQL files, dashboard_data.py and app.py; run the tests and reproduce results yourself. The following is a guide, not a script to memorize.

## 0–3 min: Business question
Night demand and margin are separate. 16.89% of postlaunch orders were night, and 85.72% of night customers repeat. Despite demand, contribution is -INR 21.52/order at night versus +97.17 during day. Recommend redesign and targeted pilot, not unlimited subsidy.

## 3–7 min: Cleaning
- Why use order ID, not exact row duplicate? 1,133 identical rows, another 2,569 same transaction IDs disagree in raw representation only. Normalize city & IST, verify business fields agree, deduplicate 3,702.
- UTC Z timestamps are UTC (legacy_pos), app naive strings already IST. Never localize all rows as UTC. 17,710 raw UTC rows change night classification after conversion.
- How reconcile delivered count? 340,249 – 3,702 – 900 – 8,661 – 10,005 = 316,981. The 10,005 refund events become parent-order refund amounts, not order counts.
- Why use original order timestamp for refunds? A refund six hours later can cross a night or week boundary. Attribution belongs to the order that generated the GMV.
- Null delivered_minutes belong to cancelled/refund events; all delivered orders have a timing value. Missing promo code means no promo reported.

## 7–12 min: Margin
Explain each term, with a numerical example: GMV 500, discount 50, fee 25 → revenue 124; night rider 58, packaging 7 → variable CM 59; if 30 orders for that store-night, allocate 2,300/30 = 76.67 → CM -17.67. Actual values are computed from data, not this example.
- Full fixed-cost ledger: 16 stores × 56 nights × INR 2,300 = 2,060,800. All 896 store-nights observed orders. If a zero-order night occurs, it becomes an idle ledger expense; never divide by zero or invent an order.
- Night margin per order = total margin / delivered night orders, not average of city-level ratios.
- Primary formula follows the cost-sheet definition. Refund-adjusted margin sensitivity is -24.36 night; the business recommendation does not change.
- Hyderabad worst on CM/order, Gurugram slightly larger total loss; the official question says per order.

## 12–17 min: Experiment
- Why count assigned users, not active customers? Conditioning on post-treatment behavior creates selection bias; use intent-to-treat. Free 21,098 assigned / control 20,902; include zero-order users.
- A 50/50 sample-ratio test p=0.34, city balance p=0.49, pre-period orders/user p=0.83. No detected mismatch, not proof of perfect randomization.
- 0.746706 vs 0.650129 night orders/user = +14.85% relative lift; customer-level absolute effect +0.09658 (95% CI +0.06696 to +0.12619).
- Conversion means at least one delivered night order (21.53% vs 21.18%, not significant). No site visit denominator.
- AOV is order-weighted ratio-of-sums; standard errors are clustered at the assignment unit using a ratio delta method.
- Variable contribution per assigned user falls INR 12.48; allocated contribution per assigned user falls INR 19.17. Shared costs may not scale with an individual treatment.
- Week 9 lift 36.57%; week 16 nearly zero. Compare first/last change per user between arms; supports novelty decay, not a mechanistic proof.
- Could result be wrong? Treatment spillovers, changes in external conditions, shared fixed costs, missing exposure/attempts, multiple outcomes, data-quality and sample-selection assumptions. Only 8 postlaunch weeks.

## 17–20 min: Dashboard, judgment, risks
Show a city filter, Night band, week range and control group; explain how filtered repeat is recomputed rather than averaging ratios. Show a drill-down and the SQL answer tab.
Demonstrate one error correction: exact row duplicates alone undercount IDs. Explain how to validate using independent code and assertions.
Discuss that forecasting uses only eight night weeks, so do not oversell accuracy. Four week forecast is a baseline; cohort analysis is descriptive. Query assistant is constrained to verified questions.
Be honest about AI assistance and identify your personal verification and improvements before submitting.
