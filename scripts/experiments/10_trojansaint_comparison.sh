#!/bin/bash
# TrojanSAINT (Lashen et al., ISCAS 2023) on the same held-out groups as SAFE: RS232, BasicRSA, AES families.
# 3 seeds (paper: 6), best run on validation reported. Runs one after another (laptop heat).
# Log: data/results/logs/trojansaint_comparison.log
cd "$(dirname "$0")/../.." || exit 1
R=data/results/6_trojansaint_comparison; mkdir -p $R
stamp() { echo "[$(date '+%F %T')] $*"; }
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
for h in uart rsa aes; do
  stamp "TrojanSAINT: hold out $h"
  nice -n 19 python3 scripts/trojansaint_baseline.py --hold-out $h --out $R/trojansaint_heldout_$h.csv > $R/trojansaint_heldout_$h.log 2>&1 \
    && stamp "$h done" || stamp "$h FAILED"
done
stamp "ALL DONE"
