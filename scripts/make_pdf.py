#!/usr/bin/env python3
"""
Branded PDF for Core Update Page Triage - built by @nithinwebwrapper.

The @nithinwebwrapper watermark and credit are part of this tool's licence
(see LICENSE). They are drawn on top of every page and the PDF is locked
against editing.

    python3 make_pdf.py core_update_results.json core_update_report.pdf
"""
import json
import secrets
import sys
from urllib.parse import urlsplit

from reportlab.lib.colors import HexColor, Color
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.pdfencrypt import StandardEncryption
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

# ---- brand (web-wrapper.com palette) -----------------------------------------
BRAND = "@nithinwebwrapper"
BRAND_URL = "https://www.instagram.com/nithinwebwrapper/"
BG = HexColor("#F5F3EF")
INK = HexColor("#121212")
INK2 = HexColor("#5A5852")
MUTED = HexColor("#8E8B83")
LINE = HexColor("#DDD9D0")
TINT = HexColor("#EBE7DF")
CARD = HexColor("#FFFFFF")
ACCENT = HexColor("#E3A812")
DARK = HexColor("#111111")
ON_DARK = HexColor("#F5F3EF")
ON_DARK2 = HexColor("#A8A49B")
RED = HexColor("#B3261E")

VERDICT_STYLE = {   # text colour, background
    "CHECK TECHNICAL": (CARD, RED), "SEO NEEDED": (CARD, RED),
    "MONITOR": (INK, ACCENT), "MONITOR (CTR)": (INK, ACCENT), "OPPORTUNITY": (INK, HexColor("#F1D58A")),
    "NO ACTION": (INK, TINT), "WINNER": (ON_DARK, DARK), "LOW DATA": (INK2, TINT),
    "NO COMPARISON": (INK2, TINT),
}

W, H = A4
M = 18 * mm

S = {
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=26, leading=30, textColor=ON_DARK),
    "tag": ParagraphStyle("tag", fontName="Times-Italic", fontSize=14, leading=18, textColor=ACCENT),
    "meta": ParagraphStyle("meta", fontName="Helvetica", fontSize=9, leading=13, textColor=ON_DARK2),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=INK, spaceBefore=14, spaceAfter=6,
                         keepWithNext=1),
    "kicker": ParagraphStyle("kicker", fontName="Helvetica-Bold", fontSize=7.5, leading=10, textColor=INK2),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=9.5, leading=14, textColor=INK),
    "small": ParagraphStyle("small", fontName="Helvetica", fontSize=8, leading=11, textColor=INK2),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=8, leading=10.5, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=8, leading=10.5, textColor=INK),
    "head": ParagraphStyle("head", fontName="Helvetica-Bold", fontSize=7.5, leading=10, textColor=INK2),
    "verdict": ParagraphStyle("verdict", fontName="Helvetica-Bold", fontSize=13, leading=17, textColor=INK),
    "kpi": ParagraphStyle("kpi", fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=INK),
}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def safe(s):
    """Base PDF fonts only cover Latin-1; mark other scripts instead of printing boxes."""
    try:
        str(s).encode("latin-1")
        return esc(s)
    except UnicodeEncodeError:
        return "<i>(non-Latin search term, see CSV)</i>"


def path_of(url):
    u = urlsplit(url)
    p = u.path or "/"
    return esc(p if len(p) < 48 else p[:45] + "...")


def chg(a, b, invert=False, fmt="%+.0f%%"):
    """Coloured change string. invert=True when lower is better (position)."""
    if invert:
        if not a or not b:
            return "-"
        d = a - b
        good = d < 0
        txt = "%+.1f" % d
    else:
        d = (a - b) / b if b else (0 if a == 0 else 1)
        good = d >= 0
        txt = fmt % (d * 100)
    col = "#121212" if good else "#B3261E"
    arrow = "&#9650;" if good else "&#9660;"
    return '<font color="%s">%s %s</font>' % (col, arrow, txt)


