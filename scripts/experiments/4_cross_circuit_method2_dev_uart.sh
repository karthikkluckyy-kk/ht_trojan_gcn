#!/bin/bash
# development run for the cross-host fix: UART fold ONLY (RSA kept untouched as the final test)
cd "$(dirname "$0")/../.."
RSA="BasicRSA-T100 BasicRSA-T200 BasicRSA-T300 BasicRSA-T400"; UART="RS232-T100 RS232-T200 RS232-T800 RS232-T500 RS232-T600 RS232-T901"
AES="AES-T100 AES-T700 AES-T800 AES-T900 AES-T1100 AES-T1200 AES-T600 AES-T1600 AES-T1700 AES-T500 AES-T1800 AES-T1900 AES-T300"
FAM=$(for d in $RSA; do echo -n "$d=rsa "; done; for d in $UART; do echo -n "$d=uart "; done)
python3 scripts/train_loo.py --graphs data/graphs/graphs_all_v3.pt --designs $AES $RSA $UART --family $FAM \
  --protocol family --seeds 1 --hold-out uart --out data/results/dev/d4_design_all_gd.csv --sets A+all \
  --norm design --group-dropout 0.5 > data/results/dev/d4.log 2>&1
echo DEV_DONE
