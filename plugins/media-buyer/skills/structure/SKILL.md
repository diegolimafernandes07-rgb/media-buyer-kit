---
name: structure
description: Design a Meta Ads campaign structure (ABO, CBO or Advantage+ sales/leads) from a short business brief - campaigns, ad sets, budgets, audiences, placements, creatives per ad set, naming and a 14-day testing plan. Use when the user is launching, restructuring or scaling a Facebook/Instagram ad account, or asks "how should I structure my campaigns" or "ABO or CBO".
argument-hint: "[product, goal, daily budget, country]"
---

# Campaign structure from a brief

## 1. Brief (ask only what is missing, in one message)

- What is sold, price / average order value, and gross margin
- Goal event: purchase, lead, message, app install (and whether the pixel / Conversions API already records it)
- Daily budget for Meta and country/region
- Account history: brand new, some data, or > 50 conversions/week already
- Existing customers list / site traffic size (for retargeting and lookalikes)
- Creative available now: how many videos, images, UGC

## 2. Pick the model with this decision table

| Situation | Structure |
|---|---|
| Budget < 3x target CPA per day, or new pixel with < 50 conversions total | **1 campaign, ABO, 1-2 ad sets**, broad audience, 3-5 creatives each. Optimize for the deepest event that will get >= 10 conversions/week; if not, the next event up (e.g. Add to cart, then switch). |
| Testing many creatives/angles, budget allows ~1x target CPA per ad set per day | **ABO testing campaign** (fixed budget per ad set, one angle per ad set) + **CBO/Advantage+ scaling campaign** that receives the winners |
| E-commerce, catalog, > 50 purchases/week | **Advantage+ sales campaign** as the main engine (broad, Advantage+ placements, 6-15 creatives), plus a small ABO test campaign to feed it new creatives |
| Lead gen / services | CBO with 2-3 ad sets (broad, lookalike of qualified leads, interest stack), instant form with higher-intent questions or a landing page; optimize for qualified lead once CRM events are sent back |
| Local business, small radius | 1 campaign, 1 ad set, broad within the radius, Advantage+ placements; let creative do the targeting |

Rules of thumb to state in the answer:
- Each ad set needs roughly **50 optimization events per week** to exit learning; fewer, bigger ad sets beat many small ones.
- Daily budget per ad set >= 1x target CPA (ideally 2-5x) for the algorithm to learn.
- Advantage+ placements by default; split placements only with a real reason.
- Exclude purchasers (last 30-180 days) from prospecting when the product is not a repeat purchase.
- Retargeting only as a separate ad set/campaign when the site has > ~5k monthly visitors; otherwise let broad campaigns pick it up.

## 3. Output

1. Recommended model in one sentence and why (cite the decision row).
2. A tree:

```
SALES_TOF_US_CBO_2612            $150/day CBO
├── BROAD_ADVPLACE_PURCH         (Advantage+ audience, no interests)
│   ├── VID_QUESTION_PAIN_V1
│   ├── VID_STAT_PROOF_V1
│   └── UGC_STORY_ROUTINE_V1
└── LAL1-PURCH_ADVPLACE_PURCH    (1% lookalike of purchasers)
    └── ... same 3 creatives
```

   Names follow `/media-buyer:naming`.
3. Budget table: campaign, ad set, daily budget, expected weekly conversions at target CPA (= budget x 7 / target CPA). If that is < 50/week per ad set, say so and offer the consolidated version.
4. 14-day plan: day 0 launch, day 3 first check (only WAIT/KILL rules from `/media-buyer:diagnose`), day 7 first decisions, day 14 move winners to scaling.
5. Pre-launch checklist: pixel + Conversions API firing the optimization event, event deduplication, domain verified, UTM parameters (`utm_source=meta&utm_medium=paid&utm_campaign={{campaign.name}}&utm_content={{ad.name}}`), exclusions set, 3+ creatives per ad set.

If a Meta Ads MCP is connected and the user asks to build it, create everything **paused**, show the summary, and only activate after explicit approval.
