"""One figure per design of the published population with its uncertainty, and one of the average over other seeds.

Run: python3 sandbox/loop/benchmarks/figures.py            (after run.py --published) figures/<design>_published.png, and the
                                                           copies the page shows, files/sandbox/benchmark-<design>.png
     python3 sandbox/loop/benchmarks/figures.py --seeds    figures/<design>_seeds.png. The results/seed_*.json in git are
                                                           version 0.6 at 10,000 people, with nothing planted.
Every figure says which version it shows and whether the effect in it is planted. The words under a title state numbers and
no verdict, so that they stay true when the files change."""
import glob, json, os, sys, textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from designs import ADAPTED   # noqa: E402

NAVY, BLUE, SKY, PALE, MIST = "#03045e", "#3375b1", "#50b1d4", "#a2deed", "#d1eff7"
INK, SOFT, GRID = "#1c2333", "#5d6675", "#e6e9ee"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
                     "xtick.major.size": 0, "ytick.major.size": 0, "legend.frameon": False, "figure.facecolor": "white", "savefig.facecolor": "white"})
SEQ = [PALE, SKY, BLUE, NAVY]   # the four quartiles of workplace pay, low to high


WHAT = ("seeds",) if "--seeds" in sys.argv else ("published",)
SEEDS_NOTE = "Version 0.6, 10,000 people in each population. Nothing is planted."
BUILD = {}


def pub_note(design):
    if design == "child_penalty" and BUILD["is_planted"]:
        return f"{BUILD['name']} {BUILD['version']}, {BUILD['start']:,} made-up people. PLANTED on purpose, after Kleven, Landais and Søgaard (2019); not evidence about Denmark."
    return f"{BUILD['name']} {BUILD['version']}, {BUILD['start']:,} made-up people. This effect is not planted. Not evidence about Denmark."


def load():
    pub = json.load(open(os.path.join(HERE, "results", "published.json")))
    seeds = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(HERE, "results", "seed_*.json")), key=lambda f: int(f.split("_")[-1].split(".")[0]))]
    return pub, seeds


def frame(fig, title, sub, design, n_line):
    fig.text(0.06, 0.965, title, fontsize=14, color=INK, weight="bold", va="top")
    fig.text(0.06, 0.915, "\n".join(l for part in sub.split("\n") for l in textwrap.wrap(part, 104)), fontsize=10.5, color=SOFT, va="top", linespacing=1.3)
    note = (SEEDS_NOTE if WHAT == ("seeds",) else pub_note(design)) + " " + n_line + " Adapted: " + ADAPTED[design]
    fig.text(0.06, 0.012, "\n".join(textwrap.wrap(note, 138)), fontsize=7.8, color=SOFT, va="bottom", linespacing=1.35)


def line(ax, x, y, color, label, lo=None, hi=None, band_label=None):
    if lo is not None:
        ax.fill_between(x, lo, hi, color=color, alpha=0.13, linewidth=0, label=band_label)
    ax.plot(x, y, color=color, linewidth=2, marker="o", markersize=6.5, markeredgecolor="white", markeredgewidth=1.6, label=label, solid_capstyle="round")


def ref(ax, x=None, y=None, text=None):
    if x is not None:
        ax.axvline(x, color=SOFT, linewidth=1.3, linestyle=(0, (6, 4)), zorder=1)
        if text:
            ax.annotate(text, (x, 1), xycoords=("data", "axes fraction"), xytext=(5, -3), textcoords="offset points", fontsize=8.5, color=SOFT, va="top")
    if y is not None:
        ax.axhline(y, color=SOFT, linewidth=1.3, linestyle=(0, (6, 4)), zorder=1)


WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "files", "sandbox")   # the site shows the published population


def save(fig, name):
    path = os.path.join(HERE, "figures", name + ".png")
    fig.savefig(path, dpi=200)
    if name.endswith("_published") and os.path.isdir(WEB):
        fig.savefig(os.path.join(WEB, "benchmark-" + name[:-len("_published")].replace("_", "-") + ".png"), dpi=130)
    plt.close(fig)
    print("wrote", os.path.relpath(path, os.path.dirname(os.path.dirname(HERE))))


def pct(ax):
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:+.0f}%" if v else "0%"))


def stack(seeds, *path):
    def get(r):
        for k in path:
            r = r[k]
        return r
    return np.array([get(s) for s in seeds], float)


