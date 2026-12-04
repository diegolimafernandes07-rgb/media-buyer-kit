---
name: hooks
description: Build a creative testing matrix for Meta Ads - angles x hook types x formats - with ready-to-shoot hooks (first 3 seconds), on-screen text, primary text and headline, named with the plugin's naming convention. Use when the user needs new ad creatives, hooks, angles, UGC scripts, or wants to replace fatigued or weak-hook ads.
argument-hint: "[product/offer] [audience] [number of concepts]"
---

# Creative and hook matrix

On Meta in 2026, creative is the targeting. The goal is not "a good ad" but a **structured test**: few variables, clearly named, so results teach you something.

## 1. Inputs

Product/offer, who buys it and why, the top 3 objections, proof available (reviews, numbers, before/after, founder story, press), formats the user can produce (talking-head video, UGC, static, carousel), and any compliance limits (health, finance, before/after rules). If `/media-buyer:diagnose` was just run, reuse it: replace KILL ads and fix WEAK_HOOK ads first.

## 2. Build the matrix

**Angles** (why someone buys) - pick 3-4: pain, desire/outcome, proof, mechanism (why it works), comparison/enemy, identity, urgency/offer, objection-handling.

**Hook types** (how the first 3 seconds open) - pick 3 per angle:

| Code | Hook type | Pattern |
|---|---|---|
| QUESTION | Question | "Still [pain] after [thing they tried]?" |
| STAT | Number/stat | "[Specific number] [people/result] in [time]" |
| CALLOUT | Audience callout | "If you're a [specific person], stop scrolling" |
| CONTRARIAN | Contrarian | "Stop doing [common advice]. Here's why." |
| DEMO | Visual demo | Product doing the thing in the first frame, no talking |
| STORY | Story/UGC | "I almost [gave up on X] until..." |
| BEFOREAFTER | Before/after | Split screen or "Day 1 vs Day 30" (check policy) |
| LISTICLE | List | "3 reasons [audience] switch to [product]" |
| OBJECTION | Objection first | "'It's too expensive.' Let's do the math." |
| OFFER | Offer-led | Price/discount/guarantee in frame 1 |

**Formats**: VID, UGC, IMG, CAR (carousel).

Produce a table: `# | Ad name | Angle | Hook type | Format | Hook (spoken, <= 12 words) | On-screen text (<= 6 words) | Visual for the first 3s`.

Ad names follow `FORMAT_HOOKTYPE_ANGLE_V#`, e.g. `VID_QUESTION_PAIN_V1`, so the Pro pattern analysis (and any spreadsheet) can group results by hook type and angle later.

## 3. Then write the copy for the top concepts

For the 3-5 strongest rows: primary text (first line carries the hook; 2 variations: short <= 125 characters, long with proof), headline (<= 40 characters), description, CTA button, and for video a 15-30s script: 0-3s hook, 3-8s problem, 8-20s solution + proof, 20-30s CTA.

## 4. Test plan

- One variable per test: same body, 3 different hooks, is the cheapest and fastest test.
- 3-6 ads per ad set; launch new concepts in the ABO test campaign, move winners to scaling.
- Judge after each ad spends ~2x target CPA, using `/media-buyer:diagnose` rules. Early read on hooks: link CTR and, for video, 3-second view rate (thumb-stop) vs account median.

## Rules

- Specific beats clever: numbers, names, timeframes.
- No claims the user cannot prove; flag anything that may break Meta advertising policies (personal attributes like "Are you overweight?", unrealistic outcomes, misleading before/after).
- Write in the language of the user's market; keep names in the convention above.
