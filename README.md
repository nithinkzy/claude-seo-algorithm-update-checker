<div align="center">

# Algorithm Update Checker — a Claude SEO Skill for Google Core Updates

**Find out if a Google core update hurt your site, and which pages actually need SEO work.**

[![CI](https://github.com/nithinkzy/claude-seo-algorithm-update-checker/actions/workflows/ci.yml/badge.svg)](https://github.com/nithinkzy/claude-seo-algorithm-update-checker/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/nithinkzy/claude-seo-algorithm-update-checker?color=E3A812)](https://github.com/nithinkzy/claude-seo-algorithm-update-checker/releases)
![Python](https://img.shields.io/badge/python-3.9%2B-121212)
![Claude Skill](https://img.shields.io/badge/Claude-Skill-E3A812)
[![License](https://img.shields.io/badge/license-attribution-5A5852)](LICENSE)

Built by **[@nithinwebwrapper](https://www.instagram.com/nithinwebwrapper/)**

<img src="docs/images/report-page-1.png" alt="Algorithm update checker PDF report showing a page-by-page Google core update verdict" width="640">

</div>

---

## Table of contents

- [What it does](#what-it-does)
- [Install](#install)
- [How to use it](#how-to-use-it)
- [What the verdicts mean](#what-the-verdicts-mean)
- [What's in the PDF report](#whats-in-the-pdf-report)
- [Run it without Claude](#run-it-without-claude)
- [FAQ](#faq)
- [Contributing](#contributing)
- [Licence](#licence)

## What it does

Most algorithm update checkers only tell you *when* Google changed something. This **Claude SEO skill** tells you *what it did to your site*, page by page, using your own Google Search Console data and [Google's official core update guidance](https://developers.google.com/search/docs/appearance/core-updates).

1. **Shows the latest Google core update**, with start and end dates read live from the [Google Search Status Dashboard](https://status.search.google.com/products/rGHU1u87FJnkP6W2GwMi/history).
2. **Tells you exactly what to export** from Search Console, with the before and after dates filled in. If it's too early to judge, it says so (Google recommends waiting a full week after rollout).
3. **Gives every page a verdict**: do SEO on it, check it, watch it, or leave it alone.
4. **Creates a clean PDF report** you can keep or send to a client.

## Install

### Claude Code

```bash
git clone https://github.com/nithinkzy/claude-seo-algorithm-update-checker.git ~/.claude/skills/core-update-page-triage
```

```bash
python3 -m pip install -r ~/.claude/skills/core-update-page-triage/requirements.txt
```

### Claude.ai and the Claude desktop app

1. Download `core-update-page-triage.skill` from the [latest release](https://github.com/nithinkzy/claude-seo-algorithm-update-checker/releases/latest).
2. In Claude, open **Settings → Capabilities → Skills → Upload skill** and choose the file.

Requirements: Python 3.9 or newer, and [ReportLab](https://pypi.org/project/reportlab/) for the PDF (installed by the command above).

## How to use it

Ask Claude:

> Was my site hit by the latest Google core update?

Claude shows the latest update dates and the export steps:

1. Open **Google Search Console → Performance → Search results**.
2. Click **Date → Compare → Custom** and enter the two date ranges Claude gives you.
3. Click **Export → Download CSV**.
4. Send the ZIP to Claude.

You get `core_update_report.pdf`, plus `core_update_pages.csv` with every page and its verdict.

## What the verdicts mean

| Verdict | What happened | What to do |
|---|---|---|
| **SEO NEEDED** | Large drop: about 10+ positions, fell off page 1, or half the clicks gone with a real rank loss | Review the page with Google's helpful-content questions and improve it for readers |
| **CHECK TECHNICAL** | The page almost vanished from search | Check indexing, redirects and manual actions first. This is rarely a core update |
| **MONITOR** | Moderate drop | No big changes. Re-check after the next update |
| **MONITOR (CTR)** | Ranking steady, clicks down | Lower demand or a changed results page, not a ranking problem |
| **NO ACTION** | Small move, like Google's "2 → 4" example | Leave it alone |
| **WINNER** | Improved | Leave it alone |
| **LOW DATA** | Too few impressions | Not judged |

Google gives only two examples of drop size: position 2 → 4 is small, and 4 → 29 is large. The cut-offs above are built around those two examples. They are this tool's rules, not Google's.

## What's in the PDF report

- Site verdict: no damage, isolated drops, or a broad drop
- Clicks, impressions, average position and CTR, before and after
- A page-by-page table with what to do
- Brand vs non-brand searches, so you can tell a drop in demand from a drop in rankings
- Search terms that lost rankings, top-3 rankings with zero clicks, and near-page-1 opportunities
- Duplicate URLs with parameters (`?utm_source=`, `?rwg_token=`, …)
- Devices and countries
- A summary of Google's guidance and the self-assessment questions

See a full example: [`examples/sample-report.pdf`](examples/sample-report.pdf) (made from fictional data).

## Run it without Claude

```bash
python3 scripts/latest_core_update.py
```

```bash
python3 scripts/triage.py path/to/export.zip --out-dir report --brand "yourbrand,your brand"
```

Try it on the sample data:

```bash
python3 scripts/triage.py examples/sample-export --out-dir report --brand example
```

Options: `--update-name`, `--update-start`, `--update-end`, `--notes notes.md`, `--min-impressions`, `--large-pos`, `--small-pos`, `--swap`, `--no-pdf`. Run `python3 scripts/triage.py -h` for details.

## FAQ

**How do I know if a Google core update hit my site?**
Compare Search Console data from after the rollout finished with the same number of days before it started. This skill picks those dates for you and checks each page.

**My traffic dropped. Should I change my pages straight away?**
Usually not. Google advises against quick fixes and against changing content that still performs well. Only large, lasting drops call for a deeper review. The report tells you which pages those are.

**How long does core update recovery take?**
From a few days to several months. Sometimes it only shows at the next core update, and recovery isn't guaranteed.

**Is a core update a penalty?**
No. Core updates are broad changes and don't target specific sites. A lower position often means other pages are now judged more helpful.

**Does my data leave my computer?**
No. Your Search Console export is processed locally. The only network request is to Google's public status page for the update dates.

## Contributing

Issues and pull requests are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md) first.

## Licence

Free to use, share and use for client work. Every report must keep the **@nithinwebwrapper** credit and watermark. See [LICENSE](LICENSE).

Not affiliated with or endorsed by Google or Anthropic.

---

<div align="center">

Built by **[@nithinwebwrapper](https://www.instagram.com/nithinwebwrapper/)**. Follow on Instagram for more SEO tools.

</div>