# ---- page decoration (drawn on every page, watermark ON TOP of content) -----
def _background(c, doc):
    c.saveState()
    c.setFillColor(BG)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(ACCENT)
    c.rect(0, H - 4, W, 4, stroke=0, fill=1)
    c.setFont("Helvetica-Bold", 7.5)
    c.setFillColor(INK2)
    c.drawString(M, H - 12 * mm, "CORE UPDATE IMPACT REPORT")
    c.drawRightString(W - M, H - 12 * mm, "BUILT BY " + BRAND.upper())
    c.setStrokeColor(LINE)
    c.line(M, 13 * mm, W - M, 13 * mm)
    c.setFont("Helvetica", 7.5)
    c.drawString(M, 9 * mm, "Built by %s  |  instagram.com/nithinwebwrapper" % BRAND)
    c.linkURL(BRAND_URL, (M, 7 * mm, M + 230, 12 * mm), relative=0)
    c.drawRightString(W - M, 9 * mm, "Page %d" % doc.page)
    c.restoreState()


def _watermark(c, doc):
    c.saveState()
    c.setFillColor(Color(0.07, 0.07, 0.07, alpha=0.07))
    c.setFont("Helvetica-Bold", 40)
    c.translate(W / 2, H / 2)
    c.rotate(35)
    for y in (-300, 0, 300):
        c.drawCentredString(0, y, BRAND)
    c.restoreState()


class BrandedDoc(SimpleDocTemplate):
    def handle_pageBegin(self):
        super().handle_pageBegin()
        _background(self.canv, self)

    def handle_pageEnd(self):
        _watermark(self.canv, self)
        super().handle_pageEnd()


# ---- building blocks ---------------------------------------------------------
def table(data, widths, header=True, zebra=True, extra=None):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
          ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
          ("BACKGROUND", (0, 0), (-1, -1), CARD),
          ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE), ("BOX", (0, 0), (-1, -1), 0.4, LINE)]
    if header:
        st += [("BACKGROUND", (0, 0), (-1, 0), TINT)]
    t.setStyle(TableStyle(st + (extra or [])))
    return t


def H2(txt):
    return Paragraph(esc(txt), S["h2"])


def P(txt, style="body"):
    return Paragraph(txt, S[style])


def hero(res):
    m = res["meta"]
    up = m.get("update") or {}
    lines = []
    if up.get("name"):
        span = " (%s to %s)" % (up.get("start"), up.get("end")) if up.get("start") else ""
        lines.append("<b>Update:</b> %s%s" % (esc(up["name"]), esc(span)))
    if m.get("periods"):
        lines.append("<b>Compared:</b> %s  vs  %s" % (esc(m["periods"][0]), esc(m["periods"][1])))
    if m.get("filters", {}).get("Search type"):
        lines.append("<b>Search type:</b> %s" % esc(m["filters"]["Search type"]))
    lines.append("<b>Generated:</b> %s   |   <b>Built by</b> %s" % (esc(m["generated"]), BRAND))
    inner = [Paragraph("CORE UPDATE IMPACT REPORT", ParagraphStyle("k2", parent=S["kicker"], textColor=ACCENT)),
             Spacer(1, 4),
             Paragraph(esc(m.get("site") or "Your website"), S["h1"]), Spacer(1, 4),
             Paragraph("Should you do SEO on this page, or leave it alone?", S["tag"]), Spacer(1, 10),
             Paragraph("<br/>".join(lines), S["meta"])]
    t = Table([[inner]], colWidths=[W - 2 * M])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), DARK),
                           ("LEFTPADDING", (0, 0), (-1, -1), 18), ("RIGHTPADDING", (0, 0), (-1, -1), 18),
                           ("TOPPADDING", (0, 0), (-1, -1), 18), ("BOTTOMPADDING", (0, 0), (-1, -1), 18)]))
    return t


def verdict_box(res):
    v = res["verdict"]
    body = [Paragraph(esc(v["headline"]), S["verdict"])] + [Spacer(1, 4)] + \
           [P("&bull; " + esc(d)) for d in v["detail"]]
    bar = RED if v["level"] in ("broad", "isolated") else ACCENT
    t = Table([["", body]], colWidths=[5, W - 2 * M - 5])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, 0), bar), ("BACKGROUND", (1, 0), (1, 0), CARD),
                           ("BOX", (0, 0), (-1, -1), 0.4, LINE),
                           ("LEFTPADDING", (1, 0), (1, 0), 14), ("TOPPADDING", (0, 0), (-1, -1), 12),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 12)]))
    return t


