#!/bin/bash
# final cross-host runs with the chosen fix (--norm design --group-dropout 0.5), chosen on the UART fold only.
cd "$(dirname "$0")/../.."
O=data/results/final; mkdir -p $O
RSA="BasicRSA-T100 BasicRSA-T200 BasicRSA-T300 BasicRSA-T400"; UART="RS232-T100 RS232-T200 RS232-T800 RS232-T500 RS232-T600 RS232-T901"
AES="AES-T100 AES-T700 AES-T800 AES-T900 AES-T1100 AES-T1200 AES-T600 AES-T1600 AES-T1700 AES-T500 AES-T1800 AES-T1900 AES-T300"
FAM=$(for d in $RSA; do echo -n "$d=rsa "; done; for d in $UART; do echo -n "$d=uart "; done)
G="--graphs data/graphs/graphs_all_v3.pt --designs $AES $RSA $UART --family $FAM --protocol family --seeds 1 --sets A+all"
FIX="--norm design --group-dropout 0.5"
stamp() { echo "[$(date '+%F %T')] $*"; }
stamp "1/4 RSA final test, fixed method";        python3 scripts/train_loo.py $G $FIX --hold-out rsa --out $O/rsa_fixed.csv > $O/rsa_fixed.log 2>&1
cp data/results/dev/d4_design_all_gd.csv $O/uart_fixed.csv
stamp "2/4 old method, UART";                    python3 scripts/train_loo.py $G --hold-out uart --out $O/uart_old.csv > $O/uart_old.log 2>&1
stamp "3/4 old method, RSA";                     python3 scripts/train_loo.py $G --hold-out rsa --out $O/rsa_old.csv > $O/rsa_old.log 2>&1
stamp "4/4 AES families, fixed method (AES-only training pool, as in the main AES results)"
python3 scripts/train_loo.py --graphs data/graphs/graphs_all_v3.pt --designs $AES --protocol family --seeds 1 --sets A+all $FIX \
  --out $O/aes_fixed.csv > $O/aes_fixed.log 2>&1
stamp "ALL DONE"