# ---------------------------------------------------------------------------------------------------------------------
def penalty_se(r):
    """The standard error of the penalty in year 10: women and men are separate regressions, treated as independent."""
    w, m, k = r["women"], r["men"], r["t"].index(10)
    return (w["alpha_se"][k] ** 2 + m["alpha_se"][k] ** 2) ** 0.5 / w["counterfactual"][k]


def child_penalty(pub, seeds):
    r = pub["child_penalty"]
    t = np.array(r["t"])
    for kind in WHAT:
        fig, ax = plt.subplots(figsize=(9, 5.8))
        fig.subplots_adjust(left=0.08, right=0.97, top=0.8, bottom=0.2)
        for name, color, lab in (("women", NAVY, "Mothers"), ("men", SKY, "Fathers")):
            if kind == "published":
                p, se = 100 * np.array(r[name]["P"]), 100 * np.array(r[name]["P_se"])
                line(ax, t, p, color, lab, p - 1.96 * se, p + 1.96 * se)
            else:
                P = 100 * stack(seeds, "child_penalty", name, "P")
                line(ax, t, P.mean(0), color, lab, P.min(0), P.max(0))
        ref(ax, y=0)
        ref(ax, x=-0.5, text="first child born")
        pct(ax)
        ax.set_xticks(t)
        ax.set_xlabel("Years since the birth of the first child")
        ax.set_ylabel("Earnings, relative to the year before the birth")
        ax.legend(loc="lower right", ncols=2)
        if kind == "published":
            frame(fig, "Earnings around a first child" + (": a planted effect" if BUILD["is_planted"] else ""),
                  f"Gap between fathers and mothers ten years after the birth: {100 * r['penalty_year_10']:.1f}% (±{196 * penalty_se(r):.1f}); in years 5 to 10: {100 * r['penalty_years_5_to_10']:.1f}%. Bands: 95% intervals.", "child_penalty",
                  f"{r['parents']:,} parents; {min(r['women']['n'])} to {max(r['women']['n'])} mothers and {min(r['men']['n'])} to {max(r['men']['n'])} fathers at each year.")
        else:
            pen = 100 * stack(seeds, "child_penalty", "penalty_years_5_to_10")
            frame(fig, f"Earnings around a first child: average of {len(seeds)} other seeds",
                  f"Gap in years 5 to 10: {pen.mean():+.1f}% on average (from {pen.min():+.1f}% to {pen.max():+.1f}%). Bands: lowest to highest population.", "child_penalty",
                  f"{int(stack(seeds, 'child_penalty', 'parents').mean()):,} parents per population on average.")
        save(fig, "child_penalty_" + kind)


def firm_movers(pub, seeds):
    r = pub["firm_movers"]
    k = np.array(r["k"])
    for kind in WHAT:
        fig, axes = plt.subplots(1, 2, figsize=(9, 5.8), sharey=True)
        fig.subplots_adjust(left=0.08, right=0.97, top=0.8, bottom=0.2, wspace=0.08)
        for ax, o, head in ((axes[0], 1, "Leaving a workplace in the lowest-paid quarter"), (axes[1], 4, "Leaving a workplace in the highest-paid quarter")):
            for d in (1, 2, 3, 4):
                if kind == "published":
                    c = r["cells"][f"{o}->{d}"]
                    m, se = np.array(c["mean"]), np.array(c["se"])
                    ax.errorbar(k + (d - 2.5) * 0.045, m, yerr=1.96 * se, color=SEQ[d - 1], linewidth=1, capsize=0, zorder=2)
                    ax.plot(k + (d - 2.5) * 0.045, m, color=SEQ[d - 1], linewidth=2, marker="o", markersize=6.5, markeredgecolor="white", markeredgewidth=1.6, label=f"to quarter {d}", zorder=3)
                else:
                    M = stack(seeds, "firm_movers", "cells", f"{o}->{d}", "mean")
                    ax.fill_between(k, M.min(0), M.max(0), color=SEQ[d - 1], alpha=0.13, linewidth=0)
                    ax.plot(k, M.mean(0), color=SEQ[d - 1], linewidth=2, marker="o", markersize=6.5, markeredgecolor="white", markeredgewidth=1.6, label=f"to quarter {d}", zorder=3)
            ref(ax, x=-0.5, text="moves")
            ax.set_title(head, fontsize=10, color=INK, loc="left", pad=8)
            ax.set_xticks(k)
            ax.set_xlabel("Years since the move")
        axes[0].set_ylabel("Mean log hourly wage")
        axes[1].legend(loc="lower right", ncols=2, title="Workplace joined, by pay level (1 lowest)", title_fontsize=8.5, fontsize=8.5)
        if kind == "published":
            up, down = r["cells"]["1->4"], r["cells"]["4->1"]
            ns = [c["n"] for c in r["cells"].values()]
            frame(fig, "Wages of people who change workplace",
                  f"Change in the hourly wage, lowest to highest quarter {100 * up['change']:+.1f}% (±{196 * up['change_se']:.1f}), highest to lowest {100 * down['change']:+.1f}% (±{196 * down['change_se']:.1f}). Bars: 95% intervals.",
                  "firm_movers", f"{r['movers']:,} moves; {min(ns)} to {max(ns)} in each of the 16 origin-destination cells.")
        else:
            up, down = 100 * stack(seeds, "firm_movers", "cells", "1->4", "change"), 100 * stack(seeds, "firm_movers", "cells", "4->1", "change")
            frame(fig, f"Wages of people who change workplace: average of {len(seeds)} other seeds",
                  f"No population has a workplace pay premium: lowest to highest quarter {up.mean():+.1f}% on average, highest to lowest {down.mean():+.1f}%. Bands: lowest to highest population.",
                  "firm_movers", f"{int(stack(seeds, 'firm_movers', 'movers').mean()):,} moves per population on average.")
        save(fig, "firm_movers_" + kind)


