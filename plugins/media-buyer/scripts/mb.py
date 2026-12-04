#!/usr/bin/env python3
"""media-buyer: deterministic Meta Ads analysis from an Ads Manager CSV export.

Pure standard library (Python 3.8+). No API, no network, no account access.
Claude runs this script so the math is exact; Claude then explains the output.

Usage:
  python3 mb.py columns  export.csv
  python3 mb.py audit    export.csv [--target-cpa 30] [--json]
  python3 mb.py diagnose export.csv [--target-cpa 30] [--level ad|adset|campaign] [--json]
  python3 mb.py report   export.csv [--prev last_week.csv] [--client "Acme"] [--target-cpa 30]
  python3 mb.py names    export.csv [--convention convention.json] [--json]
"""
import argparse
import csv
import json
import re
import sys
from datetime import datetime
from statistics import median

# --------------------------------------------------------------------------- #
# Column mapping
# --------------------------------------------------------------------------- #

ALIASES = {  # English, Portuguese (BR) and Spanish Ads Manager headers
    "campaign": ["campaign name", "campaign", "nome da campanha", "nombre de la campaña"],
    "adset": ["ad set name", "adset name", "ad set", "nome do conjunto de anúncios",
              "nombre del conjunto de anuncios"],
    "ad": ["ad name", "ad", "nome do anúncio", "nombre del anuncio"],
    "delivery": ["delivery", "ad delivery", "delivery status", "veiculação", "entrega"],
    "start": ["reporting starts", "date start", "day", "start date", "início dos relatórios",
              "inicio del informe"],
    "end": ["reporting ends", "date stop", "end date", "término dos relatórios", "fin del informe"],
    "spend": ["amount spent", "spend", "cost", "valor usado", "importe gastado"],
    "impressions": ["impressions", "impressões", "impresiones"],
    "reach": ["reach", "alcance"],
    "frequency": ["frequency", "frequência", "frecuencia"],
    "clicks": ["link clicks", "clicks (link)", "outbound clicks", "clicks", "cliques no link",
               "clics en el enlace"],
    "results": ["results", "resultados"],
    "result_type": ["result indicator", "result type", "indicador de resultado", "indicador de resultados"],
    "purchases": ["purchases", "website purchases", "compras"],
    "leads": ["leads", "website leads", "on-facebook leads", "leads no site"],
    "value": ["purchases conversion value", "purchase conversion value",
              "website purchases conversion value", "conversion value",
              "valor de conversão de compras", "valor de conversión de compras"],
}
NUMERIC = ["spend", "impressions", "reach", "frequency", "clicks", "results",
           "purchases", "leads", "value"]
CURRENCY_SUFFIX = re.compile(r"\s*\([A-Z]{3}\)\s*$")


def norm_header(h):
    h = (h or "").replace("﻿", "").strip()
    h = CURRENCY_SUFFIX.sub("", h)
    return re.sub(r"\s+", " ", h).lower()


def map_columns(headers):
    normed = {norm_header(h): h for h in headers}
    mapping = {}
    for key, options in ALIASES.items():
        for opt in options:
            if opt in normed:
                mapping[key] = normed[opt]
                break
    return mapping


def to_num(v):
    if v is None:
        return 0.0
    s = re.sub(r"[^\d.,\-]", "", str(v))
    if s in ("", "-", "--"):
        return 0.0
    if "," in s and "." in s:          # 1,234.56 (US) or 1.234,56 (EU/BR): last separator is decimal
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:                     # 1,234 (thousands) vs 12,5 (decimal)
        s = s.replace(",", "") if re.fullmatch(r"-?\d{1,3}(,\d{3})+", s) else s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return 0.0


