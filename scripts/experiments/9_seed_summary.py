#!/usr/bin/env python3
"""Proposed method over seeds 0-2: mean +- std of PR-AUC, recall and precision (threshold 0.5) per held-out design
and per circuit. Writes data/results/3_cross_circuit/SUMMARY_3_SEEDS.md."""
import pandas as pd

C = "data/results/3_cross_circuit"
CIRC = ["AES", "RSA_BasicRSA", "UART_RS232"]
t = pd.concat(pd.read_csv(f"{C}/{c}__3_proposed_seeds012.csv").assign(circuit=c) for c in CIRC)
t = t.drop_duplicates(["circuit", "held_out", "seed"])
M = [("PR_AUC", "PR-AUC"), ("R", "recall"), ("P", "precision")]
ms = lambda s: f"{s.mean():.3f} ± {s.std(ddof=0):.3f}"
L = ["# Proposed method, seeds 0-2\n",
     "Each circuit held out completely (AES: leave-one-family-out). Proposed = structural features + symmetry + asset "
     "flow + contrast + signal probability, design-relative features, group dropout 0.5. Values: mean ± std over "
     "seeds. Recall and precision at score > 0.5. Chance = PR-AUC of a random ranking (share of Trojan gates).\n",
     "## Per circuit (mean over its designs, then mean ± std over seeds)\n",
     "| circuit | chance | " + " | ".join(n for _, n in M) + " |", "|---|---|" + "---|" * len(M)]
for c, g in t.groupby("circuit"):
    per_seed = g.groupby("seed")[[k for k, _ in M]].mean()
    L.append(f"| **{c}** | {g.chance.mean():.3f} | " + " | ".join(ms(per_seed[k]) for k, _ in M) + " |")
L += ["\n## Per design\n", "| circuit | design | chance | " + " | ".join(n for _, n in M) + " |",
      "|---|---|---|" + "---|" * len(M)]
for (c, d), g in t.groupby(["circuit", "held_out"]):
    L.append(f"| {c} | {d} | {g.chance.mean():.3f} | " + " | ".join(ms(g[k]) for k, _ in M) + " |")
open(f"{C}/SUMMARY_3_SEEDS.md", "w").write("\n".join(L) + "\n")
print(f"wrote {C}/SUMMARY_3_SEEDS.md")