def kpis(res):
    s = res["site"]
    if "pre" not in s:
        return Spacer(1, 1)
    a, b = s["post"], s["pre"]
    tiles = [("CLICKS", "%d" % a["clicks"], "before %d" % b["clicks"], chg(a["clicks"], b["clicks"])),
             ("IMPRESSIONS", "{:,}".format(int(a["impressions"])), "before {:,}".format(int(b["impressions"])),
              chg(a["impressions"], b["impressions"])),
             ("AVG POSITION", "%.1f" % a["position"], "before %.1f" % b["position"], chg(a["position"], b["position"], True)),
             ("CTR", "%.1f%%" % (a["ctr"] * 100), "before %.1f%%" % (b["ctr"] * 100), chg(a["ctr"], b["ctr"]))]
    cells = [[P(k, "kicker"), Paragraph(v, S["kpi"]), P("%s &nbsp; %s" % (bf, c), "small")] for k, v, bf, c in tiles]
    w = (W - 2 * M) / 4
    t = Table([cells], colWidths=[w] * 4)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), CARD), ("BOX", (0, 0), (-1, -1), 0.4, LINE),
                           ("LINEAFTER", (0, 0), (-2, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10)]))
    return t


def pill(v):
    fg, bg = VERDICT_STYLE.get(v, (INK, TINT))
    t = Table([[Paragraph('<font color="%s"><b>%s</b></font>' % (fg.hexval().replace("0x", "#"), esc(v)),
                          ParagraphStyle("p", fontName="Helvetica-Bold", fontSize=7, leading=9))]])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("LEFTPADDING", (0, 0), (-1, -1), 4),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 2),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def counts_row(res):
    order = ["SEO NEEDED", "CHECK TECHNICAL", "MONITOR", "MONITOR (CTR)", "OPPORTUNITY", "NO ACTION", "WINNER", "LOW DATA"]
    c = res["counts"]
    items = [(k, c.get(k, 0)) for k in order if c.get(k)]
    if not items:
        return Spacer(1, 1)
    def cell(k, n):
        c = Table([[pill(k), P("<b>%d</b> page%s" % (n, "" if n == 1 else "s"), "small")]], colWidths=[84, 44])
        c.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
        return c
    cols = 4
    cells = [cell(k, n) for k, n in items]
    grid = [cells[i:i + cols] + [""] * (cols - len(cells[i:i + cols])) for i in range(0, len(cells), cols)]
    t = Table(grid, colWidths=[(W - 2 * M) / cols] * cols, hAlign="LEFT")
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def pages_table(res):
    cmp_ = res["meta"]["comparable"]
    rows = [p for p in res["pages"] if p["verdict"] != "LOW DATA"]
    if not rows:
        return [P("No page had enough search data to judge.", "small")]
    data = [[P("PAGE", "head"), P("VERDICT", "head"), P("CLICKS", "head"), P("POSITION", "head"), P("WHAT TO DO", "head")]]
    for p in rows:
        clicks = ("%d &rarr; %d" % (p["pre_clicks"], p["post_clicks"])) if cmp_ else "%d" % p["post_clicks"]
        pos = ("%.1f &rarr; %.1f" % (p["pre_position"], p["post_position"])) if cmp_ else "%.1f" % p["post_position"]
        why = "<b>%s.</b> %s" % (esc(p["action"]), esc(p["reason"]))
        if p.get("opportunity") and p["verdict"] in ("NO ACTION", "WINNER"):
            why += ' <font color="#5A5852">Optional: %s</font>' % esc(p["opportunity"])
        data.append([P(path_of(p["key"]), "cellb"), pill(p["verdict"]), P(clicks, "cell"), P(pos, "cell"), P(why, "cell")])
    out = [table(data, [92, 82, 52, 58, W - 2 * M - 284])]
    low = res["counts"].get("LOW DATA", 0)
    if low:
        out += [Spacer(1, 4), P("%d more page(s) had fewer than %d impressions and were left out: too little data to judge."
                                % (low, res["meta"]["min_impressions"]), "small")]
    return out