def parse_date(s):
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime((s or "").strip(), fmt)
        except ValueError:
            continue
    return None


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        mapping = map_columns(headers)
        rows = []
        for raw in reader:
            r = {}
            for key, col in mapping.items():
                r[key] = to_num(raw.get(col)) if key in NUMERIC else (raw.get(col) or "").strip()
            # Skip Ads Manager summary/total rows (no names at all)
            if not (r.get("campaign") or r.get("adset") or r.get("ad")):
                continue
            # Choose the conversion count: Results > Purchases > Leads
            if "results" not in mapping:
                r["results"] = r.get("purchases") or r.get("leads") or 0.0
            rows.append(r)
    if "spend" not in mapping or "impressions" not in mapping:
        sys.exit("ERROR: could not find spend/impressions columns. Run `mb.py columns FILE` "
                 "and re-export from Ads Manager with Amount spent + Impressions.")
    return rows, mapping, headers


def period_days(rows):
    starts = [parse_date(r.get("start")) for r in rows if r.get("start")]
    ends = [parse_date(r.get("end")) for r in rows if r.get("end")]
    starts = [d for d in starts if d]
    ends = [d for d in ends if d]
    if starts and ends:
        return max(1, (max(ends) - min(starts)).days + 1)
    return 7


# --------------------------------------------------------------------------- #
# Aggregation and metrics
# --------------------------------------------------------------------------- #

def aggregate(rows, level):
    keys = {"campaign": ("campaign",), "adset": ("campaign", "adset"),
            "ad": ("campaign", "adset", "ad")}[level]
    groups = {}
    for r in rows:
        k = tuple(r.get(x, "") for x in keys)
        g = groups.setdefault(k, {"name": k[-1], "path": " > ".join(k), "campaign": r.get("campaign", ""),
                                  "adset": r.get("adset", ""), "ad": r.get("ad", "") if level == "ad" else "",
                                  "delivery": r.get("delivery", ""), "n_ads": 0,
                                  **{m: 0.0 for m in NUMERIC}})
        g["n_ads"] += 1
        for m in ("spend", "impressions", "reach", "clicks", "results", "purchases", "leads", "value"):
            g[m] += r.get(m, 0.0)
        if level == "ad":
            g["frequency"] = r.get("frequency", 0.0)
        if (r.get("delivery") or "").lower() == "active":
            g["delivery"] = "active"
    out = []
    for g in groups.values():
        out.append(derive(g))
    return out


def derive(g):
    s, i, c, res = g["spend"], g["impressions"], g["clicks"], g["results"]
    if not g.get("frequency"):
        g["frequency"] = (i / g["reach"]) if g.get("reach") else 0.0
    g["ctr"] = (c / i * 100) if i else 0.0          # link CTR, %
    g["cpm"] = (s / i * 1000) if i else 0.0
    g["cpc"] = (s / c) if c else 0.0
    g["cvr"] = (res / c * 100) if c else 0.0         # results per link click, %
    g["cpa"] = (s / res) if res else None
    g["roas"] = (g["value"] / s) if s and g.get("value") else None
    return g


def totals(rows):
    t = {"name": "TOTAL", **{m: 0.0 for m in NUMERIC}}
    for r in rows:
        for m in ("spend", "impressions", "reach", "clicks", "results", "value"):
            t[m] += r.get(m, 0.0)
    # Spend-weighted frequency (reach is not additive across ads)
    sp = sum(r["spend"] for r in rows if r.get("frequency"))
    t["frequency"] = (sum(r["frequency"] * r["spend"] for r in rows if r.get("frequency")) / sp) if sp else 0.0
    return derive(t)


def medians(entities, min_impr=1000):
    pool = [e for e in entities if e["impressions"] >= min_impr]
    if not pool:
        pool = entities
    def med(key, cond=lambda e: True):
        vals = [e[key] for e in pool if cond(e) and e[key] is not None]
        return median(vals) if vals else 0.0
    return {"ctr": med("ctr"), "cpm": med("cpm"), "cvr": med("cvr", lambda e: e["clicks"] >= 30)}


# --------------------------------------------------------------------------- #
# Diagnose rules (documented in skills/diagnose/SKILL.md - keep in sync)
# --------------------------------------------------------------------------- #

