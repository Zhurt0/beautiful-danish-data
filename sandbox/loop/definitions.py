"""Apply each paper's own variable definitions to a sandbox town and ask five questions of every one.

  1 computes           the translation returns a frame; it does not stop on a register, year or variable the sandbox lacks
  2 not degenerate     there are values, and more than one of them
  3 within bounds      the values respect the code's own limits or categories
  4 coherent in time   it behaves over time as the definition says (constant within person, rises by one a year, never
                       switches back), or else its yearly level does not jump
  5 near the paper     close to a descriptive statistic the paper publishes for it

The definitions are a language model's reading of the code (the Extractor role), re-expressed in Python because no
Stata, R or SAS is installed here. They live outside the public repository (loop/local); this script writes only
pointers and results.

Run: python3 sandbox/loop/definitions.py
Writes definitions.csv, definition_checks.csv, concept_agreement.csv and sample_rows.csv next to this file."""
import csv, glob, importlib, json, os, re, sys, traceback

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "local", "defs"))
from sbdata import SB, Missing   # noqa: E402

# Proposed tolerances (Phase 1 proposal, to be agreed)
TOL = {"within_bounds": 1.0,          # every value inside the code's own bounds
       "constant_within_person": 0.99,   # share of people whose value never changes
       "step": 0.99,                  # share of person-year steps that follow the stated rule
       "jump_share": 0.10,            # a share may move 10 points from one year to the next
       "jump_mean": 0.25,             # a mean or median may move 25% from one year to the next
       "jump_distribution": 0.15,     # total variation distance between consecutive years, categorical
       "published_share": 0.10,       # a share within 10 points of the published one
       "published_level": 0.25}       # a level within 25% of the published one


def value_column(df, name):
    if name in df.columns:
        return name
    rest = [c for c in df.columns if c not in ("PNR", "YEAR")]
    return rest[-1] if rest else None


def as_number(s):
    if s.dtype == bool:
        return s.astype(float)
    if pd.api.types.is_numeric_dtype(s):
        return s.astype(float)
    return None


def over_time(df, col, d):
    """(passes, what was measured) for level 4."""
    rule = (d.get("over_time") or "none").lower()
    if "YEAR" not in df.columns or df.YEAR.nunique() < 2:
        return None, "one year or no year: nothing to compare"
    g = df.dropna(subset=[col]).sort_values(["PNR", "YEAR"]) if "PNR" in df.columns else df.dropna(subset=[col])
    num = as_number(g[col])
    if "constant" in rule and "PNR" in g.columns:
        share = float((g.groupby("PNR")[col].nunique() <= 1).mean())
        return share >= TOL["constant_within_person"], f"constant within person for {share:.1%} of people"
    if ("rises by one" in rule or "never switches" in rule) and num is not None and "PNR" in g.columns:
        step = num.groupby(g.PNR).diff()
        gap = g.YEAR.groupby(g.PNR).diff()
        ok = (step == gap) if "rises by one" in rule else (step >= 0)
        share = float(ok[gap.notna()].mean()) if gap.notna().any() else 1.0
        return share >= TOL["step"], f"{rule}: holds for {share:.1%} of year-to-year steps"
    kind = (d.get("kind") or "").lower()
    if num is not None and kind in ("binary", "continuous", "count"):
        by = num.groupby(g.YEAR).mean() if kind == "binary" else num.groupby(g.YEAR).median() if kind == "continuous" else num.groupby(g.YEAR).mean()
        if kind == "binary":
            jump = float(by.diff().abs().max())
            return jump <= TOL["jump_share"], f"share moves at most {100 * jump:.1f} points between years"
        base = by.abs().shift().replace(0, np.nan)
        jump = float((by.diff().abs() / base).max()) if base.notna().any() else 0.0
        jump = 0.0 if np.isnan(jump) else jump
        return jump <= TOL["jump_mean"], f"yearly {'median' if kind == 'continuous' else 'mean'} moves at most {100 * jump:.0f}% between years"
    dist = pd.crosstab(g.YEAR, g[col].astype(str), normalize="index")
    tv = float(dist.diff().abs().sum(axis=1).max() / 2) if len(dist) > 1 else 0.0
    return tv <= TOL["jump_distribution"], f"distribution moves at most {tv:.2f} (total variation) between years"


