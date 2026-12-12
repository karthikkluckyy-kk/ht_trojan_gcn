#!/bin/bash
# Timing of the SAFE flow per design (outputs only in $R; project files are only read).
R=${R:-$PWD/timing_out}; R=$(mkdir -p "$R" && cd "$R" && pwd)   # output folder for the timing run
P=$(cd "$(dirname "$0")/../../.." && pwd); Y=$P/data   # repo root; CELLS=$Y/lib/cells.v
cd $P
t() { local s=$(date +%s.%N); "$@" > /dev/null 2>&1; local rc=$?; local e=$(date +%s.%N); printf "%s\t%.2f\trc=%d\n" "$STEP" $(echo "$e - $s" | bc) $rc >> $R/times.tsv; }
mkdir -p $R; : > $R/times.tsv
for D in RS232-T100 BasicRSA-T100 AES-T100; do
  W=$R/$D; rm -rf $W; mkdir -p $W/net $W/toggle $W/keyvar $W/ptvar $W/high
  case $D in
    AES*) NET=$Y/netlists/$D.v; TBF=tb/tb_t300.v; TB=tb_t300; DEF="-DTROJAN"; EXTRA="+NCYC=200"; HP="";;
    BasicRSA*) NET=$Y/netlists_hosts/$D.v; TBF=hosts/tb/tb_rsa.v; TB=tb_rsa; DEF=""; EXTRA=""; HP='BasicRSA:key=inExp;state=indata;out=cypher,ready';;
    RS232*) NET=$Y/netlists_hosts/$D.v; TBF=hosts/tb/tb_uart.v; TB=tb_uart; DEF=""; EXTRA=""; HP='RS232:key=;state=xmit_dataH,uart_REC_dataH;out=uart_XMIT_dataH,rec_dataH,rec_readyH,xmit_doneH';;
  esac
  ln -s $NET $W/net/$D.v
  STEP="$D compile"; t iverilog -g2005 $DEF -s $TB -o $W/sim.vvp $TBF $NET $CELLS
  for m in "0 toggle" "1 keyvar" "2 ptvar"; do set -- $m
    STEP="$D sim_mode$1"; t vvp $W/sim.vvp +VCD=$W/$2.vcd +MODE=$1 $EXTRA
    ls -la $W/$2.vcd | awk -v d="$D" -v m=$2 '{print d" vcd_"m"\t"$5}' >> $R/vcdsize.tsv
    STEP="$D toggles_$2"; t python3 scripts/vcd_toggles.py $W/$2.vcd $W/$2/$D.csv $TB.dut.
    if [ $2 = toggle ]; then STEP="$D sigprob"; t python3 scripts/vcd_toggles.py $W/$2.vcd $W/high/$D.csv $TB.dut. --high; fi
    rm -f $W/$2.vcd
  done
  STEP="$D build_graph"; t python3 scripts/build_graphs.py --lib $Y/lib/libinfo.json --netlists $W/net --power-dir $W/toggle --extra-power keyvar=$W/keyvar ptvar=$W/ptvar high=$W/high --out $W/g.pt
  if [ -n "$HP" ]; then STEP="$D features"; t python3 scripts/features.py --graphs $W/g.pt --out $W/g3.pt --report $W/rep.csv --host-ports "$HP"
  else STEP="$D features"; t python3 scripts/features.py --graphs $W/g.pt --out $W/g3.pt --report $W/rep.csv; fi
done
echo DONE >> $R/times.tsv
