#!/usr/bin/env python3
"""Generate the static pages of Beautiful Danish Data from data/*.json.

Run `python3 build.py` after editing data/papers.json or data/variables.json.
"""
from datetime import date
from itertools import groupby
import hashlib
import html
import importlib.util
import re
import json
import math
import struct
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Changes whenever the stylesheet does, so a browser never pairs new pages with an old cached stylesheet
CSS_VERSION = hashlib.sha1((ROOT / "css" / "styles.css").read_bytes()).hexdigest()[:8]
PAPERS = json.loads((ROOT / "data" / "papers.json").read_text())
VARS = json.loads((ROOT / "data" / "variables.json").read_text())
_LPR = ROOT / "data" / "lpr.json"
LPR = json.loads(_LPR.read_text()) if _LPR.exists() else None
BREAKS = json.loads((ROOT / "data" / "breaks.json").read_text())   # what changed in the registers since 1980, in order of the first year in the new state
_SV = ROOT / "data" / "surveys.json"
SURVEYS = json.loads(_SV.read_text()) if _SV.exists() else []
_QZ = ROOT / "data" / "survey_quiz.json"
QUIZ = {q["key"]: q for q in json.loads(_QZ.read_text())} if _QZ.exists() else {}
SURVEYS_BY_PAPER = {}
for _s in SURVEYS:
    for _pid in _s.get("papers", []):
        SURVEYS_BY_PAPER.setdefault(_pid, []).append(_s)

SITE = "https://zhurt0.github.io/beautiful-danish-data/"
HOME = "https://zhurt0.github.io/rentianzhu/"

GROUPS = [
    ("top5", "Top 5", "American Economic Review, Quarterly Journal of Economics, Journal of Political Economy, Econometrica and Review of Economic Studies."),
    ("aeri", "AER: Insights", "American Economic Review: Insights, the AER's short-paper journal."),
    ("aej", "American Economic Journals", "American Economic Journal: Applied Economics, Economic Policy and Macroeconomics."),
    ("restat", "Review of Economics and Statistics", ""),
    ("ej", "Economic Journal", ""),
    ("general", "Other general-interest journals", "Journal of the European Economic Association, International Economic Review, Quantitative Economics and RAND Journal of Economics, from 2006."),
    ("jole", "Journal of Labor Economics", "The leading field journal in labour economics."),
    ("jpube", "Journal of Public Economics", "The leading field journal in public economics."),
    ("field", "Other field journals", "Journal of International Economics and Journal of Econometrics, from 2006."),
]

THEMES = [
    ("taxation", "Taxation and public finance", "Behavioural responses to income, wealth and audit policy, identified from reforms and experiments on full-population tax records."),
    ("household-finance", "Household finance, saving and consumption", "Saving, borrowing, consumption responses and wealth dynamics, built on third-party reported assets, debt and imputed consumption."),
    ("labor", "Labour markets, wages and sorting", "Search and matching, wage dynamics and who works with whom, using matched employer-employee data."),
    ("trade", "Trade and offshoring", "Firm-level imports and exports by product linked to the wages of the workers inside those firms."),
    ("firms", "Firms, ownership and innovation", "Firm accounts, management and family ownership, and product innovation."),
    ("gender", "Gender and the family", "Child penalties and the family as the unit of labour supply, health behaviour and insurance."),
    ("family", "Family responses and insurance", "How spouses and children respond to shocks hitting another family member."),
    ("health", "Health", "Hospital diagnoses, prescriptions and births as shocks and as outcomes."),
    ("migration", "Migration, neighbourhoods and refugees", "Refugee dispersal as quasi-random assignment, immigration effects on natives, and benefit cuts."),
    ("crime", "Crime", "Charges and convictions as outcomes of neighbourhoods, school timing and welfare policy."),
    ("children", "Children, intergenerational mobility and skills", "What is transmitted across generations: wealth, earnings, financial trouble, health and skills."),
    ("education", "Education", "Student aid, school starting age and schooling outcomes."),
    ("inequality", "Inequality and fairness", "Top wealth, tax evasion, sibling correlations and what people believe about their own position."),
    ("politics", "Political economy", "Electoral responses to immigration."),
    ("macro", "Macroeconomics and expectations", "Disaggregated accounts, expectations and firm pricing built from Danish micro data."),
    ("housing", "Housing", "Home ownership and labour market behaviour."),
    ("methods", "Measurement and methods", "How to build variables, such as consumption, from register data."),
    ("innovation", "Innovation", "Product innovation and growth at the firm level."),
]
THEME_NAME = {k: n for k, n, _ in THEMES}
# The life-course page walks through these stages in order of age. Each stage gathers the papers of one or more themes.
STAGES = [
    ("born", "Born", 0, "Ages 0 to 5", ["children"], "Pregnancy, birth and the first years."),
    ("school", "At school", 10, "Ages 6 to 18", ["education"], "School starting age, classmates, tests and tracking."),
    ("youth", "Coming of age", 19, "Ages 16 to 25", ["crime"], "Study choices, student aid, youth crime and the first job."),
    ("work", "Working", 26, "Ages 18 to 65", ["labor"], "Wages, careers, job loss and who works with whom."),
    ("arrive", "Arriving and settling", 28, "Any age", ["migration"], "Refugees, immigrants and the places they are sent to or choose."),
    ("family", "Partner and children", 31, "Ages 25 to 45", ["family", "gender"], "Marriage, divorce, having children, and how families share shocks."),
    ("money", "Home and money", 36, "Ages 30 to 65", ["housing", "household-finance"], "Buying a home, saving, borrowing and spending."),
    ("firm", "Inside the firm", 42, "Working life", ["firms", "trade", "innovation"], "The firm itself: owners, managers, trade and new products."),
    ("state", "Taxes and the state", 47, "Working life", ["taxation", "politics", "macro"], "Taxes, audits, benefits and the wider economy."),
    ("health", "Health", 55, "Adult life", ["health"], "Illness, hospital stays, prescriptions and what they do to work and family."),
    ("retire", "Retiring and old age", 67, "Ages 60 and up", [], "Leaving work, pensions, care, and what is left to the next generation."),
    ("legacy", "Looking back", 95, "A whole life", ["inequality", "methods"], "Lifetime inequality, mobility across generations, and how a life is measured."),
]
STAGE_OF = {t: k for k, _, _, _, ts, _ in STAGES for t in ts}
# Which stops each paper stands at, judged paper by paper from its summary and sample (not from its theme tags)
_ST = ROOT / "data" / "stages.json"
PAPER_STOPS = json.loads(_ST.read_text()) if _ST.exists() else {}
PAPER_BY_ID = {p["id"]: p for p in PAPERS}
LEVEL_LABEL = {"individual": "Individual", "firm": "Firm", "both": "Individual + firm"}


def e(s):
    return html.escape(s, quote=True)


def scholar(title):
    return "https://scholar.google.com/scholar?q=" + urllib.parse.quote_plus(title)


def head(title, description, canonical, site="Beautiful Danish Data", body=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{e(title)}</title>
    <meta name="description" content="{e(description)}">
    <meta name="author" content="Rentian Zhu">
    <link rel="canonical" href="{SITE}{canonical}">
    <link rel="alternate" hreflang="en" href="{SITE}{canonical}">
    <link rel="alternate" hreflang="zh-Hans" href="{SITE}zh/{canonical}">
    <link rel="alternate" hreflang="x-default" href="{SITE}{canonical}">
    <meta property="og:type" content="website">
    <meta property="og:site_name" content="{site}">
    <meta property="og:title" content="{e(title)}">
    <meta property="og:description" content="{e(description)}">
    <meta property="og:url" content="{SITE}{canonical}">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link rel="stylesheet" href="css/styles.css?v={CSS_VERSION}">
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&display=swap" rel="stylesheet">
</head>
<body{f' class="{body}"' if body else ""}>
"""


SB_NAME_NAV = "Datamark Sandbox"   # what the field guide calls it in its navigation; the site itself is Datamark
NAV_MAIN = [("index.html", "Summary")]
# Two themes: the people in the data (what the registers record) and the people who work on the data (the economists)
NAV_GROUPS = [
    ("Registers", [("lifecycle.html", "Life course"), ("survey.html", "Survey"), ("variables.html", "Variables"), ("definitions.html", "Definitions"), ("breaks.html", "What changed, and when"), ("samples.html", "Data & samples")]),
    ("Economists", [("papers.html", "Papers"), ("packages/index.html", "Inside the replication packages"), ("network.html", "Author network"), ("schools.html", "Places and fields"), ("publication.html", "Publication analysis"), ("ideas.html", "Ideas to work on")]),
]


NAV_SCRIPT = """    <script>document.addEventListener('click', function (ev) { document.querySelectorAll('nav details[open]').forEach(function (d) { if (!d.contains(ev.target)) d.removeAttribute('open'); }); });</script>
"""


def nav(active):
    link = lambda href, label: f'<li><a href="{href}"' + (' class="active"' if href == active else "") + f'>{label}</a></li>'
    lis = "".join(link(h, l) for h, l in NAV_MAIN)
    for title, items in NAV_GROUPS:
        here = any(h == active for h, _ in items)
        lis += ('<li class="more"><details><summary' + (' class="active"' if here else "") + f'>{title}</summary><ul>'
                + "".join(link(h, l) for h, l in items) + "</ul></details></li>")
    return f"""    <header>
        <div class="container head-row">
            <div class="brand">
                <p class="eyebrow"><a href="{HOME}">Rentian Zhu</a> &rsaquo; Useful links</p>
                <h1><a href="index.html">Beautiful Danish Data</a> <span class="beta" title="Beta version: the list is still being checked and extended">Beta</span></h1>
                <p class="tagline">A field guide to economics published with Danish administrative data</p>
            </div>
            <div class="head-right">
                <p class="lang-switch"><span class="cur">EN</span><a href="zh/{active}" lang="zh-Hans" hreflang="zh-Hans">中文</a></p>
                <nav aria-label="Pages">
                    <ul>{lis}</ul>
                </nav>
            </div>
        </div>
    </header>
""" + NAV_SCRIPT


# ---------- Datamark is a site of its own inside this one: its pages are written to datamark/ and have their own header ----------
# In this file its pages keep the names sandbox.html and teaching.html, and every link is written as if all pages lay side
# by side; place() turns the links into the real ones when a page is written. The old addresses redirect (REDIRECTS).
DM_DIR = "datamark"
DM_PAGES = {"sandbox.html": "index.html", "download.html": "download.html", "files.html": "files.html", "code.html": "code.html", "charts.html": "charts.html", "review.html": "review.html", "teaching.html": "teaching.html"}
DM_NAV = [("sandbox.html", "Overview"), ("download.html", "Download"), ("files.html", "Registers"), ("charts.html", "Charts"), ("review.html", "Pre-upload check"), ("code.html", "Real code"), ("teaching.html", "Teaching")]


def dm_nav(active):
    lis = "".join(f'<li><a href="{h}"' + (' class="active"' if h == active else "") + f">{l}</a></li>" for h, l in DM_NAV)
    return f"""    <header class="dm-head">
        <div class="container head-row">
            <div class="brand">
                <p class="eyebrow"><a href="{HOME}">Rentian Zhu</a> &rsaquo; Useful links</p>
                <h1><a href="sandbox.html" translate="no"><em>Data</em>mark</a></h1>
            </div>
            <div class="head-right">
                <p class="lang-switch"><span class="cur">EN</span><a href="zh/{active}" lang="zh-Hans" hreflang="zh-Hans">中文</a></p>
                <nav aria-label="Pages">
                    <ul>{lis}<li class="dm-out"><a href="index.html">Beautiful Danish Data</a></li></ul>
                </nav>
            </div>
        </div>
    </header>
"""


DM_FOOTER = f"""    <footer>
        <div class="container">
            <p>Datamark is made by <a href="{HOME}">Rentian Zhu</a>, Copenhagen Business School. It grew out of <a href="index.html">Beautiful Danish Data</a>, a field guide to economics published with Danish administrative data. The code is on <a href="https://github.com/Zhurt0/beautiful-danish-data/tree/main/sandbox" target="_blank" rel="noopener">GitHub</a>.</p>
            <p>The names and codes follow <a href="https://www.dst.dk/en/Statistik/dokumentation/Times" target="_blank" rel="noopener">Statistics Denmark's documentation of its variables</a>, the choice of registers follows the replication packages of published papers, for example in the <a href="https://www.openicpsr.org/openicpsr/search/aea/studies" target="_blank" rel="noopener">AEA Data and Code Repository</a> and on <a href="https://dataverse.harvard.edu/" target="_blank" rel="noopener">Dataverse</a>, and the moments come mainly from <a href="https://www.statbank.dk" target="_blank" rel="noopener">StatBank Denmark</a>.</p>
            <p>AI tokens and funding were supported by Moira Daly and Anders Humlum.</p>
        </div>
    </footer>
</body>
</html>
"""


def dm_anchors(datamark):
    """The sections of Datamark are spread over its pages. A link to #limits, or to sandbox.html#limits, is written where
    the section is quoted and may be on another page than the section. relink(src, own) gives every such link the page
    that holds the id; it is applied when a page is written, after the translation, which looks sentences up as they were
    written. The script sends on a visitor who arrives at the first page with the address of a section that has moved."""
    ids = {n: set(re.findall(r'\bid="([^"]+)"', src)) for n, src in datamark.items()}

    def relink(src, own):
        def fix(m):
            page, frag = m.group(1) or own, m.group(2)
            if page not in datamark or frag in ids[page]:
                return m.group(0)
            to = next((n for n in datamark if frag in ids[n]), None)
            return f'href="{to}#{frag}"' if to else m.group(0)
        return re.sub(r'href="((?:[a-z]+\.html)?)#([^"]+)"', fix, src)
    first = next(iter(datamark))
    moved = {i: n for n in datamark if n != first for i in sorted(ids[n]) if re.fullmatch(r"[a-z][a-z-]*", i) and i not in ids[first]}
    js = ("    <script>(function () { var to = {" + ", ".join(f"'{i}': '{DM_PAGES[n]}'" for i, n in moved.items())
          + "}, h = location.hash.slice(1); if (to.hasOwnProperty(h)) location.replace(to[h] + '#' + h); })();</script>\n")
    return relink, js


def place(src, inside):
    """A page as it is written to disk. `inside` is true for a page of Datamark, which lies one folder down in datamark/:
    its links to the rest of the site get ../ in front. A link to a page of Datamark leads into datamark/ from anywhere."""
    def url(m):
        u = m.group(2)
        if not u or re.match(r"(?:[a-z][a-z0-9+.-]*:|//|#)", u):
            return m.group(0)
        d = re.match(r"(|zh/|\.\./)(" + "|".join(n[:-5] for n in DM_PAGES) + r")\.html(.*)$", u)
        if d:
            to, name, rest = d.group(1), DM_PAGES[d.group(2) + ".html"], d.group(3)
            name = "" if name == "index.html" else name
            if inside and not to:
                u = (name or "./") + rest
            else:
                u = ("../" if inside else "") + to + DM_DIR + "/" + name + rest
        elif inside:
            u = "../" + u
        return f'{m.group(1)}="{u}"'
    return re.sub(r'\b(href|src)="([^"]*)"', url, src)


FOOTER = f"""    <footer>
        <div class="container">
            <p>Maintained by <a href="{HOME}">Rentian Zhu</a>, Copenhagen Business School. Summaries are my own reading of each paper. Corrections and additions are welcome as pull requests on <a href="https://github.com/Zhurt0/beautiful-danish-data" target="_blank" rel="noopener">GitHub</a>.</p>
        </div>
    </footer>
</body>
</html>
"""


# front page only: the invitation above the footer, and the funding line in it
SUGGEST = "Suggestions, corrections and ideas for new directions are welcome."
SUGGEST_NOTE = "Opens a public GitHub issue; a GitHub account is needed."
TOKENS = "The AI tokens used to build this site were funded by Anders Humlum."

NOT_FOUND = "Not stated in the sources checked"


def short_cite(p):
    first = p["authors"].split(",")[0].split(" and ")[0].split()[-1]
    n = len([a for a in re.split(r",| and ", p["authors"]) if a.strip()])
    return f"{first}{' et al.' if n > 2 else (' and ' + p['authors'].split(' and ')[-1].split()[-1] if n == 2 else '')} ({p['year']})"


def facts(p):
    rows = []
    rows.append(("Data", ", ".join(e(d) for d in p["data"])))
    if p.get("variables"):
        rows.append(("Key variables", "<ul>" + "".join(f"<li>{e(v)}</li>" for v in p["variables"]) + "</ul>"))
    rows.append(("Period", e(p["period"]) if p.get("period") else f'<span class="na">{NOT_FOUND}</span>'))
    if p.get("sample_size"):
        size = f'<strong>{e(p["sample_size"])}</strong>'
    else:
        size = f'<span class="na">{NOT_FOUND}</span>'
    desc = f' <span class="desc">{e(p["sample"])}</span>' if p.get("sample") else ""
    src = ""
    if p.get("sample_source"):
        tag = " (abstract)" if p.get("sample_confidence") == "abstract" else ""
        src = f' <a class="src" href="{e(p["sample_source"])}" target="_blank" rel="noopener">source{tag}</a>'
    rows.append(("Sample", size + desc + src))
    if SURVEYS_BY_PAPER.get(p["id"]):
        rows.append(("Surveys", ", ".join(f'<a href="survey.html#{sv["key"]}">{e(sv["short"])}</a>' for sv in SURVEYS_BY_PAPER[p["id"]])))
    return '                    <dl class="facts">\n' + "".join(
        f'                        <div><dt>{k}</dt><dd>{v}</dd></div>\n' for k, v in rows
    ) + "                    </dl>\n"


CONCEPTS = ["Earnings and income", "Wealth, debt and consumption", "Employment and labour force status", "Hours worked",
            "Unemployment and benefits", "Retirement and pensions", "Sector and industry", "Occupation and job hierarchy",
            "Firm characteristics and productivity", "Trade and offshoring", "Education and test scores",
            "Family links, fertility and household", "Immigration and origin", "Health care use",
            "Health outcomes, diagnoses and mortality", "Crime", "Geography and neighbourhood", "Taxes and tax rates",
            "Sample definition and timing", "Other"]
SRC_LABEL = {"replication code": "replication code", "online appendix": "online appendix", "paper": "paper", "working paper": "working paper"}


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def def_source(d):
    loc = f" &middot; {e(d['source_location'])}" if d.get("source_location") else ""
    lab = SRC_LABEL.get(d.get("source_type"), d.get("source_type") or "source")
    if d.get("source_url"):
        return f'<a class="src" href="{e(d["source_url"])}" target="_blank" rel="noopener">{e(lab)}</a>{loc}'
    return f"{e(lab)}{loc}"


def defs_block(p):
    defs = p.get("definitions") or []
    if not defs:
        return ""
    items = ""
    for d in defs:
        codes = f'<div class="codes"><span>Codes:</span> <code>{e(d["codes"])}</code></div>' if d.get("codes") else ""
        regs = f'<div class="regs"><span>Registers:</span> {e(", ".join(d["registers"]))}</div>' if d.get("registers") else ""
        items += (f'                        <li><strong>{e(d["variable"])}</strong> <span class="concept">{e(d["concept"])}</span>'
                  f'<div>{e(d["definition"])}</div>{regs}{codes}<div class="dsrc">{def_source(d)}</div></li>\n')
    rep = ""
    if p.get("replication_package"):
        rep = f'                    <p class="rep"><a href="{e(p["replication_package"])}" target="_blank" rel="noopener">Replication package</a></p>\n'
    return (f'                    <details class="defs"><summary>How variables are defined ({len(defs)})</summary>\n'
            f'                    <ul>\n{items}                    </ul>\n{rep}                    </details>\n')


# packages/ holds one page per replication package, made outside this repository from a reading of its code;
# each page has its own switch between English and Chinese, so there is no copy under zh/.
PACKAGES = sorted(f.stem for f in (ROOT / "packages").glob("[a-z]*.html") if f.stem != "index")


def package_link(p):
    if p["id"] not in PACKAGES:
        return ""
    return f"""                    <p class="defs"><a href="packages/{p['id']}.html">What the replication code does: registers, sample, variables, estimates</a></p>
"""


def paper_card(p, show_themes=True):
    themes = ""
    if show_themes:
        themes = '<p class="tags">' + " ".join(
            f'<a class="tag" href="lifecycle.html#{STAGE_OF[t]}">{e(THEME_NAME[t])}</a>' for t in p["themes"]
        ) + "</p>"
    return f"""                <article class="paper" id="{p['id']}">
                    <h4><a href="{scholar(p['title'])}" target="_blank" rel="noopener">{e(p['title'])}</a></h4>
                    <p class="meta">{e(p['authors'])} &middot; <em>{e(p['journal'])}</em>, {p['year']} &middot; <span class="level">{LEVEL_LABEL[p['level']]}</span></p>
                    <p class="summary">{e(p['summary'])}</p>
{facts(p)}{defs_block(p)}{package_link(p)}{themes}
                </article>
"""


# ---------- selection note on the Summary page ----------
HOME_INTRO = "Denmark links every resident, firm, hospital visit, tax return and job to a single identifier, and lets researchers work with the whole population from the 1980s onwards. This page is a reading list of the economics that has come out of that infrastructure in 31 leading journals in economics and econometrics: what question each paper asks, what it finds, and which registers it is built from. It tells two stories: <a href=\"lifecycle.html\">the people in the data</a>, the Danes whose lives the registers record, and <a href=\"network.html\">the people who work on the data</a>, the economists who turn those records into research. To try your own code there is <a href=\"sandbox.html\">Datamark</a>, with <a href=\"charts.html\">Stata templates for the charts</a> that papers use. What is written here comes from the papers, from <a href=\"https://www.dst.dk/en/Statistik/dokumentation/Times\" target=\"_blank\" rel=\"noopener\">Statistics Denmark's documentation of its variables</a> and from the replication packages that authors publish, for example in the <a href=\"https://www.openicpsr.org/openicpsr/search/aea/studies\" target=\"_blank\" rel=\"noopener\">AEA Data and Code Repository</a> and on <a href=\"https://dataverse.harvard.edu/\" target=\"_blank\" rel=\"noopener\">Dataverse</a>; the moments that Datamark is fitted to come mainly from <a href=\"https://www.statbank.dk\" target=\"_blank\" rel=\"noopener\">StatBank Denmark</a>."
SELECTION_AS_OF = "December 2026"
SELECTION_EXTRA = ("The list was then checked twice. The <em>Review of Economic Studies</em> for 2005&ndash;2018 was screened article by article "
                   "(titles and abstracts of all 710 articles in volumes 72&ndash;85), which added one paper, "
                   "Groes, Kircher and Manovskii (2015). In November 2026 every article listed for these journals on RePEc for "
                   "1998&ndash;2026 (about 23,500 articles) was screened by title, by author name and, where an abstract is online, by abstract. "
                   "This second check added 18 papers, two of which use Danish registers next to another country&rsquo;s data or an experiment. "
                   "About 4,000 articles have no abstract online and could only be screened by title and author: mostly the "
                   "<em>American Economic Review</em> before 2011, the <em>Journal of Public Economics</em> before 2010, the "
                   "<em>Economic Journal</em> for 2010&ndash;2017 and older volumes of the <em>Journal of Political Economy</em> and <em>Econometrica</em>. "
                   "In December 2026 the list was widened to 31 journals, screened from 2006. All of their articles (about 54,500) were searched "
                   "for Denmark in the title, abstract and full text, for Danish-affiliated authors and for citations of papers on this site; "
                   "the 5,600 articles this caught were checked in their full text (an open copy or OpenAlex&rsquo;s full-text index), or by "
                   "title and abstract for about 1,400 with no full text online. This added 33 papers.")
# Papers in which Denmark is one of several countries. They were left out until November 2026.
MULTI_COUNTRY = ["roemer2003", "bratsberg2007", "moscarini2012", "cosar2015", "eika2019", "bertheau2023", "butikofer2024", "kleven2025atlas"]


def selection_multi():
    by_id = {p["id"]: p for p in PAPERS}
    cites = ", ".join(f'<a href="papers.html#{i}">{e(short_cite(by_id[i]))}</a>' for i in MULTI_COUNTRY if i in by_id)
    n = sum(1 for i in MULTI_COUNTRY if i in by_id)
    return (f"Papers that use Danish register data as one of several countries were left out at first and have been included since "
            f"November 2026. {n} were added, each checked against the paper itself: {cites}. A paper counts when Danish register "
            f"microdata are among the country datasets it analyses.")


JOURNAL_ORDER = [
    "American Economic Review", "Quarterly Journal of Economics", "Journal of Political Economy", "Econometrica",
    "Review of Economic Studies", "AER: Insights", "AEJ: Applied Economics", "AEJ: Economic Policy",
    "AEJ: Macroeconomics", "Review of Economics and Statistics", "Economic Journal", "Journal of Labor Economics",
    "Journal of Public Economics",
    # added in December 2026, screened from 2006
    "AEJ: Microeconomics", "Journal of the European Economic Association", "International Economic Review",
    "Quantitative Economics", "RAND Journal of Economics", "Journal of Economic Literature", "Journal of Economic Perspectives",
    "Journal of International Economics", "Journal of Monetary Economics", "Journal of Econometrics",
    "Journal of Business and Economic Statistics", "Econometric Theory", "Journal of Economic Theory", "Theoretical Economics",
    "Journal of the American Statistical Association", "Journal of the Royal Statistical Society: Series B",
    "Annals of Statistics", "Biometrika",
]
N_ADDED_JOURNALS = 18


def selection_journals():
    """The selected journals with the number of papers found in each."""
    counts = {}
    for p in PAPERS:
        j = p["journal"].replace(" (forthcoming)", "")
        counts[j] = counts.get(j, 0) + 1
    unknown = sorted(set(counts) - set(JOURNAL_ORDER))
    assert not unknown, f"journal not in JOURNAL_ORDER: {unknown}"
    return ", ".join(f"<em>{e(j)}</em> ({counts.get(j, 0)})" for j in JOURNAL_ORDER) + "."


def selection_by_period():
    """Papers per period, so the thinner early coverage is visible."""
    bins = [(None, 2004), (2005, 2009), (2010, 2014), (2015, 2019), (2020, 2024), (2025, None)]
    parts = []
    for lo, hi in bins:
        n = sum(1 for p in PAPERS if (lo is None or p["year"] >= lo) and (hi is None or p["year"] <= hi))
        if not n:
            continue
        label = f"up to {hi}" if lo is None else (f"{lo} onwards" if hi is None else f"{lo}&ndash;{hi}")
        parts.append(f"{label}: {n}")
    return "Papers by publication year: " + "; ".join(parts) + "."


def build_index():
    """The front page stays short: the opening, then the way into the papers. The full list is on papers.html."""
    counts = {g: sum(1 for p in PAPERS if p["group"] == g) for g, _, _ in GROUPS}
    out = head(
        "Beautiful Danish Data | Papers using Danish administrative data",
        "Summaries of economics papers in leading journals that use Danish administrative register data, organised by journal, by theme and by variable.",
        "",
    )
    out += nav("index.html")
    out += home_hero()
    out += f"""    <section class="section intro">
        <div class="container">
            <h2 class="section-title">Papers by journal</h2>
            <p>{len(PAPERS)} papers from {len({p["journal"].replace(" (forthcoming)", "") for p in PAPERS})} journals, published {min(p["year"] for p in PAPERS)}&ndash;{max(p["year"] for p in PAPERS)}. Read them <a href="papers.html">by journal</a> or <a href="lifecycle.html">by theme</a>, or see <a href="papers.html#selection">how the papers were selected</a>.</p>
            <ul class="counts">
{"".join(f'                <li><a href="papers.html#{g}">{e(n)}</a><span>{counts[g]}</span></li>' + chr(10) for g, n, _ in GROUPS)}            </ul>
        </div>
    </section>
    <section class="section intro">
        <div class="container">
            <h2 class="section-title">Suggestions and future directions</h2>
            <p>{SUGGEST}</p>
            <form class="suggest" action="https://github.com/Zhurt0/beautiful-danish-data/issues/new" method="get" target="_blank">
                <input type="hidden" name="title" value="Suggestion">
                <input type="text" id="sg-name" maxlength="100" required autocomplete="name" placeholder="Name" aria-label="Name">
                <input type="email" id="sg-email" maxlength="200" required autocomplete="email" placeholder="Email" aria-label="Email">
                <textarea name="body" rows="2" maxlength="4000" required placeholder="Your suggestion" aria-label="Your suggestion"></textarea>
                <div class="suggest-foot"><button type="submit" class="suggest-btn">Send</button><p class="suggest-note">{SUGGEST_NOTE}</p></div>
            </form>
            <script>
            /* the form opens a new GitHub issue with the text, name and email filled in; without scripts only the text is passed */
            document.querySelector('.suggest').addEventListener('submit', function (ev) {{
                ev.preventDefault();
                var f = this, name = document.getElementById('sg-name').value.trim(), mail = document.getElementById('sg-email').value.trim();
                var url = f.action + '?title=' + encodeURIComponent('Suggestion from ' + name) + '&body=' + encodeURIComponent(f.body.value.trim() + '\\n\\nName: ' + name + '\\nEmail: ' + mail);
                var w = window.open(url, '_blank');
                if (w) w.opener = null; else location.href = url;
            }});
            </script>
        </div>
    </section>
    <script>/* old links pointed at papers on this page */ if (location.hash.length > 1 && !document.getElementById(location.hash.slice(1))) location.replace('papers.html' + location.hash);</script>
"""
    out += FOOTER.replace("</p>\n        </div>", f"</p>\n            <p>{TOKENS}</p>\n        </div>", 1)
    return out


# Search on the Papers page: every word typed must appear somewhere in a paper's card (authors, title, journal,
# summary, data, variables, definitions). Accents are ignored, so "sorensen" finds "Sørensen".
PAPER_SEARCH = """    <script>
    (function () {
        var box = document.getElementById('pfilter'), count = document.getElementById('pcount');
        var cards = Array.prototype.slice.call(document.querySelectorAll('article.paper')), text = null;
        function plain(s) {
            return s.toLowerCase().replace(/ø/g, 'o').replace(/æ/g, 'ae').replace(/å/g, 'a').normalize('NFD').replace(/[\\u0300-\\u036f]/g, '');
        }
        function run() {
            var words = plain(box.value).split(/\\s+/).filter(Boolean), n = 0;
            if (!text) text = cards.map(function (c) { return plain(c.textContent); });
            cards.forEach(function (c, i) {
                var hit = words.every(function (w) { return text[i].indexOf(w) >= 0; });
                c.hidden = !hit; if (hit) n++;
            });
            document.querySelectorAll('section.section[id]').forEach(function (s) {
                s.hidden = !s.querySelector('article.paper:not([hidden])');
            });
            document.body.classList.toggle('searching', words.length > 0);
            count.textContent = !words.length ? '' : n ? 'Showing {n} of {t} papers'.replace('{n}', n).replace('{t}', cards.length) : 'No papers match';
        }
        box.addEventListener('input', run);
        if (box.value) run();
    })();
    </script>
"""


def build_papers():
    counts = {g: sum(1 for p in PAPERS if p["group"] == g) for g, _, _ in GROUPS}
    out = head(
        "Papers | Beautiful Danish Data",
        "One-paragraph summaries of the papers built on Danish administrative register data, grouped by journal, with each paper's datasets, key variables, data period and sample size.",
        "papers.html",
    )
    out += nav("papers.html")
    out += f"""    <section class="section intro">
        <div class="container">
            <h2 class="section-title">By journal</h2>
            <input id="pfilter" class="filter" type="search" placeholder="Search papers: author, title, journal, register, variable or keyword" aria-label="Search papers" autocomplete="off">
            <p id="pcount" class="pcount muted" aria-live="polite"></p>
            <div class="selection" id="selection">
                <h3>How the papers were selected</h3>
                <dl>
                    <div><dt>Journals</dt><dd>{selection_journals()}</dd></div>
                    <div><dt>Period</dt><dd>Articles published from {min(p["year"] for p in PAPERS)} to {max(p["year"] for p in PAPERS)}, including articles accepted and forthcoming as of {SELECTION_AS_OF}. The earliest paper found is from {min(p["year"] for p in PAPERS)}. The {N_ADDED_JOURNALS} journals added in December 2026 were screened from 2006. {selection_by_period()}</dd></div>
                    <div><dt>Search</dt><dd>A Crossref search of every article in these journals whose title or abstract mentions Denmark or Danish data, plus the publication lists of the main Danish research groups and authors, with each paper then checked by hand. {SELECTION_EXTRA}</dd></div>
                    <div><dt>Included</dt><dd>Papers that analyse Danish administrative register data, whether Denmark is the only country studied or one of several.</dd></div>
                    <div><dt>Several countries</dt><dd>{selection_multi()}</dd></div>
                    <div><dt>Excluded</dt><dd><em>AEA Papers and Proceedings</em>, finance journals, and papers whose only Danish input is aggregate statistics, a survey that is not linked to the registers, a commercial database or historical records. In the statistics journals, only economics papers count.</dd></div>
                </dl>
            </div>
            <p>The list covers {len(PAPERS)} papers. It will still miss papers whose title and abstract do not name the country, especially older ones whose abstracts are not in Crossref, so additions are welcome. Each paper lists its datasets, key variables, data period and sample size, and the <a href="samples.html">Data &amp; samples</a> page puts these in one sortable table. The <a href="lifecycle.html">Themes</a> page regroups the same papers by topic, and the <a href="variables.html">Variable map</a> lists the registers and variables they rely on, at the individual and the firm level. If a paper is missing or a summary is wrong, open an issue or a pull request on GitHub.</p>
            <ul class="counts">
{"".join(f'                <li><a href="#{g}">{e(n)}</a><span>{counts[g]}</span></li>' + chr(10) for g, n, _ in GROUPS)}            </ul>
        </div>
    </section>
"""
    for g, name, blurb in GROUPS:
        papers = sorted((p for p in PAPERS if p["group"] == g), key=lambda p: (-p["year"], p["authors"]))
        out += f"""    <section class="section" id="{g}">
        <div class="container">
            <h2 class="section-title">{e(name)}</h2>
            {"<p class='blurb'>" + e(blurb) + "</p>" if blurb else ""}
            <div class="papers">
"""
        out += "".join(paper_card(p) for p in papers)
        out += """            </div>
        </div>
    </section>
"""
    out += PAPER_SEARCH
    out += FOOTER
    return out


def register_block(r):
    rows = "".join(
        f"                    <tr><td><code>{e(v)}</code></td><td>{e(d)}</td></tr>\n" for v, d in r["variables"]
    )
    used = ""
    if r["used_by"]:
        links = ", ".join(
            f'<a href="papers.html#{pid}">{e(PAPER_BY_ID[pid]["authors"].split(",")[0].split(" and ")[0].split()[-1])} ({PAPER_BY_ID[pid]["year"]})</a>'
            for pid in r["used_by"] if pid in PAPER_BY_ID
        )
        used = f'                <p class="used-by"><strong>Used by:</strong> {links}</p>\n'
    codes = r["register"].split(" — ")[0].split(" / ")
    changes = {}
    for b in BREAKS:
        for c in brk_registers(b):
            if any(c.startswith(x) for x in codes):
                changes[c] = changes.get(c, 0) + 1
    if changes:
        links = ", ".join(f'<a href="breaks.html?register={c}#changes">{c}</a> ({n})' for c, n in sorted(changes.items()))
        used += f'                <p class="used-by"><strong>What changed since 1980:</strong> {links}</p>\n'
    more = lpr_details() if r["register"].startswith("LPR") and LPR else ""
    return f"""            <div class="register" id="reg-{slug(r['register'])}">
                <h3>{e(r['register'])}</h3>
                <p class="what">{e(r['what'])}</p>
                <table>
                    <thead><tr><th>Variable</th><th>Meaning</th></tr></thead>
                    <tbody>
{rows}                    </tbody>
                </table>
{used}{more}            </div>
"""


def registers_sections():
    out = """    <section class="section" id="individual">
        <div class="container">
            <h2 class="section-title">Individual level</h2>
            <p class="blurb">Keyed on <code>PNR</code>. One row per person per year unless noted.</p>
"""
    out += "".join(register_block(r) for r in VARS["individual"])
    out += """        </div>
    </section>
    <section class="section" id="firm">
        <div class="container">
            <h2 class="section-title">Firm level</h2>
            <p class="blurb">Keyed on <code>CVRNR</code> (legal unit) and <code>ARBNR</code> (workplace). One row per firm per year unless noted.</p>
"""
    out += "".join(register_block(r) for r in VARS["firm"])
    out += """        </div>
    </section>
    <section class="section" id="bridge">
        <div class="container">
            <h2 class="section-title">Linking the two</h2>
            <div class="register">
                <table>
                    <thead><tr><th>You have</th><th>You want</th><th>Go through</th></tr></thead>
                    <tbody>
                        <tr><td>A worker (<code>PNR</code>)</td><td>Their employer's accounts</td><td>IDAN or FIDA gives <code>CVRNR</code> for the November job; BFL gives it monthly. Then join FIRM/FIRE on <code>CVRNR</code> and year.</td></tr>
                        <tr><td>A firm (<code>CVRNR</code>)</td><td>All its workers and their wages</td><td>FIDA or IDAN filtered on <code>CVRNR</code> gives the <code>PNR</code> set. Join IND for annual earnings or BFL for monthly wages and hours.</td></tr>
                        <tr><td>A firm</td><td>Its CEO's or owner's family</td><td>Company registers give the CEO's <code>PNR</code>; BEF gives parents, spouse and children.</td></tr>
                        <tr><td>A worker</td><td>Co-workers at the same establishment</td><td>IDAN on <code>ARBNR</code> and year, not <code>CVRNR</code>, since a firm can have many workplaces.</td></tr>
                        <tr><td>A worker's job history</td><td>Firm-level trade exposure</td><td>Job spells from IDAN/BFL joined to UHDI on <code>CVRNR</code> and year, as in Hummels et al. (2014).</td></tr>
                    </tbody>
                </table>
            </div>
        </div>
    </section>
"""
    return out




XLSX_NAME = "beautiful-danish-data-variables.xlsx"


def write_xlsx(path, sheets):
    """Write a plain .xlsx workbook with the standard library only. sheets = [(name, header, rows)]."""
    import zipfile
    from xml.sax.saxutils import escape

    def col(n):
        s = ""
        while n >= 0:
            s = chr(65 + n % 26) + s; n = n // 26 - 1
        return s

    def cell(r, c, v, style=0):
        ref = f"{col(c)}{r}"
        if isinstance(v, (int, float)):
            return f'<c r="{ref}" s="{style}"><v>{v}</v></c>'
        v = "" if v is None else str(v)
        clean = "".join(ch for ch in v if ch in "\t\n" or ord(ch) >= 32)
        return f'<c r="{ref}" s="{style}" t="inlineStr"><is><t xml:space="preserve">{escape(clean)}</t></is></c>'

    def sheet(header, rows, widths):
        cols = "".join(f'<col min="{i + 1}" max="{i + 1}" width="{w}" customWidth="1"/>' for i, w in enumerate(widths))
        body = '<row r="1">' + "".join(cell(1, c, h, 1) for c, h in enumerate(header)) + "</row>"
        for r, row in enumerate(rows, 2):
            body += f'<row r="{r}">' + "".join(cell(r, c, v, 2) for c, v in enumerate(row)) + "</row>"
        last = f"{col(len(header) - 1)}{len(rows) + 1}"
        return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
                f'<cols>{cols}</cols><sheetData>{body}</sheetData><autoFilter ref="A1:{last}"/></worksheet>')

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        def put(name, data):   # fixed timestamp, so the file only changes when its content does
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
        put("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1, len(sheets) + 1))
            + "</Types>")
        put("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        put("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
            + "".join(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, (n, _, _, _) in enumerate(sheets, 1)) + "</sheets></workbook>")
        put("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + "".join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1))
            + f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
        put("xl/styles.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts>'
            '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF03045E"/></patternFill></fill></fills>'
            '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
            '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"><alignment vertical="top" wrapText="1"/></xf>'
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf></cellXfs></styleSheet>')
        for i, (_, header, rows, widths) in enumerate(sheets, 1):
            put(f"xl/worksheets/sheet{i}.xml", sheet(header, rows, widths))


def variables_workbook():
    """The spreadsheet behind the Variables page: every definition, every register variable, and the papers."""
    defs = []
    for p in PAPERS:
        for d in p.get("definitions") or []:
            defs.append((d["concept"], d["variable"], d["definition"], ", ".join(d.get("registers") or []), d.get("codes") or "", short_cite(p), p["journal"], p["year"],
                         d.get("source_type") or "", d.get("source_location") or "", d.get("source_url") or "", SITE + "papers.html#" + p["id"]))
    defs.sort(key=lambda r: (r[0], r[1].lower(), -r[7]))
    regs = []
    strip = lambda s: re.sub(r"<[^>]+>", "", html.unescape(s or ""))
    for level in ("individual", "firm"):
        for r in VARS[level]:
            for v in r.get("variables", []):
                regs.append((level, r["register"], strip(r.get("what")), strip(v.get("name") if isinstance(v, dict) else v[0]), strip(v.get("description") if isinstance(v, dict) else v[1]), len(r.get("used_by", []))))
    papers = [(short_cite(p), p["authors"], p["year"], p["journal"], p["title"], "; ".join(THEME_NAME[t] for t in p["themes"]), p.get("period") or "", p.get("sample_size") or "",
               "; ".join(p.get("data") or []), SITE + "papers.html#" + p["id"]) for p in sorted(PAPERS, key=lambda p: (-p["year"], p["authors"]))]
    about = [("Source", SITE), ("Content", "Variable definitions, register variables and papers from Beautiful Danish Data."),
             ("Definitions", f"{len(defs)} definitions, one row each: how a paper builds a variable, with registers and codes where the authors state them."),
             ("Registers", f"{len(regs)} register variables from Statistics Denmark documentation."), ("Papers", f"{len(papers)} papers."),
             ("Caution", "Register variable names and codes change between years and projects. Check current Statistics Denmark documentation before reusing a code list."),
             ("Missing values", "Blank cells mean the paper or its documentation does not state the item. Nothing is estimated.")]
    write_xlsx(ROOT / "files" / XLSX_NAME, [
        ("Definitions", ["Concept", "Variable", "Definition", "Registers", "Codes", "Paper", "Journal", "Year", "Source type", "Where in the source", "Source link", "Paper on the site"], defs, [26, 30, 70, 26, 30, 24, 26, 7, 16, 26, 40, 40]),
        ("Registers", ["Level", "Register", "What it holds", "Variable", "Description", "Papers on the site using the register"], regs, [12, 34, 50, 22, 60, 14]),
        ("Papers", ["Paper", "Authors", "Year", "Journal", "Title", "Themes", "Data period", "Sample size", "Data", "Paper on the site"], papers, [24, 40, 7, 26, 50, 30, 22, 30, 60, 40]),
        ("About", ["Item", "Note"], about, [18, 110]),
    ])
    return len(defs), len(regs)


def build_variables():
    out = head(
        "Variables | Beautiful Danish Data",
        "Variables used in papers built on Danish register data and how each paper defines them, with register names and codes, plus the Statistics Denmark registers behind them. Downloadable as a spreadsheet.",
        "variables.html",
    )
    out += nav("variables.html")
    defs_html, n_defs, n_papers = definitions_sections()
    n_regs = len(VARS["individual"]) + len(VARS["firm"])
    out += f"""    <section class="section intro">
        <div class="container">
            <h2 class="section-title">Variables</h2>
            <p>Every variable on this page comes with the way a paper defines it: the rule, the threshold, the register and, where the authors state them, the exact variable names and code values. There are {n_defs} definitions from {n_papers} papers, grouped by what they measure. The {n_regs} Statistics Denmark registers behind them are listed further down.</p>
            <p class="dl"><a class="dl-btn" href="files/{XLSX_NAME}" download>Download as Excel</a> <span class="muted">Four sheets: definitions, register variables, papers, and notes.</span></p>
            <p>To see the ways of building one variable side by side, across papers and back to about 1980, go to <a href="definitions.html">Definitions compared</a>.</p>
            <p class="note">Definitions come from replication code, online appendices and data sections. Register variable names and codes change between years and projects, so check current Statistics Denmark documentation before reusing a code list. The breaks since 1980 are listed under <a href="breaks.html">What changed, and when</a>.</p>
            <ul class="toc">
                <li><a href="#definitions">Variables and definitions</a><span>{n_defs}</span></li>
                <li><a href="#individual">Registers, individual level</a><span>{len(VARS["individual"])}</span></li>
                <li><a href="#firm">Registers, firm level</a><span>{len(VARS["firm"])}</span></li>
                <li><a href="#bridge">Linking the two</a></li>
            </ul>
        </div>
    </section>
"""
    out += defs_html + registers_sections()
    out += FOOTER
    return out


def build_samples():
    out = head(
        "Data & samples | Beautiful Danish Data",
        "Sample periods, sample sizes and datasets of every paper in Beautiful Danish Data, in one sortable table.",
        "samples.html",
    )
    out += nav("samples.html")
    known = sum(1 for p in PAPERS if p.get("sample_size"))
    out += f"""    <section class="section intro">
        <div class="container">
            <h2 class="section-title">Data &amp; samples</h2>
            <p>Every paper in one table: the years its data cover, the size of its main estimation sample and the registers it draws on. Click a column header to sort, or type to filter. Sample sizes are copied from each paper or its working-paper version; the source link on the paper's card says where. Where neither the paper nor its abstract states a figure, the cell is left blank rather than estimated.</p>
            <p class="note">{known} of {len(PAPERS)} papers have a stated sample size. Sample sizes are not comparable across papers: some count people, others person-years, firms or jobs.</p>
        </div>
    </section>
    <section class="section">
        <div class="container">
            <input id="filter" class="filter" type="search" placeholder="Filter by author, title, register or journal" aria-label="Filter table">
            <div class="table-wrap">
            <table id="samples" class="sortable">
                <thead><tr><th data-k="cite">Paper</th><th data-k="journal">Journal</th><th data-k="period">Period</th><th data-k="size">Sample size</th><th data-k="level">Level</th><th data-k="data">Data</th></tr></thead>
                <tbody>
"""
    for p in sorted(PAPERS, key=lambda p: (-p["year"], p["authors"])):
        size = e(p["sample_size"]) if p.get("sample_size") else '<span class="na">&ndash;</span>'
        period = e(p["period"]) if p.get("period") else '<span class="na">&ndash;</span>'
        dl = "<ul>" + "".join(f"<li>{e(d)}</li>" for d in p["data"]) + "</ul>"
        out += (f'                    <tr><td data-label="Paper"><a href="papers.html#{p["id"]}">{e(short_cite(p))}</a><br><span class="t">{e(p["title"])}</span></td>'
                f'<td data-label="Journal">{e(p["journal"])}</td><td data-label="Period">{period}</td><td data-label="Sample size">{size}</td><td data-label="Level">{LEVEL_LABEL[p["level"]]}</td>'
                f'<td class="d" data-label="Data">{dl}</td></tr>\n')
    out += """                </tbody>
            </table>
            </div>
        </div>
    </section>
    <script>
    (function () {
        var table = document.getElementById('samples');
        var body = table.tBodies[0];
        var rows = Array.prototype.slice.call(body.rows);
        var dir = {};
        function key(row, i) {
            var t = row.cells[i].innerText.trim();
            if (i === 2) { var m = t.match(/\\d{4}/); return m ? +m[0] : 9999; }
            if (i === 3) {
                var x = t.replace(/,/g, '').match(/([\\d.]+)\\s*(million|billion)?/i);
                if (!x) return -1;
                var v = parseFloat(x[1]);
                if (x[2]) v *= /billion/i.test(x[2]) ? 1e9 : 1e6;
                return v;
            }
            return t.toLowerCase();
        }
        Array.prototype.forEach.call(table.tHead.rows[0].cells, function (th, i) {
            th.addEventListener('click', function () {
                dir[i] = !dir[i];
                rows.sort(function (a, b) {
                    var ka = key(a, i), kb = key(b, i);
                    if (ka < kb) return dir[i] ? -1 : 1;
                    if (ka > kb) return dir[i] ? 1 : -1;
                    return 0;
                });
                rows.forEach(function (r) { body.appendChild(r); });
            });
        });
        document.getElementById('filter').addEventListener('input', function () {
            var q = this.value.toLowerCase();
            rows.forEach(function (r) { r.style.display = r.innerText.toLowerCase().indexOf(q) === -1 ? 'none' : ''; });
        });
    })();
    </script>
"""
    out += FOOTER
    return out


REG_SHORT = {
    "BEF — Population register": "Population (BEF)",
    "IND — Income register": "Income (IND)",
    "FORM — Wealth register": "Wealth (FORM)",
    "IDA / IDAN / IDAP — Integrated labour market database": "Labour market (IDA)",
    "AKM — Labour market classification": "Labour status (AKM/RAS)",
    "BFL / eIndkomst — Monthly payroll": "Monthly payroll (BFL)",
    "DREAM — Public transfers (weekly)": "Transfers (DREAM)",
    "UDDA — Education register": "Education (UDDA)",
    "LPR — National Patient Register": "Hospital (LPR)",
    "LMDB — Prescription register": "Prescriptions (LMDB)",
    "MFR — Medical Birth Register": "Births (MFR)",
    "DOD — Death register": "Deaths (DOD)",
    "KRAF / KRSI — Crime registers": "Crime (KRAF/KRSI)",
    "BEFADR / FLYT / VNDS — Addresses, moves and migrations": "Migration and addresses",
    "FIRM / FIRE — Firm statistics and Accounts Statistics": "Firm accounts (FIRM/FIRE)",
    "FIDA — Firm–employee link": "Firm–worker link (FIDA)",
    "UHDI / UHDM — Foreign trade by firm": "Foreign trade (UHDI)",
    "MOMS / FIKS — VAT-based turnover": "VAT turnover",
    "Company registers (CVR, ownership, management)": "Company registers (CVR)",
    "Patents and R&D (external, linked by firm)": "Patents and R&D",
}
def definitions_sections():
    out = ""
    entries = []
    for p in PAPERS:
        for d in p.get("definitions") or []:
            entries.append((d, p))
    n_papers = sum(1 for p in PAPERS if p.get("definitions"))
    by_src = {}
    for d, _ in entries:
        by_src[d.get("source_type")] = by_src.get(d.get("source_type"), 0) + 1
    present = [c for c in CONCEPTS if any(d["concept"] == c for d, _ in entries)]
    chips = "".join(f'<button type="button" class="chip" data-c="{slug(c)}">{e(c)}</button>' for c in present)
    out += f"""    <section class="section" id="definitions">
        <div class="container">
            <h2 class="section-title">Variables and how papers define them</h2>
            <input id="cfilter" class="filter" type="search" placeholder="Search variables, codes or registers, e.g. GP, SOCIO13, public sector" aria-label="Search the codebook">
            <div class="ctl-row cb-chips"><span class="ctl-label">Concept</span>{chips}<button type="button" class="chip ghost" id="call">All</button></div>
"""
    for c in present:
        rows = sorted([(d, p) for d, p in entries if d["concept"] == c], key=lambda dp: (dp[0]["variable"].lower(), -dp[1]["year"]))
        out += f"""            <div class="cb-group" data-c="{slug(c)}">
            <h3 class="cb-title" id="{slug(c)}">{e(c)} <span>{len(rows)}</span></h3>
{dv_links(slug(c))}            <div class="table-wrap">
            <table class="codebook">
                <thead><tr><th>Variable</th><th>Paper</th><th>Definition</th><th>Registers and codes</th><th>Source</th></tr></thead>
                <tbody>
"""
        for d, p in rows:
            regs = e(", ".join(d.get("registers") or []))
            codes = f'<br><code>{e(d["codes"])}</code>' if d.get("codes") else ""
            out += (f'                    <tr><td data-label="Variable"><strong>{e(d["variable"])}</strong></td>'
                    f'<td data-label="Paper"><a href="papers.html#{p["id"]}">{e(short_cite(p))}</a></td>'
                    f'<td data-label="Definition">{e(d["definition"])}</td>'
                    f'<td data-label="Registers and codes">{regs}{codes}</td>'
                    f'<td data-label="Source">{def_source(d)}</td></tr>\n')
        out += """                </tbody>
            </table>
            </div>
            </div>
"""
    out += """        </div>
    </section>
    <script>
    (function () {
        var groups = Array.prototype.slice.call(document.querySelectorAll('.cb-group'));
        var chips = Array.prototype.slice.call(document.querySelectorAll('.cb-chips .chip[data-c]'));
        var active = null;
        function apply() {
            var q = document.getElementById('cfilter').value.toLowerCase();
            groups.forEach(function (g) {
                var show = !active || g.getAttribute('data-c') === active, n = 0;
                Array.prototype.forEach.call(g.querySelectorAll('tbody tr'), function (r) {
                    var hit = show && (!q || r.innerText.toLowerCase().indexOf(q) !== -1);
                    r.style.display = hit ? '' : 'none'; if (hit) n++;
                });
                g.style.display = n ? '' : 'none';
            });
        }
        chips.forEach(function (b) {
            b.addEventListener('click', function () {
                active = active === b.getAttribute('data-c') ? null : b.getAttribute('data-c');
                chips.forEach(function (x) { x.classList.toggle('on', x.getAttribute('data-c') === active); });
                apply();
            });
        });
        document.getElementById('call').addEventListener('click', function () {
            active = null; chips.forEach(function (x) { x.classList.remove('on'); }); apply();
        });
        document.getElementById('cfilter').addEventListener('input', apply);
    })();
    </script>
"""
    return out, len(entries), n_papers




# ---------- Definitions compared: how papers build the same variable ----------
# data/definitions.json holds both languages; the page is built once per language, and only the header and footer go through data/zh.json.
_DV = ROOT / "data" / "definitions.json"
DEFS = json.loads(_DV.read_text()) if _DV.exists() else None
DV_PAGE = "definitions.html"
DV_KIND = {"renamed": ("New name", "改名"), "recoded": ("New codes", "改代码"), "redefined": ("New definition", "改定义"),
           "other_register": ("Other register", "换登记库"), "starts": ("Starts", "开始"), "ends": ("Ends", "终止")}
DV_BUILT = {"ready_made": ("ready-made", "现成变量"), "both": ("partly ready-made", "部分为现成变量")}
DV_STATUS = {"not_verified": ("not verified", "未核实"), "project_file": ("project file", "项目文件")}


# Other words readers may type for a concept: only for the search box, in English, Danish and Chinese.
DV_WORDS = {
    "earnings": "salary salaries wage wages pay labour income labor income lønindkomst løn 工资 薪酬 工资收入",
    "hourly_wage": "salary pay rate wage rate timeløn 时薪",
    "total_disposable_income": "household income after-tax income disponibel indkomst 家庭收入 税后收入",
    "benefits": "welfare social assistance unemployment insurance UI dagpenge kontanthjælp 救助金 失业保险",
    "income_rank": "percentile decile top 1 per cent inequality 分位 不平等",
    "tax_rates": "marginal tax tax reform elasticity skat 边际税率 税",
    "net_wealth": "assets formue 资产",
    "liquid_assets": "savings bank deposits stocks hand-to-mouth 储蓄 存款",
    "housing": "home owner homeowner house price property bolig 房价 房产",
    "debt": "loans mortgage credit gæld realkredit 贷款",
    "spending": "consumption expenditure MPC forbrug 消费",
    "employed": "employment employee job work labour force participation lønmodtager beskæftiget 就业率 雇员 有工作",
    "unemployed": "unemployment jobless ledig ledighed 失业率",
    "hours": "working time part-time full-time arbejdstid 工作时间",
    "experience": "seniority labour market experience erhvervserfaring 工龄",
    "occupation": "DISCO ISCO routine tasks stilling 职业代码",
    "self_employed": "entrepreneur business owner selvstændig 创业 个体",
    "retirement_pension": "old age pension efterløn 退休金",
    "tenure_job_change": "job mobility turnover hires separations anciennitet 跳槽 离职",
    "firm_size_staff": "number of employees establishment size 企业规模",
    "job_loss": "displacement layoffs plant closing fyring 裁员 下岗",
    "industry_sector": "NACE branche public sector private sector 行业代码",
    "firm_performance": "turnover revenue output TFP profit 利润 营业额",
    "trade": "globalisation offshoring China shock 贸易 全球化",
    "managers_promotion": "CEO executive leadership leder 高管 升职",
    "firm_worker_wage_effects": "AKM fixed effects firm premium 固定效应",
    "education_level": "schooling degree college university uddannelse 学历 大学",
    "education_length": "schooling years of schooling 教育年数",
    "education_field": "major subject STEM 学科",
    "parents_education": "mother's education father's education family background 父母学历 家庭背景",
    "grades": "GPA test scores marks karakter 分数",
    "enrolment_completion": "enrollment student dropout graduation 辍学 学生",
    "couple": "married marriage spouse partner cohabitation divorce gift samlevende skilsmisse 离婚 配偶 同居",
    "children": "fertility births kids børn 生育",
    "first_child": "child penalty motherhood penalty first birth event study 生育惩罚 首次生育",
    "leave_childcare": "maternity leave paternity leave daycare day care nursery barsel 产假 幼儿园",
    "parents_money": "family background parental income intergenerational 家庭背景 代际",
    "hospital_diagnoses": "hospitalization hospitalisation admission ICD inpatient sygehus 住院",
    "mental_health": "depression psychiatric antidepressants psychiatrist 抑郁 精神",
    "doctor_prescriptions": "GP general practitioner medicine drugs lægemiddel 处方药 家庭医生",
    "death": "mortality died død 死亡率",
    "sick_leave_disability": "sickness absence disability insurance sygedagpenge førtidspension 残疾",
    "birth_outcomes": "birthweight low birth weight premature infant health 出生体重 早产",
    "crime": "criminal offence offense arrest kriminalitet 刑事",
    "municipality_moves": "region commuting address migration within Denmark kommune 搬家 通勤",
    "origin": "immigrant refugee ethnicity foreign-born indvandrer 族裔 难民",
    "immigration_permits": "refugee asylum visa emigration opholdstilladelse 难民 庇护",
    "sex_age_cohort": "gender female male køn alder 男女",
    "prices_outliers": "CPI inflation deflate winsorize winsorise trimming 通胀 缩尾",
    "sample_rules": "sample selection restrictions 样本选择",
}


def dv_id(key):
    return key.replace("_", "-")


def dv_cites():
    """Short citation of every paper on the page; two papers with the same one also get their journal."""
    used = sorted({p["paper"] for c in DEFS["concepts"] for v in c["variants"] for p in v["papers"]})
    cite = {u: short_cite(PAPER_BY_ID[u]) for u in used}
    n = list(cite.values())
    return {u: c if n.count(c) == 1 else f'{c[:-1]}, {PAPER_BY_ID[u]["journal"]})' for u, c in cite.items()}


def build_definitions(zh=False):
    L = "zh" if zh else "en"
    T = lambda en, cn: cn if zh else en
    cites = dv_cites()
    ids = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(sorted(cites, key=len, reverse=True)) + r")(?![A-Za-z0-9])")
    names = {c["key"]: c["name"][L] for c in DEFS["concepts"]}
    n_pack, n_pap = DEFS["packages"], DEFS["papers"]
    head_years = T("Data years, at most", "数据年份（最宽）")

    def tx(t):      # text of the data in the language of the page, with papers by name
        return ids.sub(lambda m: e(cites[m.group(1)]), e(t[L]))

    def stop(s):
        return s if re.search(r"[.!?。！？]$", s) else s + T(".", "。")

    def paper(pid):
        return f'<a href="papers.html#{pid}">{e(cites[pid])}</a>'

    def span(a, b):
        if a and b:
            return str(a) if a == b else f"{a}&ndash;{b}"
        return T(f"from {a}", f"{a} 年起") if a else T(f"to {b}", f"到 {b} 年") if b else ""

    def where(s):
        if s.get("place"):      # a document without line numbers
            return e(s["place"][L])
        a, b = s["line"], s.get("to")
        return T(f"lines {a}&ndash;{b}", f"第 {a}&ndash;{b} 行") if b and b != a else T(f"line {a}", f"第 {a} 行")

    def spot(pid, f, s):
        """File and line; the file opens the package it lies in, or the page of the article."""
        return f'<a href="{e(DEFS["links"][pid]["url"])}" target="_blank" rel="noopener">{e(f)}</a>{T(", ", "，")}{where(s)}'

    def refs(sources, shown):
        """Where a statement comes from. A file that the concept already lists in full is given by its last part."""
        out = []
        for s in sources:
            if s["kind"] == "dst":
                out.append(f'<a href="{e(s["url"])}" target="_blank" rel="noopener">{e(s.get("title_zh", s["title"]) if zh else s["title"])}</a>')
                continue
            f = s["file"].split("/")[-1] if (s["paper"], s["file"]) in shown else s["file"]
            note = f', {e(s["where_zh"] if zh else s["where"])}' if s.get("where") else ""
            out.append(f'{paper(s["paper"])}{T(", ", "，")}{spot(s["paper"], f, s)}{note}')
        return f'<span class="refs">{T("; ", "；").join(out)}</span>'

    def label(s):
        z = {**s, **s["zh"]} if zh and "zh" in s else s
        return z["register"], z["variable"]

    def code(t):    # a name in the files; a description in words is set as text
        return e(t) if re.search(r"[㐀-鿿]|[a-z]{3,} |^[a-z ]+$", t) else f"<code>{e(t)}</code>"

    def regs(rows):
        groups = {}
        for f in rows:
            groups.setdefault((label(f)[0], f["status"]), []).append(f)
        out = ""
        for (r, status), fs in groups.items():
            vs = T(", ", "、").join(f'<a href="{e(f["url"])}" target="_blank" rel="noopener">{code(label(f)[1])}</a>' if f.get("url") else code(label(f)[1]) for f in fs)
            mark = f' <i>{T(*DV_STATUS[status])}</i>' if status in DV_STATUS else ""
            out += f"<li><b>{e(r)}</b> {vs}{mark}</li>"
        return f"<ul>{out}</ul>" if out else f'<span class="na">{T("not shown", "包中未见")}</span>'

    def cuts(rows):
        lis = []
        for t in rows:
            v, text = e(t["value"][L]), tx(t["text"])
            lis.append(f"<li><b>{v}</b></li>" if text.rstrip("。.") == v else f"<li><b>{v}</b> {stop(text)}</li>")
        if len(lis) > 5:        # a long list would make its narrow column fill the screen
            return f'<ul>{"".join(lis[:4])}</ul><details class="dv-more"><summary>{T(f"{len(lis) - 4} more", f"另外 {len(lis) - 4} 条")}</summary><ul>{"".join(lis[4:])}</ul></details>'
        out = "".join(lis)
        return f"<ul>{out}</ul>" if out else '<span class="na">&ndash;</span>'

    def way_id(c, letter):
        return f'{dv_id(c["key"])}-way-{letter.lower()}'

    def variant(c, letter, v, shown):
        n = len({p["paper"] for p in v["papers"]})
        lab = [T("Way", "做法"), T("How it is built", "怎么构建"), T("Registers and variables", "登记库与变量"), T("Thresholds and settings", "门槛与设定"), head_years, T("Papers", "论文数")]
        tag = f' <i>{T(*DV_BUILT[v["built"]])}</i>' if v["built"] in DV_BUILT else ""
        cell = [f'<b class="dv-l">{letter}</b> <strong>{e(v["name"][L])}</strong>{tag}', tx(v["how"]) + (" " + refs(v["sources"], shown) if v.get("sources") else ""), regs(v["from"]), cuts(v["thresholds"]),
                span(v["data_years"]["first"], v["data_years"]["last"]) or f'<span class="na">{T("not shown", "包中未见")}</span>', str(n)]
        items = ""
        for p in sorted(v["papers"], key=lambda p: (-PAPER_BY_ID[p["paper"]]["year"], cites[p["paper"]])):
            own = [e(t["value"][L]) for t in v["thresholds"] if p["paper"] in t["papers"]]
            bits = [paper(p["paper"])] + [x for x in ((T("files ", "文件 ") if p.get("files") else "") + span(p.get("first"), p.get("last")), f'<i>{T(*DV_BUILT["ready_made"])}</i>' if p["ready_made"] else "") if x]
            say = (stop(tx(p["note"])) if p.get("note") else "") + (f' <span class="muted">{T("Uses: ", "取值：")}{T("; ", "；").join(own)}{T(".", "。")}</span>' if own else "")
            items += f'<li>{" &middot; ".join(bits)} &middot; <span class="dv-f">{spot(p["paper"], p["file"], p)}{"".join(T("; ", "；") + ("" if a["file"] == p["file"] else e(a["file"].split("/")[-1]) + T(", ", "，")) + where(a) for a in p.get("also", []))}</span>{"<br>" + say.strip() if say else ""}</li>\n'
        count = T(f'{n} paper{"" if n == 1 else "s"}, with file and line', f"{n} 篇论文及其文件和行号")
        return (f'<tr class="dv-v" id="{way_id(c, letter)}">{"".join(f"""<td data-label="{l}">{c}</td>""" for l, c in zip(lab, cell))}</tr>\n'
                f'<tr class="dv-p"><td colspan="6"><details><summary>{letter}{T(": ", "：")}{count}</summary><ul>\n{items}</ul></details></td></tr>\n')

    def concept(c):
        letter = {v["key"]: chr(65 + i) for i, v in enumerate(c["variants"])}
        shown = {(p["paper"], p["file"]) for v in c["variants"] for p in v["papers"]}
        first, _, rest = tx(c["measures"]).partition(T(". ", "。"))
        line = stop(first)
        here = "#" + dv_id(c["key"])
        ys = [y for v in c["variants"] for y in v["data_years"].values() if y]
        nw, np = len(c["variants"]), c["papers_counted"]
        head_row = "".join(f"<th>{x}</th>" for x in (T("Way", "做法"), T("How it is built", "怎么构建"), T("Registers and variables", "登记库与变量"), T("Thresholds and settings", "门槛与设定"), head_years, T("Papers", "论文数")))
        out = f"""            <details class="dv" id="{dv_id(c["key"])}" data-w="{e(DV_WORDS[c["key"]])}">
                <summary><h3>{e(c["name"][L])}</h3><span class="dv-line">{line}</span><span class="dv-n">{T(f"{np} papers &middot; {nw} ways &middot; data {span(min(ys), max(ys))}", f"{np} 篇论文 &middot; {nw} 种做法 &middot; 数据 {span(min(ys), max(ys))}")}</span><span class="dv-hit" aria-live="off"></span></summary>
                <div class="dv-body">
{f"                <p>{rest}</p>" + chr(10) if rest else ""}                <p class="dv-at"><a href="{here}">{T("Link to this concept", "本条链接")}</a></p>
                <ol class="dv-short">{"".join(f'<li><a href="#{way_id(c, letter[v["key"]])}"><b class="dv-l">{letter[v["key"]]}</b> {e(v["name"][L])}</a> <span>{T(str(k) + (" paper" if k == 1 else " papers"), str(k) + " 篇")}</span></li>' for v in c["variants"] for k in [len({p["paper"] for p in v["papers"]})])}</ol>
                <div class="table-wrap"><table class="dv-t">
                <thead><tr>{head_row}</tr></thead>
                <tbody>
{"".join(variant(c, letter[v["key"]], v, shown) for v in c["variants"])}                </tbody></table></div>
"""
        if c["differences"]:
            out += f'                <h4>{T("What sets the ways apart", "几种做法差在哪里")}</h4>\n                <ul class="dv-list" data-g="diff">\n'
            for d in c["differences"]:
                pair = T(" and ", " 与 ").join(letter[k] for k in d["between"]) if len(d["between"]) == 2 else T(", ", "、").join(letter[k] for k in d["between"])
                effect = f' <span class="dv-e">{T("Effect: ", "影响：")}{tx(d["effect"])}</span>' if d["effect"] else ""
                out += f'<li><b class="dv-l">{pair}</b> {tx(d["differs"])}{effect} {refs(d["sources"], shown)}</li>\n'
            out += "                </ul>\n"
        if c["names_over_time"]:
            cols = (T("Before", "之前"), T("After", "之后"), T("What changed", "变化"))

            def when(s):
                if not s:
                    return '<span class="na">&ndash;</span>'
                r, v = label(s)
                y = span(s["first"], s["last"])
                return f'<b>{e(r)}</b> {code(v)}{f"<br>{y}" if y else ""}'
            out += (f'                <h4>{T("Names over time", "名称的变迁")}</h4>\n                <div class="table-wrap"><table class="dv-t dv-names">\n'
                    f'                <thead><tr>{"".join(f"<th>{x}</th>" for x in cols)}</tr></thead>\n                <tbody>\n')
            for n in c["names_over_time"]:
                cell = (when(n["old"]), when(n["new"]), f'<strong>{T(*DV_KIND[n["kind"]])}{T(".", "。")}</strong> {tx(n["change"])} {refs(n["sources"], shown)}')
                out += f'<tr>{"".join(f"""<td data-label="{l}">{x}</td>""" for l, x in zip(cols, cell))}</tr>\n'
            out += "                </tbody></table></div>\n"
        if c["pitfalls"]:
            out += f'                <h4>{T("Pitfalls", "容易踩的坑")}</h4>\n                <ul class="dv-list" data-g="pit">\n'
            out += "".join(f'<li>{tx(p["text"])} {refs(p["sources"], shown)}</li>\n' for p in c["pitfalls"]) + "                </ul>\n"
        group = next(g for g in CONCEPTS if slug(g) == c["variables_page"])
        group = zh_get(zh_table()[0], group) or group if zh else group
        see = T(", ", "、").join(f'<a href="#{dv_id(k)}">{e(names[k])}</a>' for k in c["see_also"])
        out += (f'                <p class="dv-foot">{T("See also: ", "另见：") + see + T(". ", "。") if see else ""}'
                + T(f'Paper by paper: <a href="variables.html#{c["variables_page"]}">{e(group)}</a> on the Variables page.', f'逐篇定义见“变量”页的 <a href="variables.html#{c["variables_page"]}">{e(group)}</a>。')
                + '</p>\n                </div>\n            </details>\n')
        return out

    out = head(f"{T('Definitions compared', '变量定义对照')} | Beautiful Danish Data",
               T(f'How papers on Danish register data build the same variable: {len(names)} concepts from earnings to parents\' education, with registers, variables, cut-offs, years, and the file and line in each replication package.',
                 f"用丹麦登记数据的论文怎样构建同一个变量：从劳动收入到父母教育共 {len(names)} 个概念，列出登记库、变量、门槛、年份，以及复现包里的文件和行号。"), DV_PAGE, body="dm")
    out += nav(DV_PAGE).replace('    <header>', f'    <a class="dv-skip" href="#dvq">{T("Skip to the search box", "跳到搜索框")}</a>\n    <header>', 1) + '    <div class="dm-sections">\n'
    chips = "".join(f'<button type="button" class="chip" data-t="{dv_id(t["key"])}" aria-pressed="false">{e(t[L])}</button>' for t in DEFS["themes"])
    out += f"""    <section class="section intro dv-intro">
        <div class="container">
            <h2 class="section-title">{T("Definitions compared", "变量定义对照")}</h2>
            <p>{T(f"Two papers can both say “employed” and mean different things. Here are {len(names)} variables and the ways papers build each, side by side, with names and codes back to about 1980; <a href=\"breaks.html\">what changed in the registers, and when</a>, has a page of its own. All counts are lower bounds, out of {n_pack} replication packages.",
                  f"两篇论文都说“就业”，指的可能不是一回事。这里对照 {len(names)} 个变量：各有哪几种构建方法，1980 年前后以来名称和代码怎样变化；登记库本身<a href=\"breaks.html\">什么变了，何时变的</a>，另有一页。所有篇数都是下限，依据是 {n_pack} 个复现包。")}</p>
            <input id="dvq" class="filter" type="search" placeholder="{T("Search: variable, register, paper, e.g. LOENMV, disposable, Kleven", "搜索变量、登记库或论文，如 LOENMV、可支配、Kleven")}" aria-label="{T("Search the definitions", "搜索变量定义")}" autocomplete="off">
            <div class="ctl-row cb-chips dv-chips"><span class="ctl-label">{T("Theme", "主题")}</span>{chips}<button type="button" class="chip ghost" id="dvall">{T("All", "全部")}</button></div>
            <details class="dv-help"><summary>{T("How to read this page", "怎样读这一页")}</summary>
            <ul>
                <li>{T(f"<b>Source.</b> The code in the replication packages of {n_pack} papers; {n_pap} of them appear below. Only a paper's main definitions are covered, and many packages do not show how their files were made.",
                       f"<b>依据</b>：{n_pack} 篇论文复现包里的代码，其中 {n_pap} 篇出现在下面。每篇论文只收主要定义，而且不少复现包没有给出数据文件的生成过程。")}</li>
                <li>{T(f"<b>Counts.</b> “12 papers” means at least 12 of the {n_pack}. Register code that a package holds but has commented out is counted too; the note beside the paper says so.",
                       f"<b>篇数</b>：“12 篇”指 {n_pack} 篇中至少有 12 篇。复现包中保留、但已被注释掉的登记数据代码也计算在内，并在该论文旁注明。")}</li>
                <li>{T("<b>Years.</b> The widest span the packages show. “Files 1980–2012” means that a package loads the registers for these years; the definition or the sample may use fewer. Other years were read off the code or notes of the package, as close to the variable as it shows them.",
                       "<b>年份</b>：复现包中能看到的最宽范围。“文件 1980–2012”指复现包读取了这些年份的登记数据，定义或样本实际用到的年份可能更少；没有“文件”二字的，取自复现包中最贴近该变量的代码或说明。")}</li>
                <li>{T("<b>Links.</b> A file name opens the package it lies in. Where a journal keeps the package with the article, it opens the article, and so it does for four papers whose package came from the authors' own pages.",
                       "<b>链接</b>：点文件名可打开它所在的复现包。复现包随文章存放在期刊网站的，打开的是文章页面；另有四篇的复现包来自作者个人主页，打开的也是文章页面。")}</li>
                <li>{T("<b>Marks.</b> <i>Ready-made</i>: the variable arrives finished in the package, and its making is not shown. <i>Not verified</i>: no page of Statistics Denmark (DST) was found that confirms the name. <i>Project file</i>: a file of the paper's own project, not a DST register.",
                       "<b>标记</b>：<i>现成变量</i>指变量在复现包里已经做好，看不到生成过程；<i>未核实</i>指没有找到丹麦统计局（DST）的页面确认这个名称；<i>项目文件</i>指论文项目自己的文件，不是丹麦统计局的登记库。")}</li>
            </ul></details>
            <p id="dvc" class="pcount muted" aria-live="polite"></p>
        </div>
    </section>
    <section class="section dv-theme" id="dvtop" hidden>
        <div class="container">
            <h2 class="section-title">{T("Best match", "最相符")}</h2>
        </div>
    </section>
"""
    for t in DEFS["themes"]:
        cs = [c for c in DEFS["concepts"] if c["theme"] == t["key"]]
        more = T('What each paper keeps, with its years and sample size, is on <a href="samples.html">Data &amp; samples</a>.', '各篇论文的年份和样本量见<a href="samples.html">数据与样本</a>。')
        out += f"""    <section class="section dv-theme" id="theme-{dv_id(t["key"])}" data-t="{dv_id(t["key"])}">
        <div class="container">
            <h2 class="section-title">{e(t[L])}</h2>
{f'            <p class="blurb">{more}</p>' + chr(10) if t["key"] == "sample_rules" else ""}{"".join(concept(c) for c in cs)}        </div>
    </section>
"""
    words = {"show": T("Showing {n} of {t} concepts.", "共 {t} 个概念，符合条件的有 {n} 个。"),
             "none": T("Nothing matches “{q}”.", "没有与“{q}”相符的内容。"), "noneIn": T("Nothing matches “{q}” in this theme.", "这个主题里没有与“{q}”相符的内容。"),
             "tip": T("Try one word, a variable name such as LOENMV, a register such as BEF, or an author.", "可以试试单个词、变量名（如 LOENMV）、登记库名（如 BEF）或作者姓氏。"),
             "clear": T("Clear the search", "清除搜索"), "wide": T("Search all themes ({n})", "在全部主题中搜索（{n}）"),
             "found": T("Found in ", "见于："), "sep": T("; ", "；"), "more": T(" and {n} more", "，另有 {n} 种做法"),
             "list": T(" (paper list)", "（论文列表）"), "word": T("Another word for it", "近义词相符"),
             "intro": T("the introduction", "说明"), "diff": T("what sets the ways apart", "做法差异"), "names": T("names over time", "名称的变迁"), "pit": T("pitfalls", "容易踩的坑"),
             "left": T("The search was cleared to show this concept.", "为显示这个概念，已清除搜索条件。"), "back": T("Back to the results", "回到搜索结果")}
    out += DV_JS.replace("@WORDS", json.dumps(words, ensure_ascii=False))
    return out + "    </div>\n" + FOOTER


def dv_links(group):
    """The concepts of the comparison page that belong to a group of the Variables page."""
    cs = [c for c in DEFS["concepts"] if c["variables_page"] == group] if DEFS else []
    if not cs:
        return ""
    links = lambda L: " &middot; ".join(f'<a href="{DV_PAGE}#{dv_id(c["key"])}">{e(c["name"][L])}</a>' for c in cs)
    return '            <p class="dv-to">' + zh_dyn("<span>Side by side:</span> {links}", {"links": links("en")}, {"links": links("zh")}) + "</p>\n"


DV_JS = """    <script>
    (function () {
        var W = @WORDS;
        var box = document.getElementById('dvq'), count = document.getElementById('dvc'), all = document.getElementById('dvall'), top = document.getElementById('dvtop');
        var list = function (s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); };
        var items = list('details.dv'), themes = list('.dv-theme'), chips = list('.dv-chips .chip[data-t]'), theme = null, index = null, moved = false;
        var homes = items.map(function (d) { return d.parentNode; });
        /* one spelling for both sides: small letters, no accents, ø = oe, æ = ae, å = aa, no underscores */
        function plain(s) {
            return s.toLowerCase().replace(/ø|oe/g, 'o').replace(/æ|ae/g, 'a').replace(/å|aa/g, 'a').replace(/_/g, '').replace(/[\\u2018\\u2019]/g, "'").normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').replace(/\\s+/g, ' ');
        }
        /* a concept matches when one of its parts holds all the words: its name and line, one way with its papers, or one note */
        function read(d) {
            var part = function (g, s) { return list(s, d).map(function (x) { return { el: x, group: g, text: plain(x.textContent) }; }); };
            return {
                name: plain(d.querySelector('h3').textContent),
                top: plain(d.querySelector('h3').textContent + ' ' + d.querySelector('.dv-line').textContent),
                also: plain(d.getAttribute('data-w')),
                ways: list('tr.dv-v', d).map(function (r) {
                    var lis = list('li', r.nextElementSibling).map(function (x) { return { el: x, text: plain(x.textContent) }; });
                    return { row: r, name: r.querySelector('.dv-l').textContent + ' ' + r.querySelector('strong').textContent, text: plain(r.textContent), papers: lis, fold: r.nextElementSibling.querySelector('details') };
                }),
                rest: part('intro', '.dv-body > p:not(.dv-foot):not(.dv-at)').concat(part('diff', '[data-g=diff] li'), part('names', '.dv-names tbody tr'), part('pit', '[data-g=pit] li'))
            };
        }
        /* 3: the name itself; 2: it starts with the words; 1: they start a word of the name; 0: not in the name */
        function rank(name, q) {
            if (name === q) return 3;
            if (name.indexOf(q) === 0) return 2;
            return (' ' + name.replace(/-/g, ' ')).indexOf(' ' + q) >= 0 || (/[\\u3400-\\u9fff]/.test(q) && name.indexOf(q) >= 0) ? 1 : 0;
        }
        function button(text, act) {
            var b = document.createElement('button'); b.type = 'button'; b.className = 'chip'; b.textContent = text; b.addEventListener('click', act); return b;
        }
        function say(text, buttons) {
            count.textContent = text;
            (buttons || []).forEach(function (b) { count.appendChild(document.createTextNode(' ')); count.appendChild(b); });
        }
        function unfold(d) {    /* in an open concept, the paper lists that hold a match */
            index[items.indexOf(d)].ways.forEach(function (w) { if (w.papers.some(function (p) { return p.el.classList.contains('hit'); })) w.fold.open = true; });
        }
        function run() {
            var raw = box.value.trim(), q = plain(raw), words = q.split(' ').filter(Boolean), n = 0, wide = 0, best = [];
            var has = function (t) { return words.every(function (w) { return t.indexOf(w) >= 0; }); };
            if (words.length && !index) index = items.map(read);
            items.forEach(function (d, i) {
                var x = index && index[i], mine = !theme || homes[i].parentNode.getAttribute('data-t') === theme, ok = true, found = [], mark = function (el, on) { el.classList.toggle('hit', on); return on; };
                if (x) {
                    x.ways.forEach(function (w) {
                        var own = words.length > 0 && has(w.text), inList = 0;
                        w.papers.forEach(function (p) { if (mark(p.el, words.length > 0 && has(p.text))) inList++; });
                        mark(w.row, own || inList > 0);
                        if (own || inList) found.push(w.name + (own ? '' : W.list));
                    });
                    var groups = [];
                    x.rest.forEach(function (r) { if (mark(r.el, words.length > 0 && has(r.text)) && groups.indexOf(W[r.group]) < 0) groups.push(W[r.group]); });
                    if (found.length > 3) found = found.slice(0, 2).concat(found[2] + W.more.replace('{n}', found.length - 3));
                    found = found.concat(groups);
                    var inTop = words.length > 0 && has(x.top), alias = (q.length > 2 || /[\\u3400-\\u9fff]/.test(q)) && (' ' + x.also).indexOf(' ' + q) >= 0;
                    ok = !words.length || inTop || alias || found.length > 0;
                    if (alias && !rank(x.name, q)) found.unshift(W.word);
                    if (ok && mine && words.length) { var r = rank(x.name, q) || (alias ? 0.5 : 0); if (r) best.push([r, i]); }
                    if (d.open && words.length) unfold(d);
                }
                d.querySelector('.dv-hit').textContent = !found.length ? '' : (found[0] === W.word ? W.word + (found.length > 1 ? W.sep + W.found + found.slice(1).join(W.sep) : '') : W.found + found.join(W.sep));
                if (ok) wide++;
                d.hidden = !(ok && mine); if (!d.hidden) n++;
            });
            /* concepts with the words in their name come first; the others stay in their themes */
            best.sort(function (a, b) { return b[0] - a[0] || a[1] - b[1]; });
            var up = best.map(function (b) { return b[1]; });
            if (moved || up.length) {
                items.forEach(function (d, i) { homes[i].appendChild(d); });
                up.forEach(function (i) { top.firstElementChild.appendChild(items[i]); });
                moved = up.length > 0;
            }
            themes.forEach(function (s) { s.hidden = !s.querySelector('details.dv:not([hidden])'); });
            chips.forEach(function (b) { var on = b.getAttribute('data-t') === theme; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
            if (!words.length && !theme) say('');
            else if (n) say(W.show.replace('{n}', n).replace('{t}', items.length));
            else if (theme && wide) say(W.noneIn.replace('{q}', raw), [button(W.wide.replace('{n}', wide), function () { theme = null; run(); }), button(W.clear, clear)]);
            else say(W.none.replace('{q}', raw) + ' ' + W.tip, [button(W.clear, clear)]);
        }
        function clear() { theme = null; box.value = ''; run(); box.focus(); }
        function go() {
            var id = decodeURIComponent(location.hash.slice(1)), t = id && document.getElementById(id), d = t && t.closest('details.dv');
            if (!d) return;
            if (d.hidden) {
                var was = { q: box.value, t: theme };
                box.value = ''; theme = null; run();
                say(W.left, [button(W.back, function () { box.value = was.q; theme = was.t; run(); box.scrollIntoView(); })]);
            }
            d.open = true; t.scrollIntoView();
        }
        chips.forEach(function (b) { b.addEventListener('click', function () { var t = b.getAttribute('data-t'); theme = theme === t ? null : t; run(); }); });
        all.addEventListener('click', function () { theme = null; box.value = ''; run(); });
        box.addEventListener('input', run);
        window.addEventListener('hashchange', go);
        /* a link to the address the page already has fires no hashchange */
        document.addEventListener('click', function (ev) {
            var a = ev.target.closest && ev.target.closest('a[href^="#"]');
            if (a && a.getAttribute('href') === location.hash) go();
        });
        /* the address follows the concept that was opened last, and the other language opens at the same place */
        items.forEach(function (d) {
            d.addEventListener('toggle', function () {
                var at = document.getElementById(decodeURIComponent(location.hash.slice(1)));
                if (d.open && box.value.trim() && index) unfold(d);
                if (d.open && !(at && d.contains(at))) history.replaceState(null, '', '#' + d.id);
                if (!d.open && at && d.contains(at)) history.replaceState(null, '', location.pathname + location.search);
            });
        });
        list('.lang-switch a').forEach(function (a) { a.addEventListener('click', function () { a.href = a.href.split('#')[0] + location.hash; }); });
        if (box.value) run();
        go();
    })();
    </script>
"""


# ---------- Charts: which form fits, and a Stata template for each ----------
# files/charts/ holds what people and agents take away: charts-index.json (every type in English, with settings and the
# featured charts), SKILL.md, the do-files and their pictures. data/charts.json has the chooser and the Chinese texts.
CH_PAGE, CH_DIR = "charts.html", "files/charts/"
_CH = ROOT / "data" / "charts.json"
CHARTS = json.loads(_CH.read_text()) if _CH.exists() else None
CH_INDEX = json.loads((ROOT / CH_DIR / "charts-index.json").read_text()) if CHARTS else None
CH_READ = date(2026, 12, 28)      # the day the yearly lists were read in a browser
CH_JOURNAL = {"American Economic Review": "AER", "American Economic Review: Insights": "AER: Insights", "American Economic Journal: Applied Economics": "AEJ: Applied",
              "American Economic Journal: Economic Policy": "AEJ: Economic Policy", "American Economic Journal: Macroeconomics": "AEJ: Macro",
              "American Economic Journal: Microeconomics": "AEJ: Micro", "Journal of Economic Perspectives": "JEP", "Journal of Economic Literature": "JEL", "AEA Papers and Proceedings": "AEA P&P"}


def ch_glyphs():
    """One small drawing per chart type, as symbols: f a dot, a the line that matters, d a dashed reference line, b a pale area.
    The looks are attributes, because a rule of the stylesheet that names a parent does not reach a drawing shown with <use>."""
    looks = {"f": 'fill="#4967AA" stroke="none"', "a": 'stroke="#4967AA" stroke-width="2"', "d": 'stroke-dasharray="3 3" stroke-width="1.2"', "b": 'fill="#C9E0F5" stroke="none"'}
    dot = lambda *ps: "".join(f'<circle class="f" cx="{x}" cy="{y}" r="2.2"/>' for x, y in ps)
    line = lambda pts, c="": f'<polyline class="{c}" points="{pts}"/>' if c else f'<polyline points="{pts}"/>'
    bars = lambda *bs: "".join(f'<path d="M{x} {a}V{b}"/>' for x, a, b in bs)
    G = {
        "event_study": line("26 3 26 33", "d") + bars((8, 7, 15), (18, 6, 14), (34, 19, 29), (43, 17, 27), (51, 13, 23)) + dot((8, 11), (18, 10), (34, 24), (43, 22), (51, 18)),
        "event_lines": line("24 3 24 33", "d") + line("4 14 23 12 30 27 40 20 52 17") + line("4 11 23 12 30 15 40 10 52 6", "a"),
        "effect_path": '<path class="b" d="M4 24 20 17 36 10 52 3V15L36 19 20 25 4 32Z"/>' + line("4 28 20 21 36 14 52 9", "a"),
        "series_shock": line("29 3 29 33", "d") + line("4 25 27 22", "a") + line("31 12 52 8", "a") + dot((8, 27), (17, 21), (37, 13), (46, 7)),
        "synthetic": line("30 3 30 33", "d") + line("4 28 14 24 30 18 40 9 52 5", "a") + line("4 28 14 24 30 18 40 16 52 13", "d"),
        "series_trend": line("4 9 16 11 28 7 40 9 52 5", "a") + line("4 20 16 18 28 21 40 18 52 19") + line("4 28 16 30 28 28 40 31 52 30"),
        "stacked_area": '<path class="b" d="M4 18 20 14 36 18 52 9V32H4Z"/><path d="M4 9 20 6 36 10 52 4M4 18 20 14 36 18 52 9M4 32H52"/>',
        "rd": line("28 3 28 33", "d") + line("4 28 27 23", "a") + line("29 13 52 7", "a") + dot((9, 29), (18, 23), (37, 13), (46, 7)),
        "threshold_density": line("30 3 30 33", "d") + line("5 31 14 23 22 12 29 7", "a") + line("31 17 38 21 46 28 52 31", "a"),
        "binscatter": line("4 29 52 7", "a") + dot((8, 26), (18, 24), (28, 17), (38, 15), (48, 8)),
        "dose_profile": line("6 28 21 22 36 15 50 8", "a") + line("6 29 21 28 36 25 50 24") + dot((6, 28), (21, 22), (36, 15), (50, 8)),
        "bars": '<path class="b" d="M6 32V20h8V32ZM30 32V14h8V32Z"/><path d="M16 32V12h8V32M40 32V6h8V32M3 32H53"/>',
        "coef_groups": line("3 7 53 7", "d") + bars((9, 11, 21), (22, 15, 25), (35, 19, 31), (48, 13, 23)) + dot((9, 16), (22, 20), (35, 25), (48, 18)),
        "quantile": '<path class="b" d="M4 7 20 10 36 14 52 21V32L36 23 20 19 4 17Z"/>' + line("4 12 20 14 36 18 52 27", "a") + line("4 4 52 4", "d"),
        "cdf": line("4 32 12 32 12 24 20 24 20 14 28 14 28 7 38 7 38 4 52 4", "a") + line("4 32 20 32 20 27 29 27 29 18 38 18 38 10 46 10 46 4 52 4", "d"),
        "raincloud": '<path class="b" d="M6 15C18 15 20 3 28 3S38 15 50 15Z"/><path d="M18 19H38V25H18ZM28 19V25"/>' + dot((13, 31), (23, 31), (29, 31), (36, 31), (46, 31)),
        "labelled_scatter": dot((14, 25), (27, 13), (41, 18)) + '<path d="M18 25H28M31 13H44M45 18H53"/><circle cx="20" cy="17" r="1.4"/><circle cx="35" cy="27" r="1.4"/><circle cx="9" cy="12" r="1.4"/>',
        "map": '<path class="b" d="M12 5 28 8 30 20 18 31 7 22Z"/><path d="M12 5 28 8 30 20 18 31 7 22ZM28 8 45 4 50 19 38 28 30 20"/>',
    }
    draw = lambda v: re.sub(r'class="(\w)"', lambda m: looks[m.group(1)], v)
    return '<svg class="ch-defs" aria-hidden="true" width="0" height="0">' + "".join(f'<symbol id="g-{k}" viewBox="0 0 56 36">{draw(v)}</symbol>' for k, v in G.items()) + "</svg>"


def ch_zip():
    """All do-files with the index and the skill, as one folder; the same input gives the same bytes."""
    import zipfile
    names = ["SKILL.md", "charts-index.json", "do/_style.do"] + [t["do_file"] for t in CH_INDEX["types"] if t["template"]]
    with zipfile.ZipFile(ROOT / CH_DIR / "datamark-charts.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for n in names:
            z.writestr(zipfile.ZipInfo("datamark-charts/" + n, (2026, 1, 1, 0, 0, 0)), (ROOT / CH_DIR / n).read_bytes(), zipfile.ZIP_DEFLATED)


def build_charts(zh=False):
    L = "zh" if zh else "en"
    T = lambda en, cn: cn if zh else en
    types = {t["slug"]: t for t in CH_INDEX["types"]}
    n_feat, n_tpl = sum(len(t["featured_examples"]) for t in types.values()), sum(t["template"] for t in types.values())
    y0, y1 = (f(x["list_year"] for t in types.values() for x in t["featured_examples"]) for f in (min, max))
    name = lambda s: CHARTS["types_zh"][s]["name"] if zh else types[s]["name"]
    colon, stop, semi = T(": ", "："), T(".", "。"), T("; ", "；")
    keep = ' translate="no"'
    out_link = lambda url, text, attr="": f'<a href="{e(url)}" target="_blank" rel="noopener"{attr}>{text}</a>'

    def ref(x):
        """The full reference, with the DOI as a link."""
        return f'<span translate="no">{e(x["citation"])}</span> {out_link(x["doi"], e(x["doi"].removeprefix("https://")), keep)}'

    def sources(x):
        packs = x["replication_package"]
        links = [out_link(x["aea_page"], T("chart at the AEA", "AEA 图表页"))] + [out_link(u, T("replication package", "复现包") + (f" {i}" if len(packs) > 1 else "")) for i, u in enumerate(packs, 1)]
        return " &middot; ".join(links)

    def code(slug):
        """The do-file as text, with the block of lines to change shaded."""
        src = (ROOT / CH_DIR / types[slug]["do_file"]).read_text()
        m = re.search(r"^\* =+ CHANGE THESE LINES =+\n(.*?)^\* =+\n", src, re.S | re.M)
        for g in types[slug]["globals_to_change"]:
            assert re.search(rf"^global {g['name']}\s", m.group(1), re.M), (slug, g["name"])
        return e(src[:m.start()]) + f'<span class="ch-set">{e(m.group(0))}</span>' + e(src[m.end():].rstrip("\n"))

    def card(slug, show):
        t, z = types[slug], CHARTS["types_zh"][slug]
        val = {g["name"]: g["example"] for g in t["globals_to_change"]}
        fill = lambda s: re.sub(r"\$(\w+)", lambda m: val[m.group(1)], s)
        tx = lambda en, cn: e(fill(z[cn] if zh else t[en]))
        feat = t["featured_examples"]
        n = len(feat)
        out = f"""                <details class="ch" id="{slug}">
                    <summary><svg class="ch-g" aria-hidden="true"><use href="#g-{slug}"/></svg><span class="ch-q">{e(show[L])}</span><span class="ch-t">{e(name(slug))}</span><span class="ch-n">{T(f"{n} featured", f"上榜 {n} 张")}</span></summary>
                    <div class="ch-body">
"""
        when = f"""                            <h4>{T("Use it when", "适合")}</h4><p>{tx("use_when", "use")}</p>
                            <h4>{T("Not when", "不适合")}</h4><p>{tx("do_not_use_when", "no")}</p>
"""
        tips = f'<h4>{T("What makes the form work", "这种图好在哪里、怎么画清楚")}</h4><ul>{"".join(f"<li>{e(x)}</li>" for x in (z["tips"] if zh else t["design_advice"]))}</ul>'
        if t["template"]:
            w, h = struct.unpack(">II", (ROOT / CH_DIR / t["picture"]).read_bytes()[16:24])
            can = "" if t["datamark_can_show"] == "Form only. The shape is no finding." else " " + tx("datamark_can_show", "can")
            opts = tx("optional_user_commands", "options")
            opts = "" if opts == "None needed." else opts.removeprefix("None needed. ").removeprefix("User commands that do parts of this: ").removeprefix("能完成其中一部分的用户命令：")
            do = t["do_file"].split("/")[-1]
            c = t["colours_as_in"]
            hue = T(f"Colours as in {c['figure']} of: ", f"配色取自下文的 {c['figure']}：") + ref(c) + " &middot; " + out_link(c["aea_page"], T("chart at the AEA", "AEA 图表页")) + stop
            out += f"""                        <div class="ch-top">
                        <figure><a class="ch-big" href="{CH_DIR}{t["picture"]}" target="_blank" rel="noopener"><img src="{CH_DIR}{t["picture"]}" width="{w}" height="{h}" loading="lazy" decoding="async" alt="{T("Made-up data", "虚构数据")}{colon}{tx("example", "example")}"><span>{T("Open the picture in full size", "打开原尺寸图片")}</span></a>
                            <figcaption>{tx("example", "example")} <b>{T("Drawn from Datamark's made-up data; the shape is no finding.", "用 Datamark 的虚构数据画成，形状不是发现。")}</b>{can} {hue}</figcaption></figure>
                        <div>
{when}                            {tips}
                        </div>
                        </div>
                        <div class="ch-two">
                        <div><h4>{T("How to make it", "怎么做")}</h4><ol>
                            <li><b>{T("Data.", "数据。")}</b> {tx("data_shape", "data")} {T("Here: ", "这里用到：")}{tx("registers_text", "regs")}{stop}</li>
                            <li><b>{T("Numbers.", "计算。")}</b> {tx("method", "method")}</li>
                            <li><b>{T("Picture.", "画图。")}</b> {T(f'Put <code>{do}</code> and <code>_style.do</code> into one folder and run <code>do {do} "folder with the .dta files"</code>. It writes <code>{do[:-3]}.png</code> and <code>{do[:-3]}.pdf</code> there.', f'把 <code>{do}</code> 和 <code>_style.do</code> 放进同一个文件夹，运行 <code>do {do} "数据文件夹"</code>。图会存在同一处：<code>{do[:-3]}.png</code> 和 <code>{do[:-3]}.pdf</code>。')}</li>
                            <li><b>{T("Reading it.", "读图。")}</b> {tx("how_to_read", "read")}</li></ol></div>
                        <div><h4>{T("Careful", "注意")}</h4><p>{tx("careful", "careful")}</p>
                        <h4>{T("What to change", "要改哪里")}</h4>
                        <p>{T("The shaded lines of the code: files, outcome, years, ages, titles, and the fewest people behind a point.", "代码里加了底色的那几行：文件、结果变量、年份、年龄、标题，以及每个点背后的最少人数。")} {T("Beyond them", "此外")}{colon}{tx("also_edit", "also")}{f' <span class="ch-opt">{T("Commands you may have, not needed here", "可选的其他命令，这里用不到")}{colon}{opts}</span>' if opts else ""}</p></div>
                        </div>
                        <details class="ch-code"><summary>{T("The Stata code", "Stata 代码")} <span translate="no">{do}</span></summary>
                        <p class="ch-act"><button type="button" class="chip ch-copy" data-copy="code-{slug}" hidden>{T("Copy", "复制")}</button> <a href="{CH_DIR}{t["do_file"]}" download>{T("Download", "下载")} {do}</a> &middot; <a href="{CH_DIR}do/_style.do" download>{T("and", "以及")} _style.do</a></p>
                        <pre id="code-{slug}" tabindex="0" role="region" aria-label="{T("Stata code", "Stata 代码")}" translate="no" lang="en">{code(slug)}</pre></details>
"""
        else:
            why = T(e(t["why_no_template"]) + " The scatter with named points can name the places instead. With a boundary file, <code>spshape2dta</code> and <code>grmap</code> come with Stata 15 and later; we have not tried them.", e(z.get("why", "")) + e(z.get("instead", "")))
            out += f"""                        <div class="ch-two"><div>
{when}                        </div><div>{tips}</div></div>
                        <h4>{T("No template", "没有模板")}</h4><p>{why}</p>
"""
        lis = "".join(f'<li>{ref(x)}<br><span class="ch-by">{T(f"list of {x["list_year"]}, no. {x["rank"]}", f"{x["list_year"]} 年榜单第 {x["rank"]} 位")} &middot; {sources(x)}</span><br>{e(CHARTS["notes_zh"][f"{x["list_year"]}-{x["rank"]}"] if zh else x["design_in_our_words"])}</li>\n' for x in feat)
        return out + f"""                        <details class="ch-code"><summary>{T(f"{n} featured chart{'s' if n > 1 else ''} of this type", f"上榜的同类图表（{n} 张）")}</summary>
                        <ul class="ch-feat">
{lis}                        </ul></details>
                        <p class="ch-by"><a href="#{slug}">{T("Link to this chart", "本条链接")}</a></p>
                    </div>
                </details>
"""

    title, base = T("Charts", "图表"), SITE + CH_DIR
    quick = dm_zip("10k", "all")
    out = head(f"{title} | {SB_NAME}", T(f"Which chart shows it? {len(types)} chart types from the American Economic Association's Featured Charts of {y0} to {y1}, with when to use each, and Stata templates that run on made-up Danish registers.",
                                          f"该用哪种图？从美国经济学会 {y0} 至 {y1} 年精选图表归纳出的 {len(types)} 种图：何时用、何时不用，以及能在虚构的丹麦登记数据上运行的 Stata 模板。"), f"{DM_DIR}/{CH_PAGE}", site=SB_NAME, body="dm")
    out += dm_nav(CH_PAGE) + f"""    {ch_glyphs()}
    <div class="dm-sections">
    <section class="section intro ch-intro">
        <div class="container">
            <h2 class="section-title">{title}</h2>
            <p>{T(f"Say what you want to show, and find the chart that shows it. The {len(types)} types come from the {n_feat} charts in the American Economic Association's yearly top ten lists of Featured Charts, {y0} to {y1}; for {n_tpl} of them there is Stata code of our own. Our pictures are drawn from Datamark's made-up people, so they show the form and no finding. The colours of each picture follow one of the featured charts, cited in full under it. If your figure follows one of these charts, cite its paper.",
                  f"先想好要展示什么，再找能展示它的图。这 {len(types)} 种图归纳自美国经济学会（AEA）{y0} 至 {y1} 年“精选图表”（Featured Charts）年度十佳榜单上的 {n_feat} 张图，其中 {n_tpl} 种配有我们自己写的 Stata 代码。我们的图用 Datamark 里虚构的人画成，只展示形式，不是研究发现。每张图的配色取自一张上榜原图，图下写有完整引用。如果你的图参照了其中某一张，请引用那篇论文。")}</p>
            <p class="ch-jump"><a href="#choose">{T("Choose a chart", "选图")}</a> <a href="#run">{T("Run a template", "运行模板")}</a> <a href="#agents">{T("For AI agents", "给 AI 智能体")}</a> <a href="#featured">{T(f"All {n_feat} featured charts", f"全部 {n_feat} 张上榜图表")}</a></p>
        </div>
    </section>
    <section class="section" id="choose">
        <div class="container">
            <h2 class="section-title">{T("What do you want to show?", "你想展示什么？")}</h2>
            <div class="ctl-row ch-chips" role="group" aria-label="{T("What do you want to show?", "你想展示什么？")}" hidden><button type="button" class="chip on" data-g="" aria-pressed="true">{T("All", "全部")}</button>{"".join(f'<button type="button" class="chip" data-g="{g["key"]}" aria-pressed="false">{e(g[L])}</button>' for g in CHARTS["groups"])}</div>
"""
    for g in CHARTS["groups"]:
        out += f'            <div class="ch-group" data-g="{g["key"]}">\n                <h3>{e(g[L])}</h3>\n' + "".join(card(s["slug"], s) for s in g["types"]) + "            </div>\n"
    rows = sorted(((x, t["slug"]) for t in types.values() for x in t["featured_examples"]), key=lambda r: (-r[0]["list_year"], r[0]["rank"]))
    cols = (T("List", "榜单"), T("Paper", "论文"), T("Journal", "期刊"), T("Type of chart", "图的类型"), T("Links", "链接"))
    body = "".join(f'<tr data-y="{x["list_year"]}" data-t="{s}">' + "".join(f'<td data-label="{l}">{c}</td>' for l, c in zip(cols, (
        T(f'{x["list_year"]}, no. {x["rank"]}', f'{x["list_year"]} 年第 {x["rank"]} 位'),
        f'{out_link(x["doi"], e(x["paper"]), keep)}<br><span class="ch-by" translate="no">{e(", ".join(x["authors"]))}</span>',
        f'<span translate="no" title="{e(x["journal"])}">{e(CH_JOURNAL[x["journal"]])} {e(x["citation"].split(x["journal"] + " ")[-1].rstrip("."))}, {x["year"]}</span>', f'<a href="#{s}">{e(name(s))}</a>', sources(x)))) + "</tr>\n" for x, s in rows)
    years = [out_link(l["aea_page"], str(l["list_year"])) for l in reversed(CH_INDEX["lists"])]
    years = T(", ".join(years[:-1]) + " and " + years[-1], "、".join(years))
    no_pack = sum(not x["replication_package"] for x, _ in rows)
    ask = T(f"Read {base}SKILL.md and {base}charts-index.json. Help me choose a chart that shows [what I want to show], adapt its Stata template to my variables [names], and test it on Datamark quick. Tell me what you changed and what you did not test.",
            f"请阅读 {base}SKILL.md 和 {base}charts-index.json，帮我选一种能展示［我想展示的内容］的图，把对应的 Stata 模板改成用我的变量［变量名］，并在 Datamark 快速版上试跑。告诉我你改了什么、哪些没有测试。")
    day = T(f"{CH_READ.day} {CH_READ:%B %Y}", f"{CH_READ.year} 年 {CH_READ.month} 月 {CH_READ.day} 日")
    out += f"""        </div>
    </section>
    <section class="section" id="run">
        <div class="container">
            <h2 class="section-title">{T("Run a template", "运行模板")}</h2>
            <ol class="ch-run">
                <li>{T(f'Download <a href="{CH_DIR}datamark-charts.zip" download>all {n_tpl} do-files</a> as a zip and unpack it. Or put one do-file and <a href="{CH_DIR}do/_style.do" download>_style.do</a> into one folder.', f'下载<a href="{CH_DIR}datamark-charts.zip" download>全部 {n_tpl} 个 do 文件</a>（zip）并解压；或者只下载一个 do 文件和 <a href="{CH_DIR}do/_style.do" download>_style.do</a>，放进同一个文件夹。')}</li>
                <li>{T(f'Unpack <a href="{quick["url"]}">Datamark quick for Stata</a> ({dm_mb(quick)}): {DM_QUICK_N:,} made-up people.', f'解压 <a href="{quick["url"]}">Datamark 快速版（Stata）</a>（{dm_mb(quick)}）：{DM_QUICK_N:,} 个虚构的人。')}</li>
                <li>{T('In Stata, use <code>cd</code> to go to the folder with the do-files; in the unpacked zip it is <code>datamark-charts/do</code>. Then type, for example, <code>do event_study.do "folder with the .dta files"</code>.', '在 Stata 里用 <code>cd</code> 进入 do 文件所在的文件夹；解压后的 zip 里是 <code>datamark-charts/do</code>。然后输入例如 <code>do event_study.do "数据文件夹"</code>。')}</li>
                <li>{T('After a few seconds to about three minutes the picture is in that same folder, here as <code>event_study.png</code> and <code>event_study.pdf</code>. To save it elsewhere, add an existing folder at the end: <code>do event_study.do "folder with the .dta files" "folder for the picture"</code>.', '几秒到三分钟左右，图就存在同一个文件夹里，这里是 <code>event_study.png</code> 和 <code>event_study.pdf</code>。想存到别处，在末尾加上一个已有的文件夹：<code>do event_study.do "数据文件夹" "图片文件夹"</code>。')}</li>
                <li>{T("For your own data change the shaded lines, set <code>minn</code> to the smallest cell your project allows, and put your project's education table in place of <code>hfaudd_levels</code>. Whether a picture may leave the research server is for you and your project's rules to decide.", "换成自己的数据时，改加了底色的那几行，把 <code>minn</code> 设为项目允许的最小人数，并用项目自己的教育分类表替换 <code>hfaudd_levels</code>。图能不能带出研究服务器，由你和项目的规定决定。")}</li>
            </ol>
            <p class="note">{T("The templates use only commands that come with Stata and are written for version 15 or later. They were run in Stata 18 on Datamark quick 1.1.0, not in Stata 15 itself and not at Statistics Denmark.", "模板只用 Stata 自带的命令，按 Stata 15 及以后版本的语法编写。已在 Stata 18 中用 Datamark 快速版 1.1.0 运行过；没有在 Stata 15 本身，也没有在丹麦统计局运行过。")}</p>
        </div>
    </section>
    <section class="section" id="agents">
        <div class="container">
            <h2 class="section-title">{T("For AI agents", "给 AI 智能体")}</h2>
            <p class="blurb">{T(f'<a href="{CH_DIR}charts-index.json">charts-index.json</a> lists every type with its question, data shape, settings, code and featured charts. <a href="{CH_DIR}SKILL.md">SKILL.md</a> says how to choose, adapt, test and hand over. Paste this into your agent and fill in the brackets:', f'<a href="{CH_DIR}charts-index.json">charts-index.json</a> 列出每种图回答的问题、所需的数据形状、设定、代码和上榜图表；<a href="{CH_DIR}SKILL.md">SKILL.md</a> 说明怎样选图、改写、测试和交付。把下面这段话贴给你的智能体，并填好方括号：')}</p>
            <pre id="ch-ask" class="ch-ask" translate="no">{e(ask)}</pre>
            <p><button type="button" class="chip ch-copy" data-copy="ch-ask" hidden>{T("Copy", "复制")}</button></p>
        </div>
    </section>
    <section class="section" id="featured">
        <div class="container">
            <h2 class="section-title">{T(f"All {n_feat} featured charts", f"全部 {n_feat} 张上榜图表")}</h2>
            <p class="blurb">{T(f"These are the AEA's yearly top ten lists of {years}, read by hand in a browser on {day}, and not the whole series. The lists rank by page views, not by quality. The charts belong to the AEA and the authors: we link to them, copy no picture, caption or code, and say in our own words how each one is drawn. A title leads to the paper, “chart at the AEA” to the published chart.",
                                f"这里收录的是 AEA {years} 年的年度十佳榜单，于 {day} 在浏览器里人工读取，并不是整个系列。榜单按网页浏览量排名，不代表质量。图表的权利属于 AEA 和作者：我们只给链接，不复制图片、图注或代码，每张图怎么画都用我们自己的话说明。点标题打开论文，点“AEA 图表页”查看发表的原图。")}</p>
            <div class="ctl-row ch-filter" hidden>
                <label>{T("Year", "年份")} <select id="ch-y"><option value="">{T("All", "全部")}</option>{"".join(f"<option>{y}</option>" for y in range(y1, y0 - 1, -1))}</select></label>
                <label>{T("Type", "类型")} <select id="ch-k"><option value="">{T("All", "全部")}</option>{"".join(f'<option value="{s["slug"]}">{e(name(s["slug"]))}</option>' for g in CHARTS["groups"] for s in g["types"])}</select></label>
                <span id="ch-c" class="muted" aria-live="polite"></span>
            </div>
            <table class="ch-table">
                <thead><tr>{"".join(f"<th>{c}</th>" for c in cols)}</tr></thead>
                <tbody>
{body}                </tbody>
            </table>
            <p class="note">{T(f"The replication packages were found by title and not opened; for {no_pack} papers none was found.", f"复现包是按论文标题找到的，没有打开过；有 {no_pack} 篇论文没有找到复现包。")}</p>
        </div>
    </section>
"""
    words = {"n": T("{n} of {t} charts", "共 {t} 张，符合条件的有 {n} 张"), "ok": T("Copied", "已复制"), "no": T("Press Ctrl or Cmd and C", "请按 Ctrl/Cmd + C")}
    if zh:      # no space after a Chinese full stop, colon or semicolon
        out = re.sub(r"([。：；])(</b>|</span>)? +(?=\S)", r"\1\2", out)
    return out + CH_JS.replace("@WORDS", json.dumps(words, ensure_ascii=False)) + "    </div>\n" + DM_FOOTER


CH_JS = """    <script>
    (function () {
        var W = @WORDS, byId = function (i) { return document.getElementById(i); };
        var list = function (s) { return Array.prototype.slice.call(document.querySelectorAll(s)); };
        var chips = list('.ch-chips .chip'), groups = list('.ch-group'), cards = list('details.ch'), rows = list('.ch-table tbody tr');
        list('.ch-chips, .ch-filter, .ch-copy').forEach(function (x) { x.hidden = false; });
        function pick(k) {
            chips.forEach(function (b) { var on = b.getAttribute('data-g') === k; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
            groups.forEach(function (g) { g.hidden = k !== '' && g.getAttribute('data-g') !== k; });
        }
        chips.forEach(function (b) { b.addEventListener('click', function () { pick(b.getAttribute('data-g')); }); });
        /* the address of a chart opens its card, also when another group is shown */
        function go() {
            var d = byId(location.hash.slice(1));
            if (!d || !d.classList.contains('ch')) return;
            if (d.parentNode.hidden) pick('');
            d.open = true; d.scrollIntoView();
        }
        window.addEventListener('hashchange', go);
        document.addEventListener('click', function (ev) {
            var a = ev.target.closest && ev.target.closest('a[href^="#"]');
            if (a && a.getAttribute('href') === location.hash) go();
        });
        cards.forEach(function (d) {
            d.addEventListener('toggle', function () {
                if (d.open && location.hash !== '#' + d.id) history.replaceState(null, '', '#' + d.id);
                if (!d.open && location.hash === '#' + d.id) history.replaceState(null, '', location.pathname + location.search);
            });
        });
        list('.lang-switch a').forEach(function (a) { a.addEventListener('click', function () { a.href = a.href.split('#')[0] + location.hash; }); });
        /* copy: the clipboard needs https, so a page opened from the disk marks the text and uses the old command */
        list('.ch-copy').forEach(function (b) {
            var was = b.textContent;
            function say(t) { b.textContent = t; setTimeout(function () { b.textContent = was; }, 2000); }
            function old(el) {
                var r = document.createRange(), s = window.getSelection();
                r.selectNodeContents(el); s.removeAllRanges(); s.addRange(r);
                var ok = false; try { ok = document.execCommand('copy'); } catch (x) { ok = false; }
                if (ok) s.removeAllRanges();
                say(ok ? W.ok : W.no);
            }
            b.setAttribute('aria-live', 'polite');
            b.addEventListener('click', function () {
                var el = byId(b.getAttribute('data-copy'));
                if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(el.textContent).then(function () { say(W.ok); }, function () { old(el); });
                else old(el);
            });
        });
        var y = byId('ch-y'), k = byId('ch-k');
        function filter() {
            var n = 0;
            rows.forEach(function (r) { r.hidden = !((!y.value || r.getAttribute('data-y') === y.value) && (!k.value || r.getAttribute('data-t') === k.value)); if (!r.hidden) n++; });
            byId('ch-c').textContent = W.n.replace('{n}', n).replace('{t}', rows.length);
        }
        y.addEventListener('change', filter); k.addEventListener('change', filter); filter();
        go();
    })();
    </script>
"""


# ---------- What changed, and when: the breaks in the registers since 1980 ----------
BRK_GROUPS = [("people", "People and places"), ("work", "Work and benefits"), ("jobs", "Jobs and pay"), ("income", "Income and wealth"),
              ("education", "Education"), ("health", "Health"), ("crime", "Crime"), ("firms", "Firms and homes")]
BRK_YEARS = range(1980, 2026)
BRK_SOURCE = {"": "{r}", "history": "history of {r}", "variables": "variables of {r}", "files": "files of {r}", "remark": "remark on {r}"}   # which page of Statistics Denmark a source is


def brk_registers(b):
    """The registers a reader can filter by: the tables of the patient register count as one."""
    return list(dict.fromkeys(re.sub(r"^LPR_\w+", "LPR", r) for r in b["registers"]))


def brk_code(s):
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", e(s))


def brk_names(b):
    """Old and new names. Pairs stand line by line, each old name beside the one that takes its place."""
    if "pairs" in b:
        return "".join(f'<p>{brk_code(old)} <span class="to">{brk_code(new)}</span></p>' for old, new in b["pairs"])
    return f'<p>{brk_code(b["old"])}</p><p class="to">{brk_code(b["new"])}</p>'


def brk_timeline():
    """One lane per group of registers, one place per year. The stylesheet turns the axes on a phone, where the years run down."""
    place = lambda y: y - BRK_YEARS[0] + 1
    out = "".join(f'<span class="tl-group" style="--g:{g}">{name}</span><i class="tl-lane" style="--g:{g}"></i>' for g, (_, name) in enumerate(BRK_GROUPS, 1))
    out += f'<i class="tl-top" style="--y:{place(2008)}"></i>'
    out += "".join(f'<span class="tl-year" style="--y:{place(y)}">{y}</span>' for y in (1980, 1985, 1990, 1995, 2000, 2004, 2008, 2012, 2016, 2020, 2025))
    for g, (key, name) in enumerate(BRK_GROUPS, 1):
        for y in BRK_YEARS:
            n = sum(b["group"] == key and y in (b["year"], *b["also"]) for b in BREAKS)
            if n:
                label = f"{name}, {y}: {n}"
                out += f'<a class="tl-{min(n, 3)}" href="#changes" data-group="{key}" data-year="{y}" style="--y:{place(y)};--g:{g}" title="{label}" aria-label="{label}">{n}</a>'
    return f'            <div class="timeline">{out}</div>\n'


def brk_row(b):
    also = f'<br><span class="muted">also {", ".join(map(str, b["also"]))}</span>' if b["also"] else ""
    note = f' <span>{e(b["register_note"])}</span>' if b.get("register_note") else ""
    papers = ""
    if b["papers"]:
        items = "".join(f'<li><a href="papers.html#{p["paper"]}">{e(short_cite(PAPER_BY_ID[p["paper"]]))}</a>: <span>{e(p["how"])}</span>'
                        f'<div class="dsrc"><code>{e(p["file"])}</code><span>, line {p["line"]}</span></div></li>' for p in b["papers"])
        papers = f'<details class="defs"><summary>How papers bridge it ({len(b["papers"])})</summary><ul>{items}</ul></details>'
    sources = ", ".join(f'<a href="{e(url)}" target="_blank" rel="noopener">{e(zh_dyn(BRK_SOURCE[page], {"r": r}) if page else r)}</a>' for page, r, url in b["sources"])
    years = " ".join(map(str, (b["year"], *b["also"])))
    return (f'                    <tr id="{b["id"]}" data-years="{years}" data-registers="{b["group"]} {" ".join(brk_registers(b))}">'
            f'<td data-label="Year"><a href="#{b["id"]}" title="Link to this change">{b["year"]}</a>{also}</td>'
            f'<td data-label="Register"><strong>{", ".join(b["registers"])}</strong>{note}<div><span class="concept">{b["kind"]}</span></div></td>'
            f'<td data-label="What changed"><p>{e(b["what"])}</p></td>'
            f'<td data-label="Old name to new name">{brk_names(b)}</td>'
            f'<td data-label="To join the years"><p>{e(b["join"])}</p>{papers}</td>'
            f'<td data-label="Source">{sources}</td></tr>\n')


BRK_JS = """    <script>
    (function () {
        var rows = Array.prototype.slice.call(document.querySelectorAll('#changes tbody tr'));
        var boxes = Array.prototype.slice.call(document.querySelectorAll('#bregisters input'));
        var from = document.getElementById('bfrom'), to = document.getElementById('bto'), box = document.getElementById('bfilter'), count = document.getElementById('bcount');
        var chosen = document.getElementById('bchosen'), all = chosen.textContent;
        function run() {
            var picked = boxes.filter(function (b) { return b.checked; });
            var words = box.value.trim().toLowerCase().split(/\\s+/), n = 0;
            rows.forEach(function (r) {
                var registers = r.getAttribute('data-registers').split(' '), text = r.textContent.toLowerCase();
                var hit = (!picked.length || picked.some(function (b) { return registers.indexOf(b.value) >= 0; }))
                    && r.getAttribute('data-years').split(' ').some(function (y) { return (!from.value || y >= from.value) && (!to.value || y <= to.value); })
                    && words.every(function (w) { return text.indexOf(w) >= 0; });
                r.style.display = hit ? '' : 'none'; if (hit) n++;
            });
            chosen.textContent = picked.map(function (b) { return b.parentNode.textContent.trim(); }).join(', ') || all;
            count.textContent = n ? 'Showing {n} of {t} changes'.replace('{n}', n).replace('{t}', rows.length) : 'No changes match';
        }
        // the address keeps the choice, so that it can be shared
        function keep() {
            var asked = [['register', boxes.filter(function (b) { return b.checked; }).map(function (b) { return b.value; }).join(',')], ['from', from.value], ['to', to.value], ['search', encodeURIComponent(box.value.trim())]];
            asked = asked.filter(function (x) { return x[1]; }).map(function (x) { return x.join('='); }).join('&');
            history.replaceState(null, '', location.pathname + (asked ? '?' + asked + '#changes' : ''));
        }
        function pick(registers, first, last, words) {
            boxes.forEach(function (b) { b.checked = registers.indexOf(b.value) >= 0; });
            from.value = first; to.value = last; box.value = words; run();
        }
        // a link to one change shows it, whatever the filters are
        function seek(hash) {
            var row = hash && document.getElementById(hash.slice(1));
            if (row && row.style.display === 'none') { pick([], '', '', ''); history.replaceState(null, '', location.pathname + location.hash); row.scrollIntoView(); }
        }
        document.querySelectorAll('.timeline a').forEach(function (a) {
            a.addEventListener('click', function () { var y = a.getAttribute('data-year'); pick([a.getAttribute('data-group')], y, y, ''); keep(); });
        });
        document.getElementById('ball').addEventListener('click', function () { pick([], '', '', ''); keep(); });
        boxes.concat(from, to, box).forEach(function (x) { x.addEventListener('input', function () { run(); keep(); }); });
        document.addEventListener('click', function (ev) { var a = ev.target.closest('a[href^="#"]'); if (a) seek(a.hash); });
        window.addEventListener('hashchange', function () { seek(location.hash); });
        var asked = new URLSearchParams(location.search);
        pick((asked.get('register') || '').split(','), asked.get('from') || '', asked.get('to') || '', asked.get('search') || '');
        seek(location.hash);
    })();
    </script>
"""


def build_breaks():
    per_year = {y: sum(y in (b["year"], *b["also"]) for b in BREAKS) for y in BRK_YEARS}
    assert sorted(per_year, key=per_year.get)[:-3:-1] == [2008, 2007]   # the first paragraph says so
    out = head(
        "What changed, and when | Beautiful Danish Data",
        "The breaks in the Danish registers from 1980 to today: which variables changed name or meaning, in which year, what to do when joining the years, and how papers bridge them.",
        "breaks.html",
    )
    out += nav("breaks.html")
    registers = sorted({r for b in BREAKS for r in brk_registers(b)})
    years = "".join(f"<option>{y}</option>" for y in BRK_YEARS)
    out += f"""    <section class="section intro">
        <div class="container">
            <h2 class="section-title">What changed, and when</h2>
            <p>2008 is the largest break since 1980: {per_year[2008]} of the {len(BREAKS)} changes on this page touch that year. Employers' monthly reports (e-Indkomst) replaced the yearly pay slips, so the registers of <a href="#ida-2008">jobs and pay</a>, <a href="#ras-2008">work status</a> and <a href="#unemployment-2008">unemployment</a> go on with new variables, a new employer number and fewer people counted as employed. The <a href="#industry-codes">industry codes</a> and the <a href="#family">official family</a> change in the same year.</p>
            <p>2007 comes second: <a href="#municipalities-2007">271 municipalities became 98</a>, and crime files follow <a href="#crime-2007">new rules</a>. Other subjects break in other years: the names of the income variables in <a href="#ind-2014">2013&ndash;2014</a>, hospital data in <a href="#lpr-1994">1994</a> and <a href="#lpr3-2019">2019</a>.</p>
            <p class="note">A year is the first one in the new state; for RAS and IDA it is the November of that year. Extracts and project files made earlier can keep old names for longer than Statistics Denmark's lists say. The registers of births, medicine and sales of homes were not searched. How papers build a variable on either side of a break is compared under <a href="definitions.html">Definitions compared</a>.</p>
        </div>
    </section>
    <section class="section">
        <div class="container">
            <h2 class="section-title">From 1980 to today</h2>
            <p class="blurb">A square is a year in which something changed, the number how many changes. Choose one to see them in the table, or go <a href="#changes">straight to the table</a>.</p>
{brk_timeline()}        </div>
    </section>
    <section class="section" id="changes">
        <div class="container">
            <h2 class="section-title">Every change</h2>
            <details class="defs" id="bregisters">
                <summary>Registers: <span id="bchosen">all</span></summary>
                <fieldset><legend>Groups</legend>{"".join(f'<label><input type="checkbox" value="{k}"> {n}</label>' for k, n in BRK_GROUPS)}</fieldset>
                <fieldset><legend>Single registers</legend>{"".join(f'<label><input type="checkbox" value="{r}"> {r}</label>' for r in registers)}</fieldset>
            </details>
            <div class="ctl-row brk-filters">
                <select id="bfrom" class="filter" aria-label="First year"><option value="">From any year</option>{years}</select>
                <select id="bto" class="filter" aria-label="Last year"><option value="">To any year</option>{years}</select>
                <input id="bfilter" class="filter" type="search" placeholder="Search a variable, code or word" aria-label="Search the changes" autocomplete="off">
                <button type="button" class="chip ghost" id="ball">Show all</button>
            </div>
            <p id="bcount" class="pcount muted" aria-live="polite"></p>
            <div class="table-wrap">
            <table class="codebook breaks">
                <thead><tr><th>Year</th><th>Register</th><th>What changed</th><th>Old name to new name</th><th>To join the years</th><th>Source</th></tr></thead>
                <tbody>
{"".join(brk_row(b) for b in BREAKS)}                </tbody>
            </table>
            </div>
            <p class="note">The sources are pages of Statistics Denmark unless the link says otherwise, most of them in Danish, read on 27 December 2026. What papers do is read from their published replication code, at the file and line given.</p>
        </div>
    </section>
"""
    out += BRK_JS
    out += FOOTER
    return out


IDEAS = [
    ("wp-vs-published", "What changes between the working paper and the published paper?",
     "Most papers here circulated as working papers for years before they appeared in a journal. What changes on the way, in the estimates, the robustness checks and the registers used, and how long does it take?"),
    ("replication", "What is in the replication packages, and how can register-based results be reproduced?",
     "Danish register data cannot be shared, so a replication package can hold only code and instructions for access through Statistics Denmark. What do these packages actually contain, and could someone with approved access reproduce the published results from them?"),
    ("data-direction", "Does the availability of data shift the direction of economic research?",
     "Many of the papers here exist because a particular register became available to researchers. Does access to data steer economists towards the questions that data can answer, and away from those it cannot?"),
]

def build_ideas():
    out = head(
        "Ideas to work on | Beautiful Danish Data",
        "Open research questions that the papers collected in Beautiful Danish Data make it possible to study: how working papers change before publication, and what replication packages for register-based research contain.",
        "ideas.html",
    )
    out += nav("ideas.html")
    out += """    <section class="section intro">
        <div class="container">
            <h2 class="section-title">Ideas to work on</h2>
            <p>Questions that the papers collected on this site make it possible to study. They are open: if you would like to work on one, or have a related idea, please get in touch or open an issue on GitHub.</p>
        </div>
    </section>
"""
    for n, (key, title, text) in enumerate(IDEAS, 1):
        out += f"""    <section class="section idea" id="{key}">
        <div class="container">
            <h3 class="idea-title"><span class="idea-n">{n}</span>{e(title)}</h3>
"""
        out += f"            <p>{e(text)}</p>\n        </div>\n    </section>\n"
    out += FOOTER
    return out


def build_survey():
    out = head(
        "Survey | Beautiful Danish Data",
        "Questionnaires behind the surveys that papers in Beautiful Danish Data link to Danish registers: Labour Force Survey, Expenditure Survey, DALSC, SHARE, election studies and the authors' own surveys.",
        "survey.html",
    )
    out += nav("survey.html")
    by_id = {p["id"]: p for p in PAPERS}
    QT = ("questionnaire", "appendix with questions", "codebook", "questions quoted in paper")
    n_docs = sum(1 for sv in SURVEYS for d in sv.get("documents", []) if d.get("type") in QT)
    with_q = sum(1 for sv in SURVEYS if any(d.get("type") in QT for d in sv.get("documents", [])))
    out += f"""    <section class="section intro">
        <div class="container">
            <h2 class="section-title">Survey</h2>
            <p>Many papers link register data to a survey through the personal identifier: the Labour Force Survey for hours and occupations, the Expenditure Survey to validate imputed consumption, children's cohort surveys, election studies, or a survey the authors fielded themselves. Each card below shows one thing respondents were actually asked. Answer it yourself, and the card shows what a paper did with the answers. The questionnaires are under each card.</p>
            <details class="reg-more"><summary>About the questionnaires on this page</summary><p class="note">{len(SURVEYS)} surveys used by {len({pid for sv in SURVEYS for pid in sv.get("papers", [])})} papers; {with_q} have question wording online: a full questionnaire, a codebook with the questions, an appendix listing them, or at least the questions quoted in the paper ({n_docs} documents in all). Every document was opened and checked before it was listed. Statistics Denmark documents are also mirrored here, because its <a href="https://www.dst.dk/da/presse/kildeangivelse" target="_blank" rel="noopener">terms</a> allow free copying with the source credited. Each copy was checked before mirroring (a genuine PDF served from dst.dk, no embedded files, scripts or forms) and shows its SHA-256 checksum. SHARE questionnaires are linked rather than copied, because SHARE-ERIC holds the rights and its conditions of use grant no right to republish them; other documents link to their publishers. The microdata themselves are confidential and accessed through Statistics Denmark or the survey owner.</p></details>
        </div>
    </section>
    <section class="section">
        <div class="container">
"""
    GROUPS = [("home", "Households and money"), ("work", "Work"), ("kids", "Children and school"),
              ("health", "Health and ageing"), ("views", "Politics and values"), ("firm", "Firms")]
    GROUP_OF = {"des": "home", "dces": "home", "kll2019": "home", "kls2016": "home", "klw2020": "home", "hks": "views", "epper": "home", "clp": "work",
                "aku": "work", "dwecs": "work", "echp": "work", "fluchtmann_aux": "work", "dtus": "home", "foreign_edu": "work",
                "cyd": "kids", "dalsc": "kids", "trivsel": "kids", "dnhis": "health", "share": "health",
                "dnes": "views", "issp2002": "views", "fire_survey": "firm", "ppi": "firm"}
    TYPE_LABEL = {"questionnaire": "Questionnaire", "codebook": "Codebook", "appendix with questions": "Questions in appendix", "questions quoted in paper": "Questions quoted in paper", "documentation": "Documentation"}
    out += '            <p class="q-chips" role="group" aria-label="Who is asked"><button type="button" class="q-chip on" data-g="all">All</button>'
    out += "".join(f'<button type="button" class="q-chip" data-g="{g}">{e(lab)}</button>' for g, lab in GROUPS) + "</p>\n"
    out += '            <div class="q-grid">\n'
    order = {g: n for n, (g, _) in enumerate(GROUPS)}
    def rank(sv):
        q = QUIZ.get(sv["key"], {})
        lead = ["issp2002", "dnes", "dnhis", "fluchtmann_aux", "kls2016", "clp"]
        if sv["key"] in lead:
            return (0, lead.index(sv["key"]))
        return (1 if q.get("options") and q.get("verbatim", True) else 2 if q.get("verbatim", True) else 3, order[GROUP_OF[sv["key"]]])
    for sv in sorted(SURVEYS, key=rank):
        q = QUIZ.get(sv["key"], {})
        papers = ", ".join(f'<a href="papers.html#{pid}">{e(short_cite(by_id[pid]))}</a>' for pid in sv.get("papers", []) if pid in by_id)
        docs = ""
        for d in sv.get("documents", []):
            meta = " &middot; ".join(e(str(x)) for x in [d.get("language"), d.get("wave"), (f'{d["pages"]} pages' if d.get("pages") else None), d.get("location")] if x)
            mirror = ""
            if d.get("mirror"):
                m = d["mirror"]
                mirror = (f'<div class="mirror"><a href="{e(m["path"])}" download>Download copy (PDF, {m["pages"]} pages, {m["bytes"] / 1e6:.1f} MB)</a>'
                          f' &middot; Source: {e(m["source"])}, <a href="{e(d["url"])}" target="_blank" rel="noopener">original</a>, retrieved {e(m["retrieved"])}'
                          f' &middot; <span class="sha" title="SHA-256 {e(m["sha256"])}">sha256 {e(m["sha256"][:12])}&hellip;</span></div>')
            docs += (f'<li><span class="dtype t-{slug(d.get("type") or "doc")}">{e(TYPE_LABEL.get(d.get("type"), d.get("type") or "Document"))}</span> '
                     f'<a href="{e(d["url"])}" target="_blank" rel="noopener">{e(d["title"])}</a>'
                     f'{" <span class=muted>" + meta + "</span>" if meta else ""}{mirror}</li>')
        docs_html = f"<ul class=\"docs\">{docs}</ul>" if docs else '<p class="na">No questionnaire found online.</p>'
        landing = f' &middot; <a href="{e(sv["landing_page"])}" target="_blank" rel="noopener">Survey home page</a>' if sv.get("landing_page") else ""
        extra = ""
        if sv.get("access"):
            extra += f'<p class="sv-meta"><strong>Access:</strong> {e(sv["access"])}</p>'
        if sv.get("notes"):
            extra += f'<p class="sv-meta muted">{e(sv["notes"])}</p>'
        verb = q.get("verbatim", True)
        opts = q.get("options") or []
        dist = q.get("distribution") or []
        if opts and q.get("answer_type") == "allocation":
            rows = ""
            for n, o in enumerate(opts):
                pct = dist[n] if n < len(dist) and dist[n] is not None else None
                bar = f'<span class="q-bar" style="width:{pct:g}%"></span><span class="q-pct">{pct:g}%</span>' if pct is not None else ""
                rows += f'<div class="q-opt q-row"><span class="q-lab">{e(o)}</span>{bar}</div>'
            answer = f'<div class="q-opts">{rows}</div><div class="q-num"><button type="button" class="q-go">{"See the averages" if dist else "See who used it"}</button></div>'
        elif opts:
            btns = ""
            for n, o in enumerate(opts):
                pct = dist[n] if n < len(dist) and dist[n] is not None else None
                bar = f'<span class="q-bar" style="width:{pct:g}%"></span><span class="q-pct">{pct:g}%</span>' if pct is not None else ""
                btns += f'<button type="button" class="q-opt"><span class="q-lab">{e(o)}</span>{bar}</button>'
            answer = f'<div class="q-opts">{btns}</div>'
        elif q.get("answer_type") == "number":
            answer = (f'<div class="q-num"><input type="number" inputmode="decimal" aria-label="Your answer"><span class="q-unit">{e(q.get("unit") or "")}</span>'
                      f'<button type="button" class="q-go">Answer</button></div>')
        else:
            answer = '<div class="q-num"><button type="button" class="q-go">See who used it</button></div>'
        pid = q.get("paper_id")
        cite = f'<a href="papers.html#{pid}">{e(short_cite(by_id[pid]))}</a>, <em>{e(by_id[pid]["journal"])}</em>' if pid in by_id else ""
        back = ""
        if dist and q.get("distribution_note"):
            back += f'<p class="q-note"><span class="q-tag">How respondents answered</span>{e(q["distribution_note"])}</p>'
        back += f'<p class="q-used"><span class="q-tag">What the paper did with it</span>{e(q.get("paper_use") or "")} <span class="q-cite">{cite}</span></p>'
        if q.get("source_url"):
            where = f', {e(str(q["source_page"]))}' if q.get("source_page") else ""
            back += f'<p class="q-src">Source: <a href="{e(q["source_url"])}" target="_blank" rel="noopener">{e(q.get("source_title") or "the source document")}</a>{where}.</p>'
        caveat = f'<p class="sv-meta"><strong>About the question shown:</strong> {e(q["caveat"])}</p>' if q.get("caveat") else ""
        prompt = f'<p class="q-prompt">{e(q["prompt"])}</p>' if q.get("prompt") else ""
        orig = f'<p class="q-orig" lang="da">{e(q["question_original"])}</p>' if q.get("question_original") else ""
        kick = "Firms were asked to report" if q.get("kicker") == "firm" else "Respondents were asked" if verb else "No wording online. What was asked"
        out += f"""            <article class="survey q-card" id="{e(sv['key'])}" data-g="{GROUP_OF[sv['key']]}">
                <p class="q-kicker">{e(sv['short'])} <span>{e(kick)}</span></p>
                <p class="q-text">{e(q.get('question_en') or sv.get('description') or '')}</p>
                {orig}
                {prompt}
                {answer}
                <div class="q-back" hidden>
                    {back}
                </div>
                <details class="q-more">
                    <summary>Questionnaires and access</summary>
                    <h4>{e(sv['name'])}</h4>
                    <p class="meta">{e(sv.get('owner') or '')}{landing}</p>
                    <p class="summary">{e(sv.get('description') or '')}</p>
                    <p class="sv-meta"><strong>Used by:</strong> {papers} &middot; <strong>Waves used:</strong> {e(sv.get('waves_used') or 'not stated')}</p>
                    {docs_html}
                    {extra}
                    {caveat}
                </details>
            </article>
"""
    out += """            </div>
        </div>
    </section>
    <script>
    (function () {
        var cards = document.querySelectorAll('.q-card');
        function reveal(card) { card.classList.add('answered'); card.querySelector('.q-back').hidden = false; }
        Array.prototype.forEach.call(cards, function (card) {
            Array.prototype.forEach.call(card.querySelectorAll('.q-opt'), function (b) {
                b.addEventListener('click', function () {
                    Array.prototype.forEach.call(card.querySelectorAll('.q-opt'), function (x) { x.classList.remove('picked'); });
                    b.classList.add('picked'); reveal(card);
                });
            });
            var go = card.querySelector('.q-go');
            if (go) go.addEventListener('click', function () { reveal(card); });
        });
        Array.prototype.forEach.call(document.querySelectorAll('.q-chip'), function (c) {
            c.addEventListener('click', function () {
                Array.prototype.forEach.call(document.querySelectorAll('.q-chip'), function (x) { x.classList.toggle('on', x === c); });
                var g = c.getAttribute('data-g');
                Array.prototype.forEach.call(cards, function (card) { card.style.display = (g === 'all' || card.getAttribute('data-g') === g) ? '' : 'none'; });
            });
        });
        if (location.hash) { var t = document.getElementById(location.hash.slice(1)); if (t && t.classList.contains('q-card')) { t.querySelector('.q-more').open = true; } }
    })();
    </script>
"""
    out += FOOTER
    return out


LC_REG = {
    "BEF": "BEF — Population register", "VNDS": "BEFADR / FLYT / VNDS — Addresses, moves and migrations", "MFR": "MFR — Medical Birth Register",
    "LPR": "LPR — National Patient Register", "LMDB": "LMDB — Prescription register", "DOD": "DOD — Death register",
    "UDDA": "UDDA — Education register", "IDA": "IDA / IDAN / IDAP — Integrated labour market database",
    "AKM": "AKM — Labour market classification", "BFL": "BFL / eIndkomst — Monthly payroll",
    "IND": "IND — Income register", "FORM": "FORM — Wealth register", "DREAM": "DREAM — Public transfers (weekly)",
    "KRAF": "KRAF / KRSI — Crime registers",
}
# lanes of the chart: group, then (key, ages at which the register follows a person)
LC_LANES = [
    ("Who you are and where you live", [("BEF", [(0, 95)]), ("VNDS", [(0, 95)])]),
    ("Health", [("MFR", [(0, 0.6), (20, 45)]), ("LPR", [(0, 95)]), ("LMDB", [(0, 95)]), ("DOD", [])]),
    ("Education", [("UDDA", [(5, 30)])]),
    ("Work", [("IDA", [(15, 74)]), ("AKM", [(15, 95)]), ("BFL", [(15, 70)]), ("FIRMS", [(16, 67)])]),
    ("Money", [("IND", [(15, 95)]), ("FORM", [(18, 95)]), ("DREAM", [(16, 95)])]),
    ("Crime", [("KRAF", [(15, 95)])]),
]
LC_EVENTS = [
    ("Birth", 0, 0, 0, "A person enters the registers the day they are born in Denmark.",
     [("MFR", "Birth weight, gestational age and Apgar score, linked to the mother"),
      ("BEF", "A personal number (PNR) is created, with mother's and father's PNR and municipality"),
      ("LPR", "The birth stay and any neonatal admissions"),
      ("VNDS", "First address")]),
    ("Childhood health care", 5, 0, 15, "Hospital visits and medicines from the first years of life.",
     [("LPR", "Every hospital contact with diagnoses (ICD-10) and dates"),
      ("LMDB", "Every prescription filled at a pharmacy (ATC code, date, amount)")]),
    ("Starting school", 6, 5, 7, "School enrolment starts the education record.",
     [("UDDA", "Enrolment spells by programme (KOTRE) from the first school year")]),
    ("Parents separate or the family moves", 9, 0, 17, "Changes in the household while growing up.",
     [("BEF", "Family ID and family type change; parents' marital status"),
      ("VNDS", "Each move, with date, municipality and parish")]),
    ("End of compulsory school", 16, 15, 17, "Lower secondary school is completed.",
     [("UDDA", "Primary and lower secondary becomes the highest completed education (HFAUDD)")]),
    ("Contact with the police", 19, 15, 30, "Danish criminal responsibility starts at 15; charges peak in the late teens and twenties.",
     [("KRAF", "Charges and convictions with offence code, decision type and dates")]),
    ("First job", 18, 15, 25, "Student jobs and the first regular job link the person to an employer.",
     [("IDA", "Employer (CVRNR), workplace, occupation (DISCO) and hourly wage for the November job"),
      ("BFL", "Monthly pay, paid hours and job start date (from 2008)"),
      ("AKM", "Socio-economic status changes to employed"),
      ("IND", "Wage income for the year"),
      ("FIRMS", "The employer's industry, size, accounts and trade, through the firm-worker link")]),
    ("Upper secondary or vocational school", 18, 16, 20, "Gymnasium or a vocational programme.",
     [("UDDA", "Programme spells, start and completion dates")]),
    ("Leaving home", 20, 18, 24, "Moving out of the parents' household.",
     [("BEF", "A new family ID, no longer counted in the parents' family"),
      ("VNDS", "New address and move date")]),
    ("Higher education", 22, 19, 28, "University or professional degree.",
     [("UDDA", "Programme, start and completion dates, new highest education"),
      ("DREAM", "Weeks on the state study grant (SU)")]),
    ("Arriving in Denmark", 27, 0, 60, "For immigrants, the record starts on arrival rather than at birth.",
     [("BEF", "Origin type (immigrant, descendant) and country of origin"),
      ("VNDS", "Immigration date and first address"),
      ("UDDA", "Foreign qualifications are only partly covered; Statistics Denmark filled gaps with a survey (see the Survey page)")]),
    ("Moving in together or marrying", 29, 24, 35, "Forming a couple.",
     [("BEF", "Partner's PNR, marital status and a shared family ID"),
      ("VNDS", "Shared address")]),
    ("Having children", 31, 25, 40, "The person now appears as a parent, and the child's records link back to them.",
     [("MFR", "Recorded as the mother or father; the child's birth outcomes"),
      ("BEF", "The child is linked through MOR_ID / FAR_ID"),
      ("LPR", "Pregnancy and birth admissions for the mother"),
      ("DREAM", "Weeks of parental leave benefit"),
      ("BFL", "Monthly hours and pay around the birth")]),
    ("Buying a home", 32, 25, 40, "Becoming a home owner.",
     [("FORM", "Property value, mortgage and bank debt at year end"),
      ("IND", "Interest expenses"),
      ("VNDS", "Move date and new address")]),
    ("Changing job or being promoted", 38, 20, 60, "Moving between employers or up the hierarchy.",
     [("IDA", "New employer and workplace, occupation (DISCO), tenure"),
      ("BFL", "Exact start and end dates of each job"),
      ("FIRMS", "The new employer's characteristics"),
      ("IND", "Change in earnings")]),
    ("Separation or divorce", 42, 30, 55, "A couple splits up.",
     [("BEF", "Marital status and family ID change; the partner link ends"),
      ("VNDS", "One partner moves out"),
      ("FORM", "Assets and debts now recorded separately")]),
    ("Job loss and unemployment", 45, 20, 64, "Losing a job and searching for a new one.",
     [("BFL", "Job end date; monthly pay stops"),
      ("DREAM", "Weeks on unemployment insurance or social assistance"),
      ("IDA", "Degree of unemployment over the year"),
      ("AKM", "Status changes to unemployed"),
      ("IND", "Public transfers received")]),
    ("Illness and sick leave", 50, 20, 65, "A health shock during working life.",
     [("LPR", "Diagnoses and admission dates"),
      ("LMDB", "Prescriptions filled"),
      ("DREAM", "Weeks on sickness benefit"),
      ("BFL", "Hours and pay during and after the illness")]),
    ("Disability pension or early retirement", 60, 50, 64, "Leaving the labour market before pension age.",
     [("DREAM", "Weeks on disability pension or voluntary early retirement"),
      ("AKM", "Status changes to outside the labour force"),
      ("IND", "Transfer income")]),
    ("Retirement", 67, 62, 70, "Reaching pension age.",
     [("DREAM", "Public old-age pension"),
      ("IND", "Pension income"),
      ("FORM", "Pension wealth (later years)"),
      ("AKM", "Status changes to retired"),
      ("BFL", "The last month of pay")]),
    ("Health care in old age", 78, 70, 90, "Hospital use and medicines rise steeply.",
     [("LPR", "Hospital contacts and diagnoses"),
      ("LMDB", "Prescriptions filled")]),
    ("Death", 82, 60, 95, "The record ends.",
     [("DOD", "Date of death and underlying and contributing causes (ICD-10)"),
      ("BEF", "The person leaves the population"),
      ("LPR", "The last hospital contacts")]),
]


_N, _B, _S, _P, _M, _W, _SK, _BR, _RED, _SUN = "#03045e", "#3375b1", "#50b1d4", "#a2deed", "#d1eff7", "#ffffff", "#f3cfa9", "#7a5a3c", "#c8102e", "#fbe9a8"
_G = 220   # ground line of every roadside picture


def _sv(body):
    return f'<svg viewBox="0 0 340 220" aria-hidden="true">{body}</svg>'


def _person(x, h, shirt, pants, hair, dress=False):
    """A small standing figure in the same chunky style as the walker; feet on the ground line."""
    top = _G - h; r = h * 0.17
    legs = "" if dress else (f'<rect x="{x - h * 0.13:.1f}" y="{_G - h * 0.3:.1f}" width="{h * 0.12:.1f}" height="{h * 0.3:.1f}" rx="3" fill="{pants}"/>'
                              f'<rect x="{x + h * 0.01:.1f}" y="{_G - h * 0.3:.1f}" width="{h * 0.12:.1f}" height="{h * 0.3:.1f}" rx="3" fill="{pants}"/>')
    body = (f'<path d="M{x - h * 0.14:.1f} {top + 1.9 * r:.1f} h{h * 0.28:.1f} l{h * 0.12:.1f} {h - 1.9 * r:.1f} h-{h * 0.52:.1f} z" fill="{shirt}"/>' if dress else
            f'<rect x="{x - h * 0.17:.1f}" y="{top + 1.85 * r:.1f}" width="{h * 0.34:.1f}" height="{h * 0.4:.1f}" rx="{h * 0.07:.1f}" fill="{shirt}"/>')
    return (legs + body + f'<rect x="{x - r:.1f}" y="{top:.1f}" width="{2 * r:.1f}" height="{1.9 * r:.1f}" rx="{r * 0.75:.1f}" fill="{_SK}"/>'
            f'<path d="M{x - r:.1f} {top + r * 0.8:.1f} q0 -{r:.1f} {r:.1f} -{r:.1f} q{r:.1f} 0 {r:.1f} {r:.1f} q-{r:.1f} -{r * 0.4:.1f} -{2 * r:.1f} 0 z" fill="{hair}"/>'
            f'<circle cx="{x - r * 0.38:.1f}" cy="{top + r:.1f}" r="{max(1.1, r * 0.13):.1f}" fill="{_N}"/><circle cx="{x + r * 0.38:.1f}" cy="{top + r:.1f}" r="{max(1.1, r * 0.13):.1f}" fill="{_N}"/>')


def _tree(x, h, c1=None, c2=None):
    c1 = c1 or _B; c2 = c2 or _S
    return (f'<rect x="{x - 4}" y="{_G - h * 0.45:.0f}" width="8" height="{h * 0.45:.0f}" fill="{_BR}"/><circle cx="{x}" cy="{_G - h * 0.68:.0f}" r="{h * 0.3:.0f}" fill="{c1}"/>'
            f'<circle cx="{x - h * 0.17:.0f}" cy="{_G - h * 0.55:.0f}" r="{h * 0.18:.0f}" fill="{c2}"/><circle cx="{x + h * 0.18:.0f}" cy="{_G - h * 0.58:.0f}" r="{h * 0.16:.0f}" fill="{c2}"/>')


def _bush(x, r=14):
    return f'<circle cx="{x}" cy="{_G - r * 0.6:.0f}" r="{r}" fill="{_S}"/><circle cx="{x + r:.0f}" cy="{_G - r * 0.45:.0f}" r="{r * 0.75:.0f}" fill="{_B}"/>'


def _lamp(x, h=120):
    return (f'<rect x="{x - 2.5}" y="{_G - h}" width="5" height="{h}" fill="{_N}"/><path d="M{x} {_G - h} q0 -12 16 -12" fill="none" stroke="{_N}" stroke-width="5"/>'
            f'<circle cx="{x + 18}" cy="{_G - h - 10}" r="7" fill="{_SUN}" stroke="{_N}" stroke-width="2.5"/>')


def _flag(x, top):
    return (f'<rect x="{x - 2}" y="{top}" width="4" height="{_G - top}" fill="{_N}"/><rect x="{x + 2}" y="{top + 2}" width="36" height="24" fill="{_RED}"/>'
            f'<path d="M{x + 13} {top + 2} v24 M{x + 2} {top + 14} h36" stroke="{_W}" stroke-width="4.5"/>')


def _win(x, y, w=18, h=18, lit=False):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="{_SUN if lit else _P}" stroke="{_N}" stroke-width="2.5"/><path d="M{x + w / 2} {y} v{h} M{x} {y + h / 2} h{w}" stroke="{_N}" stroke-width="1.5"/>'


def _car(x, body):
    return (f'<path d="M{x} {_G - 10} v-18 q0 -6 6 -6 h14 l10 -16 h36 l12 16 h14 q6 0 6 6 v18 z" fill="{body}"/><path d="M{x + 34} {_G - 34} l7 -11 h13 v11 z M{x + 58} {_G - 34} v-11 h10 l8 11 z" fill="{_M}"/>'
            f'<circle cx="{x + 24}" cy="{_G - 10}" r="10" fill="{_N}"/><circle cx="{x + 24}" cy="{_G - 10}" r="4" fill="{_W}"/><circle cx="{x + 76}" cy="{_G - 10}" r="10" fill="{_N}"/><circle cx="{x + 76}" cy="{_G - 10}" r="4" fill="{_W}"/>')


SCENERY = {
    # nursery: pram, teddy bear, building blocks, a mobile of stars
    "born": _sv(
        f'<path d="M150 132 a58 58 0 0 1 116 0 z" fill="{_B}"/><path d="M150 132 a58 58 0 0 1 58 -58 v58 z" fill="{_S}"/><path d="M146 132 h124 a62 44 0 0 1 -124 0 z" fill="{_N}"/>'
        f'<path d="M270 132 l30 -44" stroke="{_N}" stroke-width="6" stroke-linecap="round"/><path d="M176 172 l-10 22 M240 172 l10 22" stroke="{_N}" stroke-width="5"/>'
        f'<circle cx="166" cy="198" r="20" fill="{_W}" stroke="{_N}" stroke-width="6"/><circle cx="166" cy="198" r="5" fill="{_N}"/><circle cx="250" cy="198" r="20" fill="{_W}" stroke="{_N}" stroke-width="6"/><circle cx="250" cy="198" r="5" fill="{_N}"/>'
        # teddy
        f'<circle cx="66" cy="186" r="26" fill="{_BR}"/><circle cx="66" cy="148" r="20" fill="{_BR}"/><circle cx="50" cy="132" r="8" fill="{_BR}"/><circle cx="82" cy="132" r="8" fill="{_BR}"/><circle cx="66" cy="154" r="9" fill="{_SK}"/>'
        f'<circle cx="59" cy="144" r="2.4" fill="{_N}"/><circle cx="73" cy="144" r="2.4" fill="{_N}"/><circle cx="66" cy="152" r="2.6" fill="{_N}"/><circle cx="66" cy="190" r="13" fill="{_SK}"/>'
        f'<circle cx="42" cy="206" r="10" fill="{_BR}"/><circle cx="90" cy="206" r="10" fill="{_BR}"/>'
        # blocks
        + "".join(f'<rect x="{x}" y="{y}" width="24" height="24" rx="3" fill="{c}" stroke="{_N}" stroke-width="2.5"/><text x="{x + 12}" y="{y + 18}" text-anchor="middle" font-size="16" font-weight="700" font-family="sans-serif" fill="{_N}">{t}</text>'
                  for x, y, c, t in ((100, 196, _SUN, "A"), (124, 196, _P, "B"), (112, 172, _W, "C")))
        # mobile
        + f'<path d="M190 8 h80 M200 8 v22 M230 8 v34 M260 8 v20" stroke="{_N}" stroke-width="2.5"/>'
        + "".join(f'<path d="M{x} {y - 9} l3 6 l7 1 l-5 5 l1 7 l-6 -3 l-6 3 l1 -7 l-5 -5 l7 -1 z" fill="{_SUN}" stroke="{_N}" stroke-width="1.5"/>' for x, y in ((200, 40), (230, 52), (260, 38)))),
    # school: building with clock and flag, playground, children
    "school": _sv(
        _tree(30, 110) + f'<rect x="70" y="108" width="210" height="112" fill="{_W}" stroke="{_N}" stroke-width="5"/><path d="M58 110 L175 48 L292 110 z" fill="{_B}" stroke="{_N}" stroke-width="5" stroke-linejoin="round"/>'
        f'<circle cx="175" cy="86" r="13" fill="{_W}" stroke="{_N}" stroke-width="3"/><path d="M175 86 v-8 M175 86 h6" stroke="{_N}" stroke-width="2.5" stroke-linecap="round"/>'
        + "".join(_win(x, 126, 26, 26) for x in (86, 124, 200, 238)) + "".join(_win(x, 170, 26, 26) for x in (86, 238))
        + f'<path d="M150 220 v-52 a25 25 0 0 1 50 0 v52 z" fill="{_N}"/><circle cx="191" cy="194" r="3" fill="{_SUN}"/><rect x="140" y="212" width="70" height="8" fill="{_S}"/>'
        + _flag(175, 6) + _person(308, 62, _S, _N, "#5a3d28") + _person(326, 54, _RED, _B, "#2d2118") + f'<circle cx="292" cy="212" r="8" fill="{_W}" stroke="{_N}" stroke-width="2.5"/>'),
    # youth: bicycle, a stack of books with a graduation cap, a street lamp
    "youth": _sv(
        _lamp(40, 150) + f'<circle cx="120" cy="178" r="38" fill="none" stroke="{_N}" stroke-width="7"/><circle cx="236" cy="178" r="38" fill="none" stroke="{_N}" stroke-width="7"/>'
        + "".join(f'<path d="M{cx} 178 l{dx} {dy}" stroke="{_N}" stroke-width="1.5"/>' for cx in (120, 236) for dx, dy in ((0, -38), (33, -19), (33, 19), (0, 38), (-33, 19), (-33, -19)))
        + f'<path d="M120 178 L164 108 L222 108 L236 178 M164 108 L178 178 L120 178 M178 178 L222 108 M152 94 h28 M214 86 l10 22 M206 84 h24" fill="none" stroke="{_B}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="178" cy="178" r="8" fill="{_N}"/><rect x="146" y="88" width="34" height="8" rx="4" fill="{_N}"/>'
        f'<rect x="270" y="200" width="56" height="12" rx="2" fill="{_B}"/><rect x="274" y="188" width="50" height="12" rx="2" fill="{_SUN}" stroke="{_N}" stroke-width="2"/><rect x="268" y="176" width="54" height="12" rx="2" fill="{_S}"/><rect x="268" y="212" width="60" height="8" rx="2" fill="{_N}"/>'
        f'<path d="M262 160 l33 -14 l33 14 l-33 14 z" fill="{_N}"/><path d="M278 167 v9 q17 9 34 0 v-9" fill="{_N}"/><path d="M328 160 v18" stroke="{_SUN}" stroke-width="3"/><circle cx="328" cy="180" r="4" fill="{_SUN}"/>'),
    # work: an office district
    "work": _sv(
        f'<rect x="30" y="70" width="84" height="150" fill="{_B}" stroke="{_N}" stroke-width="4"/>' + "".join(_win(x, y, 16, 16, lit=(x + y) % 3 == 0) for x in (42, 64, 86) for y in (84, 110, 136, 162))
        + f'<rect x="124" y="14" width="112" height="206" fill="{_N}"/>' + "".join(f'<rect x="{x}" y="{y}" width="18" height="16" rx="2" fill="{_SUN if (x * 7 + y) % 5 == 0 else _P}"/>' for x in (136, 162, 188, 212) for y in range(28, 168, 26))
        + f'<rect x="160" y="184" width="40" height="36" fill="{_S}"/><path d="M180 184 v36" stroke="{_N}" stroke-width="2"/><path d="M150 184 h60 l8 -12 h-76 z" fill="{_RED}"/>'
        f'<rect x="246" y="104" width="70" height="116" fill="{_W}" stroke="{_N}" stroke-width="4"/>' + "".join(_win(x, y, 16, 16) for x in (256, 290) for y in (116, 144, 172))
        + _bush(28, 11) + _person(232, 60, _N, "#2b3350", "#2d2118") + f'<rect x="244" y="196" width="16" height="12" rx="2" fill="{_BR}"/>'),
    # arriving: suitcases, a signpost and an aeroplane
    "arrive": _sv(
        f'<path d="M40 44 l70 -14 l-8 -14 l10 -2 l22 12 l40 -8 q16 -2 6 8 l-40 14 l-6 26 l-10 2 l-4 -22 l-36 12 l-8 14 l-8 2 l2 -18 l-22 -4 z" fill="{_W}" stroke="{_N}" stroke-width="3.5" stroke-linejoin="round"/>'
        f'<rect x="258" y="70" width="7" height="150" fill="{_BR}"/><path d="M265 80 h52 l12 12 l-12 12 h-52 z" fill="{_B}" stroke="{_N}" stroke-width="3"/><path d="M258 116 h-52 l-12 12 l12 12 h52 z" fill="{_W}" stroke="{_N}" stroke-width="3"/>'
        f'<rect x="60" y="112" width="100" height="108" rx="10" fill="{_B}" stroke="{_N}" stroke-width="4"/><path d="M88 112 v-18 a8 8 0 0 1 8 -8 h28 a8 8 0 0 1 8 8 v18" fill="none" stroke="{_N}" stroke-width="7"/><path d="M60 146 h100 M60 186 h100" stroke="{_N}" stroke-width="4"/>'
        f'<rect x="76" y="124" width="26" height="16" rx="3" fill="{_SUN}" stroke="{_N}" stroke-width="2"/><circle cx="132" cy="166" r="9" fill="{_RED}"/>'
        f'<rect x="150" y="154" width="72" height="66" rx="8" fill="{_S}" stroke="{_N}" stroke-width="4"/><path d="M172 154 v-10 h28 v10" fill="none" stroke="{_N}" stroke-width="5"/><path d="M150 186 h72" stroke="{_N}" stroke-width="3"/>'
        f'<rect x="30" y="176" width="34" height="44" rx="6" fill="{_W}" stroke="{_N}" stroke-width="4"/><path d="M40 176 v-10 h14 v10" fill="none" stroke="{_N}" stroke-width="4"/>'),
    # family: a wedding arch with flowers, the couple, a child, balloons
    "family": _sv(
        f'<path d="M70 220 V96 a100 100 0 0 1 200 0 V220" fill="none" stroke="{_W}" stroke-width="12"/><path d="M70 220 V96 a100 100 0 0 1 200 0 V220" fill="none" stroke="{_N}" stroke-width="3"/>'
        + "".join(f'<circle cx="{x}" cy="{y}" r="9" fill="{c}"/><circle cx="{x}" cy="{y}" r="3.5" fill="{_SUN}"/>' for x, y, c in ((70, 150, _RED), (76, 100, _S), (100, 52, _RED), (140, 18, _P), (170, -2, _RED), (200, 18, _S), (240, 52, _RED), (264, 100, _P), (270, 150, _RED), (70, 190, _P), (270, 190, _S)))
        + _person(138, 118, _N, "#2b3350", "#2d2118") + _person(200, 110, _W, _W, "#5a3d28", dress=True)
        + f'<path d="M186 96 q14 -6 28 0 l8 30 q-22 -10 -44 0 z" fill="{_W}" opacity="0.7"/><circle cx="168" cy="176" r="9" fill="{_RED}"/><circle cx="160" cy="184" r="6" fill="{_SUN}"/><circle cx="176" cy="186" r="6" fill="{_P}"/>'
        + _person(170, 46, _S, _B, "#5a3d28")
        + f'<path d="M170 60 c-12 -16 -34 0 -22 16 l22 22 l22 -22 c12 -16 -10 -32 -22 -16 z" fill="{_RED}"/>'
        + f'<path d="M36 210 q-6 -50 4 -86" stroke="{_N}" stroke-width="2" fill="none"/><ellipse cx="42" cy="104" rx="16" ry="20" fill="{_S}"/><path d="M26 212 q0 -40 -8 -66" stroke="{_N}" stroke-width="2" fill="none"/><ellipse cx="16" cy="126" rx="14" ry="18" fill="{_SUN}"/>'
        + f'<path d="M306 212 q6 -50 -2 -92" stroke="{_N}" stroke-width="2" fill="none"/><ellipse cx="302" cy="100" rx="16" ry="20" fill="{_RED}"/>'),
    # home and money: a house with a garden, fence, car and a For Sale sign turned Sold
    "money": _sv(
        _tree(302, 130) + f'<rect x="196" y="56" width="18" height="40" fill="{_N}"/><path d="M40 116 L140 36 L240 116 z" fill="{_N}"/><rect x="58" y="116" width="164" height="104" fill="{_W}" stroke="{_N}" stroke-width="5"/>'
        + _win(74, 134, 32, 32, lit=True) + _win(174, 134, 32, 32) + f'<circle cx="140" cy="86" r="12" fill="{_P}" stroke="{_W}" stroke-width="3"/>'
        f'<path d="M122 220 v-56 h36 v56 z" fill="{_B}"/><circle cx="150" cy="194" r="3" fill="{_SUN}"/><rect x="114" y="212" width="52" height="8" fill="{_S}"/>'
        + "".join(f'<path d="M{x} 220 v-26 l5 -6 l5 6 v26 z" fill="{_W}" stroke="{_N}" stroke-width="2"/>' for x in range(0, 56, 14)) + f'<path d="M0 204 h56" stroke="{_N}" stroke-width="2.5"/>'
        + f'<rect x="246" y="150" width="4" height="70" fill="{_N}"/><rect x="232" y="138" width="34" height="22" rx="2" fill="{_RED}"/><text x="249" y="154" text-anchor="middle" font-size="11" font-weight="700" font-family="sans-serif" fill="{_W}">SOLD</text>'
        + _bush(226, 10)),
    # the firm: factory with chimneys, a lorry and crates
    "firm": _sv(
        f'<rect x="196" y="20" width="24" height="120" fill="{_B}" stroke="{_N}" stroke-width="3"/><rect x="230" y="50" width="20" height="90" fill="{_S}" stroke="{_N}" stroke-width="3"/>'
        f'<circle cx="212" cy="6" r="13" fill="{_M}"/><circle cx="232" cy="-8" r="10" fill="{_M}"/><circle cx="244" cy="38" r="9" fill="{_M}"/><circle cx="258" cy="26" r="7" fill="{_M}"/>'
        f'<path d="M20 220 V118 L72 146 V118 L124 146 V118 L176 146 H270 V220 z" fill="{_N}"/>' + "".join(_win(x, 164, 24, 22, lit=x == 86) for x in (36, 86, 136, 186))
        + f'<rect x="226" y="176" width="34" height="44" fill="{_S}"/><path d="M226 187 h34 M226 198 h34 M226 209 h34" stroke="{_N}" stroke-width="2"/>'
        f'<rect x="268" y="170" width="46" height="34" rx="3" fill="{_W}" stroke="{_N}" stroke-width="3"/><path d="M314 180 h14 l10 12 v12 h-24 z" fill="{_B}" stroke="{_N}" stroke-width="3"/><rect x="318" y="184" width="10" height="8" fill="{_M}"/>'
        f'<circle cx="282" cy="208" r="9" fill="{_N}"/><circle cx="282" cy="208" r="3.5" fill="{_W}"/><circle cx="324" cy="208" r="9" fill="{_N}"/><circle cx="324" cy="208" r="3.5" fill="{_W}"/>'
        + "".join(f'<rect x="{x}" y="{y}" width="20" height="18" fill="{_BR}" stroke="{_N}" stroke-width="2"/><path d="M{x} {y} l20 18 M{x + 20} {y} l-20 18" stroke="{_N}" stroke-width="1.2"/>' for x, y in ((0, 202), (0, 184))),
    ),
    # the state: a public building with columns, steps and the flag
    "state": _sv(
        _flag(34, 30) + f'<path d="M64 92 L180 28 L296 92 z" fill="{_N}"/><circle cx="180" cy="66" r="12" fill="{_SUN}" stroke="{_W}" stroke-width="3"/><rect x="70" y="92" width="220" height="14" fill="{_B}"/>'
        + "".join(f'<rect x="{x}" y="106" width="18" height="78" fill="{_W}" stroke="{_N}" stroke-width="3.5"/><path d="M{x + 6} 110 v70 M{x + 12} 110 v70" stroke="{_P}" stroke-width="1.5"/>' for x in (82, 122, 162, 202, 242, 262) if x != 262)
        + f'<rect x="262" y="106" width="18" height="78" fill="{_W}" stroke="{_N}" stroke-width="3.5"/><rect x="146" y="130" width="10" height="54" fill="{_N}"/>'
        f'<rect x="64" y="184" width="232" height="12" fill="{_W}" stroke="{_N}" stroke-width="3"/><rect x="52" y="196" width="256" height="12" fill="{_W}" stroke="{_N}" stroke-width="3"/><rect x="40" y="208" width="280" height="12" fill="{_N}"/>'
        + _person(316, 58, _B, _N, "#2d2118") + f'<rect x="322" y="184" width="14" height="18" fill="{_W}" stroke="{_N}" stroke-width="2"/>'),
    # health: a hospital and an ambulance
    "health": _sv(
        f'<rect x="20" y="64" width="190" height="156" fill="{_W}" stroke="{_N}" stroke-width="5"/><rect x="86" y="22" width="58" height="50" fill="{_W}" stroke="{_N}" stroke-width="5"/><path d="M115 32 v30 M100 47 h30" stroke="{_RED}" stroke-width="10"/>'
        + "".join(_win(x, y, 26, 24, lit=(x == 92 and y == 126)) for x in (36, 92, 164 - 16) for y in (88, 126))
        + f'<path d="M92 220 v-52 h46 v52 z" fill="{_S}"/><path d="M115 168 v52" stroke="{_N}" stroke-width="2.5"/><path d="M80 168 h70 l6 -10 h-82 z" fill="{_B}"/>'
        f'<path d="M224 208 v-46 q0 -6 6 -6 h62 l22 20 q6 6 6 12 v20 z" fill="{_W}" stroke="{_N}" stroke-width="4" stroke-linejoin="round"/><path d="M292 160 l18 18 h-18 z" fill="{_M}" stroke="{_N}" stroke-width="2.5"/>'
        f'<path d="M258 168 v22 M247 179 h22" stroke="{_RED}" stroke-width="7"/><rect x="262" y="146" width="12" height="10" rx="3" fill="{_B}"/><path d="M224 196 h96" stroke="{_RED}" stroke-width="4"/>'
        f'<circle cx="246" cy="210" r="10" fill="{_N}"/><circle cx="246" cy="210" r="4" fill="{_W}"/><circle cx="300" cy="210" r="10" fill="{_N}"/><circle cx="300" cy="210" r="4" fill="{_W}"/>'),
    # old age: a park bench under a tree, a lamp, an older couple
    "retire": _sv(
        _tree(250, 190) + _lamp(30, 140)
        + f'<rect x="76" y="162" width="130" height="10" rx="3" fill="{_BR}"/><rect x="76" y="136" width="130" height="8" rx="3" fill="{_BR}"/><rect x="76" y="148" width="130" height="8" rx="3" fill="{_BR}"/><path d="M86 136 v84 M196 136 v84 M86 172 l-10 48 M196 172 l10 48" stroke="{_N}" stroke-width="6" stroke-linecap="round"/>'
        + f'<g transform="translate(0 -52)">' + _person(118, 64, _S, "#4a5672", "#dfe4ea") + _person(160, 60, _P, "#4a5672", "#dfe4ea", dress=True) + '</g>'
        + f'<path d="M286 40 q6 -8 12 0 q6 -8 12 0" fill="none" stroke="{_N}" stroke-width="2.5" stroke-linecap="round"/><path d="M308 62 q5 -7 10 0 q5 -7 10 0" fill="none" stroke="{_N}" stroke-width="2.5" stroke-linecap="round"/>'
        + _bush(300, 12)),
    # looking back: an old tree with a swing, three generations beside it
    "legacy": _sv(
        f'<path d="M160 220 q8 -80 -6 -124 h36 q-14 44 -6 124 z" fill="{_BR}"/><path d="M168 130 q-40 -10 -62 -40 M184 124 q40 -14 64 -44" stroke="{_BR}" stroke-width="10" fill="none" stroke-linecap="round"/>'
        f'<circle cx="172" cy="62" r="66" fill="{_N}"/><circle cx="108" cy="84" r="40" fill="{_B}"/><circle cx="238" cy="80" r="42" fill="{_B}"/><circle cx="172" cy="30" r="38" fill="{_S}"/><circle cx="130" cy="44" r="22" fill="{_S}"/><circle cx="214" cy="46" r="22" fill="{_P}"/>'
        f'<path d="M232 110 v70 M258 110 v70" stroke="{_N}" stroke-width="2.5"/><rect x="226" y="178" width="38" height="7" rx="2" fill="{_BR}"/>'
        + _person(40, 70, _S, "#4a5672", "#dfe4ea") + _person(76, 80, _N, "#2b3350", "#2d2118") + _person(108, 44, _RED, _B, "#5a3d28")
        + f'<circle cx="300" cy="60" r="26" fill="{_SUN}"/>'),
}


def sky_svg():
    cloud = lambda x, y, s: (f'<g transform="translate({x} {y}) scale({s})" fill="#ffffff"><circle cx="0" cy="0" r="22"/><circle cx="26" cy="-12" r="28"/><circle cx="58" cy="-2" r="24"/><circle cx="84" cy="4" r="16"/><rect x="-10" y="0" width="100" height="22" rx="11"/></g>')
    return ('<svg viewBox="0 0 600 420" preserveAspectRatio="xMidYMax slice" aria-hidden="true">'
            f'<circle cx="486" cy="96" r="44" fill="{_SUN}"/><circle cx="486" cy="96" r="62" fill="{_SUN}" opacity="0.35"/>'
            + cloud(60, 110, 1.0) + cloud(250, 60, 0.75) + cloud(400, 190, 0.6) + cloud(150, 230, 0.5)
            + f'<path d="M0 420 V352 Q80 300 170 340 T340 330 T520 336 T600 320 V420 z" fill="{_P}" opacity="0.7"/>'
            f'<path d="M0 420 V376 Q110 336 230 372 T460 366 T600 360 V420 z" fill="{_S}" opacity="0.55"/>'
            + "".join(f'<path d="M{x} 420 v-{h} l8 -14 l8 14 v{h} z" fill="{_B}" opacity="0.6"/>' for x, h in ((36, 30), (92, 22), (196, 26), (372, 24), (448, 32), (540, 22))) + '</svg>')


def person_svg():
    """The walker: a chunky toy-like cartoon figure, facing the reader. Five versions, one per age band; CSS shows the one
    that matches the age set on the scene and makes it step while the page scrolls."""
    SKIN, INK, SHOE, BLUSH = "#f3cfa9", "#1b1f3a", "#1b1f3a", "#f08a7b"

    def fig(cls, s, shirt, pants, hair, hair_d, extra="", face="", sleeve=None):
        sleeve = sleeve or shirt
        arms = "".join(
            f'<g class="arm {k}" style="transform-origin:{ox}px 124px"><g transform="rotate({rot} {ox} 124)"><rect x="{x}" y="120" width="13" height="40" rx="6.5" fill="{sleeve}"/><circle cx="{x + 6.5}" cy="163" r="7.5" fill="{SKIN}"/></g></g>'
            for k, x, ox, rot in (("l", 24, 31, 9), ("r", 83, 89, -9)))
        legs = "".join(
            f'<g class="leg {k}"><rect x="{x}" y="166" width="20" height="38" rx="6" fill="{pants}"/><rect x="{x - 2}" y="199" width="24" height="13" rx="6" fill="{SHOE}"/></g>' for k, x in (("l", 39), ("r", 61)))
        body = ('<path d="M40 118 h40 a8 8 0 0 1 8 8 l3 40 a6 6 0 0 1 -6 7 h-50 a6 6 0 0 1 -6 -7 l3 -40 a8 8 0 0 1 8 -8 z" fill="%s"/>' % shirt)
        head = (f'<rect x="30" y="62" width="60" height="54" rx="22" fill="{SKIN}"/>'
                f'<circle cx="49" cy="92" r="3.4" fill="{INK}"/><circle cx="71" cy="92" r="3.4" fill="{INK}"/><circle cx="50.2" cy="90.8" r="1.1" fill="#fff"/><circle cx="72.2" cy="90.8" r="1.1" fill="#fff"/>'
                f'<circle cx="42" cy="101" r="4.5" fill="{BLUSH}" opacity="0.45"/><circle cx="78" cy="101" r="4.5" fill="{BLUSH}" opacity="0.45"/>'
                + (face or f'<path d="M51 102 Q60 110 69 102" fill="none" stroke="{INK}" stroke-width="2.6" stroke-linecap="round"/>')
                + (f'<path d="{hair_d}" fill="{hair}"/>' if hair_d else ""))
        return (f'<g class="fig {cls}"><ellipse cx="60" cy="212" rx="{30 * s:.0f}" ry="5" fill="#03045e" opacity="0.13"/>'
                f'<g transform="translate(60 212) scale({s}) translate(-60 -212)"><g class="bob">{legs}{arms}{body}{extra}{head}</g></g></g>')

    short = "M30 88 Q28 60 60 60 Q92 60 90 88 Q84 74 60 76 Q36 74 30 88 Z"
    side = "M30 92 Q26 58 60 58 Q94 58 90 92 Q88 78 78 72 Q62 80 40 72 Q32 78 30 92 Z"
    figs = [
        # toddler: white romper, one curl, dummy
        fig("f-baby", 0.5, "#ffffff", "#ffffff", "#b98b5e", "M54 64 q6 -12 14 -4 q-8 -2 -8 6 z",
            extra='<path d="M52 118 h16 v10 a8 8 0 0 1 -16 0 z" fill="#a2deed"/>',
            face=f'<circle cx="60" cy="104" r="5" fill="#50b1d4"/><circle cx="60" cy="104" r="2" fill="#fff"/>'),
        # schoolchild: cap and rucksack straps
        fig("f-child", 0.68, "#50b1d4", "#03045e", "#5a3d28", short,
            extra='<rect x="44" y="118" width="7" height="34" rx="3" fill="#03045e"/><rect x="69" y="118" width="7" height="34" rx="3" fill="#03045e"/>'
                  '<path d="M30 80 Q30 56 60 56 Q90 56 90 80 Z" fill="#3375b1"/><path d="M58 78 h44 a4 4 0 0 1 0 8 h-44 z" fill="#03045e"/>'),
        # teenager: hoodie and headphones
        fig("f-teen", 0.86, "#d1eff7", "#3375b1", "#3b2a1e", side,
            extra='<path d="M46 150 h28 a4 4 0 0 1 4 4 v10 h-36 v-10 a4 4 0 0 1 4 -4 z" fill="#a2deed"/><path d="M52 118 l8 12 l8 -12" fill="none" stroke="#a2deed" stroke-width="4" stroke-linecap="round"/>'
                  '<path d="M28 90 Q26 52 60 52 Q94 52 92 90" fill="none" stroke="#03045e" stroke-width="5" stroke-linecap="round"/><rect x="22" y="82" width="11" height="20" rx="5" fill="#03045e"/><rect x="87" y="82" width="11" height="20" rx="5" fill="#03045e"/>'),
        # adult: jacket, tie and a briefcase
        fig("f-adult", 1.0, "#03045e", "#2b3350", "#2d2118", short,
            extra='<path d="M50 118 h20 l-10 16 z" fill="#ffffff"/><path d="M57 122 h6 l2 22 l-5 6 l-5 -6 z" fill="#50b1d4"/>'
                  '<rect x="80" y="166" width="30" height="22" rx="4" fill="#7a5a3c"/><rect x="89" y="160" width="12" height="8" rx="3" fill="none" stroke="#7a5a3c" stroke-width="3"/><rect x="92" y="174" width="6" height="5" rx="1" fill="#e3bf9f"/>'),
        # older: grey hair, glasses, cardigan and a stick
        fig("f-elder", 0.94, "#50b1d4", "#4a5672", "#dfe4ea", "M30 86 Q30 60 60 60 Q90 60 90 86 Q84 78 76 78 Q76 68 60 68 Q44 68 44 78 Q36 78 30 86 Z",
            extra='<path d="M56 118 h8 v54 h-8 z" fill="#d1eff7"/><circle cx="60" cy="134" r="2" fill="#03045e"/><circle cx="60" cy="148" r="2" fill="#03045e"/><circle cx="60" cy="162" r="2" fill="#03045e"/>'
                  '<path d="M96 160 q-2 -12 9 -12" fill="none" stroke="#7a5a3c" stroke-width="4.5" stroke-linecap="round"/><line x1="96" y1="160" x2="100" y2="211" stroke="#7a5a3c" stroke-width="4.5" stroke-linecap="round"/>',
            face=f'<circle cx="49" cy="92" r="8" fill="none" stroke="{INK}" stroke-width="2.2"/><circle cx="71" cy="92" r="8" fill="none" stroke="{INK}" stroke-width="2.2"/><path d="M57 92 h6" stroke="{INK}" stroke-width="2.2"/>'
                 f'<path d="M52 104 Q60 110 68 104" fill="none" stroke="{INK}" stroke-width="2.6" stroke-linecap="round"/>'),
    ]
    return f'<svg class="walker" viewBox="0 0 120 220" aria-hidden="true">{"".join(figs)}</svg>'


def build_lifecycle():
    """Themes and life course in one page: a person walks from birth to old age, and each stage lists its papers."""
    ev_by_stage = {k: [] for k, *_ in STAGES}
    bounds = [s[2] for s in STAGES]
    for ev in LC_EVENTS:
        # an event belongs to the last stage that starts at or before its typical age
        k = max((i for i, a in enumerate(bounds) if a <= ev[1]), default=0)
        ev_by_stage[STAGES[k][0]].append(ev)
    out = head(
        "Life course | Beautiful Danish Data",
        "Walk through a life in the Danish registers, from birth to old age: at each stage, the events the registers record and the economics papers written about it.",
        "lifecycle.html",
    )
    out += nav("lifecycle.html")
    STEP = 620
    signs = ""; sections = ""
    for i, (k, title, age, ages, themes, blurb) in enumerate(STAGES):
        papers = sorted((p for p in PAPERS if (k in PAPER_STOPS[p["id"]]["stops"] if p["id"] in PAPER_STOPS else bool(set(p["themes"]) & set(themes)))),
                        key=lambda p: (-p["year"], p["authors"]))
        side = -1 if i % 2 == 0 else 1
        for q, (kind, dx) in enumerate((("tree", 560), ("tree", 600))):   # things along the road between two stops
            zz = i * STEP + STEP * (0.35 + 0.3 * q)
            pic = _sv(_tree(170, 200 if (i + q) % 2 else 160) + _bush(120, 16)) if kind == "tree" else _sv(_lamp(170, 190))
            signs += f'<span class="prop filler" data-z="{zz:.0f}" style="transform: translate3d({(side if q == 0 else -side) * dx}px, 0, {-zz:.0f}px)">{pic}</span>'
        signs += f'<span class="prop" data-z="{(i + 1) * STEP - 120}" style="transform: translate3d({-side * 330}px, 0, {-(i + 1) * STEP + 120}px)">{SCENERY.get(k, "")}</span>'
        signs += (f'<a class="sign" href="#{k}" data-z="{(i + 1) * STEP}" style="transform: translate3d({side * 190}px, 0, {-(i + 1) * STEP}px)">'
                  f'<span class="sign-age">{age}</span><span class="sign-title">{e(title)}</span><span class="sign-n">{len(papers)} papers</span></a>')
        regs = []
        for ev in ev_by_stage[k]:
            for r, _ in ev[5]:
                if r not in regs:
                    regs.append(r)
        events = "".join(f'<li><strong>{e(ev[0])}</strong> <span class="muted">(about age {ev[1]})</span> <span class="ev-d">{e(ev[4])}</span></li>' for ev in ev_by_stage[k])
        ev_html = (f'                <details class="st-events"><summary>What the registers record here</summary><ul>{events}</ul>'
                   f'<p class="st-regs"><span>Registers:</span> {", ".join(f"<code>{e(r)}</code>" for r in regs)}</p></details>\n') if events else ""
        li = lambda p: (f'<li><a href="papers.html#{p["id"]}">{e(short_cite(p))}</a> <span class="st-t">{e(p["title"])}</span> '
                        f'<span class="st-j">{e(p["journal"].replace(" (forthcoming)", ""))}</span></li>')
        first, rest = papers[:6], papers[6:]
        more = (f'<details class="st-more"><summary>Show all {len(papers)} papers</summary><ul class="st-papers">{"".join(li(p) for p in rest)}</ul></details>' if rest else "")
        tags = " ".join(f'<span class="tag" id="{t}">{e(THEME_NAME[t])}</span>' for t in themes)
        sections += f"""            <section class="stage" id="{k}" data-age="{age}" data-i="{i}">
                <p class="st-age">{e(ages)}</p>
                <h3 class="st-title">{e(title)}</h3>
                <p class="st-blurb">{e(blurb)}</p>
                <p class="tags">{tags}</p>
{ev_html}                <ul class="st-papers">{"".join(li(p) for p in first)}</ul>
                {more}
            </section>
"""
    L = (len(STAGES) + 1) * STEP
    out += f"""    <section class="section intro life-intro">
        <div class="container">
            <h2 class="section-title">A life in the registers</h2>
            <p>Scroll to walk through a life, from birth to old age. Each stop shows what the registers record at that age and the papers about that point in life. Papers were placed one by one from what they study, so a paper on toddlers is at the first stop even if its theme is health. A paper that follows people from one stage to another appears at both. To try the registers on made-up people, open the <a href="sandbox.html">sandbox</a>. The registers changed along the way too: see <a href="breaks.html">what changed, and when</a>.</p>
        </div>
    </section>
    <div class="container life">
        <div class="scene-wrap">
            <div class="scene" id="scene" data-step="{STEP}" data-age="0">
                <div class="sky">{sky_svg()}</div>
                <div class="world" id="world">
                    <div class="ground" style="height:{L + 700}px"></div>
                    {signs}
                </div>
                <div class="walker-wrap">{person_svg()}</div>
                <p class="age-now"><span>Age</span> <b id="agenow">0</b></p>
            </div>
        </div>
        <div class="stages">
{sections}        </div>
    </div>
""" + LIFE_SCRIPT
    out += FOOTER
    return out


LIFE_SCRIPT = """    <script>
    (function () {
        var scene = document.getElementById('scene'), world = document.getElementById('world'), ageEl = document.getElementById('agenow');
        var stages = Array.prototype.slice.call(document.querySelectorAll('.stage')), signs = Array.prototype.slice.call(document.querySelectorAll('.sign, .prop'));
        var STEP = +scene.getAttribute('data-step'), stopTimer = null;
        function update() {
            // where the reading line (40% down the window) sits among the stage headings
            var line = window.scrollY + window.innerHeight * 0.4, tops = stages.map(function (s) { return s.getBoundingClientRect().top + window.scrollY; });
            var i = 0; while (i < tops.length - 1 && tops[i + 1] <= line) i++;
            var next = i < tops.length - 1 ? tops[i + 1] : tops[i] + stages[i].offsetHeight;
            var f = Math.max(0, Math.min(1, (line - tops[i]) / Math.max(1, next - tops[i])));
            if (line < tops[0]) { i = 0; f = 0; }
            var a0 = +stages[i].getAttribute('data-age'), a1 = i < stages.length - 1 ? +stages[i + 1].getAttribute('data-age') : a0;
            var age = Math.round(a0 + f * (a1 - a0)), z = (i + f) * STEP;
            world.style.transform = 'translateZ(' + z.toFixed(0) + 'px)';
            signs.forEach(function (s) {
                var d = +s.getAttribute('data-z') - z;   // distance ahead of the walker
                s.style.opacity = d < 60 ? 0 : d > 2600 ? 0 : d > 1700 ? (2600 - d) / 900 : 1;
                s.style.pointerEvents = d < 60 || d > 2600 ? 'none' : '';
            });
            ageEl.textContent = age; scene.setAttribute('data-age', age);
            scene.className = 'scene ' + (age < 3 ? 'baby' : age < 13 ? 'child' : age < 20 ? 'teen' : age < 60 ? 'adult' : 'elder') + ' walking';
            stages.forEach(function (s, k) { s.classList.toggle('on', k === i); });
            clearTimeout(stopTimer); stopTimer = setTimeout(function () { scene.classList.remove('walking'); }, 220);
        }
        var busy = false;
        function onScroll() { if (!busy) { busy = true; requestAnimationFrame(function () { busy = false; update(); }); } }
        window.addEventListener('scroll', onScroll, { passive: true }); window.addEventListener('resize', onScroll);
        // old theme links such as #taxation point at a tag inside a stage: open that stage's full list
        function openTarget() { var t = location.hash && document.getElementById(location.hash.slice(1)); var st = t && t.closest('.stage'); var m = st && st.querySelector('.st-more'); if (m && t !== st) m.open = true; }
        window.addEventListener('hashchange', openTarget); openTarget(); update();
    })();
    </script>
"""




_NW = ROOT / "data" / "network.json"
NETWORK = json.loads(_NW.read_text()) if _NW.exists() else None
# One palette for the whole site ("Ocean Breeze"); groups differ by lightness, not hue
NAVY, BLUE, SKY, PALE, MIST = "#03045e", "#3375b1", "#50b1d4", "#a2deed", "#d1eff7"
NET_GROUPS = [("Danish universities", NAVY), ("Other Danish institutions", BLUE),
              ("Institutions abroad", SKY), ("Not listed", "#c3cbd6")]

NETWORK_JS = r"""
    <script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js"></script>
    <script>
    (function () {
        var D = __DATA__;
        var COLOR = {}; D.groups.forEach(function (g) { COLOR[g[0]] = g[1]; });
        var nodes = D.nodes.map(function (n, i) { return Object.assign({ i: i }, n); });
        var links = D.links.map(function (l) { return { source: l[0], target: l[1], w: l[2], p: l[3] }; });
        var adj = nodes.map(function () { return []; });
        links.forEach(function (l) { adj[l.source].push([l.target, l.w, l.p]); adj[l.target].push([l.source, l.w, l.p]); });
        function r(n) { return 3 + 2.4 * Math.sqrt(n.papers.length); }

        var sim = d3.forceSimulation(nodes)
            .force('link', d3.forceLink(links).distance(function (l) { return 30 + 14 / l.w; }).strength(0.6))
            .force('charge', d3.forceManyBody().strength(-70))
            .force('collide', d3.forceCollide(function (n) { return r(n) + 1.5; }))
            .force('x', d3.forceX(0).strength(0.07))
            .force('y', d3.forceY(0).strength(0.07))
            .stop();
        for (var t = 0; t < 420; t++) sim.tick();

        var box = document.getElementById('net');
        var W = box.clientWidth, H = box.clientHeight;
        var svg = d3.select(box).append('svg').attr('width', W).attr('height', H).attr('viewBox', [0, 0, W, H]);
        var g = svg.append('g');
        var link = g.append('g').attr('stroke', '#c9dbe5').attr('stroke-linecap', 'round').selectAll('line').data(links).join('line')
            .attr('x1', function (l) { return l.source.x; }).attr('y1', function (l) { return l.source.y; })
            .attr('x2', function (l) { return l.target.x; }).attr('y2', function (l) { return l.target.y; })
            .attr('stroke-width', function (l) { return 0.8 + 1.1 * (l.w - 1); }).attr('stroke-opacity', 0.75);
        var node = g.append('g').selectAll('circle').data(nodes).join('circle')
            .attr('cx', function (n) { return n.x; }).attr('cy', function (n) { return n.y; }).attr('r', r)
            .attr('fill', function (n) { return COLOR[n.group]; }).attr('stroke', '#ffffff').attr('stroke-width', 1)
            .style('cursor', 'pointer');
        var labelG = g.append('g').attr('class', 'net-labels');
        var kc = 1, near = null, focusI = null;
        // name authors at a constant on-screen size, most prolific first, skipping any label that would overlap one already placed
        function labels() {
            var cand = near ? nodes.filter(function (n) { return near[n.i]; }) : nodes.filter(function (n) { return n.papers.length >= 3; });
            cand.sort(function (a, b) { return (b.i === focusI) - (a.i === focusI) || b.papers.length - a.papers.length || adj[b.i].length - adj[a.i].length; });
            var placed = [], fs = 11 / kc;
            var keep = cand.filter(function (n) {
                var x = n.x + r(n) + 2 / kc, bx = [x, n.y - 0.6 * fs, x + 0.58 * fs * n.name.length, n.y + 0.6 * fs];
                var hit = placed.some(function (q) { return bx[0] < q[2] && bx[2] > q[0] && bx[1] < q[3] && bx[3] > q[1]; });
                if (!hit) placed.push(bx);
                return !hit;
            });
            labelG.style('font-size', fs + 'px').style('stroke-width', (3 / kc) + 'px');
            labelG.selectAll('text').data(keep, function (n) { return n.i; }).join('text')
                .attr('x', function (n) { return n.x + r(n) + 2 / kc; }).attr('y', function (n) { return n.y + 0.35 * fs; })
                .attr('font-weight', function (n) { return n.i === focusI ? 700 : 400; })
                .text(function (n) { return n.name; });
        }

        var zoom = d3.zoom().scaleExtent([0.3, 8])
            .on('zoom', function (ev) {
                g.attr('transform', ev.transform);
                labelG.style('font-size', (11 / ev.transform.k) + 'px').style('stroke-width', (3 / ev.transform.k) + 'px');
            })
            .on('end', function (ev) { kc = ev.transform.k; labels(); });
        function fit(list, ms) {
            // leave room on the right for the names
            var a0 = d3.min(list, function (n) { return n.x - r(n); }), a1 = d3.max(list, function (n) { return n.x + r(n); });
            var b0 = d3.min(list, function (n) { return n.y - r(n); }), b1 = d3.max(list, function (n) { return n.y + r(n); });
            var pad = Math.min(130, W * 0.25);
            var s = Math.min(2.4, Math.min((W - pad - 20) / Math.max(a1 - a0, 1), (H - 30) / Math.max(b1 - b0, 1)));
            var tr = d3.zoomIdentity.translate((W - pad) / 2, H / 2).scale(s).translate(-(a0 + a1) / 2, -(b0 + b1) / 2);
            if (ms) svg.transition().duration(ms).call(zoom.transform, tr); else svg.call(zoom.transform, tr);
        }
        svg.call(zoom);
        fit(nodes, 0);

        var tip = d3.select(box).append('div').attr('class', 'net-tip').style('display', 'none');
        var selected = null, inst = '';
        function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
        function paint(focus) {
            near = null; focusI = focus;
            if (focus !== null) { near = {}; near[focus] = 1; adj[focus].forEach(function (a) { near[a[0]] = 1; }); }
            node.attr('opacity', function (n) {
                if (near) return near[n.i] ? 1 : 0.12;
                if (inst) return n.institutions.indexOf(inst) >= 0 ? 1 : 0.12;
                return 1;
            }).attr('stroke', function (n) { return n.i === focus ? '#03045e' : '#ffffff'; }).attr('stroke-width', function (n) { return n.i === focus ? 2 : 1; });
            link.attr('stroke-opacity', function (l) {
                if (near) return (l.source.i === focus || l.target.i === focus) ? 0.95 : 0.06;
                if (inst) return (l.source.institutions.indexOf(inst) >= 0 && l.target.institutions.indexOf(inst) >= 0) ? 0.9 : 0.06;
                return 0.75;
            }).attr('stroke', function (l) { return near && (l.source.i === focus || l.target.i === focus) ? '#03045e' : '#c9dbe5'; });
            labels();
            labelG.selectAll('text').attr('opacity', function (n) { return inst && !near && n.institutions.indexOf(inst) < 0 ? 0.15 : 1; });
        }
        function show(i, zoomTo) {
            selected = i;
            paint(i);
            if (zoomTo) fit(nodes.filter(function (n) { return near[n.i]; }), 500);
            var n = nodes[i], panel = document.getElementById('net-panel');
            var co = adj[i].slice().sort(function (a, b) { return b[1] - a[1] || nodes[a[0]].name.localeCompare(nodes[b[0]].name); });
            var h = '<h3>' + esc(n.name) + '</h3>';
            h += '<p class="np-aff"><span class="sw" style="background:' + COLOR[n.group] + '"></span>' + (n.primary.length ? esc(n.primary.join('; ')) : 'Affiliation not listed') + '</p>';
            if (n.institutions.length > n.primary.length) h += '<p class="np-sub">All affiliations on these papers: ' + esc(n.institutions.join('; ')) + '</p>';
            h += '<h4>' + n.papers.length + (n.papers.length === 1 ? ' paper' : ' papers') + '</h4><ul>';
            n.papers.forEach(function (pid) { var p = D.papers[pid]; h += '<li><a href="papers.html#' + pid + '">' + esc(p.cite) + '</a>, <em>' + esc(p.title) + '</em></li>'; });
            h += '</ul><h4>' + co.length + (co.length === 1 ? ' co-author' : ' co-authors') + '</h4>';
            if (co.length) {
                h += '<ul class="np-co">';
                co.forEach(function (a) { h += '<li><button type="button" class="linkish" data-i="' + a[0] + '">' + esc(nodes[a[0]].name) + '</button>' + (a[1] > 1 ? ' <span class="muted">(' + a[1] + ' papers)</span>' : '') + '</li>'; });
                h += '</ul>';
            } else h += '<p class="muted">Sole author of every paper listed here.</p>';
            h += '<p class="np-sub"><a href="' + n.openalex + '" target="_blank" rel="noopener">OpenAlex profile</a></p>';
            panel.innerHTML = h;
        }
        function clear() {
            selected = null; paint(null);
            document.getElementById('net-panel').innerHTML = document.getElementById('net-panel-default').innerHTML;
        }
        node.on('mouseenter', function (ev, n) {
            if (selected === null) paint(n.i);
            tip.style('display', 'block').html('<strong>' + esc(n.name) + '</strong><br>' + (n.primary.length ? esc(n.primary[0]) : 'Affiliation not listed') + '<br>' + n.papers.length + (n.papers.length === 1 ? ' paper' : ' papers') + ', ' + adj[n.i].length + ' co-authors');
        }).on('mousemove', function (ev) {
            var p = d3.pointer(ev, box);
            tip.style('left', Math.min(p[0] + 14, W - 240) + 'px').style('top', (p[1] + 14) + 'px');
        }).on('mouseleave', function () {
            tip.style('display', 'none');
            if (selected === null) paint(null);
        }).on('click', function (ev, n) { ev.stopPropagation(); show(n.i); });
        svg.on('click', function () { if (selected !== null) clear(); });

        document.addEventListener('click', function (ev) {
            var b = ev.target.closest('[data-i]');
            if (!b) return;
            ev.preventDefault();
            show(+b.getAttribute('data-i'), true);
            if (!b.closest('#net-panel')) box.scrollIntoView({ behavior: 'smooth', block: 'center' });
        });
        var search = document.getElementById('net-search');
        search.addEventListener('change', function () {
            var q = search.value.trim().toLowerCase();
            var hit = nodes.filter(function (n) { return n.name.toLowerCase() === q; })[0] || nodes.filter(function (n) { return n.name.toLowerCase().indexOf(q) >= 0; })[0];
            if (q && hit) show(hit.i, true);
        });
        var sel = document.getElementById('net-inst');
        sel.addEventListener('change', function () { inst = sel.value; if (selected !== null) clear(); else paint(null); });
        document.getElementById('net-reset').addEventListener('click', function () {
            inst = ''; sel.value = ''; search.value = ''; clear();
            fit(nodes, 400);
        });

        clear();

        document.querySelectorAll('table.net-sort').forEach(function (table) {
            var body = table.tBodies[0], rows = Array.prototype.slice.call(body.rows), dir = {};
            Array.prototype.forEach.call(table.tHead.rows[0].cells, function (th, c) {
                th.addEventListener('click', function () {
                    dir[c] = !dir[c];
                    rows.sort(function (a, b) {
                        var ka = a.cells[c].getAttribute('data-v') || a.cells[c].innerText.trim().toLowerCase();
                        var kb = b.cells[c].getAttribute('data-v') || b.cells[c].innerText.trim().toLowerCase();
                        if (!isNaN(ka) && !isNaN(kb)) { ka = +ka; kb = +kb; }
                        return (ka < kb ? -1 : ka > kb ? 1 : 0) * (dir[c] ? 1 : -1);
                    });
                    rows.forEach(function (row) { body.appendChild(row); });
                });
            });
        });
    })();
    </script>
"""


def build_network():
    nw = NETWORK
    idx = {n["id"]: i for i, n in enumerate(nw["nodes"])}
    nodes = nw["nodes"]
    deg = [0] * len(nodes)
    for l in nw["links"]:
        deg[idx[l["source"]]] += 1
        deg[idx[l["target"]]] += 1
    cnt = {g: sum(1 for n in nodes if n["group"] == g) for g, _ in NET_GROUPS}
    # institutions: authors who list it on any paper, and the papers they wrote while listing it
    inst = {}
    for i, n in enumerate(nodes):
        for name in n["institutions"]:
            inst.setdefault(name, set()).add(i)
    inst_papers = {k: {pid for i in v for pid in nodes[i]["papers"]} for k, v in inst.items()}
    inst_rows = sorted(inst, key=lambda k: (-len(inst[k]), -len(inst_papers[k]), k))
    # connected components
    parent = list(range(len(nodes)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for l in nw["links"]:
        parent[find(idx[l["source"]])] = find(idx[l["target"]])
    comp = {}
    for i in range(len(nodes)):
        comp[find(i)] = comp.get(find(i), 0) + 1
    biggest = max(comp.values())
    solo = sum(1 for d in deg if d == 0)

    out = head(
        "Author network | Beautiful Danish Data",
        "Who has written with whom among the authors of papers using Danish administrative data, and where they were based.",
        "network.html",
    )
    out += nav("network.html")
    legend = "".join(f'<span class="lg"><span class="sw" style="background:{c}"></span>{e(g)} <span class="muted">({cnt[g]})</span></span>' for g, c in NET_GROUPS if cnt[g])
    opts = "".join(f'<option value="{e(k)}">{e(k)} ({len(inst[k])})</option>' for k in inst_rows if len(inst[k]) >= 2)
    names = "".join(f'<option value="{e(n["name"])}"></option>' for n in sorted(nodes, key=lambda n: n["name"]))
    out += f"""    <section class="section intro">
        <div class="container">
            <h2 class="section-title">Author network</h2>
            <p class="scope-note"><strong>This network only covers papers that use Danish data.</strong> It is built from the {len(PAPERS)} papers on this site, so an author&rsquo;s papers, co-authors and position here reflect only that work, not their research as a whole.</p>
            <p>Every author of the {len(PAPERS)} papers, linked to everyone they wrote one of these papers with. {len(nodes)} authors and {len(nw["links"])} co-author pairs. {biggest} authors are joined in one connected group; {solo} wrote all their papers here alone.</p>
            <p class="note">Names are spelled as on the papers. Affiliations are those listed for each paper, taken mostly from OpenAlex; where that source was wrong or empty they were checked against the published byline, and for papers added later they come from the paper or its publisher record. Colour shows where an author was based on most of their papers here. Research networks such as NBER, CEPR, IZA and CESifo are left out, since nearly everyone lists one. If your name or affiliation is wrong, or a paper of yours is missing, please open an issue on GitHub.</p>
        </div>
    </section>
    <section class="section viz-section">
        <div class="container">
            <div class="controls">
                <div class="ctl-row net-legend">{legend}</div>
                <div class="ctl-row"><span class="ctl-label">Find an author</span><input id="net-search" class="net-input" list="net-names" placeholder="Type a name" aria-label="Find an author"><datalist id="net-names">{names}</datalist>
                <span class="ctl-label">Highlight an institution</span><select id="net-inst" class="net-input" aria-label="Highlight an institution"><option value="">All institutions</option>{opts}</select>
                <button type="button" class="chip ghost" id="net-reset">Reset</button></div>
            </div>
            <div class="net-wrap">
                <div id="net" class="viz net" role="img" aria-label="Network of co-authors. The tables below list the same authors, institutions and pairs."></div>
                <aside id="net-panel" class="net-panel" aria-live="polite"></aside>
            </div>
            <template id="net-panel-default"><h3>Click an author</h3><p class="muted">Circle size is the number of papers; line width is the number of papers a pair wrote together. Most authors with three or more papers are named; the rest show their name on hover. Hover to see an author's co-authors, click to list their papers and affiliations, drag to pan and scroll to zoom.</p></template>
            <p class="viz-help">The same information is in the tables below.</p>

            <h3 class="sub-title">Pairs who wrote the most papers together</h3>
            <div class="table-wrap"><table class="net-sort">
                <thead><tr><th>Authors</th><th>Joint papers</th><th>Papers</th></tr></thead>
                <tbody>
"""
    pairs = sorted(nw["links"], key=lambda l: (-l["weight"], nodes[idx[l["source"]]]["name"]))
    for l in [x for x in pairs if x["weight"] >= 2]:
        a, b = idx[l["source"]], idx[l["target"]]
        ps = "; ".join(f'<a href="papers.html#{pid}">{e(nw["papers"][pid]["cite"])}</a>' for pid in l["papers"])
        out += (f'                    <tr><td><a href="#net" data-i="{a}">{e(nodes[a]["name"])}</a> &amp; <a href="#net" data-i="{b}">{e(nodes[b]["name"])}</a></td>'
                f'<td data-v="{l["weight"]}">{l["weight"]}</td><td>{ps}</td></tr>\n')
    out += f"""                </tbody>
            </table></div>

            <h3 class="sub-title">Institutions</h3>
            <p class="blurb">Institutions listed by at least two authors, with the number of authors who list them and the papers those authors wrote. Click a column to sort.</p>
            <div class="table-wrap"><table class="net-sort">
                <thead><tr><th>Institution</th><th>Authors</th><th>Papers</th></tr></thead>
                <tbody>
"""
    for k in [x for x in inst_rows if len(inst[x]) >= 2]:
        out += f'                    <tr><td>{e(k)}</td><td data-v="{len(inst[k])}">{len(inst[k])}</td><td data-v="{len(inst_papers[k])}">{len(inst_papers[k])}</td></tr>\n'
    out += f"""                </tbody>
            </table></div>

            <details class="net-all">
                <summary>All {len(nodes)} authors</summary>
                <div class="table-wrap"><table class="net-sort">
                    <thead><tr><th>Author</th><th>Papers</th><th>Co-authors</th><th>Affiliations</th></tr></thead>
                    <tbody>
"""
    order = sorted(range(len(nodes)), key=lambda i: (-len(nodes[i]["papers"]), -deg[i], nodes[i]["name"]))
    for i in order:
        n = nodes[i]
        aff = e("; ".join(n["institutions"])) if n["institutions"] else '<span class="muted">Not listed</span>'
        out += (f'                        <tr><td><a href="#net" data-i="{i}">{e(n["name"])}</a></td><td data-v="{len(n["papers"])}">{len(n["papers"])}</td>'
                f'<td data-v="{deg[i]}">{deg[i]}</td><td>{aff}</td></tr>\n')
    out += """                    </tbody>
                </table></div>
            </details>
        </div>
    </section>
"""
    payload = dict(groups=NET_GROUPS, papers=nw["papers"],
                   nodes=[dict(name=n["name"], papers=n["papers"], primary=n["primary"], group=n["group"],
                               institutions=n["institutions"], openalex=n["openalex"]) for n in nodes],
                   links=[[idx[l["source"]], idx[l["target"]], l["weight"], l["papers"]] for l in nw["links"]])
    out += NETWORK_JS.replace("__DATA__", json.dumps(payload, ensure_ascii=False).replace("</", "<\\/"))
    out += FOOTER
    return out


# ---------- Copenhagen vs Aarhus ----------
# Three university cities. A paper counts for a city if any of its authors lists the university among their institutions.
PLACES = [("Copenhagen", "University of Copenhagen", "s0"), ("Aarhus", "Aarhus University", "s2"), ("Odense", "University of Southern Denmark", "s1")]


def fisher_p(a, b, c, d):
    """Two-sided Fisher exact test for the table [[a, b], [c, d]]."""
    from math import comb
    n, r1, c1 = a + b + c + d, a + b, a + c
    prob = lambda x: comb(r1, x) * comb(n - r1, c1 - x) / comb(n, c1)
    p0 = prob(a)
    return min(1.0, sum(prob(x) for x in range(max(0, c1 - (n - r1)), min(r1, c1) + 1) if prob(x) <= p0 * (1 + 1e-9)))


def schools_data():
    """Papers per city, and for each theme the share of each city's papers that carry it."""
    where = {}
    for n in NETWORK["nodes"]:
        for inst in n["institutions"]:
            for pid in n["papers"]:
                where.setdefault(pid, set()).add(inst)
    groups = [[p for p in PAPERS if uni in where.get(p["id"], ())] for _, uni, _ in PLACES]
    rows = []
    for k, name, _ in THEMES:
        xs = [sum(k in p["themes"] for p in g) for g in groups]
        if sum(xs) < 8:
            continue
        shares = [100 * x / len(g) if g else 0 for x, g in zip(xs, groups)]
        rows.append((name.split(",")[0].split(" and ")[0], shares, xs))
    rows.sort(key=lambda r: -(max(r[1]) - min(r[1])))
    return groups, rows


def place_bars(rows):
    top = max(max(s) for _, s, _ in rows) or 1
    out = '            <div class="pb">\n'
    for label, shares, xs in rows:
        bars = "".join(f'<span class="pb-bar"><i class="{cls}" style="width:{84 * s / top:.1f}%"></i><b>{s:.0f}%</b></span>' for s, (_, _, cls) in zip(shares, PLACES))
        out += f'                <div class="pb-row"><span class="pb-label">{e(label)}</span><span class="pb-bars">{bars}</span></div>\n'
    return out + "            </div>\n"


def build_schools():
    groups, rows = schools_data()
    key = "".join(f'<span class="k"><i class="{cls}"></i><span>{city} ({len(g)} papers)</span></span>' for (city, _, cls), g in zip(PLACES, groups))
    out = head(
        "Places and fields | Beautiful Danish Data",
        "Economists in Copenhagen, Aarhus and Odense all publish with Danish register data, but on different topics: the share of each city's papers by theme.",
        "schools.html",
    )
    out += nav("schools.html")
    out += f"""    <section class="section intro">
        <div class="container">
            <h2 class="section-title">Different places, different fields</h2>
            <p>The same registers are open to everyone, yet each university city has its own favourite questions. The chart shows, for papers with an author in Copenhagen, Aarhus or Odense, the share that work on each theme.</p>
            <h3 class="cf-title">Share of each city's papers, by theme</h3>
            <p class="stk-key">{key}</p>
{place_bars(rows)}            <p class="note">A paper counts for a city if one of its authors lists the University of Copenhagen, Aarhus University or the University of Southern Denmark (Odense). A paper with authors in two cities counts for both, and a paper can carry several themes. Odense has few papers, so its shares move a lot with a single paper.</p>
"""
    for (city, _, _), ps in zip(PLACES, groups):
        items = "".join(f'<li><a href="papers.html#{p["id"]}">{e(short_cite(p))}</a>, <em>{e(p["title"])}</em></li>' for p in sorted(ps, key=lambda p: (-p["year"], p["authors"])))
        out += f'            <details class="net-all"><summary>The {len(ps)} {city} papers</summary><ul class="plain">{items}</ul></details>\n'
    out += """        </div>
    </section>
"""
    out += FOOTER
    return out


# ---------- National Patient Register (LPR) ----------
def lpr_refs(keys):
    return ' <span class="refs">' + "; ".join(f'<a href="#src-{k}">{e(LPR["sources"][k]["short"])}</a>' for k in keys) + "</span>"


def lpr_details():
    """Everything about the National Patient Register, shown inside its block on the Variable map."""
    L = LPR
    reg = next(r for r in VARS["individual"] if r["register"].startswith("LPR"))
    touches = lambda d: any(re.search(r"\bLPR\b|patient regist", x, re.I) for x in d.get("registers", [])) or bool(re.search(r"\bLPR\b", d.get("definition", "")))
    use = {}
    for p in PAPERS:
        ds = [d for d in p.get("definitions", []) if touches(d)]
        if p["id"] in reg["used_by"] or ds:
            use[p["id"]] = ds
    papers = sorted((PAPER_BY_ID[i] for i in use), key=lambda p: (p["year"], p["authors"]))
    n_defs = sum(len(v) for v in use.values())
    bins = [("up to 2019", lambda y: y <= 2019), ("2020&ndash;2024", lambda y: 2020 <= y <= 2024), ("2025 onwards", lambda y: y >= 2025)]
    by_period = "; ".join(f"{lab}: {sum(1 for p in papers if f(p['year']))}" for lab, f in bins)
    first = papers[0]
    codes = lambda t: "<br>".join(f"<code>{e(x)}</code>" for x in t.split(", "))

    out = f"""                <details class="reg-more" id="lpr">
                    <summary>More on this register: history, content, variables and pitfalls</summary>
                    <p>{e(L["summary"])}{lpr_refs(L["summary_src"])}</p>
                    <div class="selection">
                        <h3>At a glance</h3>
                        <dl>
"""
    for lab, val, src in L["key_facts"]:
        out += f'                            <div><dt>{e(lab)}</dt><dd>{e(val)}{lpr_refs(src)}</dd></div>\n'
    out += """                        </dl>
                    </div>
                    <h4>How it grew</h4>
                    <p class="blurb">The register did not start as the all-contacts register it is today. Each extension is also a break in any series that runs across it.</p>
                    <div class="table-wrap"><table class="lpr">
                        <thead><tr><th>Year</th><th>What changed</th></tr></thead>
                        <tbody>
"""
    for year, ev, src in L["timeline"]:
        out += f'                            <tr><td data-label="Year"><strong>{e(year)}</strong></td><td data-label="What changed">{e(ev)}{lpr_refs(src)}</td></tr>\n'
    out += f"""                        </tbody>
                    </table></div>
                    <p class="note">{e(L["timeline_note"])}</p>
                    <h4>What a record contains</h4>
                    <div class="table-wrap"><table class="lpr">
                        <thead><tr><th>Part</th><th>What is recorded</th></tr></thead>
                        <tbody>
"""
    for item, detail, src in L["content"]:
        out += f'                            <tr><td data-label="Part"><strong>{e(item)}</strong></td><td data-label="What is recorded">{e(detail)}{lpr_refs(src)}</td></tr>\n'
    out += f"""                        </tbody>
                    </table></div>
                    <h4>Tables and variables</h4>
                    <p>{e(L["tables_note"])}{lpr_refs(L["tables_src"])}</p>
                    <div class="table-wrap"><table class="lpr">
                        <thead><tr><th>Variable</th><th>Meaning</th><th>Table</th></tr></thead>
                        <tbody>
"""
    for name, meaning, table, src in L["variables"]:
        out += (f'                            <tr><td data-label="Variable">{codes(name)}</td><td data-label="Meaning">{e(meaning)}{lpr_refs(src)}</td>'
                f'<td data-label="Table">{codes(table)}</td></tr>\n')
    out += f"""                        </tbody>
                    </table></div>
                    <p class="note">Variable names are those printed in Statistics Denmark's researcher variable lists and in the Health Data Authority's extract guide. Names, tables and the years each variable exists differ between the two and change over time, so check the documentation that comes with your own extract.</p>
                    <h4>What to watch out for</h4>
                    <p>{e(L["quality_intro"])}{lpr_refs(L["quality_intro_src"])}</p>
                    <ol class="lpr-points">
"""
    for title, text, src in L["quality"]:
        out += f'                        <li><strong>{e(title)}.</strong> {e(text)}{lpr_refs(src)}</li>\n'
    out += """                    </ol>
                    <h4>Access and linkage</h4>
                    <ul class="lpr-points">
"""
    for title, text, src in L["access"]:
        out += f'                        <li><strong>{e(title)}.</strong> {e(text)}{lpr_refs(src)}</li>\n'
    out += f"""                    </ul>
                    <p class="note">{e(L["access_note"])}</p>
                    <h4>Papers on this site that use it</h4>
                    <p>{len(papers)} of the {len(PAPERS)} papers use the register, and the <a href="variables.html">Codebook</a> holds {n_defs} of their variable definitions that draw on it. The register goes back to 1977, but the first of these papers is {e(short_cite(first))}. Papers by publication year: {by_period}.</p>
                    <div class="table-wrap"><table class="lpr lpr-papers">
                        <thead><tr><th>Paper</th><th>Journal</th><th>What it takes from the register</th></tr></thead>
                        <tbody>
"""
    for p in sorted(papers, key=lambda p: (-p["year"], p["authors"])):
        ds = use[p["id"]]
        if ds:
            what = "<ul>" + "".join(f'<li>{e(d["variable"])}' + (f' <code>{e(d["codes"])}</code>' if d.get("codes") and len(d["codes"]) <= 90 else "") + "</li>" for d in ds[:4]) + "</ul>"
            if len(ds) > 4:
                what += f'<span class="muted">and {len(ds) - 4} more in the Codebook</span>'
        else:
            src_items = [x for x in p["data"] if re.search(r"\bLPR\b|patient regist|hospital", x, re.I)]
            what = f'<span class="muted">{e(src_items[0])}</span>' if src_items else '<span class="muted">Listed among the paper&rsquo;s data; no definition recorded yet</span>'
        out += (f'                            <tr><td data-label="Paper"><a href="papers.html#{p["id"]}">{e(short_cite(p))}</a><br><span class="t">{e(p["title"])}</span></td>'
                f'<td data-label="Journal">{e(p["journal"])}</td><td data-label="Uses">{what}</td></tr>\n')
    out += """                        </tbody>
                    </table></div>
                    <p class="note">A paper is listed if its data description names the register or if one of its Codebook definitions is built on it. Definitions are quoted from the papers and their replication material.</p>
                    <h4>Sources</h4>
                    <p>The starting point is the article on the register in the <em>Scandinavian Journal of Public Health</em>'s 2011 supplement on Danish registers. Only its abstract is openly available, so most detail on this page comes from the open-access 2015 review by Schmidt and co-authors and from the documentation of the Danish Health Data Authority and Statistics Denmark. Each statement above names its source.</p>
                    <ul class="lpr-sources">
"""
    for k, v in L["sources"].items():
        out += f'                        <li id="src-{k}"><strong>{e(v["short"])}.</strong> {e(v["citation"])} <a href="{e(v["url"])}" target="_blank" rel="noopener">Link</a> <span class="muted">Read: {e(v["read"])}.</span></li>\n'
    out += """                    </ul>
                </details>
"""
    return out


# ---------- home page: three picture cards ----------
def thumb_schools():
    groups, rows = schools_data()
    top = rows[:4]
    W, H, x0, bw = 420, 250, 132, 200
    col = {"s0": NAVY, "s1": BLUE, "s2": SKY}
    g = f'<svg viewBox="0 0 {W} {H}" role="img" aria-hidden="true">'
    for i, (city, _, cls) in enumerate(PLACES):
        g += f'<rect x="{x0 + i * 92}" y="12" width="10" height="10" rx="2" fill="{col[cls]}"/><text x="{x0 + i * 92 + 15}" y="21" font-size="12" fill="#4a5672">{city}</text>'
    mx = max(max(s) for _, s, _ in top) or 1
    for i, (label, shares, _) in enumerate(top):
        yy = 40 + i * 52
        g += f'<text x="{x0 - 10}" y="{yy + 22}" text-anchor="end" font-size="12.5" fill="#1f2a44">{e(label)}</text>'
        for j, (s, (_, _, cls)) in enumerate(zip(shares, PLACES)):
            w = max(2, bw * s / mx)
            g += f'<rect x="{x0}" y="{yy + j * 13}" width="{w:.1f}" height="10" rx="2.5" fill="{col[cls]}"/><text x="{x0 + w + 6:.1f}" y="{yy + j * 13 + 9}" font-size="11" fill="#4a5672">{s:.0f}%</text>'
    return g + "</svg>", top[0]


def thumb_network():
    """A static picture of the largest connected group of co-authors (spring layout, fixed seed)."""
    import random
    from math import sqrt
    nodes = NETWORK["nodes"]; idx = {n["id"]: i for i, n in enumerate(nodes)}
    adj = {i: set() for i in range(len(nodes))}
    for l in NETWORK["links"]:
        a, b = idx[l["source"]], idx[l["target"]]; adj[a].add(b); adj[b].add(a)
    seen, best = set(), []
    for i in adj:
        if i in seen:
            continue
        comp, stack = [], [i]; seen.add(i)
        while stack:
            u = stack.pop(); comp.append(u)
            for v in adj[u]:
                if v not in seen:
                    seen.add(v); stack.append(v)
        if len(comp) > len(best):
            best = comp
    # Fruchterman-Reingold with a pull to the centre (stronger vertically, so the picture comes out wide);
    # fixed seed, so the picture only changes when the data do
    AR = 1.68
    rnd = random.Random(7); n = len(best); pos = {u: [rnd.uniform(-AR, AR), rnd.uniform(-1, 1)] for u in best}
    k = sqrt(4 * AR / n); iters = 300
    edges = [(u, v) for u in best for v in adj[u] if u < v]
    for it in range(iters):
        temp = 0.25 * (1 - it / iters) ** 1.5 + 0.002
        disp = {u: [-0.9 * pos[u][0] / AR, -0.9 * AR * pos[u][1]] for u in best}
        for a in range(n):
            u = best[a]; pu = pos[u]
            for b in range(a + 1, n):
                v = best[b]; dx, dy = pu[0] - pos[v][0], pu[1] - pos[v][1]
                d2 = dx * dx + dy * dy + 1e-6; f = k * k / d2
                disp[u][0] += dx * f; disp[u][1] += dy * f; disp[v][0] -= dx * f; disp[v][1] -= dy * f
        for u, v in edges:
            dx, dy = pos[u][0] - pos[v][0], pos[u][1] - pos[v][1]
            d = sqrt(dx * dx + dy * dy) + 1e-6; f = d / k
            disp[u][0] -= dx * f; disp[u][1] -= dy * f; disp[v][0] += dx * f; disp[v][1] += dy * f
        for u in best:
            dx, dy = disp[u]; d = sqrt(dx * dx + dy * dy) + 1e-6; step = min(d, temp)
            pos[u][0] += dx / d * step; pos[u][1] += dy / d * step
    xs = [q[0] for q in pos.values()]; ys = [q[1] for q in pos.values()]
    x_lo, x_hi, y_lo, y_hi = min(xs), max(xs), min(ys), max(ys)
    W, H, m = 420, 250, 16
    sx = lambda x: m + (x - x_lo) / (x_hi - x_lo) * (W - 2 * m)
    sy = lambda y: m + (y - y_lo) / (y_hi - y_lo) * (H - 2 * m)
    color = dict(NET_GROUPS)
    g = f'<svg viewBox="0 0 {W} {H}" role="img" aria-hidden="true">'
    g += "".join(f'<line x1="{sx(pos[u][0]):.1f}" y1="{sy(pos[u][1]):.1f}" x2="{sx(pos[v][0]):.1f}" y2="{sy(pos[v][1]):.1f}" stroke="#c9dbe5" stroke-width="0.7"/>' for u, v in edges)
    for u in sorted(best, key=lambda u: len(nodes[u]["papers"])):
        g += f'<circle cx="{sx(pos[u][0]):.1f}" cy="{sy(pos[u][1]):.1f}" r="{2.0 + 1.1 * sqrt(len(nodes[u]["papers"])):.1f}" fill="{color[nodes[u]["group"]]}" stroke="#fff" stroke-width="0.6"/>'
    return g + "</svg>", len(best)


def thumb_lifecycle():
    W, H, x0, x1 = 420, 250, 96, 404
    sx = lambda age: x0 + (x1 - x0) * min(age, 95) / 95
    g = f'<svg viewBox="0 0 {W} {H}" role="img" aria-hidden="true">'
    ages = sorted(ev[1] for ev in LC_EVENTS)
    g += f'<line x1="{x0}" y1="34" x2="{x1}" y2="34" stroke="#c9dbe5" stroke-width="1.2"/>'
    last, row = -99, 0
    for a in ages:
        row = (row + 1) % 3 if sx(a) - last < 11 else 0
        g += f'<circle cx="{sx(a):.1f}" cy="{34 - row * 10}" r="4.6" fill="{NAVY}" stroke="#fff" stroke-width="1.2"/>'
        last = sx(a)
    y = 58
    for group, ls in LC_LANES:
        rows = [sp for _, sp in ls if sp]
        if not rows:
            continue
        g += f'<text x="{x0 - 10}" y="{y + 4 + (len(rows) - 1) * 4.5:.1f}" text-anchor="end" font-size="11" fill="#4a5672">{e(group.split(" and ")[0] if len(group) > 12 else group)}</text>'
        for spans in rows:
            g += "".join(f'<rect x="{sx(a):.1f}" y="{y:.1f}" width="{max(4, sx(b) - sx(a)):.1f}" height="5" rx="2.5" fill="{PALE}"/>' for a, b in spans)
            y += 9
        y += 7
    for a in (0, 20, 40, 60, 80):
        g += f'<text x="{sx(a):.1f}" y="{H - 8}" text-anchor="middle" font-size="11" fill="#76839b">{a}</text>'
    return g + "</svg>", len(LC_EVENTS), len(LC_REG) + 1



EXPLORE_JS = """            <script>
            (function () {
                var box = document.getElementById('explore');
                if (!box || (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches)) return;
                var radios = box.querySelectorAll('input[name="explore"]'), paused = false, stopped = false;
                box.addEventListener('mouseenter', function () { paused = true; });
                box.addEventListener('mouseleave', function () { paused = false; });
                box.addEventListener('focusin', function () { paused = true; });
                box.addEventListener('focusout', function () { paused = false; });
                Array.prototype.forEach.call(box.querySelectorAll('.seg label'), function (l) { l.addEventListener('click', function () { stopped = true; }); });
                setInterval(function () {
                    if (stopped || paused || document.hidden) return;
                    for (var i = 0; i < radios.length; i++) if (radios[i].checked) break;
                    radios[(i + 1) % radios.length].checked = true;
                }, 6000);
            })();
            </script>
"""

def thumb_datamark():
    """The sandbox's people as points of light on a sunflower spiral, the oldest in the middle: a still of the picture on its
    page, with 1,400 points whatever the size and gaps where people have died."""
    L = SANDBOX["lights"]
    n, m, W, H, R = len(L["born"]), 1400, 420, 250, 112
    golden = math.pi * (3 - math.sqrt(5))
    d = ""
    for j in range(m):
        i = j * n // m
        if L["gone"][i] == "0":   # still alive at the end
            r, a = R * math.sqrt((j + 0.5) / m), j * golden
            d += f"M{W / 2 + r * math.cos(a):.1f} {H / 2 + r * math.sin(a):.1f}h0"
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-hidden="true"><rect width="{W}" height="{H}" rx="10" fill="{NAVY}"/>'
            f'<path d="{d}" fill="none" stroke="{PALE}" stroke-width="2.4" stroke-linecap="round"/></svg>')


# The first picture beside the opening of the Datamark page: the way from a question to a result, as a ring of five steps, clockwise from the top.
# Pictures are in files/workflow; the marks of Claude and ChatGPT are from Simple Icons.
RING_STEPS = [
    ("Researcher", "Asks the question", [("researcher.webp", "An economist with a research idea")]),
    ("AI agent", "Writes the do-file", [("claude.svg", "Claude"), ("chatgpt.svg", "ChatGPT")]),
    ("DATAMARK", "Test run on synthetic data", [("datamark.svg", "Datamark's people as a disc of dots")]),
    ("analysis.do", "Goes to your DST contact", [("do-file.webp", "A do-file")]),
    ("Statistics Denmark", "Runs it on the real data", [("dst.webp", "The building of Statistics Denmark")]),
]


def workflow_ring():
    """The steps stand on a circle of radius 36 in a frame of 100; an arrow runs along the circle from each to the next."""
    R, gap, n = 36, 25, len(RING_STEPS)
    at = lambda deg, r=R: (50 + r * math.cos(math.radians(deg)), 50 + r * math.sin(math.radians(deg)))
    arrows = steps = ""
    for i, (name, text, pics) in enumerate(RING_STEPS):
        a = 360 * i / n - 90
        (x0, y0), (x1, y1) = at(a + gap), at(a + 360 / n - gap)
        arrows += f"M{x0:.2f} {y0:.2f}A{R} {R} 0 0 1 {x1:.2f} {y1:.2f}"
        for r, back in ((R - 1.9, 3.6), (R + 1.9, 3.6)):
            x, y = at(a + 360 / n - gap - back, r)
            arrows += f"M{x:.2f} {y:.2f}L{x1:.2f} {y1:.2f}"
        x, y = at(a)
        fixed = ' translate="no"' if name in ("DATAMARK", "analysis.do") else ""
        imgs = "".join(f'<img src="files/workflow/{f}" alt="{e(alt)}">' for f, alt in pics)
        steps += f"""
                        <li style="left:{x:.2f}%;top:{y:.2f}%"><span class="ring-pic">{imgs}</span><b{fixed}>{name}</b><span>{text}</span></li>"""
    return f"""<div class="ring">
                    <svg viewBox="0 0 100 100" aria-hidden="true"><path d="{arrows}"/></svg>
                    <p class="ring-title">Workflow</p>
                    <ol>{steps}
                    </ol>
                </div>"""


def home_hero():
    n_defs = sum(len(p.get("definitions", [])) for p in PAPERS)
    n_regs = len(VARS["individual"]) + len(VARS["firm"])
    stats = [(f"{len(PAPERS):,}", "Papers")]
    panels = ""
    if NETWORK:
        stats.append((f"{len(NETWORK['nodes']):,}", "Authors"))
        s_svg, top = thumb_schools()
        n_svg, n_big = thumb_network()
        l_svg, n_ev, n_reg = thumb_lifecycle()
        tabs = [
            ("network.html", "Network", n_svg, "Author network", f"{len(NETWORK['nodes'])} authors and who they write with. {n_big} of them form one connected group."),
            ("schools.html", "Places", s_svg, "Different places, different fields", f"Copenhagen, Aarhus and Odense use the same registers for different questions. {top[0]}: {top[1][0]:.0f}%, {top[1][1]:.0f}% and {top[1][2]:.0f}% of their papers."),
            ("lifecycle.html", "Life course", l_svg, "Life course", f"{n_ev} events in a life, from birth to death, and the {n_reg} registers that record them."),
        ]
        if SANDBOX:
            tabs.append(("sandbox.html", "Datamark", thumb_datamark(), "Datamark",
                         f"{SANDBOX['start']:,} made-up people whose lives fill files shaped like the real ones. Write and test your code there."))
        inputs = "".join(f'<input type="radio" name="explore" id="ex{i}"{" checked" if i == 1 else ""}>' for i in range(1, len(tabs) + 1))
        labels = "".join(f'<label for="ex{i}">{e(t[1])}</label>' for i, t in enumerate(tabs, 1))
        cards = "".join(
            f'\n                <a class="panel p{i}" href="{href}"><span class="panel-fig">{svg}</span><span class="panel-body"><span class="panel-title">{e(title)}</span>'
            f'<span class="panel-text">{e(text)}</span><span class="panel-link">Open the page</span></span></a>'
            for i, (href, _, svg, title, text) in enumerate(tabs, 1))
        panels = f"""            <div class="explore" id="explore">
                {inputs}
                <div class="explore-head"><span class="explore-label">Explore</span><div class="seg">{labels}</div></div>{cards}
            </div>
{EXPLORE_JS}"""
    stats += [(f"{n_regs:,}", "Registers"), (f"{n_defs:,}", "Definitions")]
    st = "".join(f'<div><dt>{e(l)}</dt><dd>{v}</dd></div>' for v, l in stats)
    return f"""    <section class="hero">
        <div class="container hero-grid">
            <div class="hero-text">
                <h2 class="hero-title">What have economists learned from <em>Danish registers</em>?</h2>
                <p class="hero-lead">{HOME_INTRO}</p>
                <dl class="stats">{st}</dl>
                <div class="qr"><img src="files/qr-beautiful-danish-data.svg" width="104" height="104" alt="QR code for zhurt0.github.io/beautiful-danish-data"><p>Scan to open this site on your phone</p></div>
            </div>
{panels}        </div>
    </section>
"""


# ---------- Sandbox: a made-up population in files shaped like the registers (made by sandbox/generate.py) ----------
_SB = ROOT / "data" / "sandbox.json"
SANDBOX = json.loads(_SB.read_text()) if _SB.exists() else None
if SANDBOX:   # Datamark is a site of its own in datamark/ (DM_PAGES); the field guide links to it once
    NAV_MAIN.append(("sandbox.html", SB_NAME_NAV))
SB_CODE = "https://github.com/Zhurt0/beautiful-danish-data/tree/main/sandbox"
# THE SWITCH. The version that can be downloaded and the day it came out. On the day of a release this line is the only one to change:
# it picks data/datamark-manifest-<version>.json, and with it every download, size, version number and date on the pages.
DM_OUT = ("1.2.0", "2026-12-29")
DM_BEFORE = "1.1.0"          # the version before the one that data/sandbox.json describes: registers and columns that its manifest lacks are marked as new
DM_FULL, DM_QUICK = (f"Datamark {DM_OUT[0].rsplit('.', 1)[0]}",) * 2, ("Datamark quick", "Datamark 快速版")   # the two versions, English and Chinese
DM_FULL_N, DM_QUICK_N = 100_000, 10_000


def _dm_json(path):
    f = ROOT / path
    return json.loads(f.read_text()) if f.exists() else None


DM = _dm_json(f"data/datamark-manifest-{DM_OUT[0]}.json")                     # package.py --page-copy: names, sizes and addresses of the downloads
DM_OLD = _dm_json(f"data/datamark-manifest-{DM_BEFORE}.json")
DM_CHECKS = _dm_json("data/datamark-checks.json")                             # release_counts.py: how many tests pass, and how much of the papers' code finds its files
SB_GEO = _dm_json("sandbox/geo_release.json")                                 # geo_check.py --release: the spread over Denmark
SB_DESIGNS = _dm_json("sandbox/loop/benchmarks/results/published.json")       # run.py --published, then figures.py: the four figures
SB_PLANT = _dm_json("sandbox/planted_100k/results.json")                      # the planted effect as judged and measured
SB_V, DM_AHEAD = "", False   # the version the pages describe, and whether it is still ahead of the one that can be downloaded
if SANDBOX:
    _v, _bad = SANDBOX["version"], []
    _num = lambda v: tuple(int(x) for x in v.split("-")[0].split("."))
    SB_V, DM_AHEAD = "{}.{}".format(*_num(_v)), _num(_v) > _num(DM_OUT[0])
    if not DM_AHEAD and _v != DM_OUT[0]:
        _bad.append(f"data/sandbox.json is of version {_v}, and the downloads are {DM_OUT[0]}")
    if (SANDBOX["start"], SANDBOX.get("is_planted")) != (DM_FULL_N, True):
        _bad.append(f"data/sandbox.json is not the full version of {DM_FULL_N:,} people with the planted effect")
    if not DM or DM["version"] != DM_OUT[0] or not {"100k", "10k"} <= set(DM["sizes"]):
        _bad.append(f"data/datamark-manifest-{DM_OUT[0]}.json is missing or not the manifest of both sizes of {DM_OUT[0]}")
    elif not DM["sizes"]["100k"]["is_planted"] or DM["sizes"]["10k"]["is_planted"] or not all(z["url"] for z in DM["files"] + DM["other_files"]):
        _bad.append(f"data/datamark-manifest-{DM_OUT[0]}.json: the full version must be planted, the quick one not, and every file must have an address")
    if not DM_OLD or not DM_CHECKS:
        _bad.append(f"data/datamark-manifest-{DM_BEFORE}.json or data/datamark-checks.json is missing")
    for _d, _f in ((SB_GEO, "sandbox/geo_release.json"), (SB_DESIGNS, "sandbox/loop/benchmarks/results/published.json")):
        _b = (_d or {}).get("build", {})
        if _b.get("version") not in ({_v, DM_OUT[0]} if DM_AHEAD else {_v}) or (_b.get("start"), _b.get("is_planted")) != (DM_FULL_N, True):
            _bad.append(f"{_f} is missing or was not made from the full version of {_v}")
    if _bad:
        raise SystemExit("The Datamark pages cannot be built (sandbox/README.md, \"Run it\"):\n  " + "\n  ".join(_bad))
# The people of the municipalities on 31 December 2008, counted from BEF200812. Count these, and SB_MOVED, again when the build changes.
SB_SMALL = {"largest": 9384, "median": 790, "under100": 3, "under500": 21, "Læsø": 38, "Fanø": 60, "Samsø": 76}
SB_MOVED = 92_501   # people whose KOM differs between two consecutive BEF files, BEF200712 to BEF202512, summed. The log's "moves" are only the yearly draw per household.
SB_GEO_REPORT = "https://github.com/Zhurt0/beautiful-danish-data/blob/main/sandbox/GEO_RESULTS.md"
SB_PLANT_REPORT = "https://github.com/Zhurt0/beautiful-danish-data/blob/main/sandbox/planted_100k/RESULTS.md"
SB_README = "https://github.com/Zhurt0/beautiful-danish-data/blob/main/sandbox/README.md"
SB_LIMITS = [
    "{n} registers so far. The hospital registers end in 2018, because they changed in 2019, and the housing census is there for one day, 31 December 2008.",
    "KOM and REG in BEF, KOM in BOL and PSOC_STATUS_KODE in IDAP are numbers in the Stata files here and text at Statistics Denmark. Convert them first, or code that runs here stops there.",
    "Some columns hold one value, such as KOERETOEJART in DMRB, because every vehicle here is a passenger car. They are there so that code runs. Nothing can be analysed with them, and code that forgets to choose looks right here and is wrong on the real data.",
    "Wealth around the purchase of a home cannot be studied: owners are picked partly by the real estate they have in later years, and the register of owners and the income file often disagree about who owns.",
    "Events in the new registers lead to nothing. A hospital stay, a diagnosis, a course or a prison term changes nobody's pay, work or benefits.",
    "Unemployment is laid over incomes that were drawn first. The totals follow the published tables, but a person's benefits do not always fit the unemployment.",
    "The files start in 2008. Many papers use earlier years, and registers that ended before then, such as FAIN.",
    "Some behaviour has no published table behind it and is set by hand, for example when young adults leave home and when couples move in together.",
]
# Limits that a register's own text in data/sandbox.json (sandbox/dictionary.py) does not say. sandbox/README.md, "Where it does not", has the numbers.
_HOME = "Do not study who becomes an owner, or wealth around the purchase or sale of a home: owners are picked partly by the real estate they have in later years, and the real estate in IND goes on and off from year to year."
_KOM = "{} is a number in the Stata files here, and papers' code treats it as text: convert it first."
_SENTENCED = "Do not study the age or sex of the people sentenced to prison: far too many are under 18 or women."
_FAMILIES = "Do not study types of family over time: single fathers are almost absent in 2008 and then grow in number for no real reason."
_FIRST = "Do not study firms over time: turnover falls to about a fifth when a firm gets its first employee"
_FIRMS = _FIRST + ", and in education it collapses from 2013 to 2014."
_BIRTHS = "Do not study the time between births: some brothers and sisters are born too close together."
SB_NOTES = {
    "BEF": "KOM and REG are numbers in the Stata files here and text at Statistics Denmark: convert them first. " + _FAMILIES,
    "IDAP": "PSOC_STATUS_KODE is a number in the Stata files here and text at Statistics Denmark: convert it first.",
    "BEFADR": "Homes that are let have no earlier tenants. " + _KOM.format("KOM"),
    "BEFBOP": "Nobody has an address before the one of 31 December 2007.",
    "FLYT": "Moves inside a municipality are far too few: only those of people who leave their parents or a partner.",
    "BOL": "KOM is a number in the Stata files here and text at Statistics Denmark: convert it first. Do not join the census with the wealth in IND: the two disagree about who owns.",
    "EJER": _HOME + " " + _KOM.format("KOM"), "EJVK": _HOME + " " + _KOM.format("KOM"), "FORMEJER": _HOME,
    "EJSA": "There are too few sales, and prices do not follow the size or the place of the home. " + _HOME + " " + _KOM.format("KOM_KD"),
    "FAIK": "Do not study who becomes an owner or a tenant: most changes of FAMBOLIGFORM are in families that did not move, and EJER picks owners partly by the real estate they have in later years. " + _FAMILIES,
    "FTBARN": _BIRTHS, "FTDB": _BIRTHS,
    "MFR": "Do not study care of newborns: children born much too early go home as others do.",
    "DAGI": "Who is in day care follows age and municipality and knows nothing else of the family.",
    "LPR_ADM": "Do not study death after a diagnosis: who lives and who dies was settled before.",
    "LPR_DIAG": "Codes have five characters here and five or more in the real files: test the beginning of a code.",
    "SSSY": "Do not study how long treatment lasts.",
    "PSYK_ADM": "Do not study who has which illness.",
    "PSYK_DIAG": "Do not study the finer codes.",
    "UDG": "Grades follow the parents' education much less than in Denmark.",
    "LON": "Do not compare the public with the private sector.",
    "LONN": "Do not compare the public with the private sector, and do not study bonuses, pensions or overtime.",
    "DREAM": "Do not study anything by month: a year's pay is spread evenly over the days of a job.",
    "FIRE": _FIRST + ".",
    "FIKS": _FIRMS + " The exports to countries outside the EU are goods only; the real box has more.",
    "FIRM": _FIRMS + " Accounts do not add up over time: do not build capital stocks or production functions on them.",
    "INPI": "Which kind of pension people pay into is made up.",
    "DMRB": "Who has a car follows sex, age and the first municipality, and no partner, child, wage or job.",
    "FORMBIL": "A car does not lose value here. A few are worth millions: use the median, not the mean.",
    "FATI": "An owner abroad changes nothing in the firm.", "IFATS": "An owner abroad changes nothing in the firm.",
    "VEUV": "AFSLUTN, how a course ended, is not here. SAS takes a missing column as empty, so code that keeps passed courses runs without an error and finds that nobody passed.",
    "KRAF": _SENTENCED, "KRIN": _SENTENCED,
    "KROF": "Do not count victims per case.",
    "VARK": "From 2017 on a firm's purchases follow its accounts at a fixed share: do not study how they change.",
    "FUI": "Use the weight, and mind -9999, which marks what was not asked.",
    "FUI_FORSK": "Use the weight, and mind -9999, which marks what was not asked.",
    "INDSLUT": "Do not study who uses the deduction.",
}
SB_PEOPLE = _dm_json("data/people.json")                                      # sandbox/people.py: three people followed across the registers
_SBU = ROOT / "sandbox" / "usage.json"
SB_USAGE = json.loads(_SBU.read_text()) if _SBU.exists() else None
# How the sandbox stands against real code (made by sandbox/loop): five papers' build code read line by line
_SBL = ROOT / "sandbox" / "loop"
SB_LOOP = None
if (_SBL / "scoreboard.json").exists() and (_SBL / "definitions_summary.json").exists():
    _b, _d = json.loads((_SBL / "scoreboard.json").read_text())["papers"], json.loads((_SBL / "definitions_summary.json").read_text())
    _r = [round(100 * v["pass_rate_of_register_statements"]) for v in _b.values()]
    SB_LOOP = {"papers": len(_b), "low": min(_r), "high": max(_r), "defs": _d["definitions"], "computes": _d["computes"],
               "conditions": sum(v["conditions"] for v in _b.values()), "alive": sum(v["conditions_alive"] for v in _b.values())}
SB_REPORT = "https://github.com/Zhurt0/beautiful-danish-data/blob/main/sandbox/loop/PHASE1.md"


def sb_bench_death():
    """The fifth figure, a parent's death after Jensen and Zhang (2026), when the results have it."""
    r = (SB_DESIGNS or {}).get("parental_death") or {}
    if "sons" not in r:
        return []
    hi = lambda v: ("more", "多") if v > 0 else ("less", "少")
    a, c = r["sons"]["after_less_before_share"], r["daughters"]["after_less_before_share"]
    size = lambda v: f"{100 * abs(v):.1f}%"
    return [("parental-death", "Earnings of sons and daughters around the death of a parent",
             zh_dyn("The death of a parent, after Jensen and Zhang (2026). Not planted. In the year of the death and the {w} after it, sons earn {a} {wa} and daughters {c} {wc} than in the {w} years before, next to people of the same sex and age who lose no parent until {w} years later (in per cent of earnings in the year before the death; standard errors {sa} and {sc} points). The design does not use the cause of death (in the files from version 1.1), so deaths of every cause count, not only the unexpected ones of the paper.",
                    {"w": r["window"], "a": size(a), "wa": hi(a)[0], "c": size(c), "wc": hi(c)[0], "sa": f"{100 * r['sons']['after_less_before_se_share']:.1f}", "sc": f"{100 * r['daughters']['after_less_before_se_share']:.1f}"},
                    {"wa": hi(a)[1], "wc": hi(c)[1]}))]


# The designs whose figures the page shows. The lost job and the top-tax threshold are still run and drawn (run.py,
# figures.py) but are left off the page for now.
SB_BENCH_SHOWN = ("child-penalty", "firm-movers", "parental-death")


def sb_bench():
    """The four figures: file, text for a screen reader, caption. The numbers are those of the build the figures were drawn from."""
    D = SB_DESIGNS
    p, m, l, x = D["child_penalty"], D["firm_movers"]["cells"], D["job_loss"]["earnings"], D["bunching"]
    k = p["t"].index(10)
    se = (p["women"]["alpha_se"][k] ** 2 + p["men"]["alpha_se"][k] ** 2) ** 0.5 / p["women"]["counterfactual"][k]
    pc = lambda v: f"{100 * v:.1f}%".replace("-", "−")
    up, down = m["1->4"]["change"], m["4->1"]["change"]
    if up * down <= 0 or abs(up - down) >= 0.005:
        raise SystemExit("published.json: the hourly wage no longer changes by the same amount on a move up and on a move down; write the firm-movers caption in sb_bench() again")
    rise, zh_rise = ("rises", "上升") if up > 0 else ("falls", "下降")
    hi = lambda v: ("higher", "高") if v > 0 else ("lower", "低")
    l0, l5 = l["delta_share"][5], l["delta_share"][10]
    size = lambda v: f"{100 * abs(v):.1f}%"
    return [
        ("child-penalty", "Earnings of mothers and fathers around the birth of a first child",
         zh_dyn("A first child. Planted, after Kleven, Landais and Søgaard (2019). Ten years on, the gap between fathers and mothers is {a} (standard error {se}).", {"a": pc(p["penalty_year_10"]), "se": f"{100 * se:.1f}"})),
        ("firm-movers", "Wages of people who change workplace, by the pay level of the workplace left and joined",
         zh_dyn("A new workplace. Not planted. The hourly wage {rise} by {a} on a move from the lowest-paid to the highest-paid quarter of workplaces, and {rise} by {b} on the opposite move too: here the direction of the move makes no difference.",
                {"rise": rise, "a": size(up), "b": size(down)}, {"rise": zh_rise})),
        ("job-loss", "Earnings and prescriptions around the loss of a long-held job",
         zh_dyn("A lost job. Not planted. Against the third year before the loss, earnings are {a} {w0} in the year of the loss and {b} {w5} five years later.",
                {"a": size(l0), "w0": hi(l0)[0], "b": size(l5), "w5": hi(l5)[0]}, {"w0": hi(l0)[1], "w5": hi(l5)[1]})),
        ("bunching", "Number of wage earners around the top-tax threshold",
         zh_dyn("The top-tax threshold. Not planted. The excess mass at the threshold is {b} (standard error {se}).", {"b": f"{x['b']:.2f}".replace("-", "−"), "se": f"{x['b_se']:.2f}"})),
    ] + sb_bench_death()




SB_NAME = "Datamark"   # the sandbox's own name, with a subtitle in English and in Danish
SB_TAG = "Code with agent. Test synthetically. Run at DST."   # the line under the name
# The picture at the top: one person in ten a point of light on a sunflower spiral, in order of birth, so the oldest sit in
# the middle and each year's newborns form the rim; with every person of the full version the disc would be solid. The
# number under it counts everybody (data-n). The years play once; a click plays them again.
SB_LIGHTS_JS = """    <script>
    (function () {
        var c = document.getElementById('sb-lights');
        if (!c || !c.getContext) return;
        var born = c.getAttribute('data-born'), gone = c.getAttribute('data-gone'), n = born.length, y0 = +c.getAttribute('data-y0');
        var year = document.getElementById('sb-lights-year'), count = document.getElementById('sb-lights-n');
        var people = c.getAttribute('data-n').split(','), last = people.length - 1;
        var ctx = c.getContext('2d'), timer = null, golden = Math.PI * (3 - Math.sqrt(5));
        function draw(t) {
            var size = c.width, mid = size / 2, R = mid - 16;
            ctx.clearRect(0, 0, size, size);
            for (var i = 0; i < n; i++) {
                var b = parseInt(born[i], 36), g = parseInt(gone[i], 36);
                if (b > t || (g && g <= t)) continue;
                var r = R * Math.sqrt((i + 0.5) / n), a = i * golden, fresh = b === t && t > 0;
                ctx.globalAlpha = fresh ? 1 : 0.35 + 0.5 * ((i * 7919) % 97) / 96;
                ctx.fillStyle = fresh ? '#E66A57' : i % 5 ? '#4967AA' : '#242E70';
                ctx.beginPath();
                ctx.arc(mid + r * Math.cos(a), mid + r * Math.sin(a), fresh ? 4.4 : 2.6, 0, 6.2832);
                ctx.fill();
            }
            year.textContent = y0 + t;
            count.textContent = (+people[t]).toLocaleString('en-US');
        }
        function play() {
            var t = 0;
            clearInterval(timer);
            draw(t);
            timer = setInterval(function () { t++; draw(t); if (t >= last) clearInterval(timer); }, 650);
        }
        var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        function start() { if (still) draw(last); else play(); }
        c.addEventListener('click', play);
        // the switch above the picture: the workflow or the population; the years play when the population is shown
        var town = c.closest('.sb-town'), buttons = town.querySelectorAll('.sb-switch button'), views = town.querySelectorAll('.sb-view');
        function show(v) {
            buttons.forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-v') === v ? 'true' : 'false'); });
            views.forEach(function (d) { d.hidden = d.getAttribute('data-v') !== v; });
            if (v === 'pop') start(); else clearInterval(timer);
        }
        buttons.forEach(function (b) { b.addEventListener('click', function () { show(b.getAttribute('data-v')); }); });
    })();
    </script>
"""
SB_AREA = {"000": "All Denmark", "1": "Capital", "2": "Metropolitan", "3": "Provincial", "4": "Commuter", "5": "Rural",
           "084": "Hovedstaden", "085": "Sjælland", "083": "Syddanmark", "082": "Midtjylland", "081": "Nordjylland"}
SB_PLOT = dict(W=340, H=176, L=34, R=12, T=10, B=22)   # the hover script below uses the same numbers
SB_DASH_JS = """    <script>
    (function () {
        var dash = document.getElementById('sb-dash');
        if (!dash) return;
        var L = %(L)d, R = %(R)d, T = %(T)d, B = %(B)d, W = %(W)d, H = %(H)d;
        var plots = Array.prototype.slice.call(dash.querySelectorAll('svg.sb-plot')).map(function (svg) {
            var box = svg.parentNode, q = function (c) { return box.querySelector(c); };
            return { svg: svg, s: svg.getAttribute('data-s').split(','), d: svg.getAttribute('data-d').split(','), lo: +svg.getAttribute('data-lo'), hi: +svg.getAttribute('data-hi'),
                     y0: +svg.getAttribute('data-y0'), i0: +svg.getAttribute('data-i0'), x: q('.sb-x'), ps: q('.sb-ps'), pd: q('.sb-pd'), yr: q('.sb-yr'), vs: q('.sb-vs'), vd: q('.sb-vd') };
        });
        function show(i) {
            plots.forEach(function (p) {
                var on = i !== null, k = on ? i : p.i0, n = p.s.length, x = L + k * (W - L - R) / (n - 1);
                var y = function (v) { return T + (H - T - B) * (1 - (v - p.lo) / (p.hi - p.lo)); };
                p.yr.textContent = p.y0 + k;
                p.vs.textContent = p.s[k] === '' ? '\u2013' : p.s[k];
                p.vd.textContent = p.d[k] === '' ? '\u2013' : p.d[k];
                p.x.style.display = on ? '' : 'none';
                p.x.setAttribute('x1', x); p.x.setAttribute('x2', x);
                [[p.ps, p.s[k]], [p.pd, p.d[k]]].forEach(function (m) {
                    m[0].style.display = on && m[1] !== '' ? '' : 'none';
                    if (m[1] !== '') { m[0].setAttribute('cx', x); m[0].setAttribute('cy', y(+m[1])); }
                });
            });
        }
        plots.forEach(function (p) {
            function at(ev) {
                var r = p.svg.getBoundingClientRect(), x = (ev.clientX - r.left) / r.width * W, n = p.s.length;
                show(Math.max(0, Math.min(n - 1, Math.round((x - L) / ((W - L - R) / (n - 1))))));
            }
            p.svg.addEventListener('pointermove', at);
            p.svg.addEventListener('pointerdown', at);
            p.svg.addEventListener('pointerleave', function () { show(null); });
        });
    })();
    </script>
""" % SB_PLOT


def sb_dashboard(S):
    """Small line charts, the sandbox next to Denmark, drawn once for the country, once for each group of municipalities and
    once for each region. Radio buttons pick the area (CSS only); the script adds a read-out of the year under the pointer."""
    D = S["dashboard"]
    years, n = D["years"], len(D["years"])
    W, H, L, R, T, B = (SB_PLOT[k] for k in "WHLRTB")
    sx = lambda i: L + i * (W - L - R) / (n - 1)
    fmt = lambda v: "" if v is None else f"{v:.1f}"
    cards = ""
    for c in D["charts"]:
        vals = [v for side in ("sandbox", "denmark") for a in c[side].values() for v in a if v is not None]
        lo, hi = (0 if c["id"] == "unemployment" else min(vals)), max(vals)
        step = next(s for s in (1, 2, 5, 10, 20, 50, 100) if (hi - lo) / s <= 4.5)
        lo, hi = math.floor(lo / step) * step, math.ceil(hi / step) * step
        sy = lambda v: T + (H - T - B) * (1 - (v - lo) / (hi - lo))
        grid = "".join(f'<line x1="{L}" y1="{sy(v):.1f}" x2="{W - R}" y2="{sy(v):.1f}" stroke="#dfecf2" stroke-width="1"/><text x="{L - 6}" y="{sy(v) + 3.5:.1f}" text-anchor="end">{v}</text>'
                       for v in range(lo, hi + 1, step))
        grid += "".join(f'<text x="{sx(i):.1f}" y="{H - 6}" text-anchor="middle">{y}</text>' for i, y in enumerate(years) if (y - years[0]) % 4 == 0)
        path = lambda vs: " ".join(f"{'M' if j == 0 else 'L'}{sx(i):.1f} {sy(v):.1f}" for j, (i, v) in enumerate((i, v) for i, v in enumerate(vs) if v is not None))
        blocks = ""
        for k, a in enumerate(D["areas"]):
            s, d = c["sandbox"][a["id"]], c["denmark"][a["id"]]
            i0 = max(i for i, v in enumerate(s) if v is not None)   # the read-out starts on the sandbox's last year
            blocks += (f'<div class="sb-a sb-a{k}"><p class="sb-read"><span class="sb-yr">{years[i0]}</span> <span class="sb-k sb-ks">Sandbox</span> <b class="sb-vs">{fmt(s[i0])}</b> '
                       f'<span class="sb-k sb-kd">Denmark</span> <b class="sb-vd">{fmt(d[i0])}</b></p>'
                       f'<svg class="sb-plot" viewBox="0 0 {W} {H}" role="img" aria-label="{e(c["title"])}: sandbox and Denmark by year" data-s="{",".join(map(fmt, s))}" data-d="{",".join(map(fmt, d))}" '
                       f'data-lo="{lo}" data-hi="{hi}" data-y0="{years[0]}" data-i0="{i0}">{grid}'
                       f'<line class="sb-x" x1="0" y1="{T}" x2="0" y2="{H - B}" stroke="#9fb4c2" stroke-width="1" style="display:none"/>'
                       f'<path d="{path(d)}" fill="none" stroke="#4a5672" stroke-width="1.5" stroke-dasharray="5 4" stroke-linecap="round" stroke-linejoin="round"/>'
                       f'<path d="{path(s)}" fill="none" stroke="{BLUE}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
                       f'<circle cx="{sx(i0):.1f}" cy="{sy(s[i0]):.1f}" r="4" fill="{BLUE}" stroke="#fff" stroke-width="2"/>'
                       f'<circle class="sb-pd" r="4" fill="#4a5672" stroke="#fff" stroke-width="2" style="display:none"/><circle class="sb-ps" r="4.5" fill="{BLUE}" stroke="#fff" stroke-width="2" style="display:none"/>'
                       f'</svg></div>')
        cards += f'                <div class="sb-card"><h3>{e(c["title"])} <span class="muted">{e(c["unit"])}</span></h3>{blocks}</div>\n'
    radios = "".join(f'<input type="radio" name="sb-area" id="sba{k}"{" checked" if k == 0 else ""}>' for k in range(len(D["areas"])))
    labels = lambda kinds: "".join(f'<label for="sba{k}">{SB_AREA[a["id"]]}</label>' for k, a in enumerate(D["areas"]) if a["kind"] in kinds)
    caps = ""
    for k, a in enumerate(D["areas"]):
        big = a["largest"] if a["municipalities"] <= 3 else a["largest"][:2]
        names = " and ".join([", ".join(big[:-1]), big[-1]]) if a["municipalities"] <= 3 else f'{big[0]}, {big[1]} and {a["municipalities"] - 2} more'
        what = f'All {a["municipalities"]} municipalities.' if a["id"] == "000" else f'{e(a["name"])}: {e(names)}.'
        caps += f'<p class="muted sb-cap sb-a sb-a{k}">{what} {a["people"]:,} of the sandbox\'s people lived there at the end of {years[-1]}.</p>'
    return f"""            <div class="sb-dash" id="sb-dash">
                {radios}
                <div class="sb-dash-head"><span class="explore-label">By type of municipality</span><div class="seg sb-seg">{labels(("country", "group"))}</div></div>
                <div class="sb-dash-head"><span class="explore-label">By region</span><div class="seg sb-seg">{labels(("region",))}</div></div>
                {caps}
                <div class="sb-grid">
{cards}                </div>
            </div>
"""


SB_GROUP10 = {"1": "Agriculture and fishing", "2": "Manufacturing and utilities", "3": "Construction", "4": "Trade and transport",
              "5": "Information and communication", "6": "Finance and insurance", "7": "Real estate", "8": "Business services",
              "9": "Public sector, education and health", "10": "Arts and other services"}   # Statistics Denmark's ten industry groups, shortened
SB_SIZE = {"1": "1 job", "2-4": "2 to 4", "5-9": "5 to 9", "10-19": "10 to 19", "20-49": "20 to 49", "50-99": "50 to 99", "130": "100 or more"}


def sb_firms(S):
    """Three cards of bars for the firm side: a bar for the sandbox and a tick for Denmark on the same scale,
    with both numbers written out, so every row can be read without the colours."""
    F = S["firms"]

    def card(title, unit, d, names, skip=()):
        rows = [r for r in d["rows"] if r["id"] not in skip]
        top = 1.08 * max(max(r["sandbox"], r["denmark"]) for r in rows)
        fmt = lambda v: f"{v:.1f}"
        body = "".join(f'<div class="sb-bar"><span class="sb-bar-l">{e(names[r["id"]])}</span><span class="sb-bar-t"><i class="sb-bar-s" style="width:{100 * r["sandbox"] / top:.1f}%"></i>'
                       f'<i class="sb-bar-d" style="left:{100 * r["denmark"] / top:.1f}%"></i></span><span class="sb-bar-v"><b>{fmt(r["sandbox"])}</b> {fmt(r["denmark"])}</span></div>' for r in rows)
        return (f'                <div class="sb-card"><h3>{e(title)} <span class="muted">{e(unit)}</span></h3>'
                f'<p class="sb-read"><span class="sb-yr">{d["year"]}</span> <span class="sb-k sb-kb">Sandbox</span> <span class="sb-k sb-kt">Denmark</span></p>'
                f'<div class="sb-bars">{body}</div></div>\n')

    cards = (card("Jobs by industry", "% of main jobs", F["industry"], SB_GROUP10)
             + card("Jobs by size of workplace", "% of jobs", F["size"], SB_SIZE)
             + card("Turnover per employee", "million kr.", F["turnover"], SB_GROUP10, skip=("9",)))
    return f"""    <section class="section" id="firms">
        <div class="container">
            <h2 class="section-title">Jobs, workplaces and firms</h2>
            <p class="blurb">Every job links a person to a workplace and a firm, in <code>IDAN</code>, <code>IDAS</code>, <code>FIRM</code> and, month by month, <code>BFL</code>. A bar is the sandbox, counted from its own files; the tick is Denmark, from Statistics Denmark's published tables.</p>
            <div class="sb-grid">
{cards}            </div>
            <p class="note">Turnover per full-time employee lies below Denmark's. One reason is size: firms with 100 or more full-time employees have 36% of all full-time employees here and 61% in Denmark (2021), and in manufacturing and transport such firms sell more per employee. Jobs by industry are main jobs at the end of November. Public sector, education and health are left out of the turnover chart, because the published turnover covers only the private firms there, and finance has no published turnover. Denmark's numbers are from StatBank tables LBESK20 (employees by industry), ERHV3A (jobs by size of workplace, all its years together) and GF3 (firms' turnover and full-time employees).</p>
        </div>
    </section>
"""


def dm_zip(size, group, fmt="stata"):
    """The manifest's entry of one download."""
    return next(z for z in DM["files"] if (z["size"], z["group"], z["format"]) == (size, group, fmt))


def dm_file(size, tag):
    """The manifest's entry of one of the files that are no zip."""
    return next(z for z in DM["other_files"] if z["size"] == size and z["name"].endswith(f"-{tag}.csv"))


def dm_mb(z):
    mb = z["bytes"] / 1e6
    if mb < 0.1:
        return f"{z['bytes'] / 1e3:.0f} KB"
    return f"{mb:,.0f} MB" if mb >= 10 else f"{max(mb, 0.1):.1f} MB"


def dm_button(size, group, en, zh):
    z = dm_zip(size, group)
    return f'<a class="dl-btn" href="{z["url"]}">' + zh_dyn("{what} for Stata ({mb})", {"what": en, "mb": dm_mb(z)}, {"what": zh}) + "</a>"


def dm_soon():
    """The line that says that the pages are ahead of the downloads; nothing once DM_OUT is the version they describe."""
    if not DM_AHEAD:
        return ""
    return f'<p class="blurb"><b>Datamark {SB_V} is not released yet. These pages describe it; the downloads are still those of {DM_OUT[0]}.</b></p>'


def dm_groups():
    """The groups of the downloads and their registers, from sandbox/package.py, so that a new register is on the pages as soon as it is packed."""
    spec = importlib.util.spec_from_file_location("package", ROOT / "sandbox" / "package.py")
    pack = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pack)
    groups = {g: [r for r in regs if r in SANDBOX["schema"]] for g, (_, regs) in pack.GROUPS.items()}
    left = set(SANDBOX["schema"]) - {r for regs in groups.values() for r in regs}
    if left:
        raise SystemExit(f"sandbox/package.py has no group for {sorted(left)}")
    return {g: regs for g, regs in groups.items() if regs}


def dm_title(group):
    return "Pay statistics" if group == "earnings" else group.replace("-", " ").capitalize()   # "Earnings" is a variable of papers, with a Chinese word of its own


def sb_new():
    """What the version adds, by group, how far it is from Denmark, and the two downloads that hold no people. Before the release the section of the version that can be downloaded follows."""
    day, C, old = date.fromisoformat(DM_OUT[1]), DM_CHECKS, DM_OLD["registers"]
    codes = lambda names: " ".join(f"<code>{x}</code>" for x in names)
    new = {g: [r for r in regs if r not in old] for g, regs in dm_groups().items()}
    rows = "".join(f"<tr><td>{dm_title(g)}</td><td>{codes(regs)}</td></tr>\n" for g, regs in new.items() if regs)
    more = {r: [v[0] for v in SANDBOX["schema"][r]["vars"] if v[0] not in old[r]["variables"]] for r in old}
    cols = [(r, vs) for r, vs in more.items() if vs]
    first = zh_dyn("{n} registers are new{on}; the page <a href=\"files.html#files\">Registers</a> says what each one holds. New columns: {cols}. No value of {before} changed.",
                   {"n": sum(map(len, new.values())), "before": DM_BEFORE.rsplit(".", 1)[0], "on": "" if DM_AHEAD else f" in version {DM_OUT[0]}, released on {day.day} {day:%B} {day.year}",
                    "cols": "; ".join(f"{codes(vs)} in <code>{r}</code>" for r, vs in cols)},
                   {"on": "" if DM_AHEAD else f"（版本 {DM_OUT[0]}，发布于 {day.year} 年 {day.month} 月 {day.day} 日）", "cols": "；".join(f"<code>{r}</code> 的 {codes(vs)}" for r, vs in cols)})
    tests, care = ([sum(x[k] for x in C[part].values()) for k in (0, 1)] for part in ("tests", "tests_health"))
    tools, tables = (next(z for z in DM["common_files"] if z["name"].endswith(f"-{t}.zip")) for t in ("tools", "education-tables"))
    older = ("list the names that older code uses", "列出旧代码使用的名称") if DM_AHEAD else ("write the files under the names that older code opens", "按旧代码打开的文件名写出文件")   # the tools of 1.1 have only the list
    return f"""    <section class="section" id="new">
        <div class="container">
            <h2 class="section-title">New in {SB_V}</h2>
            {dm_soon()}
            <p class="blurb">{first}</p>
            <div class="table-wrap">
            <table class="sb-fit">
                <thead><tr><th>Group</th><th>New registers</th></tr></thead>
                <tbody>{rows}</tbody>
            </table>
            </div>
            <p class="blurb">The names, codes, keys and dates follow the documentation where there is any; some are read from papers' code or not verified, and the page <a href="files.html#files">Registers</a> says which. Many published levels are missed: {tests[0]:,} of {tests[1]:,} tests against published numbers pass, and {care[0]} of {care[1]} for hospitals and health insurance. So use {SB_V} to write code, not to learn numbers. Wealth around the purchase of a home cannot be studied, and no paper's code runs from start to end.</p>
            <h3 class="sb-h3">Tools and education tables</h3>
            <p class="blurb">{zh_dyn('Two more downloads hold no people and serve both versions. The <a href="{a}">tools</a> ({ma}) stack the yearly files in Stata and R, read the CSV files into SAS, and {older}. The SAS programs have not been run in SAS. The <a href="{b}">education tables</a> ({mb}) give title, level, field and months of schooling for every Danish education code, as Stata and CSV files (source: Statistics Denmark, own processing).',
                                     {"a": tools["url"], "ma": dm_mb(tools), "b": tables["url"], "mb": dm_mb(tables), "older": older[0]}, {"older": older[1]})}</p>
        </div>
    </section>
""" + (sb_new_out(day) if DM_AHEAD else "")


def sb_new_out(day):
    """What 1.1, still the version to download, added. Shown until DM_OUT is 1.2.0; delete it then."""
    first = zh_dyn("Version {v}, released on {on}, is still the one to download. Three registers were new in it: causes of death (<code>DODSAASG</code>), children and their parents (<code>FTBARN</code>) and origin (<code>IEPE</code>). Ten job variables, such as work experience and year of hiring, stand at the end of <code>IDAN</code>, <code>IDAP</code> and <code>RAS</code>, and 25 income variables, such as kinds of pensions and benefits, at the end of <code>IND</code>. No value of 1.0 changed.",
                   {"v": DM_OUT[0], "on": f"{day.day} {day:%B} {day.year}"}, {"on": f"{day.year} 年 {day.month} 月 {day.day} 日"})
    # 25 of 141 and 42 of 45: sandbox/check_additions.py and check_deaths.py on the build of 1.1.0
    return f"""    <section class="section" id="new-1-1">
        <div class="container">
            <h2 class="section-title">New in 1.1</h2>
            <p class="blurb">{first}</p>
            <p class="blurb">The new variables have the right names, types and links, but their levels are rough: of 141 tests against published numbers 25 pass, and for the causes of death 42 of 45. Use them to write code, not to learn about Denmark.</p>
        </div>
    </section>
"""


def dm_get():
    """The download at the top of the page: the full version for Stata, and the way to every other file."""
    z = dm_zip("100k", "all")
    what = zh_dyn("Download {what}", {"what": DM_FULL[0]}, {"what": DM_FULL[1]})
    return f"""<p class="dm-get"><a class="dm-get-btn" href="{z["url"]}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/></svg><span><b>{what}</b><small translate="no">Stata &middot; {dm_mb(z)}</small></span></a>
                <a class="dm-get-more" href="download.html">CSV and smaller files</a></p>"""


def sb_download():
    """Every download with its size, by group of registers, both versions."""
    def cell(size, g):
        return "<td>" + "<br>".join(f'<a href="{z["url"]}">{lab}</a> <span class="muted" style="white-space: nowrap">{dm_mb(z)}</span>' for lab, z in (("Stata", dm_zip(size, g)), ("CSV", dm_zip(size, g, "csv")))) + "</td>"
    rows = "".join(f'<tr><td style="white-space: normal">{e(d["what"])}</td><td>{" ".join(f"<code>{r}</code>" for r in d["registers"])}</td>{cell("100k", g)}{cell("10k", g)}</tr>\n' for g, d in DM["groups"].items())
    apart = [f"<code>{r}</code>" for d in DM["groups"].values() for r in d["registers"] if r not in dm_zip("100k", "all")["registers"]]   # too large for the zip of everything
    every = zh_dyn("<b>All of the above but {apart}</b>", {"apart": ", ".join(apart)}, {"apart": "、".join(apart)}) if apart else "<b>All of the above</b>"
    rows += f'<tr><td>{every}</td><td></td>{cell("100k", "all")}{cell("10k", "all")}</tr>'
    base = DM["files"][0]["url"].rsplit("/", 1)[0]
    more = zh_dyn('The answer to the planted effect is kept apart: <a href="{key}">for each mother and year</a> ({mb}) and <a href="{sum}">summed up</a>. For scripts and AI assistants, <a href="{base}/manifest.json">manifest.json</a> lists what is in every file; <a href="{base}/SHA256SUMS">SHA256SUMS</a> has the checksums.',
                  {"key": dm_file("100k", "answer-key")["url"], "mb": dm_mb(dm_file("100k", "answer-key")), "sum": dm_file("100k", "planted_child_penalty")["url"], "base": base})
    k = next(x for x in SANDBOX["planted"]["effects"] if x["parameter"] == "kappa")
    by_t = {r["event_time"]: r for r in SB_PLANT["corrections_after_review"]["the_plant_moves_wages_among_women"]["by_event_time"]}
    key = zh_dyn('In the file by mother and year, <code>LOENMV_13</code> is what she earns and <code>LOENMV_13_WITHOUT_HER_LOAD</code> what she would earn if she alone did not carry the effect. The gap of {gap}% in the summary is for mothers with a first birth in {b0} to {b1}, {t} years on. It is not the {less}% in the <a href="https://github.com/Zhurt0/beautiful-danish-data/blob/main/sandbox/README.md#what-is-planted" target="_blank" rel="noopener">README</a>, which compares with a population where no mother carries the effect.',
                 {"gap": f"{100 * k['value_reached']:.1f}", "b0": k["sample"]["first_births"][0], "b1": k["sample"]["first_births"][1], "t": k["sample"]["event_time"], "less": f"{-by_t[10]['percent']:.1f}"})
    sizes = zh_dyn("There are two versions: {full}, with {n_full} people and one <a href=\"https://github.com/Zhurt0/beautiful-danish-data/blob/main/sandbox/README.md#what-is-planted\" target=\"_blank\" rel=\"noopener\">planted effect</a>, and {quick}, with {n_quick} people and nothing planted, for a fast first run. The files have the same names and variables, but the people are others: never combine the two.",
                   {"full": DM_FULL[0], "n_full": f"{DM_FULL_N:,}", "quick": DM_QUICK[0], "n_quick": f"{DM_QUICK_N:,}"}, {"full": DM_FULL[1], "quick": DM_QUICK[1]})
    return f"""    <section class="section" id="download">
        <div class="container">
            <h2 class="section-title">Download</h2>
            <p class="blurb">{sizes}</p>
            <p class="blurb">Fetch only the registers you need. Every group needs the first one, the population, to add age, sex, municipality or family. Each zip unpacks into a folder of its own; put the files you use together in one folder. The CSV files do not say which version they are, so keep the two versions in separate folders.</p>
            <div class="table-wrap">
            <table class="sb-fit sb-dl">
                <thead><tr><th>Group</th><th>Registers</th><th>{DM_FULL[0]}</th><th>Datamark quick</th></tr></thead>
                <tbody>{rows}</tbody>
            </table>
            </div>
            <p class="note">{more}</p>
            <p class="note">{key}</p>
        </div>
    </section>
"""


PP_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
PP_WHO = {"child": "The child", "mother": "The mother", "father": "The father", "mother father": "Both parents", "graduate": "The graduate", "workplace": "The workplace",
          "firm": "The firm", "pensioner": "The pensioner", "spouse": "The spouse"}
PP_LEVEL_ZH = {"Primary school": "基础教育", "Upper secondary": "高中", "Vocational": "职业教育", "Short higher education": "短期高等教育", "Professional bachelor": "专业学士",
               "Bachelor": "学士", "Master": "硕士", "PhD": "博士"}
PP_MEANS_ZH = {"married couple": "已婚夫妇", "couple with a joint child": "有共同子女的同居伴侣", "other couple living together": "其他同居伴侣", "single": "单身",
               "unemployed": "失业", "employee": "雇员", "old-age pension": "老年养老金",
               "lives with a single mother": "与单身母亲同住", "lives with the mother, who has a new partner": "与有新伴侣的母亲同住",
               "lives with a single father": "与单身父亲同住", "lives with the father, who has a new partner": "与有新伴侣的父亲同住", "does not live with a parent": "不与父母同住"}


def pp_day(d):
    """A date of the files in words, English and Chinese: a day, or a month for 2015-07."""
    y, m, day = (d.split("-") + [""])[:3]
    return (f"{int(day)} {PP_MONTHS[int(m) - 1]} {y}", f"{y} 年 {int(m)} 月 {int(day)} 日") if day else (f"{PP_MONTHS[int(m) - 1]} {y}", f"{y} 年 {int(m)} 月")


def pp_list(items, zh=False):
    return ("、".join(items[:-1]) + " 和 " + items[-1] if zh else ", ".join(items[:-1]) + " and " + items[-1]) if len(items) > 1 else items[0]


def pp_bio(p):
    """The biography of one of the three people, written from data/people.json: every number, date, code and place is a fact read from the files."""
    F = {k: v["value"] for k, v in p["facts"].items()}
    kr = lambda v: f"{v:,}"
    name = e                                              # place names stay as they are; no translate="no" here: zh_page takes such an element out before it looks up the paragraph
    da = lambda t: f'<span lang="da">{e(t)}</span>'
    en, zh = {}, {}

    def put(k, a, z=None):
        en[k] = a
        if z is not None:
            zh[k] = z

    def day(k, d):
        put(k, *pp_day(d))

    if p["key"] == "child":
        put("sex", *{1: ("boy", "男孩"), 2: ("girl", "女孩")}[F["sex"]])
        day("born", F["born"]); put("kom", name(F["kom_birth_name"]))
        put("couple", F["family_type_before_means"], PP_MEANS_ZH[F["family_type_before_means"]])
        for k in ("mother_age", "father_age", "parents_from", "year_before", "birth_year", "fixed_exams", "mean_grade", "school_year"):
            put(k, str(F[k]))
        put("class_year", str(int(F["class_year"])))
        for k in ("mother_wages_before", "father_wages_before", "mother_wages_birth", "father_wages_birth"):
            put(k, kr(F[k]))
        path = " → ".join(name(n) for n in F["path_names"])
        if len(F["path"]) == 1:
            put("moves", "", "")
        elif F["together_before"]:
            put("moves", f" ({path})", f"（{path}）")
        else:
            put("moves", f" (the mother: {path})", f"（母亲：{path}）")
        a, z = [], []
        if F["siblings"] == 1:
            a.append(f"then one more child follows in {F['last_sibling']}"); z.append(f"{F['last_sibling']} 年家里又添了一个孩子")
        elif F["siblings"]:
            a.append(f"then {({2: 'two', 3: 'three', 4: 'four'}.get(F['siblings'], F['siblings']))} more children follow by {F['last_sibling']}"); z.append(f"到 {F['last_sibling']} 年家里又添了 {F['siblings']} 个孩子")
        if F["leaves_both"]:
            fm_en, fm_zh = F["fm_then_means"], PP_MEANS_ZH[F["fm_then_means"]]
            divorce = F["parents_civst_then"] == "F" and F["parents_civ_date"][:4] == str(F["leaves_both"])
            if divorce:
                d_en, d_zh = pp_day(F["parents_civ_date"])
                a.append(f"the parents divorce on {d_en}"); z.append(f"父母于 {d_zh}离婚")
            a.append(("" if divorce else f"from {F['leaves_both']} ") + f"<code>FM_MARK</code> {'then ' if divorce else ''}says the child {fm_en}")
            z.append(("此后" if divorce else f"从 {F['leaves_both']} 年起") + f" <code>FM_MARK</code> 显示孩子{fm_zh}")
        else:
            a.append(f"the child lives with both parents through {F['last_year']}"); z.append(f"直到 {F['last_year']} 年孩子一直与父母双方同住")
        s_en = pp_list(a) if len(a) < 3 else ", ".join(a[:-1]) + ", and " + a[-1]
        put("later", " " + s_en[0].upper() + s_en[1:] + ".", "，".join(z) + "。")
        day("rx", F["first_prescription"])
        day("done", F["school_done"])
        if F["next_code"]:
            put("next", f" and starts {da(F['next_title'])}", f"，接着开始读 {da(F['next_title'])}")
        else:
            put("next", "", "")
        return zh_dyn('The child is a {sex}, born on {born} in {kom}. <code>MOR_ID</code> and <code>FAR_ID</code> in <code>BEF</code> lead to the parents, a {couple} aged {mother_age} and {father_age} at the birth, in the files from {parents_from}{moves}. '
                      'In {year_before} the mother earns {mother_wages_before} kroner and the father {father_wages_before}; in the birth year she earns {mother_wages_birth} and he {father_wages_birth}. '
                      'This fall is no finding but the hand-set leave rule and, for her, the <a href="https://github.com/Zhurt0/beautiful-danish-data/blob/main/sandbox/README.md#what-is-planted" target="_blank" rel="noopener">planted child penalty</a>.{later} '
                      'The child redeems a first prescription on {rx}, sits {fixed_exams} fixed exams in {school_year} (mean {mean_grade}), finishes grade {class_year} on {done}{next}.', en, zh)
    if p["key"] == "graduate":
        put("sex", *{1: ("man", "男性"), 2: ("woman", "女性")}[F["sex"]])
        put("born", F["born"][:4]); day("degree", F["degree_date"])
        put("title", da(F["degree_title"])); put("level", F["degree_level"], PP_LEVEL_ZH[F["degree_level"]])
        for k in ("before_code", "degree_code", "age", "months_without_pay", "unemployed_share", "degree_year", "job_year", "ras_code", "workplace", "firm", "last_year", "years_after", "years_employee"):
            put(k, str(F[k]))
        for k in ("benefits", "first_wages", "last_wages"):
            put(k, kr(F[k]))
        day("from", F["no_pay_from"]); day("to", F["no_pay_to"]); day("start", F["job_start"])
        put("ras_means", F["ras_means"], PP_MEANS_ZH[F["ras_means"]])
        a, b = F["spell_first"], F["spell_last"]
        put("span", *((f"in {a}", f"{a} 年") if a == b else (f"in {a} and {b}", f"{a} 和 {b} 两年") if b == a + 1 else (f"from {a} to {b}", f"{a} 至 {b} 年")))
        put("kom", name(F["work_kom_name"]))
        if F["work_kom"] == F["home_kom"]:
            put("home", "where the graduate also lives", "毕业生也住在这个市镇")
        else:
            put("home", f"while the home is in {name(F['home_kom_name'])}", f"而住在 {name(F['home_kom_name'])}")
        return zh_dyn('The graduate is a {sex} born in {born}. On {degree}, <code>UDDA</code> moves the highest education from {before_code} to {degree_code}: {title}, level {level}. Then nobody pays wages for {months_without_pay} months. '
                      '<code>BFL</code> has no row from {from} to {to}, <code>IND</code> shows {benefits} kroner of benefits {span}, <code>IDAP</code> counts {unemployed_share} thousandths of {degree_year} as unemployment, '
                      'and <code>RAS</code> has status {ras_code} ({ras_means}) at the end of November {degree_year}. The job starts on {start}, at workplace {workplace} in {kom} (firm {firm}), {home}. '
                      'Wages are {first_wages} kroner in {job_year} and {last_wages} in {last_year}; <code>AKM</code> has employee as the main status in {years_employee} of these {years_after} years.', en, zh)
    put("sex", *{1: ("man", "男性"), 2: ("woman", "女性")}[F["sex"]])
    day("born", F["born"]); day("last_pay", F["last_pay"])
    put("title", da(F["education_title"]))
    for k in ("first_year", "last_work_year", "retires", "age", "workplaces", "akm_before", "akm_then", "ras_then", "schemes"):
        put(k, str(F[k]))
    for k in ("last_wages", "public_pension", "private_pension", "disposable_before", "disposable_then", "pension_wealth"):
        put(k, kr(F[k]))
    put("akm_before_means", F["akm_before_means"], PP_MEANS_ZH[F["akm_before_means"]]); put("akm_then_means", F["akm_then_means"], PP_MEANS_ZH[F["akm_then_means"]])
    put("ras_then_means", F["ras_then_means"], PP_MEANS_ZH[F["ras_then_means"]])
    put("stop", *(("wages stop", "工资停发") if F["wages_then"] == 0 else (f"wages fall to {kr(F['wages_then'])} kroner", f"工资降到 {kr(F['wages_then'])} 克朗")))
    a, z = "", ""
    if len(F["moves"]) == 1:
        (m0, m1), y = F["move_names"][0], F["moves"][0][2]
        a += f" The home moves from {name(m0)} to {name(m1)} in {y}."; z += f"{y} 年从 {name(m0)} 搬到 {name(m1)}。"
    elif F["moves"]:
        (m0, m1), y = F["move_names"][-1], F["moves"][-1][2]
        a += f" The home moves {len(F['moves'])} times, last to {name(m1)} in {y}."; z += f"共搬家 {len(F['moves'])} 次，最后一次是 {y} 年搬到 {name(m1)}。"
    if F["widowed"]:
        d_en, d_zh = pp_day(F["widowed"])
        same = F["spouse_died"] == F["widowed"]
        a += f" <code>CIVST</code> turns to E, widowed, on {d_en}" + (", the day the spouse dies in <code>DOD</code>." if same else ".")
        z += f"{d_zh}，<code>CIVST</code> 变为 E（丧偶）" + ("，<code>DOD</code> 记录的配偶死亡日期正是这一天。" if same else "。")
    put("events", a, z)
    return zh_dyn('The pensioner, a {sex} born on {born}, has the education {title} in <code>UDDA</code>. <code>AKM</code> says employee in every year from {first_year} to {last_work_year}, at {workplaces} workplaces in <code>IDAN</code>; '
                  'wages are {last_wages} kroner in {last_work_year}. In {retires}, the year of turning {age}, {stop}: the last day with pay in <code>BFL</code> is {last_pay}. '
                  '<code>IND</code> then shows {public_pension} kroner of public pension and {private_pension} of private pension, and disposable income goes from {disposable_before} to {disposable_then} kroner. '
                  '<code>AKM</code> changes from {akm_before} ({akm_before_means}) to {akm_then} ({akm_then_means}) and <code>RAS</code> has {ras_then} ({ras_then_means}) in November. '
                  '<code>PENSFORM</code> lists {schemes} schemes at the end of {retires}, worth {pension_wealth} kroner before tax.{events}', en, zh)


def pp_how(p, P):
    """One line on how the person was chosen and where to find them in the downloads."""
    F, R = {k: v["value"] for k, v in p["facts"].items()}, p["rule"]
    regs = [f"<code>{r}</code>" for r in p["registers"] if r not in ("IDAS", "FIRM", "DOD")]
    en = {"n": f"{R['fits']:,}", "pnr": p["PNR"], "regs": pp_list(regs)}
    zh = {"regs": pp_list(regs, zh=True)}
    if p["key"] == "child":
        en.update(born=F["birth_year"], before=F["year_before"], mother=F["mother"], father=F["father"])
        return zh_dyn('Chosen as the one closest to the middle, in the age of the mother at the birth and the wages of each parent in {before}, of {n} children born in {born} who are the first child of both parents, live with both at the end of that year, '
                      'have school grades, and whose parents are in every file and both earned wages in {before}. '
                      'To find the family in the downloads, keep <code>PNR</code> {pnr} (child), {mother} (mother) and {father} (father) in {regs}.', en, zh)
    if p["key"] == "graduate":
        g0, g1 = P["rule_years"]["graduate"]
        seen = [str(m) for m in R["months_seen"]]
        en.update(g0=g0, g1=g1, run=P["rule_years"]["run"], months=pp_list(seen), lbnr=F["workplace_serial"], cvr=F["firm"])
        zh.update(months=pp_list(seen, zh=True))
        jan = (" Their spells last {months} months: in these files a job after such a spell starts in January.", "这些人没有工资的时间分别为 {months} 个月：在这些文件里，这样一段空档之后的工作都从 1 月开始。") if R["job_starts_in_month"] == [1] else \
              (" Their spells last {months} months.", "这些人没有工资的时间分别为 {months} 个月。")
        en["jan"], zh["jan"] = jan[0].format(**en), jan[1].format(**{**en, **zh})
        return zh_dyn('Chosen as the one closest to the middle, in months without pay, wages in the first year of the job and age, of {n} people who finished a vocational or higher education in {g0} to {g1} as students, had no pay in that year, '
                      'were registered as unemployed in every year until a job, and then had pay in at least {run} months in a row.{jan} '
                      'To find this person in the downloads, keep <code>PNR</code> {pnr} in {regs}; the workplace is <code>LBNR</code> {lbnr} in <code>IDAS</code>, the firm <code>CVRNR</code> {cvr} in <code>FIRM</code>.', en, zh)
    r0, r1 = P["rule_years"]["pensioner"]
    en.update(y0=F["first_year"], r0=r0, r1=r1)
    sp = next((x["PNR"] for x in p["relatives"] if x["role"] == "spouse"), None)
    en["spouse"], zh["spouse"] = (f"; the spouse is {sp}, also in <code>DOD</code>", f"；配偶是 {sp}，在 <code>DOD</code> 里也有记录") if sp and F["spouse_died"] else ("", "")
    return zh_dyn('Chosen as the one closest to the middle, in age in the year the pension begins, wages the year before, and public and private pension the year after, of {n} people who are employees in <code>AKM</code> in every year from {y0} '
                  'until old-age pension begins in a year from {r0} to {r1}, have no wages afterwards and make the same change in <code>RAS</code>. '
                  'To find this person in the downloads, keep <code>PNR</code> {pnr} in {regs}{spouse}.', en, zh)


def pp_table(p, last_year):
    """The timeline of one person: only what changes."""
    name = lambda n: f'<span translate="no">{e(n)}</span>'

    def value(v, r, when=None):
        if v is None:
            return '<td><span class="muted">no row</span></td>'
        if v == "":
            return '<td><span class="muted">empty</span></td>'
        w = f' <span class="muted">({when})</span>' if when else ""
        if r["kind"] in ("amount", "count"):
            return f'<td class="num">{int(v):,}{w}</td>'
        return f"<td>{v}{w}</td>" if r["kind"] in ("date", "mean") else f"<td><code>{v}</code>{w}</td>"

    def meaning(v, m, level, r):
        if not m:
            return ""
        if r["variable"] in ("KOM",):
            return name(m)
        if r["variable"] in ("HFAUDD", "UDD"):
            return f'<span lang="da" translate="no">{e(m)}</span> <span class="pp-l">{e(level)}</span>'
        if r["variable"] == "SSKTYPKOD":   # several types of company: a code and its meaning each
            return ", ".join(f"<code>{c}</code> <span{' translate=\"no\"' if t == 'ATP' else ''}>{e(t)}</span>" for c, t in (x.split(" ", 1) for x in m.split("; ")))
        return f"<span>{e(m)}</span>"

    rows = ""
    for r in p["timeline"]:
        a, b = meaning(r["from"], r["from_means"], r.get("from_level"), r), meaning(r["to"], r["to_means"], r.get("to_level"), r)
        n = r.get("note") or {}
        if n.get("key") == "same_meaning":
            a = ""
        elif a and not b:
            b = "<span>none</span>"
        what = f'<span{" class=\"pp-k\"" if b else ""}>{e(r["what"])}</span>' + (f" {a} → {b}" if a else f" {b}" if b else "")
        note = {
            "same_meaning": lambda: "the same as before, under the code used from BEF201512 on",
            "rx": lambda: zh_dyn("ATC code {atc}; {n} prescriptions by the end of {y}", {"atc": n["atc"], "n": n["n"], "y": last_year}),
            "first_pay": lambda: zh_dyn("at workplace {arbnr} in {kom}", {"arbnr": n["ARBNR"], "kom": n["kom_name"]}),
            "grade_rows": lambda: zh_dyn("rows of that school year: {n}", {"n": n["n"]}),
            "grades": lambda: zh_dyn("{n} exams; the school year has {rows} rows in the file", {"n": n["n"], "rows": n["rows"]}),
            "institution": lambda: zh_dyn("at institution {inst}", {"inst": n["IGINSTNR"]}),
            "gap": lambda: zh_dyn("{m} months after the degree; no row in BFL since {d}", {"m": n["months"], "d": n["last_before"]}) if n["last_before"] else zh_dyn("{m} months after the degree; no row in BFL before it", {"m": n["months"]}),
            "job": lambda: zh_dyn("firm {cvr}, serial number of the workplace {lbnr}, {days} days in the job in the year", {"cvr": n["CVRNR"], "lbnr": n["LBNR"], "days": n["days"]}),
            "home": lambda: zh_dyn("the home is in {kom} (BEF.KOM {code})", {"kom": n["kom_name"], "code": n["KOM"]}),
            "last_pay": lambda: zh_dyn("at workplace {arbnr}; no row in BFL after that", {"arbnr": n["ARBNR"]}),
            "first_file": lambda: "the first file of this register",
            "new_number": lambda: "the same scheme under a new number, which a share of contracts get every year",
        }.get(n.get("key"))
        if note:
            what += f'<br><span class="muted">{e(note())}</span>'
        rows += (f'<tr><td>{r["when"]}</td><td>{PP_WHO[" ".join(r["who"])]}</td><td><code>{r["register"]}</code></td><td><code>{r["variable"]}</code></td>'
                 f'{value(r["from"], r, r.get("from_when"))}{value(r["to"], r)}<td>{what}</td></tr>\n                    ')
    return f"""                <details class="sb-more sb-rows">
                <summary>What changes, row by row</summary>
                <div class="table-wrap">
                <table class="sb-table sb-tl">
                    <thead><tr><th>When</th><th>Who</th><th>Register</th><th>Variable</th><th>From</th><th>To</th><th>What it means</th></tr></thead>
                    <tbody>
                    {rows.rstrip()}
                    </tbody>
                </table>
                </div>
                </details>
"""


def sb_people(S, six):
    """Three people followed from register to register (data/people.json, made by sandbox/people.py), and below them the six lives year by year."""
    P = SB_PEOPLE
    if not P or P["people_at_start"] != S["start"] or P["years"] != S["years"]:
        raise SystemExit("data/people.json is missing or not made from this build: run sandbox/people.py")
    out = ""
    for p in P["people"]:
        out += f"""            <div class="sb-person" id="person-{p["key"]}">
                <h3 class="sb-h3">{e(p["label"])} <code>{p["PNR"]}</code></h3>
                <p class="blurb">{pp_bio(p)}</p>
{pp_table(p, P["years"][1])}                <p class="note">{pp_how(p, P)}</p>
            </div>
"""
    return f"""    <section class="section" id="people">
        <div class="container">
            <h2 class="section-title">Three people</h2>
            <p class="blurb">Three of the made-up people of {DM_FULL[0]}, each picked by a fixed rule as the most typical of a kind. The same person can be followed from register to register by <code>PNR</code>, which is the point of register data. The table under each lists only what changes: a dated row comes from a date in the files, a row with a year from the file of that year.</p>
{out}{six}        </div>
    </section>
"""


def sb_places():
    """How the people are spread over the 98 municipalities, what the smallest ones hold, and what is not as in Denmark."""
    v = {(r["id"], r["year"]): r for r in SB_GEO["rows"]}   # the jobs of "2025" are those of November 2023, the last year of IDAS
    n, t = SB_SMALL, SB_GEO["summary"]
    other = sorted({r["id"] for r in SB_GEO["rows"] if r["verdict"] == "miss"} - {"work_pairs_filled", "origin_level"})
    if other:
        raise SystemExit(f"sandbox/geo_release.json has misses the page does not name: {other}; write them into sb_places() first")
    out_, pairs, o0, o1 = v["work_outside_kom", 2025], v["work_pairs_filled", 2025], v["origin_level", 2008], v["origin_level", 2025]
    return f"""    <section class="section" id="places">
        <div class="container">
            <h2 class="section-title">Spread over Denmark</h2>
            <p class="blurb">One made-up person stands for about 55 residents. Every municipality gets its published share of people of each age, and people move and travel to work between municipalities as the published tables say: in {out_['data_year']}, {out_['sandbox']:.1f}% of those with a job worked outside the municipality they live in, against {out_['published']:.1f}% in Denmark. Of {sum(t.values())} values tested against limits fixed before the first build, {t['pass']} pass and {t['miss']} miss; the misses are the first two points below. The <a href="{SB_GEO_REPORT}" target="_blank" rel="noopener">report</a> on GitHub was made before the effect was planted.</p>
            <p class="blurb">Some municipalities have very few people. At the end of 2008 Copenhagen has {n['largest']:,} and the median municipality {n['median']}; {n['under500']} have fewer than 500 and {n['under100']} fewer than 100: Læsø {n['Læsø']}, Fanø {n['Fanø']} and Samsø {n['Samsø']}. Use the small ones to test that your code runs. A number computed for one of them means nothing. In the quick version they are ten times smaller, and Læsø is empty in 2020 and 2021.</p>
            <h3 class="sb-h3">What will not be as in Denmark</h3>
            <ul class="sb-limits">
                <li>Flows between two municipalities. Most pairs of a home and a work municipality are empty: {pairs['sandbox']:,.0f} of 9,506 have a commuter in {pairs['data_year']}, against {pairs['published']:,.0f} in Denmark.</li>
                <li>Migration. Nobody immigrates or emigrates, so the population does not grow and grows older than Denmark&#x27;s. Immigrants and descendants fall from {o0['sandbox']:.1f}% in 2008 to {o1['sandbox']:.1f}% in 2025, while in Denmark they rise from {o0['published']:.1f}% to {o1['published']:.1f}%.</li>
                <li>Local character. The industry of a workplace is drawn for the whole country, and every municipality has two made-up institutions at each level of education, whatever its size.</li>
                <li>Families and places. A move does not take account of relatives, so families drift apart over the years. An address is only a number: there are no roads, parishes or neighbours.</li>
            </ul>
        </div>
    </section>
"""


def sb_vars(variables):
    """The variables of a register: name, Statistics Denmark's label, text, and whether the row stands for a run of five or more that differ only in a number, such as the months of DREAM."""
    same = lambda v: tuple(re.sub(r"\d+", "#", x) for x in (v[0], v[2]))
    for _, run in groupby(variables, key=same):
        run = list(run)
        if len(run) < 5:
            yield from ((*v[:3], False) for v in run)
        else:
            yield f"{run[0][0]} ... {run[-1][0]}", run[0][1], run[0][2], True


def sb_var_row(name, label, what, is_run):
    """One variable as a row. A remark of ours inside a Danish label becomes English text, and **...** in a text becomes bold."""
    danish, remark, _ = label.partition(" (no label in Statistics Denmark's list)")
    lab = f'<td><span lang="da">{e(danish)}</span> <span class="muted">{e(remark.strip())}</span></td>' if remark else f'<td lang="da">{e(label)}</td>'
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", e(what))
    if is_run:
        text = f'<span>{text}</span> <span>This is the first column; each of the others is for the year or month in its own name.</span>'
    return f"<tr><td><code>{name}</code></td>{lab}<td>{text}</td></tr>"


def build_sandbox():
    S = SANDBOX
    y0, y1 = S["years"]
    sb_note = ('Births, deaths and marriages jump more from year to year than in Denmark, most in the smaller areas. Nobody moves in from abroad, so the sandbox grows older than Denmark, with fewer births and more deaths per 1,000 people in the later years. '
               'Employment is a job at the end of November or a firm of one\'s own. Unemployment is full-time unemployment, with people in activation counted, over the people in work and the unemployed. Both lines end in 2024, where the job file <code>IDAN</code> and the unemployment file <code>IDAP</code> end, as the real ones do.')
    out = head(
        f"{SB_NAME} | {SB_TAG}",
        f"{SB_NAME}: {S['start']:,} made-up people spread over all 98 Danish municipalities, in files shaped like Statistics Denmark's research registers, for writing the first version of code that will then run on the real data.",
        DM_DIR + "/", site=SB_NAME, body="dm",
    )
    out += dm_nav("sandbox.html")
    L = S["lights"]
    one_in = 10
    born, gone = L["born"][::one_in], L["gone"][::one_in]
    counts = ",".join(str(x) for x in [S["start"]] + [r["population"] for r in S["by_year"]])
    out += f"""    <section class="hero sb-hero">
        <div class="container hero-grid">
            <div class="hero-text intro">
                <h2 class="hero-title sb-name" translate="no"><em>{SB_NAME[:4]}</em>{SB_NAME[4:]}</h2>
                <p class="sb-sub">{e(SB_TAG)}</p>
                <p class="hero-lead"><b>Build and test Stata code with synthetic Danish registers before taking your code to Statistics Denmark</b> — on your own or with an AI coding agent. The real registers can only be opened on Statistics Denmark's research machines, so Datamark is {S['start']:,} made-up people, spread over all 98 Danish municipalities in proportion to the real population and living through {y0} to {y1}, written out as {len(S["schema"])} registers with the real dataset names, variable names and codes.</p>
                {dm_soon()}
                {dm_get()}
            </div>
            <div class="sb-town">
                <div class="sb-switch"><button type="button" data-v="flow" aria-pressed="true">Workflow</button><button type="button" data-v="pop" aria-pressed="false">Population</button></div>
                <div class="sb-view" data-v="flow">
                {workflow_ring()}
                </div>
                <div class="sb-view" data-v="pop" hidden>
                    <canvas id="sb-lights" width="1400" height="1400" role="img" aria-label="The people of the sandbox as points of light, year by year" title="Play again" data-born="{born}" data-gone="{gone}" data-n="{counts}" data-y0="{y0 - 1}"></canvas>
                    <p class="sb-town-read"><b id="sb-lights-year">{y1}</b> <span id="sb-lights-n">{S['by_year'][-1]['population']:,}</span> people</p>
                    <p class="sb-town-cap">Each light is a person, and one person in {one_in} is shown: the oldest in the middle, newborns at the rim. A light goes out when the person dies.</p>
                </div>
            </div>
        </div>
    </section>
{SB_LIGHTS_JS}"""
    # first what shows how good the files are: the sandbox next to Denmark (the dashboard), and jobs, workplaces and firms;
    # then the downloads
    out += f"""    <section class="section" id="fit">
        <div class="container">
            <h2 class="section-title">How close to Denmark</h2>
            <p class="blurb">Each chart shows the sandbox, counted from its own files, next to Denmark, from Statistics Denmark's published tables. Pick a type of municipality (Statistics Denmark's five groups, from urban to rural) or a region to split the country.</p>
{sb_dashboard(S)}            <p class="note">{sb_note}</p>
        </div>
    </section>
{SB_DASH_JS}"""
    designs = ""   # research designs run on the files: the first finds what is planted, the others have nothing to find
    if SB_LOOP:
        shown = [x for x in sb_bench() if x[0] in SB_BENCH_SHOWN]
        figs = "".join(f"""                <figure><a href="files/sandbox/benchmark-{k}.png"><img src="files/sandbox/benchmark-{k}.png" width="1170" height="754" loading="lazy" alt="{e(alt)}"></a><figcaption>{e(cap)}</figcaption></figure>
""" for k, alt, cap in shown)
        n_en, n_zh = {2: ("Two", "两"), 3: ("Three", "三"), 4: ("Four", "四"), 5: ("Five", "五")}[len(shown)]
        rest = {1: ("the other", "另外一个", "it shows", "它显示"), 2: ("the other two", "另外两个", "they show", "它们显示"), 3: ("the other three", "另外三个", "they show", "它们显示"),
                4: ("the other four", "另外四个", "they show", "它们显示")}[len(shown) - 1]
        ran = "Datamark " + SB_DESIGNS["build"]["version"].rsplit(".", 1)[0]
        d_title = zh_dyn("{n} designs, one planted effect", {"n": n_en}, {"n": n_zh})
        d_blurb = zh_dyn("{n} research designs from published papers were run on {full}. The first should find the effect that is planted. No effect has been built in for {rest}: what {show} is chance, or a side effect of the way the population is made.",
                         {"n": n_en, "full": ran, "rest": rest[0], "show": rest[2]}, {"n": n_zh, "rest": rest[1], "show": rest[3]})
        designs = f"""    <section class="section" id="designs">
        <div class="container">
            <h2 class="section-title">{d_title}</h2>
            <p class="blurb">{d_blurb}</p>
            <div class="sb-bench">
{figs}            </div>
        </div>
    </section>
"""
    out += sb_firms(S) + designs
    p_download = sb_download() + sb_new()
    # six lives, one table each
    sex = {1: "Man", 2: "Woman"}
    origin = {1: "Danish origin", 2: "Immigrant", 3: "Descendant"}
    kr = lambda v: "" if v is None else f"{v:,}"
    opts = "".join(f'<option value="{i}"{" selected" if i == 1 else ""}>{e(l["why"])}</option>' for i, l in enumerate(S["lives"]))   # start on an adult life
    lives = ""
    for i, l in enumerate(S["lives"]):
        who = [("PNR", f'<code>{l["PNR"]}</code>'), ("Sex", sex[l["KOEN"]]), ("Born", l["FOED_DAG"]), ("Origin", origin[l["IE_TYPE"]]), ("Own children", str(l["n_children"]))]
        if l["DODDATO"]:
            who.append(("Died", l["DODDATO"]))
        dl = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in who)
        edu = "".join(f"<li>{d[:4]}: <code>{c}</code> <span lang=\"da\">{e(t)}</span></li>" for d, c, t in l["edu"])
        body = "".join(
            f'<tr><td>{r["year"]}</td><td>{r["ALDER"]}</td><td><code>{r["KOM"]}</code> <span class="muted" translate="no">{e(r["kom_name"])}</span></td><td><code>{r["CIVST"]}</code></td>'
            f'<td>{r["FAMILIE_TYPE"]}</td><td>{r["PLADS"]}</td><td>{r["ANTBOERNF"]}</td><td>{r["HFAUDD"]}</td><td class="num">{kr(r["LOENMV_13"])}</td><td class="num">{kr(r["OFF_OVERFORSEL_13"])}</td><td class="num">{kr(r["DISPON_13"])}</td></tr>'
            for r in l["rows"])
        lives += f"""            <div class="sb-life" data-i="{i}">
                <h3>{e(l["why"])}</h3>
                <dl class="sb-who">{dl}</dl>
                {f'<ul class="sb-edu">{edu}</ul>' if edu else ''}
                <div class="table-wrap">
                <table class="sb-table">
                    <thead><tr><th>Year</th><th><code>ALDER</code></th><th><code>KOM</code></th><th><code>CIVST</code></th><th><code>FAMILIE_TYPE</code></th><th><code>PLADS</code></th><th><code>ANTBOERNF</code></th><th><code>HFAUDD</code></th><th><code>LOENMV_13</code></th><th><code>OFF_OVERFORSEL_13</code></th><th><code>DISPON_13</code></th></tr></thead>
                    <tbody>{body}</tbody>
                </table>
                </div>
            </div>
"""
    p_files = sb_places()
    # the six lives stay, folded under the three people: they show the other shape of the same data, one row per person and year
    p_files += sb_people(S, f"""            <details class="sb-more sb-six" id="lives">
                <summary>Six more people, year by year</summary>
                <p class="muted">Six of the people, as the registers see them: one row per year, with the population, education and income files joined on <code>PNR</code>.</p>
                <p><select id="sb-pick" class="net-input" aria-label="Choose a person">{opts}</select></p>
{lives}                <p class="note"><code>CIVST</code>: U never married, G married, F divorced, E widowed. <code>FAMILIE_TYPE</code>: married couple is 1 up to 2014 and 7 from 2015, single is 5 and then 9; 3 and 4 are couples living together unmarried. <code>PLADS</code>: 1 identifying person, 2 partner, 3 child living at home. Amounts are in kroner.</p>
            </details>
""")
    p_files += """    <script>
    (function () {
        var pick = document.getElementById('sb-pick'), lives = document.querySelectorAll('.sb-life');
        function show() { lives.forEach(function (d) { d.hidden = d.getAttribute('data-i') !== pick.value; }); }
        document.body.classList.add('sb-js'); pick.addEventListener('change', show); show();
        if (location.hash === '#lives') document.getElementById('lives').open = true;
    })();
    </script>
"""
    # the files, register by register, in the groups of the downloads: the first sentence of a register's text stands on the card, the rest inside
    regs = ""
    for group, names in dm_groups().items():
        cards = ""
        for reg in names:
            r = S["schema"][reg]
            line, _, rest = r["what"].partition(". ")
            inside = "".join(f'<p class="blurb">{e(x)}</p>' for x in (rest and rest + ".", SB_NOTES.get(reg, "")) if x)
            files = zh_dyn("Files: {files}. {n} rows in all.", {"files": e(r["files"]), "n": f"{S['rows'][reg]:,}"}, {"files": e(r["files"]).replace(" ... ", " … ").replace(", ", "、")})
            rows = "".join(sb_var_row(*v) for v in sb_vars(r["vars"]))
            mark = "" if reg in DM_OLD["registers"] else f'<span class="sb-mark">{SB_V}</span>'
            cards += f"""            <details class="sb-reg">
                <summary data-label="{S["rows"][reg]:,} rows"><code>{reg}</code>{mark}<span class="sb-what">{e(line)}</span></summary>
                {inside}<p class="muted">{files}</p>
                <div class="table-wrap">
                <table>
                    <thead><tr><th>Variable</th><th>Statistics Denmark's label</th><th>In the sandbox</th></tr></thead>
                    <tbody>{rows}</tbody>
                </table>
                </div>
            </details>
"""
        regs += f"""            <h3 class="sb-h3">{dm_title(group)}</h3>
            <div class="sb-regs">
{cards}            </div>
"""
    usage = ""
    if SB_USAGE:
        U = SB_USAGE
        rows_u = ""
        shown = list(U["registers"])[:10]
        shown += [r for r in U["registers"] if r in S["schema"] and r not in shown]   # every register the sandbox has is listed
        for reg in shown:
            d = U["registers"][reg]
            have = {v[0] for v in S["schema"][reg]["vars"]} if reg in S["schema"] else set()
            uses = sum(d["variables"].values())
            cov = f"{round(100 * sum(n for v, n in d['variables'].items() if v in have) / uses)}%" if have and uses else "not yet"
            bar = f' style="--cov: {cov}"' if cov != "not yet" else ""
            top = [v for v in d["variables"] if v not in ("PNR", "CPRTJEK", "CPRTYPE")][:5]
            rows_u += (f'<tr><td><code>{reg}</code> <span class="muted" lang="da">{e(d["title"])}</span></td><td class="num">{len(d["papers"])}</td><td class="num sb-cov"{bar}>{cov}</td>'
                       f'<td>{" ".join(f"<code>{v}</code>" for v in top)}</td></tr>')
        conf = ""
        if S.get("conformance"):
            c = S["conformance"]
            low, up = c["lower_case"].get("lower", 0), c["lower_case"].get("upper", 0)
            codes = [f"<code>{v}</code>" for v in c["mixed"]]
            vals = {v: [x for x in xs if len(x) == 1 or x.isdigit()] for v, xs in c["never"].items()}
            conf = '            <p class="blurb">' + zh_dyn(
                'The same code decides how each variable is stored, so that code written here runs on the research machine; the exceptions are under <a href="#limits">What it does not do yet</a>. The code compares, converts or applies date functions to {checked} of the sandbox variables; {agree} are stored the way it treats them, as text, number or date. Different papers treat {mixed} both ways. The Stata files use lower-case variable names and names like <code>bef2008.dta</code>, as {low} of the {files} Stata files in that code do. Some values the code tests for are never here, and such code finds nobody: for example {never}.',
                {"checked": c["checked"], "agree": c["agree"], "low": low, "files": low + up, "mixed": " and ".join(codes),
                 "never": "; ".join(f"<code>{v}</code> " + ", ".join(xs) for v, xs in vals.items())},
                {"mixed": "、".join(codes[:-1]) + " 和 " + codes[-1] if len(codes) > 1 else "".join(codes),
                 "never": "；".join(f"<code>{v}</code> 的 " + "、".join(xs) for v, xs in vals.items())}) + "</p>\n"
        old_names = ('            <p class="muted">For <code>PENSFORM</code> the share counts today\'s names only: four of the six papers also name <code>kontraktnr</code>, which Statistics Denmark replaced by <code>PF_KTRAKNR_DST</code> in 2022, so only one paper\'s code for this register runs here as written.</p>\n'
                     if "PENSFORM" in S["schema"] and "PENSFORM" in U["registers"] else "")
        usage = f"""    <section class="section" id="usage">
        <div class="container">
            <h2 class="section-title">What the papers use</h2>
            <p class="blurb">The replication code of {U["packages"]} papers in <a href="index.html">Beautiful Danish Data</a> was read to see which registers it loads and which of their variables it names; {U["with_register"]} of them name a register. This decides what the sandbox gets next.</p>
            <p class="note">How papers turn these variables into earnings, employment or parents' education is on <a href="definitions.html">Definitions compared</a>.</p>
            <details class="sb-more sb-rows">
                <summary>Register by register</summary>
{conf}            <p class="muted">The share shows how much of the papers' use of a register's variables the sandbox already has.</p>
            <div class="table-wrap">
            <table class="sb-fit sb-use">
                <thead><tr><th>Register</th><th>Papers</th><th>In the sandbox</th><th>Variables used most</th></tr></thead>
                <tbody>{rows_u}</tbody>
            </table>
            </div>
{old_names}            </details>
        </div>
    </section>
"""
    code = ""
    if SB_LOOP:
        K = SB_LOOP
        ks = [(str(K["papers"]), "Papers checked"), (f"{K['low']}–{K['high']}%", "Register statements that would run"),
              (f"{K['computes']} / {K['defs']}", "Derived variables that compute"), (f"{K['alive']} / {K['conditions']}", "Conditions that fire")]
        kst = "".join(f"<div><dt>{e(l)}</dt><dd>{v}</dd></div>" for v, l in ks)
        U = DM_CHECKS["loads"]
        code = f"""    <section class="section" id="code">
        <div class="container">
            <h2 class="section-title">Against real code</h2>
            <p class="blurb">The test of a sandbox is whether code written for the real registers runs on it. The code that builds the data of {K['papers']} papers in <a href="index.html">Beautiful Danish Data</a> was read line by line and checked against the files. It was read, not run. These checks were made on version 0.9, with 10,000 people, and have not been made again for this one. About half the conditions never fired in them, because that version had no duplicates, no missing values and none of the odd codes that cleaning code is written for.</p>
            <dl class="stats sb-stats sb-code">{kst}</dl>
            <p class="blurb">For version {SB_V} only the first step was counted again, whether the files and columns that the code asks for are there. Of {U['statements']:,} statements that load data of {y0} or later, in the code of {U['papers']} papers, {U['todays_names']} find all they need under today's names. With the files that the new programs for older names write, {U['satisfied']} do, but many of those older names are guessed. No script runs to its end yet. The usual first stop is a file from before {y0} or a variable under an older name. The next versions work on these gaps.</p>
            <p class="note">The reading of the code is imperfect: in a check of 101 sampled facts 94 were right, and about one in five of the cleaning steps in the code were missed. The <a href="{SB_REPORT}" target="_blank" rel="noopener">full report</a> has the tables, and four such designs on version 0.6, averaged over 20 populations of 10,000 people built with other seeds.</p>
        </div>
    </section>
"""
    tabs = ", ".join(S["tables"])
    got = date.fromisoformat(S["retrieved"])
    sb_src = zh_dyn('Rates come from StatBank tables {tabs}, retrieved on {got}. Variable names, labels and codes follow Statistics Denmark\'s research variable lists and TIMES documentation; drug codes are from the ATC/DDD Index of the WHO Collaborating Centre for Drug Statistics Methodology. The full list of simplifications is in the <a href="{readme}" target="_blank" rel="noopener">README</a>.',
                    {"tabs": tabs, "got": f"{got.day} {got:%B} {got.year}", "readme": SB_CODE},
                    {"tabs": "、".join(S["tables"]), "got": f"{got.year} 年 {got.month} 月 {got.day} 日"})
    n_reg, n_new = len(S["schema"]), sum(x not in DM_OLD["registers"] for x in S["schema"])
    p_files = f"""    <section class="section" id="files">
        <div class="container">
            <h2 class="section-title">What is in the files</h2>
            {dm_soon()}
            <p class="blurb">{n_reg} registers, in the groups of the downloads; {n_new} are new in {SB_V} and marked with it. Open one to see its limits and its variables. STYLISED means set by hand, without a published number behind it.</p>
{regs}            <p class="note">The population files also list the municipalities with their region and Statistics Denmark's group of municipalities (capital, metropolitan, provincial, commuter or rural). Merge it on <code>KOM</code> to split anything into urban and rural.</p>
        </div>
    </section>
""" + p_files      # the registers first: the page has their name
    p_code = usage + code + f"""    <section class="section" id="limits">
        <div class="container">
            <h2 class="section-title">What it does not do yet</h2>
            <p class="note">Nobody in these files exists, and results from them say nothing about Denmark. The simulation runs on published statistics and documentation, and on assumptions set by hand where nothing is published; no microdata were used.</p>
            <ul class="sb-limits">
{"".join(f"                <li>{e(x.format(n=n_reg))}</li>" + chr(10) for x in SB_LIMITS)}            </ul>
            <h3 class="sb-h3" id="errors">What the data are not good for</h3>
            <p class="blurb">Errors found after 1.0 are still in {SB_V}, because no older value was changed, and they give wrong answers without any message. The worst five: many siblings are born too close together (7,455 of 59,938 pairs are 2 to 200 days apart); unemployment and cash benefits go to many people in steady work; people vanish from the income, job and prescription files in the year they die; homes and savings jump from year to year; and everybody reaches the state pension at 65. So do not study birth spacing, benefits, the last year of life, wealth over time or retirement here. The <a href="{SB_README}#known-errors" target="_blank" rel="noopener">README</a> has the longer list with counts.</p>
            <p class="blurb">Three more were found in December 2026. Do not study types of family over time: single fathers are almost absent in 2008 and then grow in number for no real reason. Do not study the age or sex of the people sentenced to prison: far too many are under 18 or women. Do not study firms over time: turnover falls to about a fifth when a firm gets its first employee, and in education it collapses from 2013 to 2014.</p>
            <details class="defs sb-src">
                <summary>Sources</summary>
                <p class="note">{sb_src}</p>
                <p class="note">The cancer register follows the Danish Health Data Authority's documentation of its table and its yearly reports of new cancer cases. The school grades also use figures published by the Ministry of Children and Education.</p>
                <p class="note">The causes of death follow published numbers of Statistics Denmark, Eurostat and the Danish Health Data Authority, processed further by us. Most of the finer codes are shared out by a rule and must not be studied.</p>
                <p class="note">The registers new in {SB_V} also follow published numbers and documentation of Statistics Denmark, the Danish Health Data Authority and Eurostat, processed further by us. The README names the source of each.</p>
            </details>
        </div>
    </section>
"""
    out += "<!--dm-moved-->\n" + DM_FOOTER

    def sub(name, title, description, sections):
        return (head(f"{title} | {SB_NAME}", description, f"{DM_DIR}/{DM_PAGES[name]}", site=SB_NAME, body="dm") + dm_nav(name)
                + '    <div class="dm-sections">\n' + sections + "    </div>\n" + DM_FOOTER)
    return {
        "sandbox.html": out,
        "download.html": sub("download.html", "Download", f"Download {DM_FULL[0]} and {DM_QUICK[0]} by group of registers, as Stata or CSV files.", p_download),
        "files.html": sub("files.html", "Registers", "What is in Datamark's files: every register with its variables, how the people are spread over the 98 municipalities, and three people followed from register to register.", p_files),
        "code.html": sub("code.html", "Against real code", "How Datamark stands against the code of published papers: which registers and variables the papers use, what runs and what does not yet, and what the sandbox does not do.", p_code),
    }


# ---------- Teaching: classroom exercises on Datamark ----------
TEACH_DIR = "files/teaching/"
TEACH_DESC = "Classroom exercises that rebuild well-known papers on Danish register data with Datamark, a made-up population in files shaped like the research registers of Statistics Denmark. The first exercise is the child penalty."
TEACH_WARNING = "Datamark is made up. Nobody in it exists. What you find in it is not evidence about Denmark. The exercise teaches the method; the paper tells you the result."
# One entry per exercise. Text fields are HTML and are written to the page as they are; each is one key in data/zh.json (keep apostrophes out of them).
# "files" are looked for in files/teaching/<key>/ and a button is shown only for a file that is there.
# "box" lists the versions of Datamark that the check numbers in the handout hold for.
TEACHING = [
    {
        "key": "child-penalty",
        "title": "The child penalty",
        "question": "When people have their first child, what happens to the earnings of mothers and of fathers, and does the gap between them close again? In Denmark it does not: the paper finds that ten years after the first child, children have put women 19.4 percent behind men in earnings (p. 189, and Figure 1 on p. 190). This is the effect of children as the paper estimates it, not the plain difference in pay between women and men.",
        "paper": '<a href="papers.html#kleven2019">Kleven, Landais and Søgaard (2019)</a>, &ldquo;Children and Gender Inequality: Evidence from Denmark&rdquo;, <em>American Economic Journal: Applied Economics</em> 11(4): 181&ndash;209. <a href="https://doi.org/10.1257/app.20180010" target="_blank" rel="noopener">doi:10.1257/app.20180010</a>',
        "rows": [
            ("Method", "An event study. For each parent, years are counted from the birth of the first child: year 0 is the year of the birth, year &minus;1 the year before. Earnings in each of these years are compared with year &minus;1, for mothers and for fathers apart, after taking out what age and the calendar year explain (equation 1, pp. 187&ndash;188). The child penalty is the gap that opens between fathers and mothers, as a share of what mothers would have earned without the child (equation 2, p. 188)."),
            ("Registers used", "<code>BEF</code>, the population register: who is whose child, dates of birth, sex. <code>IND</code>, the income register: wages of the year before tax (<code>LOENMV_13</code>)."),
            ("Not as in the paper", "The paper has all of Denmark and keeps only parents who are seen in every year from 5 before the birth to 10 after (p. 187). Datamark covers 2008 to 2025, so that rule would leave first births of three years only, too few to tell the effect of the child from age and calendar year. The exercise therefore uses every year it has for each parent. The handout lists the other differences."),
            ("What to expect", "In the full version, a lasting gap near the paper&rsquo;s 19.4 percent, because it was <a href=\"https://github.com/Zhurt0/beautiful-danish-data/blob/main/sandbox/README.md#what-is-planted\" target=\"_blank\" rel=\"noopener\">put there on purpose</a>. Finding it says something about the code and nothing about Denmark. A box in the handout gives numbers to check the code against. Datamark quick has no child penalty put in on purpose; an estimate there can still differ from zero, by chance or because of how the program makes its people. In both versions earnings drop in the years right after a birth, because the program gives parents leave."),
            ("Time", "90 minutes in class, and half a page of writing as homework."),
            ("You need", "Stata, a first course in regression, and two downloads of the full version: the population files and the income files, put together in one folder."),
        ],
        "files": [("handout.pdf", "Handout"), ("student.do", "Stata file to complete"), ("solution.do", "Solution in Stata"), ("solution.R", "Solution in R"), ("teacher_notes.pdf", "Notes for teachers, with answers")],
        "box": ["1.1.0", "1.2.0"],
        "groups": [("population", "Data: population", "数据：人口"), ("income", "Data: income", "数据：收入")],
    },
]


def build_teaching():
    S = SANDBOX
    out = head(f"Teaching | {SB_NAME}", TEACH_DESC, DM_DIR + "/teaching.html", site=SB_NAME, body="dm dm-read")
    out += dm_nav("teaching.html")
    out += f"""    <section class="section intro">
        <div class="container">
            <h2 class="section-title">Teaching</h2>
            <p>This part of the site is for the classroom. Each exercise takes one well-known paper on Danish register data and asks students to rebuild its main result with their own code. They do this on <a href="sandbox.html">Datamark</a>, the made-up population of this site, because the real registers can only be opened at Statistics Denmark. It is for teachers of applied economics, and for students who want to learn how register data are used before they have access to them.</p>
            <p class="note">{TEACH_WARNING}</p>
        </div>
    </section>
"""
    for n, x in enumerate(TEACHING, 1):
        rows = "".join(f"<div><dt>{label}</dt><dd>{text}</dd></div>" for label, text in x["rows"])
        files = "".join(f'<a class="dl-btn" href="{TEACH_DIR}{x["key"]}/{name}" download>{label}</a>'
                        for name, label in x["files"] if (ROOT / TEACH_DIR / x["key"] / name).exists())
        if DM_OUT[0] not in x["box"]:
            raise SystemExit(f"the handout of {x['key']} is for {', '.join(x['box'])}, and the downloads are {DM_OUT[0]}: run the exercise again, and add the version to its box or renew the handout")
        data = " ".join(dm_button("100k", g, en, zh) for g, en, zh in x["groups"])
        checks = zh_dyn("The data are the same files as under <a href=\"sandbox.html#download\">Download</a>. The check numbers in the handout are for version {version}, with {people} people; on any other version or size your numbers will differ.",
                        {"version": DM_OUT[0], "people": f"{DM_FULL_N:,}"})
        out += f"""    <section class="section idea" id="{x['key']}">
        <div class="container">
            <h3 class="idea-title"><span class="idea-n">{n}</span>{x['title']}</h3>
            <p>{x['question']}</p>
            <div class="selection">
                <dl>
                    <div><dt>Paper</dt><dd translate="no">{x['paper']}</dd></div>
                    {rows}
                </dl>
            </div>
            <p class="dl">{files}</p>
            <p class="dl">{data}</p>
            <p class="muted">{checks}</p>
        </div>
    </section>
"""
    out += f"""    <section class="section" id="course">
        <div class="container">
            <h2 class="section-title">How to use this in a course</h2>
            <p class="blurb">An exercise fills one session of 90 minutes: about 60 for the code and 20 for the discussion. Students get a handout, a Stata file that loads the data and leaves four steps for them to write, and the two data files. The file stops with a message at the first step that is not finished or not right. They hand in their code file, which must run from the raw files to the figure, the figure, and half a page on what they found, how sure they are, and where their steps differ from the paper.</p>
            <p class="blurb">Run the exercise yourself before class, on the files your students will download. The solutions are public, so if you grade the exercise, know that students can find them.</p>
        </div>
    </section>
    <section class="section" id="honest">
        <div class="container">
            <h2 class="section-title">What Datamark can and cannot show</h2>
            <p class="blurb">Datamark is made up. Its people, their children, their jobs and their wages are written by a computer program that was given published statistics and documentation, most of them from Statistics Denmark, and some rules set by hand. No data about real people were used.</p>
            <p class="blurb">What you find in Datamark comes from the program, not from Denmark. <a href="https://github.com/Zhurt0/beautiful-danish-data/blob/main/sandbox/README.md#what-is-planted" target="_blank" rel="noopener">What is planted</a> says what was put there on purpose; any other gap comes from chance or from the way the program makes its people. Finding the planted effect is a good sign for your code, not proof that it is right. It tells you nothing about Denmark: for that, read the paper.</p>
            <p class="blurb">Datamark is also much smaller than Denmark. An estimate moves by chance, most of all in the quick version of {DM_QUICK_N:,} people, and an effect can be hard to see even when it is there. Saying how sure you are is part of every exercise.</p>
        </div>
    </section>
"""
    out += DM_FOOTER
    return out


# ---------- Chinese edition (zh/) ----------
# The English pages are built first; the Chinese pages are the same HTML with text replaced from a translation table.
# data/zh.json holds interface text ("text": English HTML fragment -> Chinese HTML fragment; "js": string literals in scripts).
# data/papers_zh.json holds each paper's translated summary, variables, period, sample size and sample.
# Anything without a translation stays in English, so a new paper shows up in English until it is translated.
ZH_BLOCK_TAGS = "p|li|ul|ol|div|table|thead|tbody|tr|td|th|h[1-6]|dl|dt|dd|details|summary|section|select|option|label|button|header|footer|nav|title|figcaption"
ZH_LEAF = re.compile(r"<(p|li|h[1-4]|th|td|dt|dd|summary|option|label|title|button|figcaption)\b([^>]*)>((?:(?!<(?:" + ZH_BLOCK_TAGS + r")\b).)*?)</\1>", re.S)
ZH_TEXT = re.compile(r">([^<>]+)<")
ZH_NUM = re.compile(r"\d[\d,.]*\d|\d")
ZH_ATTR = re.compile(r'\b(placeholder|title|aria-label|data-label|alt)="([^"]*)"')
ZH_KEEP = re.compile(r'<(\w+)\b[^>]*\btranslate="no"[^>]*>.*?</\1>', re.S)   # names: an element marked translate="no" is left as it is
ZH_META = re.compile(r'(<meta (?:name="description"|property="og:title"|property="og:description") content=")([^"]*)(")')


# ---------- Publication analysis: what goes with a Top 5 publication ----------
_PUB = ROOT / "data" / "publication.json"
PUB = json.loads(_PUB.read_text()) if _PUB.exists() else None
# (key, label, how it is measured); a None key starts a block of rows
PUB_ROWS = [
    (None, "Author team", None),
    ("mixed", "Authors in Denmark and abroad", "Some authors based in Denmark and some abroad; the reference group is papers whose authors are all based in Denmark"),
    ("abroad_only", "Authors abroad only", "No author based in Denmark"),
    ("n_authors", "Number of authors", "Count of authors"),
    ("us_author", "Author at a US institution", "At least one author affiliated with a US institution on the paper"),
    ("top_inst", "Author at a leading department", "At least one author at Harvard, Chicago, Berkeley, Princeton, MIT, Stanford, LSE, Yale, Northwestern, Columbia, NYU or UCL"),
    ("ku", "Author at the University of Copenhagen", "At least one author who lists the University of Copenhagen"),
    ("aarhus", "Author at Aarhus University", "At least one author who lists Aarhus University"),
    ("sen_max", "Seniority of the most senior author", "Years between that author's first publications in OpenAlex and the paper's year"),
    ("sen_min", "Seniority of the most junior author", "Same measure for the author who started most recently"),
    (None, "Paper", None),
    ("year", "Publication year", "Year of publication minus 2015"),
    ("firm", "Firm-level data", "The paper uses firm-level registers, alone or with individual-level ones"),
    ("log_n", "Sample size (log10)", "Base-10 logarithm of the largest sample size reported on the Data &amp; samples page"),
    ("log_n_miss", "Sample size not reported", "Sample size missing; the median is used in its place"),
    ("span", "Years of data", "Length of the data period in years"),
    ("n_data", "Number of datasets", "Datasets listed for the paper on this site"),
    ("dk_title", "Denmark in the title", "The title contains Denmark or Danish"),
    ("survey", "Linked survey", "The paper links a survey to the registers"),
    ("repl_pkg", "Replication package", "A public replication package is listed"),
    ("log_cites", "Citations (log)", "Natural logarithm of one plus the OpenAlex citation count in November 2026"),
    ("cites_miss", "Citations not found", "No OpenAlex record matched; the median is used in its place"),
    ("has_ra", "Thanks research assistants", "The acknowledgments thank at least one person for research assistance"),
    (None, "Themes", None),
    ("th_taxation", "Taxation", "Theme on this site"), ("th_household-finance", "Household finance", "Theme on this site"),
    ("th_labor", "Labour", "Theme on this site"), ("th_health", "Health", "Theme on this site"), ("th_family", "Family", "Theme on this site"),
    ("th_firms", "Firms", "Theme on this site"), ("th_children", "Children", "Theme on this site"),
]


# ---------- Datamark: a skill for coding agents, shown as the agent reads it ----------
SKILL_FILE = "files/skills/datamark-pre-upload-review/SKILL.md"
SKILL_DST = "https://www.dst.dk/en/TilSalg/data-til-forskning/databestilling/tilknytning-af-eksterne-data"
SKILL_READ = date(2026, 12, 24)   # the day the skill's statements on sending program files were compared with Statistics Denmark's page


def md_html(text):
    """The little Markdown a skill file uses: headings, paragraphs, lists, one table, links."""
    inline = lambda t: re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', e(t))
    out = ""
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.strip().split("\n")
        if lines[0].startswith("#"):
            level, title = len(lines[0]) - len(lines[0].lstrip("#")), lines[0].lstrip("#").strip()
            out += f"<h{level + 2}>{inline(title)}</h{level + 2}>\n"
        elif all(re.match(r"\d+\. ", l) for l in lines):
            out += "<ol>\n" + "".join(f"<li>{inline(l.split('. ', 1)[1])}</li>\n" for l in lines) + "</ol>\n"
        elif all(l.startswith("- ") for l in lines):
            out += "<ul>\n" + "".join(f"<li>{inline(l[2:])}</li>\n" for l in lines) + "</ul>\n"
        elif all(l.startswith("|") for l in lines) and len(lines) > 2:
            cells = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
            out += ('<div class="table-wrap"><table>\n<thead><tr>' + "".join(f"<th>{inline(c)}</th>" for c in cells(lines[0])) + "</tr></thead>\n<tbody>\n"
                    + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells(l)) + "</tr>\n" for l in lines[2:]) + "</tbody>\n</table></div>\n")
        else:
            out += f"<p>{inline(' '.join(l.strip() for l in lines))}</p>\n"
    return out


def build_review():
    raw = (ROOT / SKILL_FILE).read_text()
    front, body = re.match(r"---\n(.*?)\n---\n(.*)$", raw, re.S).groups()
    meta = dict(l.split(": ", 1) for l in front.split("\n"))
    out = head(f"Pre-upload check | {SB_NAME}",
               "A skill for AI coding agents that reviews Stata do-files against Datamark before they are sent to Statistics Denmark: what the code computes, a test run, a screen for microdata, and what stays unknown.",
               DM_DIR + "/review.html", site=SB_NAME, body="dm dm-read")
    out += dm_nav("review.html")
    out += f"""    <section class="section intro dm-doc">
        <div class="container">
            <h2 class="section-title">Pre-upload check</h2>
            <p class="blurb">A skill for AI coding agents. Before a do-file goes to Statistics Denmark, the agent reads it as an independent replication reviewer and tests it on Datamark: what the code computes, whether it runs unchanged on the made-up registers, whether anything to be sent holds microdata, and what stays unknown on the research machine.</p>
            <p><a class="dl-btn" href="{SKILL_FILE}" download>SKILL.md</a></p>
            <p class="blurb">To use it, save the file as <code>{meta["name"]}/SKILL.md</code> in the skills folder of your agent (for Claude Code, <code>~/.claude/skills/</code>), then ask the agent to review your do-file before you send it.</p>
            <p class="note">{zh_dyn('The skill reviews and reports; it sends nothing. What Statistics Denmark asks the sender to confirm (that the files were checked and hold no microdata, what they are for, where they are to be put) is the researcher&rsquo;s to confirm. What the skill says about sending program files follows <a href="{dst}" target="_blank" rel="noopener">Statistics Denmark&rsquo;s guidance</a>, read on {day}.', {"dst": SKILL_DST, "day": f"{SKILL_READ.day} {SKILL_READ:%B %Y}"}, {"day": f"{SKILL_READ.year} 年 {SKILL_READ.month} 月 {SKILL_READ.day} 日"})}</p>
        </div>
    </section>
    <section class="section dm-doc">
        <div class="container">
            <h2 class="section-title">The skill, as the agent reads it</h2>
            <p class="muted dm-skill-meta" translate="no"><code>name: {e(meta["name"])}</code><br><code>description: {e(meta["description"])}</code></p>
            <article class="dm-skill" lang="en" translate="no">
{md_html(body)}            </article>
        </div>
    </section>
"""
    return out + DM_FOOTER


def build_publication():
    """One chart and one table: Top 5 papers against the papers in the other journals on this site."""
    M = PUB["means"]; lab = {k: l for k, l, _ in PUB_ROWS if k}
    nT, nO = PUB["n_top5"], PUB["n_papers"] - PUB["n_top5"]
    shares = ["top_inst", "us_author", "mixed", "abroad_only", "ku", "aarhus", "firm", "survey", "repl_pkg", "has_ra"]
    rows = [(lab[k], 100 * M[k][1], 100 * M[k][0]) for k in shares if k in M]
    avg = [("n_authors", "Number of authors", 2), ("sen_max", "Seniority of the most senior author, years", 1), ("sen_min", "Seniority of the most junior author, years", 1),
           ("log_n", "Sample size (log10)", 2), ("span", "Years of data", 1), ("n_data", "Number of datasets", 1)]
    t_rows = "".join(f"<tr><td>{l}</td><td>{M[k][1]:.{d}f}</td><td>{M[k][0]:.{d}f}</td></tr>" for k, l, d in avg)
    t_rows += f'<tr><td>Citations, median</td><td>{PUB["median_cites"][1]:.0f}</td><td>{PUB["median_cites"][0]:.0f}</td></tr>'
    out = head(
        "Publication analysis | Beautiful Danish Data",
        "How Danish register papers in the Top 5 journals differ from those in the other journals on this site.",
        "publication.html",
    )
    out += nav("publication.html")
    out += f"""    <section class="section intro">
        <div class="container">
            <h2 class="section-title">{TIER[0]} and other journals</h2>
            <p>How the {nT} papers in the Top 5 journals compare with the {nO} in the other journals on this site.</p>
            <h3 class="cf-title">Share of papers</h3>
{PB_KEY}{paired_bars(rows)}            <h3 class="cf-title">Averages</h3>
            <div class="table-wrap">
                <table class="regvars cnt">
                    <thead><tr><th></th><th>{TIER[0]}</th><th>{TIER[1]}</th></tr></thead>
                    <tbody>{t_rows}</tbody>
                </table>
            </div>
            <p class="note">These are differences between two groups of published papers, not causes. A leading department means Harvard, Chicago, Berkeley, Princeton, MIT, Stanford, LSE, Yale, Northwestern, Columbia, NYU or UCL. Seniority is the number of years since the author's first publication. The research-assistant line covers the papers whose full text could be read.</p>
        </div>
    </section>
"""
    # research assistants and funding used to be pages of their own
    for fn, sid in ((build_assistants, "assistants"), (build_acknowledgments, "funding")):
        if (ARA if sid == "assistants" else ACK):
            page = fn()
            out += page[page.index('    <section class="section intro">'):page.rindex(FOOTER)].replace('<section class="section intro">', f'<section class="section" id="{sid}">', 1)
    out += FOOTER
    return out


# ---------- Authors and research assistants ----------
_ARA = ROOT / "data" / "authors_ra.json"
ARA = json.loads(_ARA.read_text()) if _ARA.exists() else None
ARA_GROUP = {"top5": "Top 5", "aeri": "AER: Insights", "aej": "AEJ", "restat": "REStat", "ej": "Economic Journal", "jole": "JOLE", "jpube": "JPubE", "all": "All papers"}
ARA_TEAM = ["Authors in Denmark only", "Authors in Denmark and abroad", "Authors abroad only"]
ARA_CAT = {"academic faculty": "Faculty position", "postdoc": "Postdoc", "PhD student": "PhD student",
           "PhD completed, later position not found": "PhD completed, position not found",
           "central bank / government / intl org": "Central bank, government or international organisation",
           "research institute / think tank": "Research institute", "private sector": "Private sector",
           "still a pre-doctoral RA": "Still a research assistant", "unknown": "Not found"}


def author_location_block():
    """Where the authors are based, by journal and period; shown on the Publication analysis page."""
    A = ARA["author"]
    pct = lambda x, n: 100 * x / n if n else 0

    def stacked(rows, label_of):
        h = '            <div class="stk">\n'
        for key, *vals in rows:
            n = sum(vals)
            segs = "".join(
                f'<i class="s{i}" style="width:{pct(v, n):.2f}%" title="{v} of {n} papers">{f"<b{' class=nar' if pct(v, n) < 16 else ''}>{pct(v, n):.0f}%</b>" if pct(v, n) >= 7 else ""}</i>'
                for i, v in enumerate(vals) if v)
            h += (f'                <div class="stk-row{" total" if key == "all" else ""}"><span class="stk-label">{e(label_of(key))}</span>'
                  f'<span class="stk-bar">{segs}</span><span class="stk-n">{n}</span></div>\n')
        return h + "            </div>\n"

    def counts_table(rows, label_of, first):
        h = f'<table class="regvars cnt"><thead><tr><th>{first}</th>' + "".join(f"<th>{t}</th>" for t in ARA_TEAM) + "<th>Papers</th></tr></thead><tbody>"
        for key, *vals in rows:
            h += f"<tr><td>{e(label_of(key))}</td>" + "".join(f"<td>{v}</td>" for v in vals) + f"<td>{sum(vals)}</td></tr>"
        return h + "</tbody></table>"

    legend = '<p class="stk-key">' + "".join(f'<span class="k"><i class="s{i}"></i><span>{t}</span></span>' for i, t in enumerate(ARA_TEAM)) + "</p>"
    tot = A["by_group"][-1]; n_all = sum(tot[1:])
    t5 = A["by_group"][0]; jp = next(r for r in A["by_group"] if r[0] == "jpube")
    return f"""            <h2 class="section-title sub">Most papers are written with someone abroad</h2>
            <p>Of the {n_all} papers on this site, {tot[2] + tot[3]} ({pct(tot[2] + tot[3], n_all):.0f}%) have at least one author based outside Denmark, and {tot[1]} ({pct(tot[1], n_all):.0f}%) are written entirely by authors based in Denmark. Teams based only in Denmark are rare in the Top 5 ({t5[1]} of {sum(t5[1:])} papers) and common in the Journal of Public Economics ({jp[1]} of {sum(jp[1:])}).</p>
            <h3 class="cf-title">By journal</h3>
            {legend}
{stacked(A["by_group"], lambda k: ARA_GROUP[k])}            <h3 class="cf-title">By year of publication</h3>
            {legend}
{stacked(A["by_period"], lambda k: k)}            <p class="note">Share of papers by where the authors are based; the number on the right is the count of papers. Based means the institution an author works at, not nationality, so a Danish economist at a university abroad counts as abroad. For {A["basis"]["per-paper"]} papers the locations are the affiliations on that paper in OpenAlex; for the other {A["basis"]["author-level"]} they are the author's usual institution on the <a href="network.html">Author network</a> page.</p>
            <details class="net-all"><summary>The same numbers as a table</summary>
            <div class="table-wrap">{counts_table(A["by_group"], lambda k: ARA_GROUP[k], "Journal")}</div>
            <div class="table-wrap">{counts_table(A["by_period"], lambda k: k, "Published")}</div>
            </details>
"""


TIER = ("Top 5", "Other journals")   # the Top 5 journals, and the other journals on this site


def paired_bars(rows, unit="%"):
    """Two horizontal bars per row: Top 5 above, other journals below. rows = (label, top5 value, other value)."""
    top = max(max(a, o) for _, a, o in rows) or 1
    fmt = (lambda v: f"{v:.0f}%") if unit == "%" else (lambda v: f"{v:.1f}")
    out = '            <div class="pb">\n'
    for label, a, o in rows:
        out += (f'                <div class="pb-row"><span class="pb-label">{e(label)}</span><span class="pb-bars">'
                f'<span class="pb-bar t"><i style="width:{84 * a / top:.1f}%"></i><b>{fmt(a)}</b></span>'
                f'<span class="pb-bar o"><i style="width:{84 * o / top:.1f}%"></i><b>{fmt(o)}</b></span></span></div>\n')
    return out + "            </div>\n"


PB_KEY = (f'            <p class="stk-key"><span class="k"><i class="s0"></i><span>{TIER[0]}</span></span>'
          f'<span class="k"><i class="s2"></i><span>{TIER[1]}</span></span></p>\n')


def ra_by_tier():
    """Share of papers thanking one, and two or more, research assistants, for Top 5 and the other journals."""
    import csv
    f = ROOT / "analysis" / "top5_regression_data.csv"
    n = {1: 0, 0: 0}; one = {1: 0, 0: 0}; two = {1: 0, 0: 0}
    for r in csv.DictReader(f.open()):
        if float(r["has_pdf"]) != 1:
            continue
        t = int(float(r["top5"])); n[t] += 1
        k = float(r["n_ra"] or 0)
        one[t] += k >= 1; two[t] += k >= 2
    return n, one, two


def build_assistants():
    R = ARA["ra"]
    out = head(
        "Research assistants | Beautiful Danish Data",
        "Which Danish register papers thank research assistants in their acknowledgments, and where those assistants went next.",
        "assistants.html",
    )
    out += nav("assistants.html")
    n, one, two = ra_by_tier()
    pct = lambda x, m: 100 * x / m if m else 0
    rows = [("Thank a research assistant", pct(one[1], n[1]), pct(one[0], n[0])),
            ("Thank two or more", pct(two[1], n[1]), pct(two[0], n[0]))]
    cmax = max(v for _, v in R["cats"])
    bars = "".join(
        f'                <div class="hb-row{" none" if k == "unknown" else ""}"><span class="hb-label">{ARA_CAT[k]}</span>'
        f'<span class="hb-track"><i style="width:{100 * v / cmax:.1f}%"></i><b>{v}</b></span></div>\n' for k, v in R["cats"])
    out += f"""    <section class="section intro">
        <div class="container">
            <h2 class="section-title">Research assistants</h2>
            <p>Share of papers whose acknowledgments thank someone for research assistance, in the Top 5 journals and in the other journals on this site.</p>
            <h3 class="cf-title">Papers that thank research assistants</h3>
{PB_KEY}{paired_bars(rows)}            <p class="note">Based on the {n[1]} papers in the Top 5 journals and the {n[0]} in other journals whose full text could be read. Most texts are working-paper versions, whose acknowledgments can differ from the published ones.</p>
            <h3 class="cf-title">Where the {R["n_ra"]} people thanked are now</h3>
            <div class="hb">
{bars}            </div>
            <p class="note">Latest position found for each person, from university pages, personal sites and publication records. Some positions may be out of date.</p>
        </div>
    </section>
"""
    out += FOOTER
    return out


# ---------- Funding and thanks: what the acknowledgments say ----------
_ACK = ROOT / "data" / "acknowledgments.json"
ACK = json.loads(_ACK.read_text()) if _ACK.exists() else None
_PROD = ROOT / "data" / "productivity.json"
PROD = json.loads(_PROD.read_text()) if _PROD.exists() else None


def build_acknowledgments():
    K = ACK; T = K["thanks"]; nT, nO = K["n_top5"], K["n_other"]
    st = T["star"]
    any_rows = [("Name at least one funder", 100 * K["any_funder"][1] / nT, 100 * K["any_funder"][0] / nO)]
    f_rows = [(r["name"], 100 * r["share_top5"], 100 * r["share_other"]) for r in K["funders"]]
    t_rows = [("Thank a highly cited economist", 100 * st[2] / st[3], 100 * st[0] / st[1])]
    m_rows = [("People thanked per paper", T["mean"][1], T["mean"][0])]
    out = head(
        "Funding and thanks | Beautiful Danish Data",
        "What the acknowledgments of Danish register papers say: who funded the work, who is thanked for comments, and how Top 5 papers differ.",
        "acknowledgments.html",
    )
    out += nav("acknowledgments.html")
    out += f"""    <section class="section intro">
        <div class="container">
            <h2 class="section-title">Funding and thanks</h2>
            <p>What the acknowledgments say, for the {nT} papers in the Top 5 journals and the {nO} in the other journals on this site.</p>
            <h3 class="cf-title">Share of papers naming each funder</h3>
{PB_KEY}{paired_bars(any_rows + f_rows)}            <p class="note">A paper can name several funders. Research centres are counted under the body that funds them.</p>
            <h3 class="cf-title">Who is thanked</h3>
{PB_KEY}{paired_bars(t_rows)}{paired_bars(m_rows, unit="n")}            <p class="note">Highly cited means an h-index of {T["star_h"]} or more in OpenAlex. Authors are not counted for their own papers.</p>
        </div>
    </section>
"""
    out += FOOTER
    return out


def build_productivity():
    rows, tot = PROD["rows"], PROD["total"]
    per = lambda r: 100 * r["papers"] / r["econ"]
    big = [r for r in rows if r["econ"] >= 30]; small = [r for r in rows if r["econ"] < 30]
    mx = max(per(r) for r in big)
    short = lambda n: n.replace(" - The Danish Center for Social Science Research", "")
    bars = "".join(
        f'                <div class="hb-row"><span class="hb-label">{e(short(r["name"]))}</span>'
        f'<span class="hb-track"><i style="width:{max(per(r), 0.3) * 62 / mx:.1f}%"></i><b>{per(r):.0f}</b></span></div>\n' for r in sorted(big, key=lambda r: -per(r)))
    trs = "".join(
        f'<tr{" class=\"total\"" if r is tot else ""}><td>{e(short(r["name"]))}</td><td>{r["econ"]}</td><td>{r["econ_site"]}</td><td>{100 * r["econ_site"] / r["econ"]:.0f}%</td><td>{r["papers"]}</td><td>{r["top5"]}</td><td>{per(r):.0f}</td></tr>'
        for r in sorted(rows, key=lambda r: -r["econ"]) + [tot])
    ku = next(r for r in rows if r["name"] == "University of Copenhagen"); cbs = next(r for r in rows if r["name"] == "Copenhagen Business School")
    out = head(
        "Papers per researcher | Beautiful Danish Data",
        "How many register-data papers in the leading journals each Danish institution has for every hundred of its economics researchers.",
        "productivity.html",
    )
    out += nav("productivity.html")
    out += f"""    <section class="section intro">
        <div class="container">
            <h2 class="section-title">A small share of Denmark's economists write these papers</h2>
            <p>About {tot["econ"]} researchers in Denmark publish mainly in economics today. {tot["econ_site"]} of them, or {100 * tot["econ_site"] / tot["econ"]:.0f}%, are an author of at least one paper on this site. Set against the number of economists, the University of Copenhagen has the most papers: {per(ku):.0f} for every hundred, against {per(cbs):.0f} at Copenhagen Business School.</p>
            <div class="tiles">
                <div class="tile"><b>{tot["econ"]}</b><span>economics researchers in Denmark</span></div>
                <div class="tile"><b>{tot["econ_site"]}</b><span>of them wrote a paper on this site</span></div>
                <div class="tile"><b>{tot["papers"]}</b><span>papers with an author based in Denmark</span></div>
                <div class="tile"><b>{100 * tot["papers"] / tot["econ"]:.0f}</b><span>papers for every hundred economists</span></div>
            </div>
            <h3 class="cf-title">Papers for every hundred economics researchers</h3>
            <div class="hb">
{bars}            </div>
            <p class="note">Institutions with at least 30 economics researchers. Smaller ones are left out of the chart because with so few researchers the ratio says little; they are in the table below.</p>
            <div class="table-wrap">
                <table class="regvars cnt">
                    <thead><tr><th>Institution</th><th>Economics researchers</th><th>Of whom authors here</th><th>Share</th><th>Papers</th><th>Top 5 papers</th><th>Papers per 100</th></tr></thead>
                    <tbody>{trs}</tbody>
                </table>
            </div>
            <p class="note">The two sides of the ratio are measured differently, so read it as a rough guide. Economics researchers are people in OpenAlex whose latest institution is in Denmark, who have at least five works of which 40% or more are in economics, econometrics and finance, and who have published since 2022. That counts PhD students and visitors with enough papers and misses people OpenAlex files under another field. Papers are the papers on this site with an author who lists the institution on the <a href="network.html">Author network</a> page, at any time since 1998, so they include work by people who have since left. A paper with authors at two institutions counts for both, and the Denmark row counts each paper once.</p>
        </div>
    </section>
"""
    F = PROD.get("fields")
    if F:
        fr = sorted([r for r in F["rows"] if r["field"] != "Other"], key=lambda r: (-r["here"] / r["people"], -r["people"]))
        other = next((r for r in F["rows"] if r["field"] == "Other"), {"people": 0})
        fmax = max(r["here"] / r["people"] for r in fr)
        fbars = "".join(
            f'                <div class="hb-row"><span class="hb-label">{e(r["field"])}</span>'
            f'<span class="hb-track"><i style="width:{max(100 * r["here"] / r["people"], 0.4) * 62 / (100 * fmax):.1f}%"></i><b>{100 * r["here"] / r["people"]:.0f}%</b><span class="hb-of">{r["here"]} of {r["people"]}</span></span></div>\n' for r in fr)
        top, big = fr[0], max(fr, key=lambda r: r["people"])
        out += f"""    <section class="section">
        <div class="container">
            <h2 class="section-title">By field of the researcher</h2>
            <p>Here the people are sorted by field, not the papers. Each of the {F["n"]} economics researchers is placed in the field where most of their own publications fall, and the chart shows what share of each field has written a paper on this site. {e(top["field"])} economists are the most likely to have one ({top["here"]} of {top["people"]}). {e(big["field"])} is the largest field in Denmark, with {big["people"]} researchers, and almost none of them work with the registers in these journals.</p>
            <h3 class="cf-title">Share of researchers in each field who wrote a paper on this site</h3>
            <div class="hb">
{fbars}            </div>
            <p class="note">A researcher's field is read from the topics OpenAlex assigns to their publications, grouped into the fields above by keyword, and taken as the group with the most publications. The topics are coarse and sometimes wrong: work on risk preferences, for example, is often filed under health, and education research mostly sits outside economics in OpenAlex, which is why that field is so small here. {other["people"]} researchers whose topics fit none of the fields are left out, and topics were missing for {tot["econ"] - F["n"]} of the {tot["econ"]} researchers counted above. Treat the shares as a rough guide.</p>
        </div>
    </section>
"""
    out += FOOTER
    return out


ZH_DYN = {}     # sentences that hold a version or a generated list: English text -> (template, values, Chinese values)


def zh_dyn(template, en, zh=None):
    """English text of a sentence whose template is the key in data/zh.json, so that a new version or a longer list keeps its translation."""
    s = template.format(**en)
    ZH_DYN[zh_col(s)] = (zh_col(template), en, zh or {})
    return s


def zh_col(s):
    return re.sub(r"\s+", " ", s).strip()


def zh_norm(s):
    """Replace numbers outside tags with {0}, {1}, ... so that counts in interface sentences can change."""
    nums, out = [], []
    for part in re.split(r"(<[^>]+>)", s):
        if part.startswith("<"):
            out.append(part)
        else:
            out.append(ZH_NUM.sub(lambda m: (nums.append(m.group(0)), "{%d}" % (len(nums) - 1))[1], part))
    return "".join(out), nums


def zh_get(tm, s):
    key = zh_col(s)
    if not key or not re.search(r"[A-Za-z]", key):
        return None
    if key in tm:
        return tm[key]
    if key in ZH_DYN:
        template, en, zh = ZH_DYN[key]
        if template in tm:
            return tm[template].format(**{**en, **zh})
    nkey, nums = zh_norm(key)
    if nums and nkey in tm:
        out = tm[nkey]
        for i, n in enumerate(nums):
            out = out.replace("{%d}" % i, n)
        return out
    return None


def zh_table():
    tm, js = {}, {}
    f = ROOT / "data" / "zh.json"
    if f.exists():
        d = json.loads(f.read_text())
        tm.update({zh_col(k): v for k, v in d.get("text", {}).items()}); js.update(d.get("js", {}))
    f = ROOT / "data" / "papers_zh.json"
    if f.exists():
        pz = json.loads(f.read_text())
        for p in PAPERS:
            z = pz.get(p["id"])
            if not z:
                continue
            for k in ("summary", "period", "sample_size", "sample"):
                if p.get(k) and z.get(k):
                    tm[zh_col(e(p[k]))] = e(z[k])
            if p.get("variables") and len(z.get("variables", [])) == len(p["variables"]):
                for en, zh in zip(p["variables"], z["variables"]):
                    tm[zh_col(e(en))] = e(zh)
    return tm, js


def zh_page(page, src, tm, js):
    def keep_ws(orig, new):
        return orig[:len(orig) - len(orig.lstrip())] + new + orig[len(orig.rstrip()):]

    def block(m):
        z = zh_get(tm, m.group(3))
        return m.group(0) if z is None else f"<{m.group(1)}{m.group(2)}>{keep_ws(m.group(3), z)}</{m.group(1)}>"

    def text(m):
        z = zh_get(tm, m.group(1))
        return m.group(0) if z is None else ">" + keep_ws(m.group(1), z) + "<"

    def attr(m):
        z = zh_get(tm, m.group(2))
        return m.group(0) if z is None else f'{m.group(1)}="{re.sub("<[^>]+>", "", z)}"'

    def script(m):
        body = m.group(2)

        def dq(q):                      # JSON payload values
            try:
                raw = json.loads(q.group(0))
            except ValueError:
                return q.group(0)
            z = zh_get(tm, e(raw)) if isinstance(raw, str) else None
            return q.group(0) if z is None else json.dumps(keep_ws(raw, html.unescape(re.sub("<[^>]+>", "", z))), ensure_ascii=False).replace("</", "<\\/")

        def sq(q):                      # interface strings written in the script itself
            inner = q.group(1)
            z = js.get(inner.strip())
            return q.group(0) if z is None else "'" + keep_ws(inner, z).replace("'", "\\'") + "'"

        body = re.sub(r'"(?:[^"\\\n]|\\.)*"', dq, body)
        body = re.sub(r"'((?:[^'\\\n]|\\.)*)'", sq, body)
        body = ZH_TEXT.sub(text, body)
        return m.group(1) + body + m.group(3)

    kept = []

    def hold(m):
        kept.append(m.group(0))
        return f"\x00{len(kept) - 1}\x00"

    parts = re.split(r"(<script\b[^>]*>.*?</script>)", src, flags=re.S)
    for i, part in enumerate(parts):
        if part.startswith("<script"):
            parts[i] = re.sub(r"(<script\b[^>]*>)(.*?)(</script>)", script, part, flags=re.S)
        else:
            part = ZH_META.sub(lambda m: m.group(1) + (re.sub("<[^>]+>", "", zh_get(tm, m.group(2)) or m.group(2))) + m.group(3), part)
            part = ZH_KEEP.sub(hold, part)
            part = ZH_LEAF.sub(block, part)
            part = ZH_TEXT.sub(text, part)
            parts[i] = ZH_ATTR.sub(attr, part)
    out = re.sub("\x00(\\d+)\x00", lambda m: kept[int(m.group(1))], "".join(parts))
    out = out.replace('<html lang="en">', '<html lang="zh-Hans">', 1)
    out = out.replace(f'<link rel="canonical" href="{SITE}', f'<link rel="canonical" href="{SITE}zh/', 1)
    out = out.replace(f'<meta property="og:url" content="{SITE}', f'<meta property="og:url" content="{SITE}zh/', 1)
    out = re.sub(r'(<meta property="og:site_name" content="[^"]*">)', r'\1\n    <meta property="og:locale" content="zh_CN">', out, count=1)
    # no Google Fonts on the Chinese pages (not reachable everywhere); system serif fonts are set in the stylesheet
    out = re.sub(r'\s*<link rel="preconnect" href="https://fonts\.g[^>]*>', "", out)
    out = re.sub(r'\s*<link href="https://fonts\.googleapis\.com[^>]*>', "", out)
    out = out.replace('src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js"', 'src="../vendor/d3.min.js"')
    out = re.sub(r'(?<=["\'(])(css|files|vendor)/', r"../\1/", out)
    out = re.sub(r'href="(packages/[\w-]+\.html)"', r'href="../\1#zh"', out)
    sw_en = f'<p class="lang-switch"><span class="cur">EN</span><a href="zh/{page}" lang="zh-Hans" hreflang="zh-Hans">中文</a></p>'
    assert sw_en in out, page
    out = out.replace(sw_en, f'<p class="lang-switch"><a href="../{page}" lang="en" hreflang="en">EN</a><span class="cur">中文</span></p>')
    return out


def build_zh(pages, datamark, put):
    tm, js = zh_table()
    if not tm:
        return 0
    (ROOT / "zh").mkdir(exist_ok=True)
    if DV_PAGE in pages:   # this page and the next are built once in each language
        pages = {**pages, DV_PAGE: build_definitions(zh=True)}
    if CH_PAGE in datamark:
        datamark = {**datamark, CH_PAGE: build_charts(zh=True)}
    for page, src in pages.items():
        (ROOT / "zh" / page).write_text(put(zh_page(page, src, tm, js), None, False))
    for page, src in datamark.items():
        (ROOT / "zh" / DM_DIR).mkdir(exist_ok=True)
        (ROOT / "zh" / DM_DIR / DM_PAGES[page]).write_text(put(zh_page(page, src, tm, js), page, True))
    pages = {**pages, **datamark}
    missing = [p["id"] for p in PAPERS if zh_col(e(p["summary"])) not in tm]
    if missing:
        print(f"zh: {len(missing)} papers have no Chinese summary and are shown in English: {', '.join(missing[:8])}{' ...' if len(missing) > 8 else ''}")
    return len(pages)


def sitemap(pages, with_zh):
    """Every page, with its Chinese twin as an alternate, for submission in Google Search Console."""
    out = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
    for name in pages:
        path = name[:-len("index.html")] if name.endswith("index.html") else name
        alts = f'    <xhtml:link rel="alternate" hreflang="en" href="{SITE}{path}"/>\n    <xhtml:link rel="alternate" hreflang="zh-Hans" href="{SITE}zh/{path}"/>\n' if with_zh else ""
        for loc in [SITE + path] + ([SITE + "zh/" + path] if with_zh else []):
            out += f"  <url>\n    <loc>{loc}</loc>\n{alts}  </url>\n"
    for name in ["index"] * bool(PACKAGES) + PACKAGES:
        out += f"  <url>\n    <loc>{SITE}packages/{'' if name == 'index' else name + '.html'}</loc>\n  </url>\n"
    return out + "</urlset>\n"


REDIRECTS = {"sandbox.html": DM_DIR + "/", DM_DIR + "/definitions.html": "../definitions.html", "teaching.html": DM_DIR + "/teaching.html", "themes.html": "lifecycle.html", "codebook.html": "variables.html", "assistants.html": "publication.html#assistants", "acknowledgments.html": "publication.html#funding"}


def redirect_page(target):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>Moved</title><meta name="robots" content="noindex">
<link rel="canonical" href="{target}"><script>location.replace('{target}' + ('{target}'.indexOf('#') < 0 ? location.hash : ''));</script>
<meta http-equiv="refresh" content="0; url={target}"></head><body><p>This page has moved to <a href="{target}">{target}</a>.</p></body></html>
"""


if __name__ == "__main__":
    built = {
        "index.html": build_index(), "papers.html": build_papers(), "variables.html": build_variables(),
        "breaks.html": build_breaks(), "samples.html": build_samples(), "lifecycle.html": build_lifecycle(),
        "survey.html": build_survey(), "ideas.html": build_ideas(),
    }
    if NETWORK:
        built["network.html"] = build_network(); built["schools.html"] = build_schools()
    if PUB:
        built["publication.html"] = build_publication()
    datamark = {**build_sandbox(), "review.html": build_review(), "teaching.html": build_teaching()} if SANDBOX else {}
    relink, moved = dm_anchors(dict(datamark)) if datamark else ((lambda src, own: src), "")
    if DEFS and datamark:
        built[DV_PAGE] = build_definitions()
    if CHARTS and datamark:
        ch_zip()
        datamark[CH_PAGE] = build_charts()
    put = lambda src, own, inside: place(relink(src, own).replace("<!--dm-moved-->\n", moved), inside)
    # "Papers per researcher" (build_productivity) is not published for now
    variables_workbook()
    for old, new in REDIRECTS.items():   # pages that were merged into others, or moved, keep working as links
        if DM_DIR in old + new and not datamark:
            continue
        for d in ("", "zh/"):
            (ROOT / (d + old)).write_text(redirect_page(new))
    for name, src in built.items():
        (ROOT / name).write_text(put(src, None, False))
    for name, src in datamark.items():
        (ROOT / DM_DIR).mkdir(exist_ok=True)
        (ROOT / DM_DIR / DM_PAGES[name]).write_text(put(src, name, True))
    n_zh = build_zh(built, datamark, put)
    (ROOT / "sitemap.xml").write_text(sitemap(list(built) + [DM_DIR + "/" + DM_PAGES[n] for n in datamark], n_zh))
    built.update(datamark)
    print(f"built {len(built)} pages from {len(PAPERS)} papers and {len(VARS['individual']) + len(VARS['firm'])} registers" + (f", plus {n_zh} Chinese pages in zh/" if n_zh else ""))