def q_table(rows, title, note):
    if not rows:
        return []
    data = [[P("SEARCH TERM", "head"), P("IMPRESSIONS", "head"), P("CLICKS", "head"), P("POSITION", "head")]]
    for q in rows[:8]:
        data.append([P(safe(q["key"]), "cell"),
                     P("%d &rarr; %d" % (q["pre_impressions"], q["post_impressions"]), "cell"),
                     P("%d &rarr; %d" % (q["pre_clicks"], q["post_clicks"]), "cell"),
                     P(("%.1f &rarr; %.1f" % (q["pre_position"], q["post_position"])) if q["pre_position"] else
                       "new &rarr; %.1f" % q["post_position"], "cell")])
    return [KeepTogether([P("<b>%s</b>" % esc(title)), P(esc(note), "small"), Spacer(1, 4),
                          table(data, [W - 2 * M - 270, 95, 80, 95]), Spacer(1, 10)])]


def queries_section(res):
    q = res.get("queries")
    if not q:
        return []
    out = [H2("Search terms")]
    b, n = q["brand"], q["non_brand"]
    bt = ", ".join(q["brand_terms"][:4])
    data = [[P("", "head"), P("IMPRESSIONS", "head"), P("CLICKS", "head")],
            [P("<b>Brand searches</b> (%s)" % esc(bt), "cell"),
             P("%d &rarr; %d &nbsp; %s" % (b.get("pre_impressions", 0), b.get("post_impressions", 0),
                                         chg(b.get("post_impressions", 0), b.get("pre_impressions", 0))), "cell"),
             P("%d &rarr; %d" % (b.get("pre_clicks", 0), b.get("post_clicks", 0)), "cell")],
            [P("<b>Other searches</b>", "cell"),
             P("%d &rarr; %d &nbsp; %s" % (n.get("pre_impressions", 0), n.get("post_impressions", 0),
                                         chg(n.get("post_impressions", 0), n.get("pre_impressions", 0))), "cell"),
             P("%d &rarr; %d" % (n.get("pre_clicks", 0), n.get("post_clicks", 0)), "cell")]]
    out += [table(data, [W - 2 * M - 260, 150, 110]), Spacer(1, 4),
            P("%d search terms in total, %d new, %d disappeared. Search Console hides rare terms, so these totals "
              "are lower than the page totals." % (q["total"], q["new"], q["gone"]), "small"), Spacer(1, 10)]
    out += q_table(q["rank_drops"], "Search terms that dropped 5+ positions",
                   "Real ranking losses. Find the page that ranks for each one and review it.")
    out += q_table(q["zero_click_top"], "Top-3 rankings with zero clicks",
                   "You are visible but nobody clicks. Test a clearer title and meta description.")
    out += q_table(q["opportunities"], "Closest to page-1 gains (positions 4 to 20)",
                   "Optional upside, not caused by the update.")
    out += q_table(q["biggest_losses"][:6], "Biggest impression losses",
                   "If the position held steady, fewer people searched; it is not a ranking problem.")
    return out


def params_section(res):
    g = res.get("param_groups") or []
    if not g:
        return []
    data = [[P("PARAMETER", "head"), P("URLS", "head"), P("ON PAGE", "head"), P("LIKELY SOURCE", "head")]]
    for x in g:
        data.append([P("?" + esc(x["param"]), "cellb"), P("%d" % x["urls"], "cell"),
                     P(esc(", ".join(x["bases"])[:60]), "cell"), P(esc(x["source"]), "cell")])
    return [H2("Duplicate URLs with parameters"),
            P("Google is showing these addresses as separate pages. They are copies of a normal page with extra "
              "text after the <b>?</b>. Not a core-update issue, but worth tidying: make sure each page has a "
              "canonical tag pointing to its clean URL.", "body"), Spacer(1, 6),
            table(data, [110, 40, 120, W - 2 * M - 270])]


def dims_section(res):
    out = []
    for title, rows in (("Devices", res.get("devices")), ("Countries (top 8)", res.get("countries"))):
        if not rows or "pre_clicks" not in rows[0]:
            continue
        data = [[P(title.upper(), "head"), P("CLICKS", "head"), P("IMPRESSIONS", "head"), P("POSITION", "head")]]
        for r in rows:
            data.append([P(safe(r["key"]), "cellb"),
                         P("%d &rarr; %d" % (r["pre_clicks"], r["post_clicks"]), "cell"),
                         P("%d &rarr; %d &nbsp; %s" % (r["pre_impressions"], r["post_impressions"],
                                                     chg(r["post_impressions"], r["pre_impressions"])), "cell"),
                         P("%.1f &rarr; %.1f &nbsp; %s" % (r["pre_position"], r["post_position"],
                                                         chg(r["post_position"], r["pre_position"], True)), "cell")])
        out += [KeepTogether([table(data, [W - 2 * M - 330, 90, 130, 110]), Spacer(1, 10)])]
    return ([H2("Devices and countries")] + out) if out else []