RULES = {
    "kill_no_result_mult": 2.0,    # 0 results after spending 2x target CPA -> KILL
    "kill_cpa_mult": 1.5,          # CPA above 1.5x target ...
    "kill_cpa_spend_mult": 3.0,    # ... after spending 3x target CPA -> KILL
    "scale_cpa_mult": 0.8,         # CPA at or below 0.8x target ...
    "scale_min_results": 3,        # ... with at least 3 results ...
    "scale_max_freq": 2.5,         # ... and frequency under 2.5 -> SCALE
    "fatigue_freq": 3.5,           # frequency >= 3.5 -> FATIGUE
    "weak_hook_ctr_ratio": 0.6,    # CTR < 60% of account median -> WEAK_HOOK
    "weak_hook_min_impr": 2000,
    "post_click_cvr_ratio": 0.5,   # CTR fine but CVR < 50% of median -> POST_CLICK
    "post_click_min_clicks": 50,
    "expensive_cpm_ratio": 1.8,    # CPM > 1.8x median -> EXPENSIVE_REACH
}

FLAG_TEXT = {
    "FATIGUE": "Frequency is high: the same people keep seeing it. Refresh creative or widen the audience.",
    "WEAK_HOOK": "Link CTR is well below the account median: the first 3 seconds / headline are not stopping the scroll.",
    "POST_CLICK": "People click but do not convert: check landing page speed, offer, price and message match.",
    "EXPENSIVE_REACH": "CPM is far above the account median: audience too narrow, placement too expensive, or low ad quality.",
}

ACTION_TEXT = {
    "KILL": "Pause. It has had a fair budget and is not converting at an acceptable cost.",
    "SCALE": "Scale: raise budget 15-20% every 48-72h while CPA holds (or duplicate into a scaling campaign).",
    "FIX": "Keep running but fix the flagged problem before adding budget.",
    "HOLD": "Hold. Performance is near target; let it gather data, no edits this week.",
    "WAIT": "Wait. Not enough spend yet to judge (less than 1x target CPA).",
}


def diagnose_entities(entities, target):
    med = medians(entities)
    R = RULES
    for e in entities:
        flags = []
        if e["frequency"] >= R["fatigue_freq"]:
            flags.append("FATIGUE")
        if e["impressions"] >= R["weak_hook_min_impr"] and med["ctr"] and e["ctr"] < R["weak_hook_ctr_ratio"] * med["ctr"]:
            flags.append("WEAK_HOOK")
        if (e["clicks"] >= R["post_click_min_clicks"] and med["cvr"] and e["ctr"] >= med["ctr"]
                and e["cvr"] < R["post_click_cvr_ratio"] * med["cvr"]):
            flags.append("POST_CLICK")
        if med["cpm"] and e["cpm"] > R["expensive_cpm_ratio"] * med["cpm"] and e["impressions"] >= 1000:
            flags.append("EXPENSIVE_REACH")

        s, res, cpa = e["spend"], e["results"], e["cpa"]
        x = s / target  # spend expressed in multiples of target CPA
        if res == 0 and s >= R["kill_no_result_mult"] * target:
            v, why = "KILL", f"0 results after {x:.1f}x target CPA in spend"
        elif cpa is not None and cpa > R["kill_cpa_mult"] * target and s >= R["kill_cpa_spend_mult"] * target:
            v, why = "KILL", f"CPA {cpa / target:.1f}x target after {x:.1f}x target CPA in spend"
        elif res == 0 and s < target:
            v, why = "WAIT", f"only {x:.1f}x target CPA spent, too early to judge"
        elif (cpa is not None and cpa <= R["scale_cpa_mult"] * target and res >= R["scale_min_results"]
              and e["frequency"] < R["scale_max_freq"] and "FATIGUE" not in flags):
            v, why = "SCALE", f"CPA {cpa / target:.0%} of target on {res:.0f} results, frequency {e['frequency']:.1f}"
        elif flags:
            v, why = "FIX", "performance problem flagged: " + ", ".join(flags)
        else:
            if res == 0:
                why = f"0 results at {x:.1f}x target CPA: watch, kill at {R['kill_no_result_mult']:.0f}x"
            elif cpa is not None and cpa <= R["scale_cpa_mult"] * target:
                why = f"CPA is good but scale blocked (frequency {e['frequency']:.1f} or fewer than {R['scale_min_results']} results)"
            else:
                why = f"CPA {cpa / target:.0%} of target, within tolerance"
            v = "HOLD"
        e["verdict"], e["flags"], e["reason"] = v, flags, why
    return entities, med


