#!/usr/bin/env python3
"""
Show the latest Google core update (start / end dates, live from the Google
Search Status Dashboard) and the exact Search Console "Compare" dates to export.

    python3 latest_core_update.py            # human-readable
    python3 latest_core_update.py --json     # machine-readable

Built by @nithinwebwrapper. Stdlib only.
"""
import argparse
import datetime as dt
import json
import sys
import urllib.request

FEED = "https://status.search.google.com/incidents.json"
DASHBOARD = "https://status.search.google.com/products/rGHU1u87FJnkP6W2GwMi/history"
GSC_LAG_DAYS = 2      # Search Console data is usually ~2 days behind
MAX_WINDOW = 28       # compare up to 4 weeks on each side
WAIT_DAYS = 7         # Google: wait at least one full week after rollout completes


def d(iso):
    return dt.date.fromisoformat(iso[:10])


def fetch():
    req = urllib.request.Request(FEED, headers={"User-Agent": "core-update-page-triage/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def core_updates(incidents):
    out = []
    for i in incidents:
        name = i.get("external_desc", "")
        if "core update" not in name.lower():
            continue
        texts = [(u.get("when", ""), u.get("text", "")) for u in i.get("updates", [])]
        released = [w for w, t in texts if t.lower().startswith("released") or "rollout started" in t.lower()]
        start = d(min(released)) if released else None
        end = d(i["end"]) if i.get("end") else None
        if end:
            state = "completed"
        elif start:
            state = "rolling out"
        else:
            state = "announced"
        out.append({"name": name, "start": start, "end": end, "state": state,
                    "announced": d(i["begin"]), "uri": "https://status.search.google.com/" + i.get("uri", "")})
    out.sort(key=lambda u: u["start"] or u["announced"], reverse=True)
    return out


def plan(update, today):
    after_start = update["end"] + dt.timedelta(days=1)
    last_data = today - dt.timedelta(days=GSC_LAG_DAYS)
    after_end = min(last_data, after_start + dt.timedelta(days=MAX_WINDOW - 1))
    n = (after_end - after_start).days + 1
    ready_on = update["end"] + dt.timedelta(days=WAIT_DAYS + GSC_LAG_DAYS)
    p = {"ready": today >= ready_on, "ready_on": ready_on, "days_after": max(n, 0)}
    if n >= 1:
        before_end = update["start"] - dt.timedelta(days=1)
        p.update(after=(after_start, after_end),
                 before=(before_end - dt.timedelta(days=n - 1), before_end))
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--today", help="override today's date (YYYY-MM-DD)")
    a = ap.parse_args()
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    try:
        ups = core_updates(fetch())
    except Exception as e:  # network blocked etc.
        sys.exit("Could not read the Google Search Status Dashboard (%s).\nOpen %s and read the dates manually." % (e, DASHBOARD))

    done = [u for u in ups if u["state"] == "completed"]
    if not done:
        sys.exit("No completed core update found in the feed. Check %s" % DASHBOARD)
    latest = done[0]
    pending = [u for u in ups if u["state"] != "completed" and (u["start"] or u["announced"]) >= latest["end"]]
    p = plan(latest, today)

    if a.json:
        conv = lambda o: o.isoformat() if isinstance(o, dt.date) else o
        print(json.dumps({"latest_completed": latest, "pending": pending, "plan": p, "dashboard": DASHBOARD,
                          "recent": ups[:5]}, default=conv, indent=2))
        return

    fmt = lambda x: x.strftime("%d %b %Y")
    print("LATEST COMPLETED GOOGLE CORE UPDATE")
    print("  %s" % latest["name"])
    print("  Rollout started : %s" % fmt(latest["start"]) if latest["start"] else "  Rollout started : (see dashboard)")
    print("  Rollout finished: %s" % fmt(latest["end"]))
    for u in pending:
        print("\n  NOTE: %s is %s%s." % (u["name"], u["state"].upper(),
              (" since " + fmt(u["start"])) if u["start"] else " (announced %s, not rolling out yet)" % fmt(u["announced"])))
    print()
    if not p["ready"]:
        print("TOO EARLY: Google recommends waiting at least one full week after the rollout finishes.")
        print("  Run the analysis on or after %s for reliable results." % fmt(p["ready_on"]))
        print("  The dates below cover only %d day(s) after the update." % p["days_after"])
        r = plan(latest, p["ready_on"])
        print("  From %s, use AFTER %s to %s vs BEFORE %s to %s." % (
            fmt(p["ready_on"]), fmt(r["after"][0]), fmt(r["after"][1]), fmt(r["before"][0]), fmt(r["before"][1])))
        print()
    if "after" in p:
        print("EXPORT THIS FROM GOOGLE SEARCH CONSOLE")
        print("  1. Search Console > Performance > Search results")
        print("  2. Click the Date filter > Compare > Custom")
        print("  3. First range  (AFTER the update) : %s  to  %s" % tuple(fmt(x) for x in p["after"]))
        print("     Second range (BEFORE the update): %s  to  %s" % tuple(fmt(x) for x in p["before"]))
        print("  4. Apply, then click Export (top right) > Download CSV")
        print("  5. Give the downloaded ZIP (or its unzipped folder) to Claude")
    print("\nSource: %s" % DASHBOARD)
    print("Built by @nithinwebwrapper")


if __name__ == "__main__":
    main()