def published(df, col, d):
    """(passes, note) for level 5; None when the paper publishes nothing that can be compared directly."""
    p = d.get("published") or {}
    v = p.get("value")
    if not isinstance(v, (int, float)):
        return None, "no published statistic for this variable"
    unit = (p.get("unit") or "").lower()
    num = as_number(df[col].dropna())
    if num is None or not len(num):
        return None, "published statistic is not a mean or share of this variable"
    if re.search(r"\b(share|fraction|proportion|percent|per cent|rate)\b", unit) and not re.search(r"penalt|effect|coefficient|elasticit|estimate", unit):
        mine = float(num.mean())
        pv = v / 100 if v > 1 else v
        return abs(mine - pv) <= TOL["published_share"], f"sandbox {mine:.3f}, paper {pv:.3f} ({p.get('where', '')})"
    if re.search(r"\b(mean|average|median|dkk|kroner|years|age)\b", unit) and not re.search(r"penalt|effect|coefficient|elasticit|estimate", unit):
        mine = float(num.median() if "median" in unit else num.mean())
        return (abs(mine - v) <= TOL["published_level"] * abs(v)) if v else None, f"sandbox {mine:,.2f}, paper {v:,.2f} ({p.get('where', '')})"
    return None, "the published number is an estimate, not a descriptive statistic of this variable"


def check(mod, d, sb):
    row = {"computes": 0, "not_degenerate": "", "within_bounds": "", "coherent_over_time": "", "near_published": "", "stops_on": "", "note": "", "rows": "", "frame": None}
    fn = getattr(mod, d.get("function") or "d_" + d["name"], None)
    if fn is None:
        row["stops_on"] = "translation: function not found"
        return row
    try:
        df = fn(sb)
    except Missing as e:
        row["stops_on"] = "sandbox lacks: " + str(e)
        return row
    except Exception as e:   # a bug in the translation is not a fact about the sandbox
        row["stops_on"] = "translation error: " + type(e).__name__ + ": " + str(e)[:120]
        return row
    col = value_column(df, d["name"])
    if col is None or not len(df):
        row.update(computes=1, not_degenerate=0, rows=len(df), note="no rows")
        return row
    row.update(computes=1, rows=len(df), frame=df.rename(columns={col: "value"}))
    s = df[col]
    s = s[s.notna() & (s.astype(str) != "")]
    b, cats = d.get("bounds") or {}, d.get("categories")
    plain = isinstance(cats, list) and cats and all(not isinstance(c, (dict, list)) for c in cats)
    as_text = lambda x: str(int(x)) if isinstance(x, (int, float, np.integer, np.floating)) and not isinstance(x, bool) and float(x).is_integer() else str(x)
    empty = sorted({as_text(c) for c in cats} - set(s.map(as_text))) if plain else []
    row["not_degenerate"] = int(len(s) > 0 and s.nunique() > 1 and not empty)
    if not row["not_degenerate"]:
        row["note"] = f"{s.nunique()} distinct value(s) in {len(s)} filled rows" + (f"; categories the code defines but no row has: {', '.join(empty[:8])}" if empty else "")
        return row
    notes = []
    num = as_number(s)
    inside = None
    if num is not None and (b.get("low") is not None or b.get("high") is not None):
        ok = pd.Series(True, index=num.index)
        if isinstance(b.get("low"), (int, float)):
            ok &= num >= b["low"]
        if isinstance(b.get("high"), (int, float)):
            ok &= num <= b["high"]
        inside = float(ok.mean())
        notes.append(f"{inside:.1%} inside the code's bounds")
    elif isinstance(cats, list) and cats and all(not isinstance(c, (dict, list)) for c in cats):
        allowed = {str(c) for c in cats} | {str(float(c)) for c in cats if isinstance(c, (int, float))} | {str(int(c)) for c in cats if isinstance(c, (int, float)) and float(c).is_integer()}
        vals = s.map(lambda x: str(int(x)) if isinstance(x, (int, float, np.integer, np.floating)) and float(x).is_integer() else str(x))
        inside = float(vals.isin(allowed).mean())
        notes.append(f"{inside:.1%} in the code's categories")
    row["within_bounds"] = "" if inside is None else int(inside >= TOL["within_bounds"])
    if inside is not None and inside < TOL["within_bounds"]:
        row["note"] = "; ".join(notes)
        return row
    ok, what = over_time(df, col, d)
    notes.append(what)
    row["coherent_over_time"] = "" if ok is None else int(ok)
    if ok is False:
        row["note"] = "; ".join(notes)
        return row
    ok, what = published(df, col, d)
    notes.append(what)
    row["near_published"] = "" if ok is None else int(ok)
    row["note"] = "; ".join(notes)
    return row


