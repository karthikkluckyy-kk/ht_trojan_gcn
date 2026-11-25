#!/bin/bash
# v3 re-run after the normalisation fix in train_loo.py (a column constant in the training pool was divided by 1e-6).
# No double work: only the folds the fix changes are re-trained. Every other fold is bit-identical under the fix,
# so its earlier rows (backed up in data/results/buggy_normalisation/) are kept.
#   family protocol: keyshift and battery folds  (cdma and roundkey unchanged)
#   design protocol: every fold except the 5 models already finished before the stop (AES-T100 A/A+all,
#                    AES-T700 A/A+all, AES-T800 A); none of those is affected (only AES-T600 is)
# B+all is dropped everywhere: on every unaffected fold it was identical to A+all, so it adds nothing.
# Start from the project root with:
#   setsid nohup systemd-inhibit --what=sleep:idle --why="ht_multi_v3 fix" bash scripts/experiments/2_aes_rerun_after_normalisation_fix.sh \
#         > data/results/v3_fix.log 2>&1 < /dev/null &
SD=$(cd "$(dirname "$0")" && pwd)
PROJ=$(cd "$SD/../.." && pwd)
cd "$PROJ" || exit 1
R=$PROJ/data/results
OLD=$R/buggy_normalisation
FIX=$R/fix                      # outside the summary's v3_loo_* glob until merged
mkdir -p $FIX
stamp() { echo "[$(date '+%F %T')] $*"; }
G="--graphs $PROJ/data/graphs/graphs_v3.pt"
SETS="A A+sym A+flow A+con A+all"   # B dropped (see train_loo.py SETS)

# $1 = old csv, $2 = output; drops rows whose $3 column is in the list $4, and B+all; then appends csvs $5...
merge() {
  python3 - "$@" <<'EOF'
import sys, pandas as pd
old, out, col, drop, new = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(), sys.argv[5:]
d = pd.read_csv(old)
d = d[~d[col].isin(drop) & (d.features != "B+all")]
parts = [d] + [pd.read_csv(f) for f in new if __import__("os").path.exists(f)]
pd.concat(parts, ignore_index=True).to_csv(out, index=False)
print(f"merged {out}: {len(d)} kept rows + {sum(len(p) for p in parts[1:])} re-run rows")
EOF
}
summary() { python3 scripts/summarize_aes.py --results $R --out $R/v3_SUMMARY.md > /dev/null 2>&1 \
              && stamp "summary updated: data/results/v3_SUMMARY.md"; }

# until they are re-run, drop the affected rows so no summary ever shows them
for f in seed0 seed12; do merge $OLD/v3_loo_family_$f.csv $R/v3_loo_family_$f.csv family "keyshift battery"; done
rm -f $R/v3_loo_family_*_per_design.csv $R/v3_loo_family_*_average.csv $R/v3_loo_design*
summary

stamp "fix 1: family protocol, keyshift + battery folds, $SETS, seed 0"
python3 scripts/train_loo.py $G --out $FIX/family_seed0.csv --protocol family --seeds 1 --sets $SETS \
  --hold-out keyshift battery > $FIX/family_seed0.log 2>&1 || stamp "fix 1 FAILED, see $FIX/family_seed0.log"
merge $OLD/v3_loo_family_seed0.csv $R/v3_loo_family_seed0.csv family "keyshift battery" $FIX/family_seed0.csv
summary

stamp "fix 2: family protocol, keyshift + battery folds, A and A+all, seeds 1-2"
python3 scripts/train_loo.py $G --out $FIX/family_seed12.csv --protocol family --seed-start 1 --seeds 2 \
  --sets A A+all --hold-out keyshift battery > $FIX/family_seed12.log 2>&1 || stamp "fix 2 FAILED, see log"
merge $OLD/v3_loo_family_seed12.csv $R/v3_loo_family_seed12.csv family "keyshift battery" $FIX/family_seed12.csv
summary

stamp "fix 3: design protocol (paper), A and A+all, seed 0, skipping the 5 models already done"
python3 scripts/train_loo.py $G --out $FIX/design_t800.csv --protocol design --seeds 1 --sets A+all \
  --hold-out AES-T800 > $FIX/design_t800.log 2>&1 || stamp "fix 3a FAILED, see log"
python3 scripts/train_loo.py $G --out $FIX/design_rest.csv --protocol design --seeds 1 --sets A A+all \
  --hold-out AES-T900 AES-T1100 AES-T1200 AES-T600 AES-T1600 AES-T1700 AES-T500 AES-T1800 AES-T1900 AES-T300 \
  > $FIX/design_rest.log 2>&1 || stamp "fix 3b FAILED, see log"
# old file holds exactly the 5 finished models; keep them all (drop nothing) and append the new ones
merge $OLD/v3_loo_design.csv $R/v3_loo_design.csv held_out "" $FIX/design_t800.csv $FIX/design_rest.csv
summary

stamp "ALL DONE -- read data/results/v3_SUMMARY.md"