# --------------------------------------------------------------------------- #
# Naming convention lint
# --------------------------------------------------------------------------- #

DEFAULT_CONVENTION = {
    "separator": "_",
    "campaign": {
        "pattern": r"^(SALES|LEADS|TRAFFIC|AWARE|ENGAGE|APP|MSG)_(TOF|MOF|BOF|RET|ASC)_[A-Z]{2,5}_(CBO|ABO|ASC)_\d{4}(_.+)?$",
        "example": "SALES_TOF_US_CBO_2612",
        "tokens": ["OBJECTIVE", "FUNNEL", "GEO", "BUDGET", "YYMM", "optional-free-text"],
    },
    "adset": {
        "pattern": r"^(BROAD|INT|LAL\d*|CUSTOM|RET\d*|ADVPLUS)[A-Za-z0-9-]*_[A-Za-z0-9-]+_[A-Za-z0-9-]+(_.+)?$",
        "example": "LAL1-PURCH_ADVPLACE_PURCH",
        "tokens": ["AUDIENCE", "PLACEMENT", "OPTIMIZATION-EVENT", "optional"],
    },
    "ad": {
        "pattern": r"^(VID|IMG|CAR|COL|DPA|UGC)_[A-Za-z0-9-]+_[A-Za-z0-9-]+_V\d+(_.+)?$",
        "example": "VID_QUESTION_PAIN_V3",
        "tokens": ["FORMAT", "HOOK-TYPE", "ANGLE", "VERSION", "optional"],
    },
}


def lint_names(rows, convention):
    out = {}
    for level in ("campaign", "adset", "ad"):
        rule = convention.get(level)
        if not rule:
            continue
        rx = re.compile(rule["pattern"])
        names = sorted({r.get(level, "") for r in rows if r.get(level)})
        bad = [n for n in names if not rx.match(n)]
        out[level] = {"total": len(names), "non_compliant": bad, "example": rule.get("example"),
                      "tokens": rule.get("tokens")}
    return out


# --------------------------------------------------------------------------- #
# Audit (account health score)
# --------------------------------------------------------------------------- #

