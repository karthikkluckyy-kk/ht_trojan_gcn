#!/bin/bash
# v3 unattended run (ht_multi_v3), no internet needed. Start from the project root with:
#   nohup systemd-inhibit --what=sleep:idle --why="ht_multi_v3 overnight" bash scripts/experiments/1_aes_feature_ablation.sh \
#         > data/results/v3_overnight.log 2>&1 &
# Progress:  tail data/results/v3_overnight.log      Result:  data/results/v3_SUMMARY.md
#
# Stages, in priority order. Each writes its own files, so a later failure never loses an earlier result:
#   0 wait until the simulations / toggle counts of every new benchmark exist (max 3 h; stops on any FAIL)
#   1 graphs   -> data/graphs/graphs.pt (13 Trojan designs + baselines, with ports and contrast toggles)
#   2 priors   -> data/graphs/graphs_v3.pt + data/results/v3_unsupervised.csv (ideas 1-3, label-free scores)
#   3 smoke test of train_loo.py (2 epochs) -- stops here if training would crash
#   4 leave-one-FAMILY-out, all 7 feature sets, seed 0            -> data/results/v3_loo_family_seed0.csv
#   5 leave-one-FAMILY-out, A and A+all, seeds 1 and 2            -> data/results/v3_loo_family_seed12.csv
#   6 leave-one-DESIGN-out (paper protocol), A and A+all, seed 0  -> data/results/v3_loo_design.csv
#   7 summary  -> data/results/v3_SUMMARY.md   (also written after stages 4 and 5, so it is never missing)
# train_loo.py saves its CSV after every model, so even a stage cut short keeps every finished model.
SD=$(cd "$(dirname "$0")" && pwd)
PROJ=$(cd "$SD/../.." && pwd)
cd "$PROJ" || exit 1
Y=$PROJ/data
NEW="AES-T100 AES-T800 AES-T900 AES-T1100 AES-T1200 AES-T1600 AES-T1700 AES-T1800 AES-T1900"
stamp() { echo "[$(date '+%F %T')] $*"; }
fail() { stamp "FAIL: $*"; exit 1; }
summary() { python3 scripts/summarize_aes.py --results $Y/results --out $Y/results/v3_SUMMARY.md > /dev/null 2>&1 \
              && stamp "summary updated: data/results/v3_SUMMARY.md"; }

sims_running() { pgrep -f "run_aes_flow.sh (sim|toggles|contrast)|vvp .*ht_multi_v3|vcd_toggles.py" > /dev/null; }

stamp "stage 0: waiting for simulations of: $NEW"
for i in $(seq 1 240); do
  bad=$(grep -l "FAIL" $Y/results/v3_sim_*.log 2>/dev/null)
  [ -n "$bad" ] && fail "a simulation failed: $bad"
  missing=""
  for d in $NEW; do
    for k in power_toggle power_keyvar power_ptvar; do [ -s $Y/$k/$d.csv ] || { missing="$missing $d"; break; }; done
  done
  [ -z "$missing" ] && break
  [ $i -eq 240 ] && fail "simulations not finished after 4 h, still missing:$missing"
  if ! sims_running; then
    # the simulations were started in a separate terminal session; if that session was closed they may have been
    # killed half-way. Re-run every benchmark that is still missing an output (idempotent: overwrites).
    stamp "no simulation running, (re)starting for:$missing"
    echo $missing | tr ' ' '\n' | xargs -P 5 -I{} sh -c 'ONLY={} bash scripts/run_aes_flow.sh sim > data/results/v3_sim_{}.log 2>&1 && ONLY={} bash scripts/run_aes_flow.sh toggles >> data/results/v3_sim_{}.log 2>&1 && ONLY={} bash scripts/run_aes_flow.sh contrast >> data/results/v3_sim_{}.log 2>&1'
    continue
  fi
  sleep 60
done
while pgrep -f "vcd_toggles.py|vvp .*ht_multi_v3" > /dev/null; do sleep 20; done   # last CSV fully written
stamp "stage 0 done: all simulations and toggle counts present"

stamp "stage 1: graphs"
bash scripts/run_aes_flow.sh graphs > $Y/results/v3_graphs.log 2>&1 || fail "graphs, see data/results/v3_graphs.log"
grep -E "Trojan gates \(|WARNING|extra toggles" $Y/results/v3_graphs.log

stamp "stage 2: priors (ideas 1-3)"
bash scripts/run_aes_flow.sh priors > $Y/results/v3_priors.log 2>&1 || fail "priors, see data/results/v3_priors.log"
grep -E "^AES|label-free|orphans" $Y/results/v3_priors.log
summary

stamp "stage 3: smoke test (2 epochs, A and A+all)"
python3 scripts/train_loo.py --graphs $Y/graphs/graphs_v3.pt --out $Y/results/v3_smoke.csv --epochs 2 --seeds 1 \
  --sets A A+all > $Y/results/v3_smoke.log 2>&1 || fail "smoke test, see data/results/v3_smoke.log"
rm -f $Y/results/v3_smoke*.csv      # not a result: removed so the summary never picks it up
stamp "stage 3 done"

stamp "stage 4: leave-one-family-out, all 7 feature sets, seed 0"
python3 scripts/train_loo.py --graphs $Y/graphs/graphs_v3.pt --out $Y/results/v3_loo_family_seed0.csv \
  --protocol family --seeds 1 > $Y/results/v3_loo_family_seed0.log 2>&1 || stamp "stage 4 FAILED (continuing), see log"
summary

stamp "stage 5: leave-one-family-out, A and A+all, seeds 1-2"
python3 scripts/train_loo.py --graphs $Y/graphs/graphs_v3.pt --out $Y/results/v3_loo_family_seed12.csv \
  --protocol family --seed-start 1 --seeds 2 --sets A A+all > $Y/results/v3_loo_family_seed12.log 2>&1 \
  || stamp "stage 5 FAILED (continuing), see log"
summary

stamp "stage 6: leave-one-design-out (paper protocol), A and A+all, seed 0"
python3 scripts/train_loo.py --graphs $Y/graphs/graphs_v3.pt --out $Y/results/v3_loo_design.csv \
  --protocol design --seeds 1 --sets A A+all > $Y/results/v3_loo_design.log 2>&1 \
  || stamp "stage 6 FAILED (continuing), see log"

stamp "stage 7: summary"
python3 scripts/summarize_aes.py --results $Y/results --out $Y/results/v3_SUMMARY.md > /dev/null || fail "summary"
stamp "ALL DONE -- read data/results/v3_SUMMARY.md"
