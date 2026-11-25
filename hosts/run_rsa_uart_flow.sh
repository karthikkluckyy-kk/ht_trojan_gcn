#!/bin/bash
# v3 second and third host circuits: BasicRSA (4 Trojans) and RS232 micro-UART (6 Trojans). Same tools,
# library and graph/feature code as the AES flow (scripts/run_aes_flow.sh); the AES outputs are not touched.
# RTL: hosts/rtl/<NAME>/Trojan.v + hosts/rtl/<HOST>-common/*.v (translation / patch notes in each file header).
#   bash hosts/run_rsa_uart_flow.sh syn        # Yosys, every Trojan design + one clean baseline per host
#   bash hosts/run_rsa_uart_flow.sh sim        # gate-level simulation (known-answer check) + toggle counts and
#                                      # signal probability (vcd_toggles.py --high), MODE 0
#   bash hosts/run_rsa_uart_flow.sh contrast   # idea 3: MODE 1 / MODE 2 simulations + toggle counts
#   bash hosts/run_rsa_uart_flow.sh graphs     # graphs of ALL designs (AES + hosts) -> data/graphs/graphs_all.pt
#   bash hosts/run_rsa_uart_flow.sh priors     # ideas 1-3 -> data/graphs/graphs_all_v3.pt, data/results/hosts_unsupervised.csv
#   bash hosts/run_rsa_uart_flow.sh all
HD=$(cd "$(dirname "$0")" && pwd)
PROJ=$(dirname "$HD")
cd "$PROJ" || exit 1
Y=$PROJ/data
LIB=$Y/lib/NangateOpenCellLibrary_typical.lib
CELLS=$Y/lib/cells.v
NH=$Y/netlists_hosts
mkdir -p $NH $Y/vcd_hosts $Y/results/hosts $Y/hosts_power/{toggle,keyvar,ptvar,high}
fail() { echo "FAIL: $*"; exit 1; }
ok()   { echo "ok:   $*"; }

# NAME  HOST  TOP  DEFINES  (clean baselines: BasicRSA-free, RS232-free)
# ONLY="BasicRSA-T100 ..." restricts every step except graphs/priors to those designs
DESIGNS=(
  "BasicRSA-T100 BasicRSA RSACypher -DTROJAN"
  "BasicRSA-T200 BasicRSA RSACypher -DTROJAN"
  "BasicRSA-T300 BasicRSA RSACypher -DTROJAN"
  "BasicRSA-T400 BasicRSA RSACypher -DTROJAN"
  "RS232-T100 RS232 uart -DTROJAN_REC"
  "RS232-T200 RS232 uart -DTROJAN_REC,-DTROJAN_OBS"
  "RS232-T800 RS232 uart -DTROJAN_REC"
  "RS232-T500 RS232 uart -DTROJAN_XMIT"
  "RS232-T600 RS232 uart -DTROJAN_XMIT"
  "RS232-T901 RS232 uart -DTROJAN_XMIT"
  "BasicRSA-free BasicRSA RSACypher -"
  "RS232-free RS232 uart -"
)
if [ -n "$ONLY" ]; then
  keep=(); for e in "${DESIGNS[@]}"; do for o in $ONLY; do [ "${e%% *}" = "$o" ] && keep+=("$e"); done; done
  DESIGNS=("${keep[@]}")
fi
tb_of()  { [ "$1" = BasicRSA ] && echo tb_rsa || echo tb_uart; }

