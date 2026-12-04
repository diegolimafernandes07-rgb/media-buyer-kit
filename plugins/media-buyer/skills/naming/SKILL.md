---
name: naming
description: Create, explain or enforce a Meta Ads naming convention for campaigns, ad sets and ads, and lint an Ads Manager export for names that break it, with suggested renames. Use when the user asks about naming conventions, messy ad account names, organizing campaigns, or wants reports grouped by angle, hook or audience.
argument-hint: "[path/to/export.csv] or 'create convention'"
---

# Naming convention

Names are the only metadata that survives every export, report and tool. A good convention lets you answer "which hook type wins?" with a pivot table instead of an opinion.

## Default convention (tokens separated by `_`, words inside a token joined by `-`)

| Level | Pattern | Example |
|---|---|---|
| Campaign | `OBJECTIVE_FUNNEL_GEO_BUDGET_YYMM[_note]` | `SALES_TOF_US_CBO_2612` |
| Ad set | `AUDIENCE_PLACEMENT_OPTIMIZATION[_note]` | `LAL1-PURCH_ADVPLACE_PURCH` |
| Ad | `FORMAT_HOOKTYPE_ANGLE_V#[_note]` | `VID_QUESTION_PAIN_V3` |

Token values:
- OBJECTIVE: SALES, LEADS, TRAFFIC, AWARE, ENGAGE, APP, MSG
- FUNNEL: TOF (prospecting), MOF, BOF, RET (retargeting), ASC (Advantage+ sales)
- BUDGET: CBO, ABO, ASC
- AUDIENCE: BROAD, INT-<theme>, LAL<pct>-<seed>, CUSTOM-<name>, RET<days>-<event>, ADVPLUS
- FORMAT: VID, IMG, CAR, COL, DPA, UGC
- HOOKTYPE: QUESTION, STAT, CALLOUT, CONTRARIAN, DEMO, STORY, BEFOREAFTER, LISTICLE, OBJECTION, OFFER (see `/media-buyer:hooks`)

Avoid spaces, dates inside ad names, "copy", "final", "new" - they make grouping impossible.

## Lint an export

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/mb.py" names "<file.csv>"
```

For each non-compliant name, propose a rename using what you can infer (objective from the result indicator, format from the creative, audience from the ad set). Mark guesses with `?` and ask the user to confirm. Output a table `Current name | Suggested name | Confidence` that they can apply in Ads Manager (bulk edit: select rows > Edit > rename in the side panel).

## Custom convention

If the user (or agency) already has a convention, write it as JSON and pass `--convention file.json`:

```json
{
  "campaign": {"pattern": "^(SALES|LEADS)_[A-Z]+_.+$", "example": "SALES_US_2612", "tokens": ["OBJECTIVE", "GEO", "..."]},
  "adset":    {"pattern": "^.+_.+$", "example": "BROAD_PURCH", "tokens": ["AUDIENCE", "EVENT"]},
  "ad":       {"pattern": "^(VID|IMG)_.+_V\\d+$", "example": "VID_HOOK_V1", "tokens": ["FORMAT", "HOOK", "VERSION"]}
}
```

When asked to "create a convention", start from the default, adapt tokens to the business (e.g. add PRODUCT for multi-product stores, CLIENT for agencies), keep it to 4-5 tokens per level, and output the table above plus the JSON file.

## Dynamic URL parameters

Recommend UTM tags that reuse the names, so analytics and the CRM can group by the same tokens:
`utm_source=meta&utm_medium=paid&utm_campaign={{campaign.name}}&utm_term={{adset.name}}&utm_content={{ad.name}}`
