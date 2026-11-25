#!/bin/bash
# BACKUP FLOW (open source, runs on your laptop, Linux or Mac): Yosys replaces Genus, Icarus Verilog replaces Xcelium.
# Generalized from run_t300_yosys.sh: TROJANS below replaces the old hardcoded DESIGNS=(AES-T300 AES-free).
# Each benchmark gets its own trojan-free baseline, same reasoning as in run_ht_server.sh.
#
# Project folder layout (same as the Cadence flow):
#   scripts/run_aes_flow.sh  scripts/lib2v.py  scripts/vcd_toggles.py  scripts/build_graphs.py
#   scripts/patch/AES-T300/{TSC.v,top.v}   scripts/patch/AES-T500/{TSC.v,top.v}   tb/tb_t300.v
#   rtl/AES-T300/  (unzipped AES-T300.zip)   rtl/AES-T500/  (unzipped AES-T500.zip)
#
#   bash scripts/run_aes_flow.sh getlib    # downloads the open Nangate45 library (needs internet), makes sim models
#   bash scripts/run_aes_flow.sh check     # tools + files present?
#   bash scripts/run_aes_flow.sh prep      # RTL folders for every benchmark in TROJANS
#   bash scripts/run_aes_flow.sh syn       # Yosys synthesis of every design + its own baseline + Trojan check
#   bash scripts/run_aes_flow.sh sim       # gate-level simulation + known-answer check + VCD
#   bash scripts/run_aes_flow.sh toggles   # toggle counts
#   bash scripts/run_aes_flow.sh graphs    # library info + graph building
#   bash scripts/run_aes_flow.sh contrast  # idea 3: key-only / plaintext-only simulations + their toggle counts
#   bash scripts/run_aes_flow.sh priors    # ideas 1-3: symmetry, asset-flow, stimulus-contrast features
#   bash scripts/run_aes_flow.sh loo       # leave-one-out GCN, one row per feature set (ablation)
#   bash scripts/run_aes_flow.sh v3        # contrast + graphs + priors + loo
#   bash scripts/run_aes_flow.sh all       # everything after getlib

