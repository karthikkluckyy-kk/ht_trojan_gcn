#!/usr/bin/env python3
"""Design-level table ("is this chip infected?", as Yasaei et al. TCAD 2025), seeds 0-2.

Method: the proposed (final) method.
Chip score = highest gate score in the chip, computed the same way for the infected chip and its Trojan-free version
(both scored by the model that held that circuit out). Main chip score (fixed before the fair re-run was seen): the raw
softmax score. Secondary, chosen AFTER seeing the raw result: the neighbour-smoothed score. Decision rules:
  fixed 0.5     infected when any gate scores above 0.5
  calibrated    infected when the chip score is above T, T = highest chip score among the clean chips of the OTHER
                circuits (same seed). The test circuit's own clean chip is never used to set T.
Writes data/results/4_design_level/SUMMARY_DESIGN_LEVEL.md and design_level_rows.csv.
"""
import os
import pandas as pd

C, D = "data/results/3_cross_circuit", "data/results/4_design_level"
os.makedirs(D, exist_ok=True)
CIRC = ["AES", "RSA_BasicRSA", "UART_RS232"]
METHODS = {"proposed": "__3_proposed_seeds012.csv"}


def load(suffix):
    parts = [pd.read_csv(f"{C}/{c}{suffix}").assign(circuit=c) for c in CIRC if os.path.exists(f"{C}/{c}{suffix}")]
    if len(parts) < len(CIRC):
        return None                                  # calibration needs the clean chips of every circuit
    t = pd.concat(parts).drop_duplicates(["circuit", "held_out", "seed"])
    if "clean_max_raw" not in t or t.clean_max_raw.isna().any():
        return None
    t["fix_inf"], t["fix_clean"] = t.flagged > 0, t.clean_flagged == 0
    for tag, inf, cln in [("", "max_raw", "clean_max_raw"), ("_s", "max_score", "clean_max_score")]:
        thr = {(c, s): t[(t.circuit != c) & (t.seed == s)][cln].max() for c in CIRC for s in t.seed.unique()}
        t["T" + tag] = [thr[(c, s)] for c, s in zip(t.circuit, t.seed)]
        t["cal_inf" + tag], t["cal_clean" + tag] = t[inf] > t["T" + tag], t[cln] <= t["T" + tag]
    return t


frac = lambda s: f"{int(s.sum())} / {len(s)} ({100 * s.mean():.0f}%)"
L = ["# Design-level comparison: is this chip infected?\n",
     "Each held-out Trojan design and its own Trojan-free version are scored by the same model (trained without that "
     "circuit). Yasaei et al. (IEEE TCAD 2025) answer this question at design level only (84% recall reported).\n",
     "- **chip score** = highest gate score in the chip, the same way for infected and clean chip. Main: raw score "
     "(0-1), fixed in advance. Secondary (chosen after seeing the raw result): neighbour-smoothed score.",
     "- **fixed 0.5 rule**: infected when any gate scores above 0.5.",
     "- **calibrated rule**: infected when the chip score is above T = highest chip score of the clean chips of the "
     "*other* circuits (same seed). The test circuit's own clean chip is never used.",
     "- Seeds 0-2 pooled: 23 Trojan designs x 3 seeds = 69 tests. RSA / UART: all Trojan designs of a host share one "
     "clean design, so a clean-chip result there is one chip counted once per Trojan design.\n"]
rows = []
for meth, suf in METHODS.items():
    t = load(suf)
    if t is None:
        L.append(f"*{meth}: results not complete yet.*\n")
        continue
    rows.append(t.assign(method=meth))
    L += [f"## {meth}\n",
          "| circuit | infected (0.5) | clean (0.5) | infected (calibrated, raw) | clean (calibrated, raw) | "
          "infected (calibrated, smoothed) | clean (calibrated, smoothed) |", "|---|---|---|---|---|---|---|"]
    for c, g in list(t.groupby("circuit")) + [("**all**", t)]:
        L.append(f"| {c} | {frac(g.fix_inf)} | {frac(g.fix_clean)} | {frac(g.cal_inf)} | {frac(g.cal_clean)} | "
                 f"{frac(g.cal_inf_s)} | {frac(g.cal_clean_s)} |")
    L.append("")
    L += [f"Per design, seed 0 ({meth}):\n",
          "| circuit | design | raw: infected | raw: clean | raw: T | smoothed: infected | smoothed: clean | smoothed: T |",
          "|---|---|---|---|---|---|---|---|"]
    for _, r in t[t.seed == 0].iterrows():
        L.append(f"| {r.circuit} | {r.held_out} | {r.max_raw:.3f} | {r.clean_max_raw:.3f} | {r['T']:.3f} | "
                 f"{r.max_score:.3f} | {r.clean_max_score:.3f} | {r['T_s']:.3f} |")
    L.append("")
open(f"{D}/SUMMARY_DESIGN_LEVEL.md", "w").write("\n".join(L) + "\n")
if rows:
    pd.concat(rows).to_csv(f"{D}/design_level_rows.csv", index=False)
print(f"wrote {D}/SUMMARY_DESIGN_LEVEL.md")
