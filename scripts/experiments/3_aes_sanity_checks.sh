#!/bin/bash
# v3 sanity checks, run after run_v3_fix.sh (waits for it). Leave-one-FAMILY-out, A+all, seed 0, all 4 folds.
#   check 1  shuffled training labels  -> a model that still finds the held-out Trojan points to leakage
#   check 2  permutation importance    -> how much each feature group (struct = set A, sym, flow, con) matters
# Result: data/results/v3_SANITY.md   (csv + logs in data/results/sanity/)
# Start from the project root with:
#   setsid nohup systemd-inhibit --what=sleep:idle --why="ht_multi_v3 sanity" bash scripts/experiments/3_aes_sanity_checks.sh \
#         > data/results/v3_sanity.log 2>&1 < /dev/null &
SD=$(cd "$(dirname "$0")" && pwd)
PROJ=$(cd "$SD/../.." && pwd)
cd "$PROJ" || exit 1
R=$PROJ/data/results
S=$R/sanity
mkdir -p $S
stamp() { echo "[$(date '+%F %T')] $*"; }
G="--graphs $PROJ/data/graphs/graphs_v3.pt --protocol family --seeds 1 --sets A+all"

stamp "waiting for run_v3_fix.sh to finish"
stamp "fix run finished: $(tail -1 $R/v3_fix.log)"

stamp "check 1: shuffled training labels"
python3 scripts/train_loo.py $G --out $S/shuffled.csv --shuffle-labels > $S/shuffled.log 2>&1 \
  || stamp "check 1 FAILED, see $S/shuffled.log"

stamp "check 2: permutation importance (5 repeats per group)"
python3 scripts/train_loo.py $G --out $S/importance.csv --importance 5 > $S/importance.log 2>&1 \
  || stamp "check 2 FAILED, see $S/importance.log"

python3 - $S $R/v3_SANITY.md $R/v3_unsupervised.csv <<'EOF'
import os, sys, pandas as pd
S, out, unsup = sys.argv[1:]
md = lambda d: "\n".join(
    ["| " + " | ".join([d.index.name or ""] + list(map(str, d.columns))) + " |", "|" + "---|" * (len(d.columns) + 1)]
    + ["| " + " | ".join([str(i)] + [f"{v:.3f}" if isinstance(v, float) else str(v) for v in r]) + " |"
       for i, r in zip(d.index, d.values.tolist())]) + "\n"
txt = ["# ht_multi_v3 sanity checks (leave-one-family-out, A+all, seed 0)\n"]
f = os.path.join(S, "shuffled.csv")
if os.path.exists(f):
    d = pd.read_csv(f).set_index("held_out")
    t = d[["family", "chance", "PR_AUC", "R", "P", "R_at_budget"]].rename(columns={"PR_AUC": "PR_AUC (shuffled)"})
    if os.path.exists(unsup):
        u = pd.read_csv(unsup)
        t["PR_AUC label-free orphan rule"] = u[u.idea == "2 asset orphan"].set_index("design").PR_AUC.reindex(t.index)
    txt += ["## Check 1: training labels shuffled\n",
            "Labels permuted inside every training design. `chance` is the PR-AUC of a random ranking. A real model "
            "(1.000 in the main run) should fall far towards chance. Shuffled scores near the label-free orphan rule "
            "mean the model is ranking rare feature values, not reading labels.\n", md(t)]
f = os.path.join(S, "importance.csv")
if os.path.exists(f):
    d = pd.read_csv(f).set_index("held_out")
    for m in ("PR_AUC", "R"):
        c = [x for x in d.columns if x.startswith(f"d_{m}_")]
        t = d[["family"] + c].rename(columns=lambda x: x.replace(f"d_{m}_", ""))
        t.loc["mean"] = ["-"] + t[t.columns[1:]].mean().tolist()
        txt += [f"\n## Check 2: permutation importance, drop in {m} when one group is shuffled\n",
                "struct = paper set A, sym = idea 1, flow = idea 2, con = idea 3. Bigger drop = more important. "
                "About 0 = the model does not need that group.\n", md(t)]
open(out, "w").write("\n".join(txt))
print("".join(txt))
EOF
stamp "ALL DONE -- read data/results/v3_SANITY.md"