SD=$(cd "$(dirname "$0")" && pwd)
PROJ=${PROJ:-$(dirname "$SD")}
NCYC=${NCYC:-200}
Y=$PROJ/data
LIB=${LIB:-$Y/lib/NangateOpenCellLibrary_typical.lib}
CELLS=${CELLS:-$Y/lib/cells.v}
LIBURL=${LIBURL:-https://raw.githubusercontent.com/The-OpenROAD-Project/OpenROAD-flow-scripts/master/flow/platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib}
cd "$PROJ" || exit 1
mkdir -p $Y/{lib,netlists,vcd,power_toggle,power_keyvar,power_ptvar,graphs,results}

# One line per Trust-Hub benchmark: NAME  RTL_SUBDIR_UNDER_rtl  TJ_TOP  CLEAN_TOP  (see run_ht_server.sh for details)
TROJANS=(
  "AES-T300 AES-T300 top aes_128"
  "AES-T500 AES-T500 top aes_128"
  "AES-T700 AES-T700 top aes_128"
  "AES-T600 AES-T600 top aes_128"
  # v3 additions (patch notes in each scripts/patch/<NAME>/*.v header, summary in docs/CHANGES.md)
  "AES-T100 AES-T100 top aes_128"     # CDMA leak, always on
  "AES-T800 AES-T800 top aes_128"     # CDMA leak, plaintext-sequence trigger
  "AES-T900 AES-T900 top aes_128"     # CDMA leak, encryption-counter trigger
  "AES-T1100 AES-T1100 top aes_128"   # CDMA leak (PRNG seeded by plaintext), plaintext-sequence trigger
  "AES-T1200 AES-T1200 top aes_128"   # CDMA leak (PRNG seeded by plaintext), encryption-counter trigger
  "AES-T1600 AES-T1600 top aes_128"   # AM-radio key leak, plaintext-sequence trigger
  "AES-T1700 AES-T1700 top aes_128"   # AM-radio key leak, encryption-counter trigger
  "AES-T1800 AES-T1800 top aes_128"   # battery drain, plaintext trigger
  "AES-T1900 AES-T1900 top aes_128"   # battery drain, encryption-counter trigger
)
# ONLY=AES-T800 bash scripts/run_aes_flow.sh syn  -> run prep/syn/sim/toggles/contrast for just those benchmarks
# (space-separate several names); every other design's existing outputs are left as they are.
if [ -n "$ONLY" ]; then
  keep=()
  for entry in "${TROJANS[@]}"; do
    for o in $ONLY; do [ "${entry%% *}" = "$o" ] && keep+=("$entry"); done
  done
  [ ${#keep[@]} -gt 0 ] || { echo "FAIL: ONLY='$ONLY' matches no benchmark in TROJANS"; exit 1; }
  TROJANS=("${keep[@]}")
  echo "ONLY: running for ${ONLY}"
fi
init_dirs() { for entry in "${TROJANS[@]}"; do set -- $entry; mkdir -p "$Y/rtl/$1/tj" "$Y/rtl/$1/clean"; done; }
init_dirs   # wrapped in a function: 'set --' inside a function only changes that function's $1/$2/...,
            # not the script's own -- doing this loop bare at top level overwrote the script's real $1
            # (your "check"/"prep"/... argument) with the TROJANS table's last entry. That was the bug.

fail() { echo "FAIL: $*"; exit 1; }
ok()   { echo "ok:   $*"; }

step_getlib() {
  if [ ! -s "$LIB" ]; then
    curl -sSfL -o "$LIB" "$LIBURL" || fail "download failed. Download NangateOpenCellLibrary_typical.lib manually (search: OpenROAD-flow-scripts nangate45 lib) and save it as $LIB"
  fi
  ok "library $LIB ($(du -h "$LIB" | cut -f1))"
  python3 "$SD/lib2v.py" "$LIB" "$CELLS" || fail "lib2v.py"
}

step_check() {
  local bad=0
  for t in yosys iverilog vvp python3; do command -v $t >/dev/null && ok "$t found" || { echo "MISSING: $t (install: see top of this script)"; bad=1; }; done
  python3 -c "import torch, torch_geometric, sklearn, pandas" 2>/dev/null && ok "python packages" || echo "note: torch/torch_geometric/sklearn/pandas missing (needed for graphs/train)"
  for f in "$LIB" "$CELLS" tb/tb_t300.v scripts/vcd_toggles.py scripts/build_graphs.py; do
    [ -s "$f" ] && ok "$f" || { echo "MISSING: $f   (library files: run 'getlib')"; bad=1; }; done
  for entry in "${TROJANS[@]}"; do
    set -- $entry; NAME=$1; SUBDIR=$2
    IN_PATH=$(find "$PROJ/rtl/$SUBDIR" -type d \( -name TjIn -o -name TnIn \) 2>/dev/null | head -1)
    SRC=$(dirname "$IN_PATH"); IN_DIR=$(basename "$IN_PATH")   # Trust-Hub names this folder TjIn for most
                                                                 # benchmarks but TnIn for AES-T600 -- both accepted
    [ -d "$SRC/$IN_DIR" ] && [ -d "$SRC/TjFree" ] && ok "$NAME: Trust-Hub sources in $SRC ($IN_DIR)" || { echo "MISSING: TjIn (or TnIn) / TjFree under $PROJ/rtl/$SUBDIR (unzip ${NAME}.zip there)"; bad=1; }
    for f in scripts/patch/$NAME/top.v; do   # v3: top.v only (AES-T1600/T1700 have no TSC.v file)
      [ -s "$f" ] && ok "$f" || { echo "MISSING: $f"; bad=1; }
    done
  done
  [ $bad -eq 0 ] && echo "== check passed ==" || { echo "== check FAILED =="; return 1; }
}

step_prep() {
  for entry in "${TROJANS[@]}"; do
    set -- $entry; NAME=$1; SUBDIR=$2
    IN_PATH=$(find "$PROJ/rtl/$SUBDIR" -type d \( -name TjIn -o -name TnIn \) 2>/dev/null | head -1)
    SRC=$(dirname "$IN_PATH"); IN_DIR=$(basename "$IN_PATH")
    [ -d "$SRC/$IN_DIR" ] || fail "no TjIn/TnIn folder under $PROJ/rtl/$SUBDIR for $NAME"
    rm -rf "$Y/rtl/$NAME/tj"/* "$Y/rtl/$NAME/clean"/*
    # explicit file list, NOT *.v -- Trust-Hub ships a testbench alongside the design in TjIn (or TnIn) /TjFree
    # (test_aes_128.v for T300, battery_tb.v for T500, tb_TSC.v for T600) and these are not synthesizable
    cp "$SRC/$IN_DIR"/{aes_128,round,table}.v "$Y/rtl/$NAME/tj/" && cp scripts/patch/$NAME/*.v "$Y/rtl/$NAME/tj/" || fail "copy (Trojan RTL) for $NAME"
    cp "$SRC"/TjFree/{aes_128,round,table}.v "$Y/rtl/$NAME/clean/" || fail "copy (clean RTL) for $NAME"
    # generic check that every patch file actually landed correctly -- NOT a content check for a specific
    # string like 'trojan_obs', because not every benchmark's patch needs the same fix (T700's TSC already
    # had a real output port, so its patch set has no trojan_obs signal at all)
    for pf in scripts/patch/$NAME/*.v; do
      cmp -s "$pf" "$Y/rtl/$NAME/tj/$(basename "$pf")" || fail "$(basename "$pf") for $NAME did not copy correctly into rtl/$NAME/tj"
    done
    ok "$NAME tj: $(ls $Y/rtl/$NAME/tj | tr '\n' ' ') | clean: $(ls $Y/rtl/$NAME/clean | tr '\n' ' ')"
  done
}

step_syn() {
  for entry in "${TROJANS[@]}"; do
    set -- $entry; NAME=$1; SUBDIR=$2; TJTOP=$3; CLEANTOP=$4
    FREE="$NAME-free"

    echo "---- Yosys: $NAME (top $TJTOP) ---- (a few minutes)"
    yosys -q -l $Y/results/yosys_$NAME.log -p "read_verilog $(ls $Y/rtl/$NAME/tj/*.v | tr '\n' ' '); hierarchy -check -top $TJTOP; synth -top $TJTOP; dfflibmap -liberty $LIB; abc -liberty $LIB; opt_clean -purge; write_verilog -noattr -noexpr $Y/netlists/$NAME.v; stat -liberty $LIB" || fail "yosys failed for $NAME, see $Y/results/yosys_$NAME.log"
    [ -s $Y/netlists/$NAME.v ] || fail "no netlist for $NAME"
    ok "$Y/netlists/$NAME.v ($(du -h $Y/netlists/$NAME.v | cut -f1))"
    python3 scripts/build_graphs.py --list-modules $Y/netlists/$NAME.v | grep -E "top module|TROJAN_RE|labelled|NOTE"

    echo "---- Yosys: $FREE (top $CLEANTOP) ---- (a few minutes)"
    yosys -q -l $Y/results/yosys_$FREE.log -p "read_verilog $(ls $Y/rtl/$NAME/clean/*.v | tr '\n' ' '); hierarchy -check -top $CLEANTOP; synth -top $CLEANTOP; dfflibmap -liberty $LIB; abc -liberty $LIB; opt_clean -purge; write_verilog -noattr -noexpr $Y/netlists/$FREE.v; stat -liberty $LIB" || fail "yosys failed for $FREE, see $Y/results/yosys_$FREE.log"
    [ -s $Y/netlists/$FREE.v ] || fail "no netlist for $FREE"
    ok "$Y/netlists/$FREE.v ($(du -h $Y/netlists/$FREE.v | cut -f1))"
  done
  echo "CHECK for each benchmark: the Trojan netlist must show 'module TSC ... <-- matches TROJAN_RE' and"
  echo "  'instance Trojan ... labelled Trojan'."
}

step_sim() {
  for entry in "${TROJANS[@]}"; do
    set -- $entry; NAME=$1
    for pair in "$NAME TROJAN" "$NAME-free CLEAN"; do
      set -- $pair; N=$1; DEF=$2
      [ -s $Y/netlists/$N.v ] || fail "run syn first for $N"
      echo "---- Icarus: $N ----"
      iverilog -g2005 -D$DEF -s tb_t300 -o $Y/sim_$N.vvp tb/tb_t300.v $Y/netlists/$N.v $CELLS || fail "iverilog compile for $N"
      vvp $Y/sim_$N.vvp +VCD=$Y/vcd/$N.vcd +NCYC=$NCYC | tee $Y/results/sim_$N.log | grep -E "KAT|SIM DONE"
      grep -q "KAT PASS" $Y/results/sim_$N.log || fail "no KAT PASS for $N"
      ok "$N: KAT PASS, VCD $(du -h $Y/vcd/$N.vcd | cut -f1)"
    done
  done
}

step_toggles() {
  for entry in "${TROJANS[@]}"; do
    set -- $entry; NAME=$1
    for N in "$NAME" "$NAME-free"; do
      [ -s $Y/vcd/$N.vcd ] || fail "run sim first for $N"
      python3 scripts/vcd_toggles.py $Y/vcd/$N.vcd $Y/power_toggle/$N.csv tb_t300.dut.
    done
  done
}

step_contrast() {
  # idea 3: two extra phase-2 stimuli per Trojan design (tb/tb_t300.v +MODE): 1 = only the key varies,
  # 2 = only the plaintext varies. Only the Trojan netlists are needed (training never uses the -free ones).
  # The designs run in parallel; each vvp is a separate process.
  for entry in "${TROJANS[@]}"; do
    set -- $entry; N=$1
    (
      [ -s $Y/netlists/$N.v ] || { echo "FAIL: run syn first for $N"; exit 1; }
      iverilog -g2005 -DTROJAN -s tb_t300 -o $Y/sim_v3_$N.vvp tb/tb_t300.v $Y/netlists/$N.v $CELLS || { echo "FAIL: iverilog $N"; exit 1; }
      for pair in "1 keyvar" "2 ptvar"; do
        set -- $pair; MODE=$1; TAG=$2
        vvp $Y/sim_v3_$N.vvp +VCD=$Y/vcd/${N}_$TAG.vcd +NCYC=$NCYC +MODE=$MODE > $Y/results/sim_${N}_$TAG.log
        grep -q "KAT PASS" $Y/results/sim_${N}_$TAG.log || { echo "FAIL: no KAT PASS for $N $TAG"; exit 1; }
        python3 scripts/vcd_toggles.py $Y/vcd/${N}_$TAG.vcd $Y/power_$TAG/$N.csv tb_t300.dut. | tail -1
        ok "$N $TAG"
      done
    ) &
  done
  wait
  for entry in "${TROJANS[@]}"; do set -- $entry
    for TAG in keyvar ptvar; do [ -s $Y/power_$TAG/$1.csv ] || fail "missing $Y/power_$TAG/$1.csv"; done
  done
  ok "contrast simulations done"
}

step_graphs() {
  python3 scripts/build_graphs.py --dump-lib "$LIB" $Y/lib/libinfo.json || fail "dump-lib"
  python3 scripts/build_graphs.py --lib $Y/lib/libinfo.json --netlists $Y/netlists --power-dir $Y/power_toggle --extra-power keyvar=$Y/power_keyvar ptvar=$Y/power_ptvar --out $Y/graphs/graphs.pt || fail "build_graphs"
}

step_priors() {
  python3 scripts/features.py --graphs $Y/graphs/graphs.pt --out $Y/graphs/graphs_v3.pt \
    --report $Y/results/v3_unsupervised.csv || fail "features"
}

step_loo() {
  python3 scripts/train_loo.py --graphs $Y/graphs/graphs_v3.pt --out $Y/results/v3_loo.csv \
    ${LOO_DESIGNS:+--designs $LOO_DESIGNS} --seeds ${SEEDS:-3} --protocol ${PROTOCOL:-family} || fail "train_loo"
}

case "$1" in
  getlib) step_getlib ;; check) step_check ;; prep) step_prep ;; syn) step_syn ;; sim) step_sim ;;
  toggles) step_toggles ;; graphs) step_graphs ;;
  contrast) step_contrast ;; priors) step_priors ;; loo) step_loo ;;
  v3) step_contrast && step_graphs && step_priors && step_loo ;;
  all) step_check && step_prep && step_syn && step_sim && step_toggles && step_contrast && step_graphs && step_priors && step_loo ;;
  *) sed -n '2,30p' "$0" ;;
esac
