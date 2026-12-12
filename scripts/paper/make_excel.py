#!/usr/bin/env python3
"""All result tables of the paper in one Excel file with plainly named sheets:
data/results/SAFE_results_tables.xlsx (built from the result CSVs; run from the project root)."""
import os

import numpy as np
import pandas as pd

R, X = "data/results", "data/results/3_cross_circuit"
OUT = f"{R}/SAFE_results_tables.xlsx"
NAME = {"A": "Structural only", "A+sym": "+ Symmetry", "A+flow": "+ Asset flow", "A+con": "+ Contrast",
        "A+all": "+ All three (SAFE features)"}
CIRC = {"AES": "AES", "RSA_BasicRSA": "BasicRSA", "UART_RS232": "RS232"}
METHOD = {"__1_old_method.csv": "SAFE features, standard normalization",
          "__2_design_relative.csv": "+ design-relative normalization + group dropout",
          "__3_proposed_seeds012.csv": "Full SAFE (+ signal probability)"}
r3 = lambda d: d.round(3)
sheets = {}

# 1 unseen Trojan family (AES)
aes = pd.concat([pd.read_csv(f"{R}/1_AES_13trojans/leave_family_out_all_sets_seed0.csv"),
                 pd.read_csv(f"{R}/1_AES_13trojans/leave_family_out_A_vs_Aall_seeds1-2.csv")])
aes = aes[aes.features.isin(NAME)]
summ = (aes.groupby(["features", "seed"])[["P", "R", "F1", "PR_AUC", "R_at_budget"]].mean().groupby(level=0).mean()
        .reindex(list(NAME)).rename(index=NAME))
summ.insert(0, "seeds", aes.groupby("features").seed.nunique().reindex(list(NAME)).values)
sheets["1 AES unseen family"] = r3(summ.rename(columns={"P": "precision", "R": "recall", "PR_AUC": "PR-AUC",
                                                        "R_at_budget": "recall in top 1%"}).rename_axis("features"))
per = aes.groupby(["held_out", "family", "features"])[["R", "PR_AUC"]].mean().unstack("features")
per = per[[(m, f) for m in ["R", "PR_AUC"] for f in NAME]]
per.columns = [f"{'recall' if m == 'R' else 'PR-AUC'}: {NAME[f]}" for m, f in per.columns]
sheets["1b AES per Trojan"] = r3(per.reset_index().rename(columns={"held_out": "Trojan"}))

# 2 each feature group alone (no training)
lf = pd.read_csv(f"{X}/label_free_scores_all_circuits.csv")
piv = lf.pivot_table(index="design", columns="idea", values="PR_AUC")
piv.columns = [c.split(" ", 1)[1] for c in piv.columns]
piv.insert(0, "chance", lf.groupby("design").base_rate.first())
sheets["2 Each group no training"] = r3(piv.reset_index().rename(columns={"design": "Trojan design"}))

# 3 unseen circuits
rows, perd = [], []
for c, cn in CIRC.items():
    for suf, mn in METHOD.items():
        f = f"{X}/{c}{suf}"
        if not os.path.exists(f):
            continue
        d = pd.read_csv(f)
        ps = d.groupby("seed")[["PR_AUC", "R", "P"]].mean()
        rows.append({"held-out circuit": cn, "method": mn, "seeds": len(ps), "chance": d.chance.mean(),
                     "PR-AUC": ps.PR_AUC.mean(), "PR-AUC std": ps.PR_AUC.std(ddof=0), "recall": ps.R.mean(),
                     "precision": ps.P.mean(), "flagged gates per design": (d.TP + d.FP).mean()})
        if "proposed" in suf:
            g = d.groupby("held_out")
            perd.append(pd.DataFrame({"circuit": cn, "chance": g.chance.mean(), "PR-AUC mean": g.PR_AUC.mean(),
                                      "PR-AUC std": g.PR_AUC.std(ddof=0), "recall": g.R.mean(),
                                      "precision": g.P.mean()}).reset_index().rename(columns={"held_out": "Trojan"}))
sheets["3 Unseen circuits"] = r3(pd.DataFrame(rows))
sheets["3b SAFE per Trojan"] = r3(pd.concat(perd, ignore_index=True))