def job_loss(pub, seeds):
    r = pub["job_loss"]
    t = np.array(r["t"])
    for kind in WHAT:
        fig, axes = plt.subplots(1, 2, figsize=(9, 5.8))
        fig.subplots_adjust(left=0.08, right=0.97, top=0.8, bottom=0.2, wspace=0.24)
        if kind == "published":
            e, es = 100 * np.array(r["earnings"]["delta_share"]), 100 * np.array(r["earnings"]["se_share"])
            p, ps = np.array(r["prescriptions"]["delta"]), np.array(r["prescriptions"]["se"])
            line(axes[0], t, e, NAVY, None, e - 1.96 * es, e + 1.96 * es)
            line(axes[1], t, p, NAVY, None, p - 1.96 * ps, p + 1.96 * ps)
        else:
            E, P = 100 * stack(seeds, "job_loss", "earnings", "delta_share"), stack(seeds, "job_loss", "prescriptions", "delta")
            line(axes[0], t, E.mean(0), NAVY, None, E.min(0), E.max(0))
            line(axes[1], t, P.mean(0), NAVY, None, P.min(0), P.max(0))
        for ax, head in ((axes[0], "Earnings, relative to three years before"), (axes[1], "Prescriptions redeemed in the year, change")):
            ref(ax, y=0)
            ref(ax, x=-0.5, text="job lost")
            ax.set_title(head, fontsize=10, color=INK, loc="left", pad=8)
            ax.set_xticks(t[::2] + 1)
            ax.set_xlabel("Years since the job loss")
        pct(axes[0])
        if kind == "published":
            frame(fig, "Earnings and prescriptions after job loss",
                  f"Earnings in the year of the loss: {100 * r['earnings']['delta_share'][5]:+.1f}%; five years after: {100 * r['earnings']['delta_share'][10]:+.1f}%.\nPrescriptions: {r['prescriptions']['mean_3_years_before']:.1f} a year before the loss. Bands: 95% intervals.",
                  "job_loss", f"{r['displaced']} job losers and {r['controls']:,} others; {min(r['n'])} to {max(r['n'])} job losers at each year.")
        else:
            E = 100 * stack(seeds, "job_loss", "earnings", "delta_share")
            frame(fig, f"Earnings and prescriptions after job loss: average of {len(seeds)} other seeds",
                  f"In the year of the loss earnings change by {E[:, 5].mean():+.1f}% on average (from {E[:, 5].min():+.1f}% to {E[:, 5].max():+.1f}%).\nBands: lowest to highest population.",
                  "job_loss", f"{int(stack(seeds, 'job_loss', 'displaced').mean())} job losers per population on average (from {int(stack(seeds, 'job_loss', 'displaced').min())} to {int(stack(seeds, 'job_loss', 'displaced').max())}).")
        save(fig, "job_loss_" + kind)


