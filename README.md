# Media Buyer Kit

**Meta Ads skills for Claude Code.** Audit an account, decide what to kill or scale, plan a campaign structure, write hooks and send the weekly client report from the CSV you already export from Ads Manager.

No API keys. No account access. No MCP required. Your data stays on your machine.

```text
/plugin marketplace add diegolimafernandes07-rgb/media-buyer-kit
/plugin install media-buyer@media-buyer-kit
```

Then, in any folder holding an export:

```text
/media-buyer:audit ads-export.csv target CPA 30
```

---

## Why this one

Most "AI ad audit" prompts ask the model to read a spreadsheet and do the math in its head. That is how you get a confident CPA that is off by 20%.

Media Buyer Kit splits the work in two:

1. **A small, dependency-free Python script** (`mb.py`, stdlib only) does every calculation: totals, CPA, CTR, CPM, conversion rate, account medians, and the kill/scale rules. The output is the same every time you run it.
2. **The skills** tell Claude how to run it, read it and turn it into decisions a client understands.

The thresholds are written down in [the diagnose skill](plugins/media-buyer/skills/diagnose/SKILL.md). Disagree with "kill at 2x target CPA with zero results"? Change one number.

## Skills

| Skill | What it does | Input |
|---|---|---|
| `/media-buyer:audit` | 0-100 account health score: wasted spend, learning-phase fragmentation, fatigue, weak hooks, creative depth, naming. Ends with a ranked action list. | Ads Manager CSV (ad level) |
| `/media-buyer:diagnose` | Gives each ad, ad set or campaign a verdict (**KILL / SCALE / FIX / HOLD / WAIT**) with the reason and the funnel stage at fault (CPM, CTR or conversion rate). | CSV or pasted numbers |
| `/media-buyer:structure` | ABO vs CBO vs Advantage+ decision table, campaign tree, budget math (conversions per ad set per week), 14-day test plan, pre-launch checklist. | Short business brief |
| `/media-buyer:hooks` | Creative test matrix: angles x 10 hook types x formats, spoken hook + on-screen text + first-3s visual, copy and scripts for the best concepts. | Product, audience, proof |
| `/media-buyer:client-report` | Weekly report with week-over-week deltas, what worked, what was paused, next week's plan, "need from you". Email and chat versions. | This week + last week CSV |
| `/media-buyer:naming` | Naming convention for campaigns, ad sets and ads, a linter for your export, rename suggestions and UTM template. | CSV or nothing |

## Example

The repo ships a **fictional** 7-day account (`plugins/media-buyer/examples/sample-export.csv`, a made-up skincare brand, target CPA $30). Running the audit on it:

```text
$ python3 plugins/media-buyer/scripts/mb.py audit plugins/media-buyer/examples/sample-export.csv --target-cpa 30

# Account audit: 59/100 (grade C)

| Metric    | This period |
|-----------|-------------|
| Spend     | $2,491.45   |
| Results   | 94          |
| CPA       | $26.50      |
| ROAS      | 2.34x       |
| Link CTR  | 1.43%       |
| Frequency | 1.95        |

| Check                                                    | Deduction | Detail                                  |
|----------------------------------------------------------|-----------|-----------------------------------------|
| Wasted spend (ads that meet a KILL rule)                 | -17.2/25  | $855.95 = 34% of spend, $85.59/result   |
| Learning-phase fragmentation                             | -15.0/15  | 6/6 ad sets, 100% of spend              |
| Spend on weak-hook ads (CTR < 60% of median)             | -1.8/10   | $223.15 = 9% of spend                   |
| Naming convention compliance                             | -1.9/10   | 5/26 names do not follow the convention |
...
- KILL (7): UGC_UNBOXING_GIFT_V1 (BROAD_ADVPLACE_PURCH), ...
- SCALE (3): VID_QUESTION_PAIN_V2 (BROAD_ADVPLACE_PURCH), ...
```

And the per-ad diagnosis explains each call:

```text
| UGC_UNBOXING_GIFT_V1 | $221.60 | 3  | $73.87 | 2.31% | KILL  | POST_CLICK | CPA 2.5x target after 7.4x target CPA in spend |
| VID_QUESTION_PAIN_V2 | $402.30 | 25 | $16.09 | 1.48% | SCALE | -          | CPA 54% of target on 25 results, frequency 1.4 |
| IMG_OFFER_DISCOUNT_V1| $142.20 | 10 | $14.22 | 1.96% | FIX   | FATIGUE    | performance problem flagged: FATIGUE           |
```

Claude then writes the human version: *"The unboxing UGC gets the best click-through rate in the account (2.31%) but converts at a sixth of the median. People click and then leave, so the problem is after the click, not the creative. Check that the landing page shows the gift set the video promises..."*

## How to export the CSV

Ads Manager > **Ads** tab > pick the date range (7 days works best) > Columns: *Performance and clicks*, or a custom set with **Campaign name, Ad set name, Ad name, Delivery, Amount spent, Impressions, Reach, Frequency, Link clicks, Results, Result indicator, Purchases conversion value** > Reports > **Export table data** > CSV.

Column names are matched flexibly: English, Portuguese and Spanish exports, any currency suffix, US or European number formats, `Results` or `Purchases` or `Leads`. Amounts print with a `$` sign but use whatever currency your account reports in. Run `mb.py columns your.csv` to see what was detected.

## Works with a Meta Ads MCP (optional)

If you have a Meta Ads MCP server connected, the skills can pull insights through it and run the same script on the result. The skills never change your account on their own: any write action (pause, budget change, create) needs your explicit approval, and new campaigns are created paused.

## Run the script without Claude

```bash
S=plugins/media-buyer/scripts/mb.py
python3 $S columns  export.csv
python3 $S audit    export.csv --target-cpa 30
python3 $S diagnose export.csv --target-cpa 30 --level adset
python3 $S report   this-week.csv --prev last-week.csv --client "Acme"
python3 $S names    export.csv
python3 -m unittest discover -s tests
```

Python 3.8+, standard library only.

## Pro pack

The free kit covers the weekly loop. **[Media Buyer Kit Pro](GUMROAD_URL)** adds the agency layer:

- **Creative pattern analysis**: groups results by hook type, angle and format from your ad names, so you can say which *hook type* wins instead of which single ad
- **Scaling playbook**: budget ladder, vertical vs horizontal scaling, when to duplicate, rules that stop a scale-up
- **Pixel and Conversions API audit**: 40-point checklist with Events Manager steps
- **Hook library**: 50-hook prompt per niche for 12 niches, with seed examples
- **Agency templates**: monthly report, quarterly review, new-client onboarding audit, budget pacing

One-time payment, lifetime updates, works alongside this plugin.

## FAQ

**Does it need my Facebook login or a token?** No. It reads a CSV file you export yourself.

**Google Ads / TikTok?** Not yet. This kit does one platform well. The diagnose rules work on any CSV with the same columns, but the advice is written for Meta.

**Is the score "official"?** No. It is a transparent checklist with written weights. Read `audit()` in `mb.py`, then change it to match how you work.

**Not affiliated with Meta Platforms, Inc.** "Meta", "Facebook" and "Instagram" are trademarks of their owners and are used here only to describe compatibility.

## Contributing

Issues and pull requests are welcome, especially new column aliases from other Ads Manager languages, sample exports (anonymized!) and rule improvements with reasoning.

## License

MIT