GUIDANCE = [
    ("Most sites need to do nothing.", "Core updates are broad changes. They do not target specific sites or pages."),
    ("Wait before judging.", "Let the rollout finish, wait at least one full week, then compare with the period before it started."),
    ("Small drops: no action.", "Google's example is position 2 to 4. Don't change content that still performs."),
    ("Large drops: deeper review.", "Google's example is position 4 to 29. Review the page against the questions below."),
    ("No quick fixes.", "Make lasting improvements for readers, such as rewriting or restructuring. Delete only as a last resort."),
    ("Recovery takes time.", "From days to months, sometimes not until the next core update. There is no guarantee."),
]
QUESTIONS = [
    "Does the page offer original information, research or analysis?",
    "Is it a complete, substantial answer to what the searcher wanted?",
    "Does it add more value than the pages now ranking above it?",
    "Is it clear who wrote it, and do they show real experience or expertise?",
    "Are the title and headings accurate, not exaggerated?",
    "Would a reader leave satisfied, or need to search again?",
    "Was it made for people, or mainly to attract search traffic?",
]


def guidance_section(res):
    data = [[P("<b>%s</b>" % esc(a), "cell"), P(esc(b), "cell")] for a, b in GUIDANCE]
    out = [PageBreak(), H2("What Google says about core updates"),
           table(data, [150, W - 2 * M - 150], header=False), Spacer(1, 8),
           P("<b>Questions to ask about any page marked SEO NEEDED</b>"), Spacer(1, 3)]
    out += [P("&bull; " + esc(q), "cell") for q in QUESTIONS]
    out += [Spacer(1, 12), P("<b>How verdicts are decided</b>"),
            P("Google only gives two examples of drop size (2 to 4 is small, 4 to 29 is large). This report treats a "
              "drop of 10+ positions, falling off page 1, or losing half the clicks with a real rank loss as large; "
              "under 3 positions as small. Pages with fewer than %d impressions are not judged. These cut-offs are "
              "the tool's own, not Google rules." % res["meta"]["min_impressions"], "small"),
            Spacer(1, 8),
            P("Sources: developers.google.com/search/docs/appearance/core-updates, "
              "developers.google.com/search/docs/fundamentals/creating-helpful-content, status.search.google.com", "small"),
            Spacer(1, 14),
            P('Made with the free Core Update Page Triage skill, built by <a href="%s" color="#121212"><b>%s</b></a>. '
              'Follow on Instagram for more SEO tools.' % (BRAND_URL, BRAND), "body")]
    return out


def build(res, path):
    doc = BrandedDoc(path, pagesize=A4, leftMargin=M, rightMargin=M, topMargin=18 * mm, bottomMargin=18 * mm,
                     title="Core Update Impact Report - %s" % res["meta"].get("site", ""),
                     author=BRAND, subject="Built by " + BRAND, creator="Core Update Page Triage by " + BRAND,
                     encrypt=StandardEncryption("", ownerPassword=secrets.token_urlsafe(24), canPrint=1,
                                                canModify=0, canCopy=1, canAnnotate=0))
    story = [hero(res), Spacer(1, 12), verdict_box(res), Spacer(1, 10), kpis(res), Spacer(1, 6)]
    story += [H2("What to do with each page"), counts_row(res), Spacer(1, 6)] + pages_table(res)
    if res.get("next_steps"):
        story += [H2("Next steps")] + [P("<b>%d.</b> %s" % (i + 1, esc(s))) for i, s in enumerate(res["next_steps"])]
    if res.get("notes"):
        story += [H2("Expert notes")] + [P("&bull; " + esc(n)) for n in res["notes"]]
    story += params_section(res)
    story += queries_section(res)
    story += dims_section(res)
    story += guidance_section(res)
    doc.build(story)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1]) as fh:
        build(json.load(fh), sys.argv[2])
    print("Wrote", sys.argv[2])