def agreement(a, b, kind):
    """How far two papers' versions of one concept agree on the people (and years) both cover."""
    keys = [k for k in ("PNR", "YEAR") if k in a.columns and k in b.columns]
    if not keys:
        return None
    m = a[keys + ["value"]].drop_duplicates(keys).merge(b[keys + ["value"]].drop_duplicates(keys), on=keys, suffixes=("_a", "_b")).dropna()
    if len(m) < 30:
        return {"common_rows": len(m), "measure": "too few common rows", "value": ""}
    x, y = as_number(m.value_a), as_number(m.value_b)
    if kind == "continuous" and x is not None and y is not None:
        r = float(np.corrcoef(x, y)[0, 1]) if x.std() and y.std() else float("nan")
        return {"common_rows": len(m), "measure": "correlation", "value": round(r, 3), "ratio_of_means": round(float(x.mean() / y.mean()), 3) if y.mean() else ""}
    return {"common_rows": len(m), "measure": "share equal", "value": round(float((m.value_a.astype(str) == m.value_b.astype(str)).mean() if x is None or y is None else (x == y).mean()), 3),
            "ratio_of_means": round(float(x.mean() / y.mean()), 3) if x is not None and y is not None and y.mean() else ""}


def main():
    sb = SB()
    table, checks, samples, frames = [], [], [], {}
    for path in sorted(glob.glob(os.path.join(HERE, "local", "extract", "*.json"))):
        j = json.load(open(path))
        paper = j["paper"]
        try:
            mod = importlib.import_module(paper)
        except Exception as e:
            print(paper, "module does not import:", e)
            continue
        for d in j["definitions"]:
            where = "; ".join(f"{os.path.basename(w['file'])}:{w['lines'][0]}-{w['lines'][-1]}" for w in d.get("where", []))
            reads = " ".join(sorted({f"{r['register']}.{r['variable']}" for r in d.get("reads", [])}))
            b, p = d.get("bounds") or {}, d.get("published") or {}
            table.append({"paper": paper, "variable": d["name"], "concept": d.get("concept", ""), "defined_at": where, "raw_variables": reads, "unit": d.get("unit", ""), "kind": d.get("kind", ""),
                          "categories": json.dumps(d.get("categories")) if d.get("categories") else "", "bound_low": "" if b.get("low") is None else b["low"], "bound_high": "" if b.get("high") is None else b["high"],
                          "over_time": d.get("over_time", ""), "published_value": "" if p.get("value") is None else p["value"], "published_unit": p.get("unit", "") or "", "published_where": p.get("where", "") or "",
                          "confidence": d.get("confidence", ""), "resolved": "language model (Extractor), not run"})
            r = check(mod, d, sb)
            if r["frame"] is not None:
                frames[(paper, d.get("concept", d["name"]), d["name"], d.get("kind", ""))] = r["frame"]
            checks.append({"paper": paper, "variable": d["name"], "concept": d.get("concept", ""), **{k: v for k, v in r.items() if k != "frame"}})
        try:
            frame, steps = mod.sample(sb)
            first = steps[0][1] if steps else 0
            for i, (what, n) in enumerate(steps):
                samples.append({"paper": paper, "step": i, "what": what, "rows_left": int(n), "share_of_start": round(n / first, 4) if first else ""})
        except Missing as e:
            samples.append({"paper": paper, "step": 0, "what": "stops: sandbox lacks " + str(e), "rows_left": "", "share_of_start": ""})
        except Exception as e:
            samples.append({"paper": paper, "step": 0, "what": "translation error: " + type(e).__name__ + ": " + str(e)[:120], "rows_left": "", "share_of_start": ""})
            traceback.print_exc()

    agree = []
    by_concept = {}
    for (paper, concept, name, kind), f in frames.items():
        by_concept.setdefault(concept, []).append((paper, name, kind, f))
    for concept, items in sorted(by_concept.items()):
        papers = sorted({i[0] for i in items})
        if len(papers) < 2:
            continue
        for i in range(len(items)):
            for k in range(i + 1, len(items)):
                a, b = items[i], items[k]
                if a[0] == b[0]:
                    continue
                r = agreement(a[3], b[3], a[2] if a[2] == b[2] else "mixed")
                if r:
                    agree.append({"concept": concept, "paper_a": a[0], "variable_a": a[1], "paper_b": b[0], "variable_b": b[1], **r})
    concepts = {}
    for t in table:
        concepts.setdefault(t["concept"], set()).add(t["paper"])

    for name, rows in (("definitions.csv", table), ("definition_checks.csv", checks), ("concept_agreement.csv", agree), ("sample_rows.csv", samples)):
        if not rows:
            continue
        fields = list(dict.fromkeys(k for r in rows for k in r))
        with open(os.path.join(HERE, name), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    n = len(checks)
    lv = lambda k: sum(1 for c in checks if c[k] == 1)
    na = lambda k: sum(1 for c in checks if c["computes"] == 1 and c[k] == "")
    print(f"derived variables: {n} | 1 computes {lv('computes')} | 2 not degenerate {lv('not_degenerate')} | 3 within bounds {lv('within_bounds')} (no bounds given: {na('within_bounds')}) | "
          f"4 coherent over time {lv('coherent_over_time')} (nothing to compare: {na('coherent_over_time')}) | 5 near published {lv('near_published')} (nothing comparable: {na('near_published')})")
    for paper in sorted({c["paper"] for c in checks}):
        cs = [c for c in checks if c["paper"] == paper]
        print(f"  {paper:<14} {len(cs):>3} definitions, computes {sum(c['computes'] for c in cs)}, stops on the sandbox {sum(1 for c in cs if c['stops_on'].startswith('sandbox'))}, translation errors {sum(1 for c in cs if c['stops_on'].startswith('translation'))}")
    print("concepts defined by two or more papers:", sorted(k for k, v in concepts.items() if len(v) > 1))
    json.dump({"tolerances": TOL, "definitions": n, "computes": lv("computes"), "not_degenerate": lv("not_degenerate"), "within_bounds": lv("within_bounds"), "no_bounds_given": na("within_bounds"),
               "coherent_over_time": lv("coherent_over_time"), "nothing_to_compare_over_time": na("coherent_over_time"), "near_published": lv("near_published"), "nothing_comparable_published": na("near_published"),
               "concepts_in_two_or_more_papers": {k: sorted(v) for k, v in concepts.items() if len(v) > 1}}, open(os.path.join(HERE, "definitions_summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