step_syn() {
  for entry in "${DESIGNS[@]}"; do
    set -- $entry; N=$1; HOST=$2; TOP=$3; DEFS=${4//,/ }; [ "$DEFS" = - ] && DEFS=""
    SRC="$HD/rtl/$HOST-common/*.v"; [[ $N == *-free ]] || SRC="$SRC $HD/rtl/$N/Trojan.v"
    yosys -q -l $Y/results/hosts/yosys_$N.log -p "read_verilog $DEFS -I$HD/rtl/$HOST-common $(ls $SRC | tr '\n' ' '); hierarchy -check -top $TOP; synth -top $TOP; dfflibmap -liberty $LIB; abc -liberty $LIB; opt_clean -purge; write_verilog -noattr -noexpr $NH/$N.v; stat -liberty $LIB" \
      || fail "yosys $N, see $Y/results/hosts/yosys_$N.log"
    ok "$N: $(grep -m1 'Number of cells' $Y/results/hosts/yosys_$N.log | awk '{print $NF}') cells (top level)"
    python3 scripts/build_graphs.py --list-modules $NH/$N.v | grep -E "labelled|NOTE"
  done
}

simulate() {   # $1 = design entry, $2 = MODE, $3 = output tag (toggle | keyvar | ptvar)
  set -- $1 $2 $3; N=$1; HOST=$2; MODE=$5; TAG=$6; TB=$(tb_of $HOST)
  iverilog -g2005 -s $TB -o $Y/vcd_hosts/$N.vvp $HD/tb/$TB.v $NH/$N.v $CELLS || { echo "FAIL: iverilog $N"; return 1; }
  vvp $Y/vcd_hosts/$N.vvp +VCD=$Y/vcd_hosts/${N}_$TAG.vcd +MODE=$MODE > $Y/results/hosts/sim_${N}_$TAG.log
  grep -q "NO X" $Y/results/hosts/sim_${N}_$TAG.log || { echo "FAIL: X on outputs, $N $TAG"; return 1; }
  [[ $N == *-free ]] && { grep -q "KAT PASS" $Y/results/hosts/sim_${N}_$TAG.log || { echo "FAIL: clean $N KAT"; return 1; }; }
  python3 scripts/vcd_toggles.py $Y/vcd_hosts/${N}_$TAG.vcd $Y/hosts_power/$TAG/$N.csv $TB.dut. > /dev/null || return 1
  if [ $TAG = toggle ]; then        # signal probability (fraction of time at 1) from the normal simulation
    python3 scripts/vcd_toggles.py $Y/vcd_hosts/${N}_$TAG.vcd $Y/hosts_power/high/$N.csv $TB.dut. --high > /dev/null || return 1
  fi
  rm -f $Y/vcd_hosts/${N}_$TAG.vcd $Y/vcd_hosts/$N.vvp
  echo "ok:   $N $TAG: $(grep -E 'KAT|SIM DONE' $Y/results/hosts/sim_${N}_$TAG.log | tr '\n' ' ')"
}

step_sim()      { for e in "${DESIGNS[@]}"; do simulate "$e" 0 toggle || fail "sim"; done; }
step_contrast() { for e in "${DESIGNS[@]}"; do simulate "$e" 1 keyvar && simulate "$e" 2 ptvar || fail "contrast"; done; }

step_graphs() {
  # one combined folder of every netlist and toggle file (symlinks), so all graphs share one gate-type vocabulary
  A=$Y/all; rm -rf $A; mkdir -p $A/netlists $A/toggle $A/keyvar $A/ptvar $A/high
  ln -s $Y/netlists/*.v $NH/*.v $A/netlists/
  ln -s $Y/power_toggle/*.csv $Y/hosts_power/toggle/*.csv $A/toggle/
  ln -s $Y/power_keyvar/*.csv $Y/hosts_power/keyvar/*.csv $A/keyvar/
  ln -s $Y/power_ptvar/*.csv $Y/hosts_power/ptvar/*.csv $A/ptvar/
  ln -s $Y/power_high/*.csv $Y/hosts_power/high/*.csv $A/high/
  python3 scripts/build_graphs.py --lib $Y/lib/libinfo.json --netlists $A/netlists --power-dir $A/toggle \
    --extra-power keyvar=$A/keyvar ptvar=$A/ptvar high=$A/high --out $Y/graphs/graphs_all.pt > $Y/results/hosts/graphs.log 2>&1 \
    || fail "build_graphs, see $Y/results/hosts/graphs.log"
  grep -E "^(BasicRSA|RS232)|WARNING" $Y/results/hosts/graphs.log
}

step_priors() {
  python3 scripts/features.py --graphs $Y/graphs/graphs_all.pt --out $Y/graphs/graphs_all_v3.pt \
    --report $Y/results/hosts_unsupervised.csv \
    --host-ports "BasicRSA:key=inExp;state=indata;out=cypher,ready" \
                 "RS232:key=;state=xmit_dataH,uart_REC_dataH;out=uart_XMIT_dataH,rec_dataH,rec_readyH,xmit_doneH" \
    > $Y/results/hosts/priors.log 2>&1 || fail "priors, see $Y/results/hosts/priors.log"
  grep -E "^(BasicRSA|RS232)|label-free|orphans|missing" $Y/results/hosts/priors.log | grep -v "^AES" | head -80
}

case "$1" in
  syn) step_syn ;; sim) step_sim ;; contrast) step_contrast ;; graphs) step_graphs ;; priors) step_priors ;;
  all) step_syn && step_sim && step_contrast && step_graphs && step_priors ;;
  *) echo "usage: $0 syn|sim|contrast|graphs|priors|all"; exit 1 ;;
esac
