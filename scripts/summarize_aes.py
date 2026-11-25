#!/usr/bin/env python3
"""v3: collect every result CSV in --results into one Markdown summary (tables only, no new computation).

  label_free_scores.csv    label-free score per idea per design            (features.py)
  leave_family_out*.csv    leave-one-family-out runs, any number of seeds  (train_loo.py --protocol family)
  leave_design_out*.csv    leave-one-design-out runs (earlier protocol)    (train_loo.py --protocol design)

usage:  python3 scripts/summarize_aes.py --results data/results/1_AES_13trojans --out data/results/1_AES_13trojans/SUMMARY_AES.md
"""
import argparse
import glob
import os

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--results", default="data/results/1_AES_13trojans")
ap.add_argument("--out", default="data/results/1_AES_13trojans/SUMMARY_AES.md")
args = ap.parse_args()

ORDER = ["A", "A+sym", "A+flow", "A+con", "A+all"]
COLS = ["P", "R", "F1", "PR_AUC", "R_at_budget"]
out = ["# ht_multi_v3 results\n"]


def md(df, floatfmt=".3f"):
    """DataFrame -> Markdown table (no 'tabulate' dependency)"""
    cell = lambda v: format(v, floatfmt) if isinstance(v, float) else str(v)
    head = [str(df.index.name or "")] + [str(c) for c in df.columns]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join([str(i)] + [cell(v) for v in r]) + " |" for i, r in zip(df.index, df.values.tolist())]
    return "\n".join(lines) + "\n"


u = os.path.join(args.results, "label_free_scores.csv")
if os.path.exists(u):
    d = pd.read_csv(u)
    out.append("## Label-free scores (no training, no labels)\n\nPR-AUC per design; chance level = fraction of "
               "Trojan gates (~0.0005-0.009).\n")
    out.append(md(d.pivot(index="design", columns="idea", values="PR_AUC")))
    out.append("\nR@1% (fraction of the Trojan found when inspecting the top 1% of gates):\n")
    out.append(md(d.pivot(index="design", columns="idea", values="R_at_budget")))

for proto in ("family", "design"):
    files = sorted(glob.glob(os.path.join(args.results, f"leave_{proto}_out*.csv")))
    files = [f for f in files if not f.endswith(("_per_design.csv", "_average.csv"))]
    if not files:
        continue
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    sets = [s for s in ORDER if s in set(df.features)]
    title = "leave-one-FAMILY-out" if proto == "family" else "leave-one-DESIGN-out (paper protocol)"
    seeds = df.groupby("features").seed.nunique()
    out.append(f"\n## {title}\n\nFiles: {', '.join(os.path.basename(f) for f in files)}. "
               f"Seeds per feature set: {', '.join(f'{s}: {int(seeds[s])}' for s in sets)}.\n")
    per = df.groupby(["features", "held_out"])[COLS].mean()          # mean over seeds first
    avg = per.groupby(level=0)[COLS].agg(["mean", "std"]).loc[sets]
    out.append("\n### Average over held-out designs (std = spread across designs)\n")
    flat = pd.DataFrame({c: avg[(c, "mean")].map("{:.3f}".format) + " ± " + avg[(c, "std")].map("{:.3f}".format)
                         for c in COLS})
    out.append(md(flat))
    for metric in ("R", "PR_AUC", "R_at_budget"):
        out.append(f"\n### {metric} per held-out design (mean over seeds)\n")
        t = per[metric].unstack(0)[sets]
        if "family" in df:
            t.insert(0, "family", df.drop_duplicates("held_out").set_index("held_out").family.reindex(t.index))
        out.append(md(t))
    multi = [s for s in sets if seeds[s] > 1]
    if multi:
        out.append("\n### Seed variation (std over seeds, averaged over designs)\n")
        sv = df[df.features.isin(multi)].groupby(["features", "held_out"])[COLS].std().groupby(level=0).mean()
        out.append(md(sv.loc[multi]))

open(args.out, "w").write("\n".join(out))
print("".join(out))
print("saved", args.out)