def audit(rows, target, days):
    ads = aggregate(rows, "ad")
    adsets = aggregate(rows, "adset")
    t = totals(ads)
    target_given = target is not None
    if not target_given:
        target = t["cpa"] or 1.0
    diagnose_entities(ads, target)
    spend = t["spend"] or 1.0
    checks = []

    def add(name, deduct, maxd, detail):
        checks.append({"check": name, "deduction": round(min(deduct, maxd), 1), "max": maxd, "detail": detail})

    killed = [a for a in ads if a["verdict"] == "KILL"]
    wasted = sum(a["spend"] for a in killed)
    kres = sum(a["results"] for a in killed)
    add("Wasted spend (ads that meet a KILL rule)", 25 * (wasted / spend) * 2, 25,
        f"${wasted:,.2f} = {wasted / spend:.0%} of spend on {len(killed)} ads, {kres:.0f} results"
        + (f" (${wasted / kres:,.2f} each)" if kres else ""))

    weekly = 7.0 / days
    starving = [s for s in adsets if s["spend"] > 0 and s["results"] * weekly < 50]
    st_share = sum(s["spend"] for s in starving) / spend
    add("Learning-phase fragmentation (ad sets under ~50 results/week)", 15 * st_share, 15,
        f"{len(starving)}/{len(adsets)} ad sets, {st_share:.0%} of spend. Consider consolidating.")

    single = [s for s in adsets if s["n_ads"] == 1]
    crowded = [s for s in adsets if s["n_ads"] > 6]
    add("Creative depth per ad set (1 ad or more than 6 ads)", 5 * bool(single) + 5 * bool(crowded), 10,
        f"{len(single)} ad sets with a single ad, {len(crowded)} with more than 6 ads")

    add("Audience fatigue (spend-weighted frequency)", 0 if t["frequency"] < 2.5 else (5 if t["frequency"] < 3.5 else 10), 10,
        f"frequency {t['frequency']:.2f} over {days} days")

    weak = sum(a["spend"] for a in ads if "WEAK_HOOK" in a["flags"])
    add("Spend on weak-hook ads (CTR < 60% of median)", 10 * (weak / spend) * 2, 10,
        f"${weak:,.2f} = {weak / spend:.0%} of spend")

    if target_given and t["cpa"]:
        over = max(0.0, t["cpa"] / target - 1)
        add("Account CPA vs target", 15 * over * 2, 15, f"CPA ${t['cpa']:,.2f} vs target ${target:,.2f}")
    else:
        add("Account CPA vs target", 0, 15, "no --target-cpa given; account CPA used as baseline")

    top = max(ads, key=lambda a: a["spend"]) if ads else None
    conc = (top["spend"] / spend) if top else 0
    add("Creative concentration (one ad > 60% of spend)", 5 if conc > 0.6 else 0, 5,
        f"top ad '{top['name'] if top else '-'}' = {conc:.0%} of spend")

    lint = lint_names(rows, DEFAULT_CONVENTION)
    tot = sum(v["total"] for v in lint.values()) or 1
    bad = sum(len(v["non_compliant"]) for v in lint.values())
    add("Naming convention compliance", 10 * bad / tot, 10, f"{bad}/{tot} names do not follow the convention")

    score = max(0, round(100 - sum(c["deduction"] for c in checks)))
    grade = "A" if score >= 85 else "B" if score >= 70 else "C" if score >= 55 else "D" if score >= 40 else "F"
    verdicts = {}
    for a in ads:
        verdicts.setdefault(a["verdict"], []).append(a)
    return {"score": score, "grade": grade, "days": days, "target_cpa": target, "target_given": target_given,
            "totals": t, "checks": checks, "ads": ads, "verdicts": verdicts}


# --------------------------------------------------------------------------- #
# Output helpers
# --------------------------------------------------------------------------- #

def money(x):
    return "-" if x is None else f"${x:,.2f}"


def pct(x):
    return f"{x:.2f}%"


def kpi_table(t, prev=None):
    rows = [("Spend", money(t["spend"]), "spend"), ("Results", f"{t['results']:,.0f}", "results"),
            ("CPA", money(t["cpa"]), "cpa"), ("ROAS", f"{t['roas']:.2f}x" if t["roas"] else "-", "roas"),
            ("Link CTR", pct(t["ctr"]), "ctr"), ("CPM", money(t["cpm"]), "cpm"),
            ("Frequency", f"{t['frequency']:.2f}", "frequency")]
    head = "| Metric | This period |" + (" Previous | Change |" if prev else "")
    sep = "|---|---|" + ("---|---|" if prev else "")
    lines = [head, sep]
    for label, val, key in rows:
        line = f"| {label} | {val} |"
        if prev:
            a, b = t.get(key), prev.get(key)
            fmt = {"spend": money, "cpa": money, "cpm": money,
                   "results": lambda x: f"{x:,.0f}", "roas": lambda x: f"{x:.2f}x" if x else "-",
                   "ctr": pct, "frequency": lambda x: f"{x:.2f}"}[key]
            pv = "-" if b is None else fmt(b)
            ch = f"{(a - b) / b:+.0%}" if (a is not None and b) else "-"
            line += f" {pv} | {ch} |"
        lines.append(line)
    return "\n".join(lines)


