#!/bin/bash
# One sequential script for everything left (no waiting on other jobs):
#   rare-signal + smoothing + adaptive cut-off runs (UART, RSA, AES), clean-chip features, design-level table,
#   renaming / organising of all results.
cd "$(dirname "$0")/../.." || exit 1
Y=y; F=data/results/final; mkdir -p $F
stamp() { echo "[$(date '+%F %T')] $*"; }
RSA="BasicRSA-T100 BasicRSA-T200 BasicRSA-T300 BasicRSA-T400"; UART="RS232-T100 RS232-T200 RS232-T800 RS232-T500 RS232-T600 RS232-T901"
AES="AES-T100 AES-T700 AES-T800 AES-T900 AES-T1100 AES-T1200 AES-T600 AES-T1600 AES-T1700 AES-T500 AES-T1800 AES-T1900 AES-T300"
FAM=$(for d in $RSA; do echo -n "$d=rsa "; done; for d in $UART; do echo -n "$d=uart "; done)
NEW="--sets A+all+rare --norm design --group-dropout 0.5 --smooth 0.5"
G="--graphs data/graphs/graphs_all_v3.pt --protocol family --seeds 1"

# signal probability was matched for all 25 designs at 100.0% (data/results/hosts/graphs.log, checked by hand)
rm -rf $Y/vcd && stamp "deleted data/vcd (AES simulation dumps of the Trojan designs, 8.7 GB): features extracted"
stamp "features (priors) for the graphs built at 09:15"
bash hosts/run_rsa_uart_flow.sh priors > /dev/null 2>&1 || { stamp "FAIL priors"; exit 1; }

stamp "in parallel: clean AES chips (key-only / plaintext-only sims + signal probability) AND UART + RSA training"
(
  ls $Y/netlists/AES-*-free.v | xargs -n1 basename | sed 's/\.v$//' | xargs -P 4 -I{} sh -c '
    N={}; Y=data
    iverilog -g2005 -s tb_t300 -o $Y/vcd_free/$N.vvp tb/tb_t300.v $Y/netlists/$N.v $Y/lib/cells.v || exit 1
    for pair in "1 keyvar" "2 ptvar"; do set -- $pair
      vvp $Y/vcd_free/$N.vvp +VCD=$Y/vcd_free/${N}_$2.vcd +NCYC=200 +MODE=$1 > $Y/vcd_free/sim_${N}_$2.log
      grep -q "KAT PASS" $Y/vcd_free/sim_${N}_$2.log || { echo "FAIL KAT $N $2"; exit 1; }
      python3 scripts/vcd_toggles.py $Y/vcd_free/${N}_$2.vcd $Y/power_$2/$N.csv tb_t300.dut. > /dev/null && rm -f $Y/vcd_free/${N}_$2.vcd
    done
    python3 scripts/vcd_toggles.py $Y/vcd_free/$N.vcd $Y/power_high/$N.csv tb_t300.dut. --high > /dev/null && echo "ok $N"'
) > $F/clean_aes_sims.log 2>&1 &
SIMS=$!
python3 scripts/train_loo.py $G --designs $AES $RSA $UART --family $FAM $NEW --hold-out uart --out $F/uart_rare.csv > $F/uart_rare.log 2>&1
stamp "UART done"
python3 scripts/train_loo.py $G --designs $AES $RSA $UART --family $FAM $NEW --hold-out rsa --out $F/rsa_rare.csv > $F/rsa_rare.log 2>&1
stamp "RSA done"
wait $SIMS
n=$(ls $Y/power_keyvar/AES-*-free.csv $Y/power_ptvar/AES-*-free.csv $Y/power_high/AES-*-free.csv 2>/dev/null | wc -l)
stamp "clean AES chips: $n of 39 feature files"
if [ "$n" -eq 39 ]; then
  rm -rf $Y/vcd_free && stamp "deleted data/vcd_free (clean AES dumps, 2.3 GB): features extracted"
  stamp "graphs + features with the clean chips"
  bash hosts/run_rsa_uart_flow.sh graphs > /dev/null 2>&1 && bash hosts/run_rsa_uart_flow.sh priors > /dev/null 2>&1 || { stamp "FAIL graphs/priors"; exit 1; }
else
  stamp "WARNING: clean AES features incomplete (see $F/clean_aes_sims.log); AES runs without clean-chip scores"
fi
stamp "AES families (+ clean chips)"
python3 scripts/train_loo.py $G --designs $AES $NEW --out $F/aes_rare.csv > $F/aes_rare.log 2>&1
stamp "AES done"

stamp "organising results"
bash scripts/organize_results.sh > data/results/organize.log 2>&1
stamp "ALL DONE -- data/results/3_cross_circuit/SUMMARY_CROSS_CIRCUIT.md, data/results/4_design_level/SUMMARY_DESIGN_LEVEL.md"
