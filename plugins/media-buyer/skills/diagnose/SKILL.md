---
name: diagnose
description: Diagnose Meta Ads performance per ad, ad set or campaign with explicit, documented rules for CPA, CTR, CPM, conversion rate and frequency, returning KILL / SCALE / FIX / HOLD / WAIT with the reason. Use when the user asks "why is my CPA up", "which ads should I pause", "what should I scale", "is this creative fatigued", or pastes Meta Ads numbers.
argument-hint: "[path/to/export.csv] [target CPA] [ad|adset|campaign]"
---

# Meta Ads diagnosis (rules, not vibes)

Every verdict comes from the rule table below, applied by `mb.py`. Explain the rule that fired; do not invent new ones on the fly. If the user wants different thresholds, say which rule changes and why.

## Run

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mb.py" diagnose "<file.csv>" --target-cpa <n> --level ad
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mb.py" diagnose "<file.csv>" --target-cpa <n> --level adset
```

Use `--json` when you need to compute something further. If the user only pasted numbers (no CSV), write them to a CSV with headers `Campaign name,Ad set name,Ad name,Amount spent,Impressions,Reach,Frequency,Link clicks,Results` and run the script anyway, so the math stays exact.

With a Meta Ads MCP connected, you may pull insights at the requested level, save as CSV, and run the same command. Any write action (pause, budget change) requires the user's explicit confirmation, one change at a time.

## Verdict rules (first match wins)

T = target CPA. "Spend in T" = spend / T.

| Verdict | Rule | Action |
|---|---|---|
| KILL | 0 results and spend >= 2T | Pause |
| KILL | CPA > 1.5T and spend >= 3T | Pause |
| WAIT | 0 results and spend < 1T | Too early, do nothing |
| SCALE | CPA <= 0.8T, >= 3 results, frequency < 2.5, no fatigue | +15-20% budget every 48-72h, or duplicate into a scaling campaign |
| FIX | Any flag below fired | Fix the flagged cause before adding budget |
| HOLD | Everything else | No edits; let it learn |

## Flags (relative to the account's own medians, ads with >= 1,000 impressions)

| Flag | Rule | Usual cause | Fix |
|---|---|---|---|
| FATIGUE | frequency >= 3.5 | Same people saw it too often | New creative in the same ad set, widen audience, or exclude recent purchasers |
| WEAK_HOOK | link CTR < 60% of median (>= 2,000 impressions) | First 3 seconds / headline not stopping the scroll | New hook on the same body; test 3 hook types via `/media-buyer:hooks` |
| POST_CLICK | CTR >= median but conversion rate < 50% of median (>= 50 clicks) | Landing page, price, offer, or message mismatch | Check page speed (<3s mobile), price shock, ad promise vs page headline, checkout steps, pixel firing |
| EXPENSIVE_REACH | CPM > 1.8x median | Narrow audience, costly placement, low quality ranking | Broaden targeting / Advantage+ audience, Advantage+ placements, check ad relevance diagnostics |

## How to read the funnel (use this order when explaining)

1. **CPM** - what it costs to be seen. High = auction/audience problem.
2. **CTR (link)** - does the creative stop the scroll and earn a click. Low = creative problem.
3. **Conversion rate** (results / link clicks) - does the page and offer close. Low = post-click problem.
4. **CPA** = CPM x 10 / (CTR% x CVR%). Example: $14.85 CPM, 1.43% CTR, 3.92% CVR gives $26.50. So a CPA problem is always one of the three above. Name which one.
5. **Frequency** - context for all of the above; rising frequency with falling CTR is fatigue.

## Output format

1. One sentence: the main reason CPA is where it is (which funnel stage).
2. The script's table (keep it).
3. "Do this now" list: KILL and SCALE items with exact action.
4. "Fix list": each FIX item with the specific test to run.
5. What NOT to touch (HOLD/WAIT) and when to re-check (usually 72h or after +1T spend).

Never recommend pausing on fewer than ~2T of spend or calling a winner on 1-2 conversions, even if the user pushes; explain the noise.
