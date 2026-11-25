#!/bin/bash
# Final (proposed) method, seeds 0-2: leave-one-circuit-out (UART, RSA) and AES leave-one-family-out.
# Saves every trained model and every gate score in data/results/5_trained_models_and_gate_scores/.
# Log: data/results/logs/proposed_method_3_seeds.log
cd "$(dirname "$0")/../.." || exit 1
C=data/results/3_cross_circuit; S=data/results/5_trained_models_and_gate_scores
stamp() { echo "[$(date '+%F %T')] $*"; }
RSA="BasicRSA-T100 BasicRSA-T200 BasicRSA-T300 BasicRSA-T400"; UART="RS232-T100 RS232-T200 RS232-T800 RS232-T500 RS232-T600 RS232-T901"
AES="AES-T100 AES-T700 AES-T800 AES-T900 AES-T1100 AES-T1200 AES-T600 AES-T1600 AES-T1700 AES-T500 AES-T1800 AES-T1900 AES-T300"
FAM=$(for d in $RSA; do echo -n "$d=rsa "; done; for d in $UART; do echo -n "$d=uart "; done)
NEW="--sets A+all+rare --norm design --group-dropout 0.5 --smooth 0.5"
G="--graphs data/graphs/graphs_all_v3.pt --protocol family --seed-start 0 --seeds 3 --save-dir $S"
O=__3_proposed_seeds012
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
stamp "final method, seeds 0-2: UART, RSA, AES in parallel"
python3 scripts/train_loo.py $G --designs $AES $RSA $UART --family $FAM $NEW --hold-out uart --out $C/UART_RS232$O.csv > $C/UART_RS232$O.log 2>&1 && stamp "UART done" || stamp "UART FAILED" &
python3 scripts/train_loo.py $G --designs $AES $RSA $UART --family $FAM $NEW --hold-out rsa --out $C/RSA_BasicRSA$O.csv > $C/RSA_BasicRSA$O.log 2>&1 && stamp "RSA done" || stamp "RSA FAILED" &
python3 scripts/train_loo.py $G --designs $AES $NEW --out $C/AES$O.csv > $C/AES$O.log 2>&1 && stamp "AES done" || stamp "AES FAILED" &
wait
python3 scripts/experiments/8_design_level_table.py && python3 scripts/experiments/9_seed_summary.py
stamp "ALL DONE"
