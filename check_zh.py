"""Checks that the Chinese Datamark pages say the same as the English ones. Nothing is written. Run after build.py:  python3 check_zh.py

For definitions.html and every page in datamark/, and their copies in zh/: the same elements in the same number, the same links and ids, and no English sentence
left in the Chinese page. definitions.html is written in both languages
by build.py, and review.html quotes an English text: of these only links and ids are compared."""
import html, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OWN = {"definitions.html", "review.html"}
LEAF = re.compile(r"<(p|li|h[1-4]|th|td|dt|dd|summary|option|figcaption|b)\b([^>]*)>((?:(?!<(?:p|li|h[1-4]|th|td|dt|dd|summary|option|figcaption|div|table)\b).)*?)</\1>", re.S)
FOREIGN = re.compile(r'<code>.*?</code>|<(\w+)[^>]*(?:lang="da"|translate="no")[^>]*>.*?</\1>|<a\b[^>]*>.*?</a>', re.S)   # names, Danish and the words of links


def body(page):
    return re.sub(r'<script.*?</script>|<head>.*?</head>|<p class="lang-switch">.*?</p>', "", page.read_text(encoding="utf-8"), flags=re.S)


def english(text):
    """The words of a piece of a Chinese page if it holds none in Chinese and at least four in English."""
    plain = html.unescape(re.sub(r"<[^>]+>", "", FOREIGN.sub("", text))).strip()
    return plain if len(re.findall(r"\b[a-z]{2,}\b", plain)) > 3 and not re.search(r"[\u4e00-\u9fff]", plain) else ""


bad = 0
for page in [ROOT / "definitions.html"] + [p for p in sorted(ROOT.glob("datamark/[!.]*.html")) if 'http-equiv="refresh"' not in p.read_text(encoding="utf-8")]:      # not the pages that moved
    en, zh = body(page), body(ROOT / "zh" / page.relative_to(ROOT))
    wrong = []
    if page.name not in OWN:
        less = Counter(re.findall(r"<(\w+)", en))
        less.subtract(Counter(re.findall(r"<(\w+)", zh)))
        wrong += [f"{n} more <{t}> in English" for t, n in less.items() if n]
        wrong += [f"not translated: {x[:120]}" for _, attr, t in LEAF.findall(zh) if 'lang="da"' not in attr and 'translate="no"' not in attr and (x := english(t))]
    values = lambda s, name: Counter(re.sub(r"^(?:\.\./)*(packages/.*?)(?:#zh)?$", r"\1", x.replace("../../", "../").replace("/figure-out/zh/", "/figure-out/")) for x in re.findall(rf'\b{name}="([^"]+)"', s) if not re.search(r"\.\./(zh/)?datamark/", x))   # not the switch of language
    links, ids = ([values(s, name) for s in (en, zh)] for name in ("href", "id"))
    wrong += [f"only in one language: {x}" for a, b in (links, ids) for x in (a - b) + (b - a)]
    bad += len(wrong)
    print(page.name, "same" if not wrong else "\n  " + "\n  ".join(wrong))
sys.exit(1 if bad else 0)