def label(e):
    return f"{e['name']} ({e['adset']})" if e.get("ad") else e["name"]


def ent_row(e):
    return (f"| {label(e)} | {money(e['spend'])} | {e['results']:.0f} | {money(e['cpa'])} | "
            f"{pct(e['ctr'])} | {money(e['cpm'])} | {e['frequency']:.2f} | **{e['verdict']}** | "
            f"{', '.join(e['flags']) or '-'} | {e['reason']} |")


ENT_HEAD = ("| Name | Spend | Results | CPA | CTR | CPM | Freq | Verdict | Flags | Why |\n"
            "|---|---|---|---|---|---|---|---|---|---|")


def _round(o):
    if isinstance(o, float):
        return round(o, 4)
    if isinstance(o, dict):
        return {k: _round(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_round(v) for v in o]
    return o


def jdump(obj):
    print(json.dumps(_round(obj), indent=2, default=str))


# --------------------------------------------------------------------------- #
# Commands
# --------------------------------------------------------------------------- #

def cmd_columns(a):
    rows, mapping, headers = load(a.file)
    print(f"{len(rows)} data rows, {len(headers)} columns\n")
    for k in ALIASES:
        print(f"  {k:12s} <- {mapping.get(k, '(not found)')}")
    missing = [k for k in ("campaign", "adset", "ad", "spend", "impressions", "clicks", "results") if k not in mapping]
    if missing:
        print(f"\nMissing recommended columns: {', '.join(missing)}")


def cmd_audit(a):
    rows, _, _ = load(a.file)
    res = audit(rows, a.target_cpa, period_days(rows))
    if a.json:
        res = dict(res)
        res["ads"] = [{k: v for k, v in x.items()} for x in res["ads"]]
        res["verdicts"] = {k: [x["name"] for x in v] for k, v in res["verdicts"].items()}
        return jdump(res)
    t = res["totals"]
    print(f"# Account audit: {res['score']}/100 (grade {res['grade']})\n")
    print(f"Period: {res['days']} days. Target CPA: {money(res['target_cpa'])}"
          f"{'' if res['target_given'] else ' (account average, no target given)'}\n")
    print(kpi_table(t) + "\n")
    print("## Checks\n\n| Check | Deduction | Detail |\n|---|---|---|")
    for c in res["checks"]:
        print(f"| {c['check']} | -{c['deduction']}/{c['max']} | {c['detail']} |")
    print("\n## Ad verdicts\n")
    for v in ("KILL", "FIX", "SCALE", "HOLD", "WAIT"):
        items = res["verdicts"].get(v, [])
        if items:
            print(f"- **{v}** ({len(items)}): " + ", ".join(label(i) for i in items))
    print("\nRun `mb.py diagnose` for the per-ad table and reasons.")


def cmd_diagnose(a):
    rows, _, _ = load(a.file)
    ents = aggregate(rows, a.level)
    t = totals(ents)
    target = a.target_cpa or t["cpa"] or 1.0
    ents, med = diagnose_entities(ents, target)
    order = {"KILL": 0, "FIX": 1, "SCALE": 2, "HOLD": 3, "WAIT": 4}
    ents.sort(key=lambda e: (order[e["verdict"]], -e["spend"]))
    if a.json:
        return jdump({"target_cpa": target, "medians": med, "rules": RULES, "entities": ents})
    print(f"# Diagnosis by {a.level} (target CPA {money(target)}"
          f"{'' if a.target_cpa else ', account average'})\n")
    print(f"Account medians: CTR {pct(med['ctr'])}, CPM {money(med['cpm'])}, CVR {pct(med['cvr'])}\n")
    print(ENT_HEAD)
    for e in ents:
        print(ent_row(e))
    print("\n## What the verdicts mean\n")
    for v, txt in ACTION_TEXT.items():
        print(f"- **{v}**: {txt}")
    print("\n## What the flags mean\n")
    for f, txt in FLAG_TEXT.items():
        print(f"- **{f}**: {txt}")


def cmd_report(a):
    rows, _, _ = load(a.file)
    ads = aggregate(rows, "ad")
    t = totals(ads)
    target = a.target_cpa or t["cpa"] or 1.0
    diagnose_entities(ads, target)
    prev_t = None
    if a.prev:
        prows, _, _ = load(a.prev)
        prev_t = totals(aggregate(prows, "ad"))
    starts = sorted(r["start"] for r in rows if r.get("start"))
    ends = sorted(r["end"] for r in rows if r.get("end"))
    period = f"{starts[0]} to {ends[-1]}" if starts and ends else f"last {period_days(rows)} days"
    print(f"# Weekly performance report{(' - ' + a.client) if a.client else ''}\n")
    print(f"Period: {period}\n")
    print("## Headline numbers\n")
    print(kpi_table(t, prev_t) + "\n")
    winners = sorted([x for x in ads if x["results"] >= 3 and x["cpa"]], key=lambda x: x["cpa"])[:3]
    losers = sorted([x for x in ads if x["verdict"] == "KILL"], key=lambda x: -x["spend"])[:3]
    print("## Best performing ads\n")
    for w in winners:
        print(f"- {label(w)}: {w['results']:.0f} results at {money(w['cpa'])} CPA, CTR {pct(w['ctr'])}")
    if not winners:
        print("- Not enough conversions yet to rank ads.")
    print("\n## Paused or to pause\n")
    for l in losers:
        print(f"- {label(l)}: {money(l['spend'])} spent, {l['results']:.0f} results")
    if not losers:
        print("- Nothing to pause this week.")
    counts = {}
    for x in ads:
        counts[x["verdict"]] = counts.get(x["verdict"], 0) + 1
    print("\n## Next week (draft actions)\n")
    for v in ("SCALE", "FIX", "KILL"):
        for x in [x for x in ads if x["verdict"] == v][:5]:
            why = "; ".join(FLAG_TEXT[f] for f in x["flags"]) if x["flags"] else ACTION_TEXT[v]
            print(f"- [{v}] {label(x)}: {x['reason']}. {why}")
    print(f"\n<!-- verdict counts: {counts}; target CPA {money(target)} -->")


def cmd_names(a):
    rows, _, _ = load(a.file)
    conv = DEFAULT_CONVENTION
    if a.convention:
        with open(a.convention) as f:
            conv = json.load(f)
    res = lint_names(rows, conv)
    if a.json:
        return jdump(res)
    for level, r in res.items():
        print(f"## {level}: {r['total'] - len(r['non_compliant'])}/{r['total']} compliant "
              f"(expected like `{r['example']}`, tokens: {' / '.join(r['tokens'] or [])})")
        for n in r["non_compliant"]:
            print(f"- `{n}`")
        print()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("columns", "audit", "diagnose", "report", "names"):
        sp = sub.add_parser(name)
        sp.add_argument("file")
        if name in ("audit", "diagnose", "report"):
            sp.add_argument("--target-cpa", type=float, default=None)
        if name in ("audit", "diagnose", "names"):
            sp.add_argument("--json", action="store_true")
        if name == "diagnose":
            sp.add_argument("--level", choices=["ad", "adset", "campaign"], default="ad")
        if name == "report":
            sp.add_argument("--prev", default=None)
            sp.add_argument("--client", default=None)
        if name == "names":
            sp.add_argument("--convention", default=None)
    a = p.parse_args(argv)
    {"columns": cmd_columns, "audit": cmd_audit, "diagnose": cmd_diagnose,
     "report": cmd_report, "names": cmd_names}[a.cmd](a)


if __name__ == "__main__":
    main()