# 4 chip level
dl = pd.read_csv(f"{R}/4_design_level/design_level_rows.csv")
frac = lambda s: f"{int(s.sum())}/{len(s)}"
cl = []
for c, g in list(dl.groupby("circuit")) + [("All", dl)]:
    cl.append({"circuit": CIRC.get(c, c), "infected detected (any gate > 0.5)": frac(g.fix_inf),
               "clean accepted (any gate > 0.5)": frac(g.fix_clean),
               "infected detected (calibrated)": frac(g.cal_inf), "clean accepted (calibrated)": frac(g.cal_clean),
               "infected detected (calibrated, smoothed, post hoc)": frac(g.cal_inf_s),
               "clean accepted (calibrated, smoothed, post hoc)": frac(g.cal_clean_s)})
sheets["4 Chip level"] = pd.DataFrame(cl)
sheets["4b Chip level per test"] = r3(dl.assign(circuit=dl.circuit.map(CIRC))[
    ["circuit", "held_out", "seed", "max_raw", "clean_max_raw", "T", "cal_inf", "cal_clean"]].rename(columns={
        "held_out": "Trojan", "max_raw": "infected chip score", "clean_max_raw": "clean chip score",
        "T": "threshold (other circuits)", "cal_inf": "infected detected", "cal_clean": "clean accepted"}))

# 5 leakage checks
sh = pd.read_csv(f"{R}/2_sanity_checks/check1_shuffled_labels.csv")
im = pd.read_csv(f"{R}/2_sanity_checks/check2_feature_importance.csv")
lfo = lf[lf.idea == "2 asset orphan"].set_index("design").PR_AUC
leak = pd.DataFrame({"Trojan": sh.held_out, "chance": sh.chance.values, "PR-AUC with shuffled labels": sh.PR_AUC.values,
                     "orphan rule (no training)": sh.held_out.map(lfo).values})
for k, n in [("struct", "structural"), ("sym", "symmetry"), ("flow", "asset flow"), ("con", "contrast")]:
    leak[f"PR-AUC drop, {n} permuted"] = im.set_index("held_out")[f"d_PR_AUC_{k}"].reindex(sh.held_out).values
sheets["5 Leakage checks"] = r3(leak)

# 6 TrojanSAINT vs SAFE (when the comparison has been run)
T = f"{R}/6_trojansaint_comparison"
ts = [pd.read_csv(f"{T}/trojansaint_heldout_{h}.csv") for h in ["uart", "rsa", "aes"]
      if os.path.exists(f"{T}/trojansaint_heldout_{h}.csv")]
if ts:
    ts = pd.concat(ts)
    if "selected" in ts:
        ts = ts[ts.selected]
    sheets["6 TrojanSAINT per Trojan"] = r3(ts[["held_out", "family", "seed", "threshold", "chance", "PR_AUC", "TPR",
                                                "TNR", "P", "flagged", "gates"]].rename(columns={
        "held_out": "Trojan", "PR_AUC": "PR-AUC", "P": "precision", "flagged": "flagged gates"}))

contents = pd.DataFrame({"sheet": list(sheets), "what it shows": [
    "Unseen Trojan families (AES): what each feature group adds (paper Table 2)",
    "Same, per AES Trojan (paper Fig. 2)",
    "Each feature group used alone, without training (paper Fig. 3)",
    "Unseen circuit types: standard normalization vs. full SAFE (paper Table 3)",
    "Full SAFE per Trojan on unseen circuits, mean/std over 3 seeds (paper Fig. 4)",
    "Chip level: is this chip infected? (paper Table 4, Fig. 5)",
    "Chip level, every test: chip scores and threshold",
    "Leakage checks: shuffled labels and permutation importance (paper Table 5)",
    "TrojanSAINT on the same held-out circuits (best-validation seed)"][:len(sheets)]})
with pd.ExcelWriter(OUT, engine="openpyxl") as w:
    contents.to_excel(w, sheet_name="Contents", index=False)
    for n, d in sheets.items():
        d.to_excel(w, sheet_name=n, index=not isinstance(d.index, pd.RangeIndex))
    for ws in w.book.worksheets:                      # readable column widths
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = min(max(len(str(c.value or "")) for c in col) + 2, 60)
print(f"wrote {OUT}: {', '.join(['Contents'] + list(sheets))}")
