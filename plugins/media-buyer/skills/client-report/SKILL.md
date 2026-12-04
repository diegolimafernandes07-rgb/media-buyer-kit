---
name: client-report
description: Write a weekly Meta Ads performance report for a client or boss from this week's (and optionally last week's) Ads Manager CSV - KPI table with week-over-week change, what worked, what was paused, next week's plan, in plain language. Use when the user asks for a weekly report, client update, performance summary or "explain these results to my client".
argument-hint: "[this-week.csv] [last-week.csv] [client name]"
---

# Weekly client report

## 1. Data

Two CSV exports at ad level with the same columns: this week and the previous week (see `/media-buyer:audit` for export steps). One file also works; the report then has no week-over-week column. Ask for the client name, target CPA/ROAS, and anything that happened off-platform (promo, stockout, site down, price change) because that explains numbers better than any metric.

With a Meta Ads MCP connected you may pull both periods instead and save them as CSV.

## 2. Run

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mb.py" report "<this-week.csv>" --prev "<last-week.csv>" --client "<name>" --target-cpa <n>
```

The script output is a draft with exact numbers. Rewrite it for the client; never change a number.

## 3. Report structure (keep it to one screen)

```
Subject: [Client] Meta Ads - week of [dates]: [one-line outcome]

1. Summary (3 sentences max)
   Result vs target, the main driver, what we are doing next.

2. Numbers
   KPI table: Spend, Results, CPA, ROAS, CTR, CPM, Frequency - this week, last week, change.

3. What worked
   2-3 best ads/audiences and WHY (the angle or hook, not just the metric).

4. What we stopped
   Paused ads and the money they saved going forward.

5. Next week
   3-5 concrete actions (scale X by 20%, launch 3 new hooks on angle Y, fix landing page Z).

6. Need from you
   Approvals, new product photos, testimonials, landing page access, budget decision.
```

## Writing rules

- Lead with the business outcome (sales, leads, cost per result), not with CTR or CPM. Put technical metrics in the table only.
- Explain changes with causes: "CPA rose 9% because frequency on retargeting hit 4.6 - we are rotating new creatives Monday."
- Never hide bad weeks; pair them with the fix and the date you will check again.
- Do not promise results. Use "we expect" with the reason.
- Platform ROAS and the client's real revenue differ (attribution windows, iOS, returns). If the client shares backend numbers, report both and say which one decisions are based on.
- Match the client's language and currency. Offer a version formatted for email and one for WhatsApp/Slack (short bullets).
