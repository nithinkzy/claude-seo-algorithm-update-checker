#!/usr/bin/env python3
"""
Core Update Page Triage - built by @nithinwebwrapper

Reads a Google Search Console "Compare" export (the ZIP, its folder, or just
Pages.csv) and decides page by page whether a page needs SEO work after a
Google core update or should be left alone, following
https://developers.google.com/search/docs/appearance/core-updates

Writes:  <out>/core_update_report.pdf   (branded, watermarked report)
         <out>/core_update_pages.csv    (every page with its verdict)
         <out>/core_update_results.json (raw results)

Usage:
  python3 triage.py <export.zip | export-folder | Pages.csv> --out-dir <dir>
         [--update-name "November 2026 core update" --update-start 2026-11-10 --update-end 2026-11-24]
         [--brand "speed7,speed 7"] [--notes notes.md] [--no-pdf]
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import sys
import zipfile
from collections import defaultdict
from urllib.parse import urlsplit, parse_qsl

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ thresholds
# Google's only magnitude examples: 2 -> 4 is "small" (no action),
# 4 -> 29 is "large" (deep assessment). Everything below is a heuristic
# anchored on those two examples.
DEFAULTS = dict(
    min_impressions=0,       # 0 = automatic (1% of site impressions, clamped 20..100)
    small_pos=3.0,
    large_pos=10.0,
    large_click_drop=0.50,
    moderate_click_drop=0.25,
    ctr_gap=0.5,
)
EXPECTED_CTR = [(1, .28), (2, .15), (3, .10), (4, .07), (5, .05), (6, .04), (7, .03), (8, .025),
                (9, .02), (10, .018), (15, .01), (20, .006), (999, .002)]
KNOWN_PARAMS = {
    "rwg_token": "Reserve with Google / Google Business Profile booking links",
    "gclid": "Google Ads click IDs", "fbclid": "Facebook click IDs", "srsltid": "Google Merchant/Shopping links",
    "utm_source": "campaign tracking tags", "utm_medium": "campaign tracking tags",
    "utm_campaign": "campaign tracking tags", "ref": "referral tags",
}


def expected_ctr(pos):
    for p, c in EXPECTED_CTR:
        if pos <= p + 0.5:
            return c
    return 0.002


def num(v):
    s = str(v if v is not None else "").strip().replace(",", "")
    if s in ("", "-", "—", "N/A", "n/a"):
        return 0.0
    pct = s.endswith("%")
    try:
        f = float(s.rstrip("%"))
    except ValueError:
        return 0.0
    return f / 100 if pct else f


def pct(a, b):
    return (a - b) / b if b else (0.0 if a == 0 else 1.0)


# ------------------------------------------------------------------ input
def open_export(path):
    """Return {lowercase filename: csv text}."""
    files = {}
    if os.path.isdir(path):
        for f in os.listdir(path):
            if f.lower().endswith(".csv"):
                with open(os.path.join(path, f), encoding="utf-8-sig") as fh:
                    files[f.lower()] = fh.read()
    elif path.lower().endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                if n.lower().endswith(".csv"):
                    files[os.path.basename(n).lower()] = z.read(n).decode("utf-8-sig")
    else:
        with open(path, encoding="utf-8-sig") as fh:
            files["pages.csv"] = fh.read()
    if "pages.csv" not in files:
        sys.exit("No Pages.csv found in %s. Export the Performance report from Search Console." % path)
    return files


def rows_of(text):
    return list(csv.DictReader(io.StringIO(text)))


DATE_RE = re.compile(r"(\d{4}-\d{1,2}-\d{1,2}|\d{1,2}/\d{1,2}/\d{2,4})")


def header_date(h):
    m = DATE_RE.search(h)
    if not m:
        return None
    s = m.group(1)
    for f in ("%Y-%m-%d", "%m/%d/%y", "%m/%d/%Y", "%d/%m/%Y"):
        try:
            return dt.datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


def period_columns(headers, swap=False):
    """Map metric -> (current_col, previous_col). Returns None if not a compare export."""
    out = {}
    for m in ("clicks", "impressions", "ctr", "position"):
        cols = [h for h in headers if re.search(r"\b%s\b" % m, h.lower())]
        if len(cols) < 2:
            if m in ("clicks", "impressions", "position"):
                return None
            continue
        prev = [c for c in cols if re.search(r"previous|prior|before", c.lower())]
        cur = [c for c in cols if c not in prev]
        if prev and cur:
            pair = (cur[0], prev[0])
        else:
            d0, d1 = header_date(cols[0]), header_date(cols[1])
            pair = (cols[1], cols[0]) if (d0 and d1 and d1 > d0) else (cols[0], cols[1])
        out[m] = (pair[1], pair[0]) if swap else pair
    return out


def label_of(col, metric):
    return re.sub(r"\s*\b%s\b\s*" % metric, " ", col, flags=re.I).strip() or col


def load_dim(text, swap):
    rows = rows_of(text)
    if not rows:
        return [], None
    headers = list(rows[0].keys())
    key = headers[0]
    cols = period_columns(headers, swap)
    out = []
    for r in rows:
        k = (r.get(key) or "").strip()
        if not k:
            continue
        d = {"key": k}
        if cols:
            for m, (c, p) in cols.items():
                d["post_" + m], d["pre_" + m] = num(r.get(c)), num(r.get(p))
            for s in ("pre", "post"):
                if s + "_ctr" not in d:
                    d[s + "_ctr"] = d[s + "_clicks"] / d[s + "_impressions"] if d[s + "_impressions"] else 0
        else:
            for m in ("clicks", "impressions", "ctr", "position"):
                c = next((h for h in headers if m in h.lower()), None)
                d["post_" + m] = num(r.get(c)) if c else 0
        out.append(d)
    labels = (label_of(cols["clicks"][0], "clicks"), label_of(cols["clicks"][1], "clicks")) if cols else None
    return out, labels


# ------------------------------------------------------------------ pages
def classify(d, t, comparable):
    post_pos, post_imp, post_ctr = d["post_position"], d["post_impressions"], d["post_ctr"]
    opp = ""
    if 3.5 < post_pos <= 20 and post_imp >= t["min_impressions"] and post_ctr < expected_ctr(post_pos) * t["ctr_gap"]:
        opp = "CTR is low for position %.1f: test a clearer title and meta description." % post_pos
    elif 3.5 < post_pos <= 15 and post_imp >= t["min_impressions"] * 5:
        opp = "Many impressions at position %.1f: close to the top spots." % post_pos
    d["opportunity"] = opp

    if not comparable:
        if opp:
            return "OPPORTUNITY", "Optional improvement", opp
        return "NO COMPARISON", "Export with Compare to judge", ""

    pre_pos, pre_imp = d["pre_position"], d["pre_impressions"]
    pos_delta = post_pos - pre_pos if pre_pos and post_pos else 0.0
    clk_delta = pct(d["post_clicks"], d["pre_clicks"])
    d["position_change"], d["clicks_change"] = pos_delta, clk_delta

    if pre_imp < t["min_impressions"] and post_imp < t["min_impressions"]:
        return "LOW DATA", "Leave alone", "Fewer than %d impressions in both periods." % t["min_impressions"]
    if pre_imp >= t["min_impressions"] and post_imp < pre_imp * 0.05:
        return ("CHECK TECHNICAL", "Check indexing first",
                "Impressions collapsed (%d to %d). That pattern points to indexing, redirect, noindex or a manual "
                "action, not a core update. Inspect the URL in Search Console." % (pre_imp, post_imp))
    if pos_delta <= -1 or (clk_delta >= 0.10 and pos_delta <= 0.5):
        return ("WINNER", "Leave alone",
                "Improved: position %.1f to %.1f, clicks %+.0f%%. Keep it as it is." % (pre_pos, post_pos, clk_delta * 100))
    if pos_delta >= t["large_pos"] or (pre_pos <= 10 and post_pos > 20) or \
            (clk_delta <= -t["large_click_drop"] and pos_delta >= t["small_pos"]):
        return ("SEO NEEDED", "Deep content review",
                "Large drop: position %.1f to %.1f, clicks %+.0f%%. Run the helpful-content self-assessment and compare "
                "with the pages now ranking above it. Rewrite or restructure for readers; remove only as a last resort."
                % (pre_pos, post_pos, clk_delta * 100))
    if pos_delta < t["small_pos"] and clk_delta <= -t["moderate_click_drop"]:
        return ("MONITOR (CTR)", "No content change yet",
                "Rank is stable (%.1f to %.1f) but clicks %+.0f%%. Likely fewer searches, seasonality or a changed "
                "results page, not a ranking loss." % (pre_pos, post_pos, clk_delta * 100))
    if pos_delta < t["small_pos"]:
        return ("NO ACTION", "Leave alone",
                "Small change: position %.1f to %.1f, clicks %+.0f%%. Google: small drops like 2 to 4 need no action."
                % (pre_pos, post_pos, clk_delta * 100))
    return ("MONITOR", "Watch, small fixes only",
            "Moderate drop: position %.1f to %.1f, clicks %+.0f%%. Avoid big changes; re-check after the next update."
            % (pre_pos, post_pos, clk_delta * 100))


PRIORITY = ["CHECK TECHNICAL", "SEO NEEDED", "MONITOR", "MONITOR (CTR)", "OPPORTUNITY", "NO ACTION", "WINNER",
            "LOW DATA", "NO COMPARISON"]


def split_params(pages):
    """Separate URLs that are query-string variants of another page."""
    clean, groups = [], defaultdict(lambda: {"urls": 0, "pre_clicks": 0, "post_clicks": 0,
                                              "pre_impressions": 0, "post_impressions": 0, "bases": set()})
    for p in pages:
        u = urlsplit(p["key"])
        if u.query:
            names = [k for k, _ in parse_qsl(u.query, keep_blank_values=True)] or [u.query.split("=")[0]]
            g = groups[next((n for n in names if n in KNOWN_PARAMS), names[0])]
            g["urls"] += 1
            g["bases"].add(u.path or "/")
            for k in ("pre_clicks", "post_clicks", "pre_impressions", "post_impressions"):
                g[k] += p.get(k, 0)
        else:
            clean.append(p)
    out = []
    for name, g in sorted(groups.items(), key=lambda x: -x[1]["urls"]):
        g["param"], g["bases"] = name, sorted(g["bases"])
        g["source"] = KNOWN_PARAMS.get(name, "URL parameters")
        out.append(g)
    return clean, out


# ------------------------------------------------------------------ queries
def latin(s):
    try:
        s.encode("latin-1")
        return True
    except UnicodeEncodeError:
        return False


def query_insights(queries, brand_terms, comparable):
    if not queries or not comparable:
        return None
    norm = lambda s: re.sub(r"[\s\-_.]", "", s.lower())
    bt = [norm(b) for b in brand_terms if b.strip()]
    is_brand = lambda q: any(b and b in norm(q) for b in bt)
    agg = {k: defaultdict(float) for k in ("brand", "non_brand")}
    for q in queries:
        a = agg["brand" if is_brand(q["key"]) else "non_brand"]
        for k in ("pre_clicks", "post_clicks", "pre_impressions", "post_impressions"):
            a[k] += q[k]
    slim = lambda q: {k: q[k] for k in ("key", "pre_clicks", "post_clicks", "pre_impressions",
                                        "post_impressions", "pre_position", "post_position")}
    lost = sorted(queries, key=lambda q: q["post_impressions"] - q["pre_impressions"])
    drops = [q for q in queries if q["pre_impressions"] >= 10 and q["pre_position"] and q["post_position"]
             and q["post_position"] - q["pre_position"] >= 5]
    opps = [q for q in queries if 3.5 < q["post_position"] <= 20 and q["post_impressions"] >= 15]
    zero = [q for q in queries if 0 < q["post_position"] <= 3 and q["post_impressions"] >= 15 and q["post_clicks"] == 0]
    return {
        "brand_terms": brand_terms,
        "brand": dict(agg["brand"]), "non_brand": dict(agg["non_brand"]),
        "total": len(queries),
        "new": sum(1 for q in queries if q["pre_impressions"] == 0 and q["post_impressions"] >= 5),
        "gone": sum(1 for q in queries if q["post_impressions"] == 0 and q["pre_impressions"] >= 5),
        "biggest_losses": [slim(q) for q in lost if q["post_impressions"] < q["pre_impressions"]][:10],
        "rank_drops": [slim(q) for q in sorted(drops, key=lambda q: -q["pre_impressions"])][:10],
        "opportunities": [slim(q) for q in sorted(opps, key=lambda q: -q["post_impressions"])][:10],
        "zero_click_top": [slim(q) for q in sorted(zero, key=lambda q: -q["post_impressions"])][:10],
    }


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export")
    ap.add_argument("--out-dir", default="core-update-report")
    ap.add_argument("--update-name", default="")
    ap.add_argument("--update-start", default="")
    ap.add_argument("--update-end", default="")
    ap.add_argument("--brand", default="", help="comma-separated brand terms (default: from the domain name)")
    ap.add_argument("--notes", help="markdown/text file of extra expert notes to add to the PDF (one bullet per line)")
    ap.add_argument("--swap", action="store_true", help="the export lists the BEFORE period first")
    ap.add_argument("--no-pdf", action="store_true")
    for k, v in DEFAULTS.items():
        ap.add_argument("--" + k.replace("_", "-"), type=type(v), default=v)
    a = ap.parse_args()

    files = open_export(a.export)
    pages, labels = load_dim(files["pages.csv"], a.swap)
    comparable = labels is not None
    site_host = urlsplit(pages[0]["key"]).netloc if pages else ""

    t = {k: getattr(a, k) for k in DEFAULTS}
    total_pre = sum(p.get("pre_impressions", p["post_impressions"]) for p in pages)
    if not t["min_impressions"]:
        t["min_impressions"] = int(min(100, max(20, total_pre * 0.01)))

    clean, params = split_params(pages)
    for p in clean:
        p["verdict"], p["action"], p["reason"] = classify(p, t, comparable)
    clean.sort(key=lambda p: (PRIORITY.index(p["verdict"]), -p.get("pre_clicks", p["post_clicks"])))

    # site totals: from all pages (incl. parameter URLs)
    site = {}
    for s in (("pre", "post") if comparable else ("post",)):
        imp = sum(p[s + "_impressions"] for p in pages)
        site[s] = {"clicks": sum(p[s + "_clicks"] for p in pages), "impressions": imp,
                   "position": (sum(p[s + "_position"] * p[s + "_impressions"] for p in pages) / imp) if imp else 0}
        site[s]["ctr"] = site[s]["clicks"] / imp if imp else 0

    brand = [b.strip() for b in a.brand.split(",")] if a.brand else []
    if not brand and site_host:
        label = site_host.replace("www.", "").split(".")[0]
        brand = [label] + ([label[:-2]] if len(label) > 5 and re.search(r"(sa|uk|in|ae|us|au)$", label) else [])
    queries, _ = load_dim(files.get("queries.csv", ""), a.swap) if "queries.csv" in files else ([], None)
    qi = query_insights(queries, brand, comparable)
    devices = load_dim(files["devices.csv"], a.swap)[0] if "devices.csv" in files else []
    countries = load_dim(files["countries.csv"], a.swap)[0][:8] if "countries.csv" in files else []
    filters = {}
    if "filters.csv" in files:
        for r in rows_of(files["filters.csv"]):
            vals = list(r.values())
            if len(vals) >= 2:
                filters[vals[0]] = vals[1]

    counts = defaultdict(int)
    for p in clean:
        counts[p["verdict"]] += 1

    # ---- site verdict
    verdict = {"level": "unknown", "headline": "", "detail": []}
    if comparable:
        judged = [p for p in clean if p["verdict"] not in ("LOW DATA",)]
        big = counts["SEO NEEDED"]
        clk = pct(site["post"]["clicks"], site["pre"]["clicks"])
        imp = pct(site["post"]["impressions"], site["pre"]["impressions"])
        share = big / len(judged) if judged else 0
        if clk <= -0.20 and share >= 0.25:
            verdict.update(level="broad", headline="Broad drop across the site: a site-wide content review is needed.")
        elif big:
            verdict.update(level="isolated", headline="Isolated drops: only %d page%s need%s SEO work." %
                           (big, "s" if big > 1 else "", "" if big > 1 else "s"))
        else:
            verdict.update(level="none", headline="No core-update damage: no page needs SEO recovery work.")
        verdict["detail"].append("Clicks %+.0f%%, impressions %+.0f%%, average position %.1f to %.1f." %
                                 (clk * 100, imp * 100, site["pre"]["position"], site["post"]["position"]))
        if qi:
            b, n = qi["brand"], qi["non_brand"]
            bl = b.get("pre_impressions", 0) - b.get("post_impressions", 0)
            nl = n.get("pre_impressions", 0) - n.get("post_impressions", 0)
            if imp < -0.10 and bl > 0 and bl >= 0.4 * (bl + max(nl, 0)):
                verdict["detail"].append(
                    "Brand-name searches fell (%d to %d impressions)%s." % (
                        b.get("pre_impressions", 0), b.get("post_impressions", 0),
                        ": most of the lost impressions are lower demand, not lower rankings" if not big else
                        ", which explains part of the loss alongside the ranking drops below"))
        if site["post"]["position"] and site["pre"]["position"] and site["post"]["position"] < site["pre"]["position"] and imp < 0:
            verdict["detail"].append("Positions improved while impressions fell: a demand change, not a penalty.")
    else:
        verdict.update(level="no-compare", headline="This export has no Compare period, so core-update impact cannot be judged.")

    # ---- next steps (deterministic)
    steps = []
    if counts["CHECK TECHNICAL"]:
        steps.append("Inspect the %d page(s) marked CHECK TECHNICAL in Search Console (URL Inspection, Page indexing)." % counts["CHECK TECHNICAL"])
    if counts["SEO NEEDED"]:
        steps.append("Review the %d page(s) marked SEO NEEDED with Google's helpful-content questions (see the last page)." % counts["SEO NEEDED"])
    if params:
        steps.append("Add or check the canonical tag on pages that appear with URL parameters (%s), so Google shows the clean URL."
                     % ", ".join("?" + g["param"] for g in params[:3]))
    if qi and qi["rank_drops"]:
        steps.append("Check which page ranks for the search terms that dropped 5+ positions (Search Console: filter by query).")
    if qi and qi["zero_click_top"]:
        steps.append("Rewrite titles and meta descriptions for search terms where you rank in the top 3 but get no clicks.")
    if qi and qi["opportunities"]:
        steps.append("Strengthen the pages for search terms ranking in positions 4 to 20; they are closest to page-1 gains.")
    steps.append("Leave every page marked NO ACTION or WINNER as it is. Google warns against changing content that still performs.")
    steps.append("Re-run this report after the next core update. Recovery can take months and is not guaranteed.")

    notes = []
    if a.notes and os.path.exists(a.notes):
        with open(a.notes, encoding="utf-8") as fh:
            notes = [re.sub(r"^\s*[-*•]\s*", "", l).strip() for l in fh if l.strip() and not l.startswith("#")]

    res = {
        "meta": {"site": site_host, "input": os.path.basename(os.path.normpath(a.export)),
                 "generated": dt.date.today().isoformat(), "periods": labels, "filters": filters,
                 "update": {"name": a.update_name, "start": a.update_start, "end": a.update_end},
                 "min_impressions": t["min_impressions"], "comparable": comparable},
        "site": site, "verdict": verdict, "counts": dict(counts),
        "pages": clean, "param_groups": params, "queries": qi,
        "devices": devices, "countries": countries, "next_steps": steps, "notes": notes,
    }

    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, "core_update_results.json"), "w") as fh:
        json.dump(res, fh, indent=1, default=str)
    keys = ["pre_clicks", "post_clicks", "pre_impressions", "post_impressions", "pre_position", "post_position"]
    with open(os.path.join(a.out_dir, "core_update_pages.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["page", "verdict", "action"] + [k for k in keys if k in clean[0]] + ["reason", "opportunity"])
        for p in clean:
            w.writerow([p["key"], p["verdict"], p["action"]] + [round(p[k], 2) for k in keys if k in p] +
                       [p["reason"], p.get("opportunity", "")])
        for g in params:
            w.writerow(["%d URLs with ?%s on %s" % (g["urls"], g["param"], ", ".join(g["bases"])), "PARAMETER URLS",
                        "Check canonical"] + [g.get(k, "") for k in keys if k in clean[0]] + [g["source"], ""])

    # ---- console summary for the assistant
    print("SITE:", site_host, "| comparable:", comparable, "| min impressions:", t["min_impressions"])
    print("VERDICT:", verdict["headline"])
    for d_ in verdict["detail"]:
        print("  -", d_)
    print("COUNTS:", dict(counts))
    for p in clean:
        if p["verdict"] in PRIORITY[:5]:
            print("  [%s] %s - %s" % (p["verdict"], p["key"], p["reason"]))
    for g in params:
        print("  [PARAMS] %d URLs with ?%s (%s)" % (g["urls"], g["param"], g["source"]))

    if not a.no_pdf:
        sys.path.insert(0, HERE)
        import make_pdf
        pdf = os.path.join(a.out_dir, "core_update_report.pdf")
        make_pdf.build(res, pdf)
        print("PDF:", pdf)
    print("CSV:", os.path.join(a.out_dir, "core_update_pages.csv"))


if __name__ == "__main__":
    main()