def bunching(pub, seeds):
    r = pub["bunching"]
    x = np.array(r["centers"]) / 1000
    for kind in WHAT:
        fig, ax = plt.subplots(figsize=(9, 5.8))
        fig.subplots_adjust(left=0.08, right=0.97, top=0.8, bottom=0.2)
        if kind == "published":
            c = np.array(r["counts"], float)
            line(ax, x, c, NAVY, "Wage earners in the bin", c - 1.96 * np.sqrt(c), c + 1.96 * np.sqrt(c))
            ax.plot(x, r["fit"], color=SKY, linewidth=2, label="Smooth curve fitted away from the threshold")
            ax.set_ylabel("Wage earners per DKK 2,500 bin, 2008-2024 pooled")
        else:
            C = stack(seeds, "bunching", "counts")
            C = 100 * C / C.sum(1, keepdims=True)
            line(ax, x, C.mean(0), NAVY, "Share of wage earners in the bin", C.min(0), C.max(0))
            ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.1f}%"))
            ax.set_ylabel("Share of the wage earners in the window")
        ref(ax, x=0, text="top-tax threshold")
        ax.set_xlabel("Income relative to the top-tax threshold of the year, DKK 1,000")
        ax.set_ylim(bottom=0)
        ax.legend(loc="lower left")
        if kind == "published":
            frame(fig, "Wage earners around the top-tax threshold",
                  f"Excess mass b = {r['b']:.2f} (standard error {r['b_se']:.2f}), in the paper's unit of DKK 1,000 bins. Band: 95% interval of each count.", "bunching",
                  f"{r['in_range']:,} wage-earner years within DKK 50,000 of the threshold, {min(r['counts'])} to {max(r['counts'])} per bin; {100 * r['above_threshold_share']:.0f}% of wage earners are above it.")
        else:
            b = stack(seeds, "bunching", "b")
            frame(fig, f"Wage earners around the top-tax threshold: average of {len(seeds)} other seeds",
                  f"No bunching in any population: excess mass b = {b.mean():.2f} on average (from {b.min():.2f} to {b.max():.2f}). Band: lowest to highest population.", "bunching",
                  f"{int(stack(seeds, 'bunching', 'in_range').mean()):,} wage-earner years within DKK 50,000 of the threshold per population on average.")
        save(fig, "bunching_" + kind)


def parental_death(pub, seeds):
    """Sons and daughters around the first death of a parent. Only for the published population: the populations of other
    seeds were not run with this design."""
    if WHAT != ("published",) or "delta_share" not in pub.get("parental_death", {}).get("sons", {}):
        return
    r = pub["parental_death"]
    t = np.array(r["t"])
    fig, ax = plt.subplots(figsize=(9, 5.8))
    fig.subplots_adjust(left=0.09, right=0.97, top=0.8, bottom=0.2)
    for who, color, label in (("daughters", NAVY, "Daughters"), ("sons", SKY, "Sons")):
        e, es = 100 * np.array(r[who]["delta_share"]), 100 * np.array(r[who]["se_share"])
        line(ax, t, e, color, label, e - 1.96 * es, e + 1.96 * es)
    ref(ax, y=0)
    ref(ax, x=-0.5, text="a parent dies")
    ax.set_xticks(t)
    ax.set_xlabel("Years since the death of the parent")
    ax.set_ylabel("Earnings, relative to the year before the death")
    pct(ax)
    ax.legend(loc="lower left", ncol=2, fontsize=9.5)
    say = lambda who: f"{100 * r[who]['after_less_before_share']:+.1f}% (±{196 * r[who]['after_less_before_se_share']:.1f})"
    frame(fig, "Earnings around the death of a parent",
          f"Earnings in the year of the death and the {r['window']} after it, against the {r['window']} before: sons {say('sons')}, daughters {say('daughters')}. Bands: 95% intervals.",
          "parental_death", f"{r['events']:,} adult children who lose a parent in {r['death_years'][0]}-{r['death_years'][1]} ({r['sons']['n']:,} sons, {r['daughters']['n']:,} daughters) and {r['controls']:,} people they are compared with.")
    save(fig, "parental_death_published")


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    pub, seeds = load()
    if WHAT == ("published",):
        if "build" not in pub:
            sys.exit("results/published.json does not say which version it is; run run.py --published first")
        BUILD.update(pub["build"])
    for f in (child_penalty, firm_movers, job_loss, bunching, parental_death):
        f(pub, seeds)
