#!/usr/bin/env python3
"""Per-net toggle counts from a VCD file. Streaming parser, standard library only (runs on the server).

usage:  python3 vcd_toggles.py <in.vcd> <out.csv> <scope-prefix> [--high]
example python3 vcd_toggles.py vcd/AES-T300.vcd power_toggle/AES-T300.csv tb_t300.dut.

* v3 --high: instead of toggle counts, write the fraction of simulated time each bit is 1 (signal probability),
  in permille (0..1000) so the file keeps the same 'net,toggles' format; time at x/z is left out of the fraction.

* Only signals whose hierarchical name starts with <scope-prefix> are written; the prefix is removed.
* Buses are split into bits: k1[127:0] -> k1[127], k1[126], ... (the form used in the netlist).
* A toggle is a 0->1 or 1->0 change. Changes from/to x or z are not counted.
Output columns: net,toggles
"""
import csv
import re
import sys

HIGH = "--high" in sys.argv[4:]
if len(sys.argv) not in (4, 5):
    sys.exit(__doc__)
vcd_path, out_path, scope_prefix = sys.argv[1:4]
now = 0        # current simulation time (#t lines), used by --high

VEC = re.compile(r"^(.*?)\[(\d+):(\d+)\]$")
BIT = re.compile(r"^(.*)\[(\d+)\]$")

sigs = {}      # id code -> dict(w, prev, cnt[list per bit, LSB first], names[(rel_base, hi, lo, is_vec)])
stack = []
n_lines = n_changes = 0


def clean(n):
    return n.replace("\\", "").strip()


with open(vcd_path, errors="replace") as f:
    # ---------------- header ----------------
    for line in f:
        n_lines += 1
        if line.startswith("$scope"):
            stack.append(line.split()[2])
        elif line.startswith("$upscope"):
            stack.pop()
        elif line.startswith("$var"):
            tok = line.split()
            size, code = int(tok[2]), tok[3]
            ref = clean("".join(tok[4:-1]))
            full = ".".join(stack) + "." + ref
            if not full.startswith(scope_prefix):
                continue
            rel = full[len(scope_prefix):]
            m = VEC.match(rel)
            if m and size > 1:
                entry = (m.group(1), int(m.group(2)), int(m.group(3)), True)
            else:
                entry = (rel, 0, 0, False)
            s = sigs.setdefault(code, dict(w=size, prev=None, cnt=[0] * size, names=[], t=0, hi=[0] * size, known=[0] * size))
            s["names"].append(entry)
        elif line.startswith("$enddefinitions"):
            break

    # ---------------- value changes ----------------
    for line in f:
        n_lines += 1
        c = line[0] if line else ""
        if c == "#":
            if HIGH:
                now = int(line[1:])
            continue
        if c == "$" or c == "\n":
            continue
        if c in "bB":
            parts = line[1:].split()
            if len(parts) < 2:
                continue
            val, code = parts[0].lower(), parts[1]
        elif c in "01xXzZ":
            val, code = c.lower(), line[1:].strip()
        else:
            continue                      # real values / strings: ignored
        s = sigs.get(code)
        if s is None:
            continue
        w = s["w"]
        if len(val) < w:
            pad = "0" if val[0] in "01" else val[0]
            val = pad * (w - len(val)) + val
        prev = s["prev"]
        if HIGH and prev is not None and now > s["t"]:            # close the interval the previous value held
            dt = now - s["t"]
            for k in range(w):
                b = prev[w - 1 - k]
                if b in "01":
                    s["known"][k] += dt
                    if b == "1":
                        s["hi"][k] += dt
        if HIGH:
            s["t"] = now
        if prev is not None and val != prev:
            n_changes += 1
            if "x" not in val and "z" not in val and "x" not in prev and "z" not in prev:
                d = int(val, 2) ^ int(prev, 2)
                k = 0
                while d:
                    if d & 1:
                        s["cnt"][k] += 1
                    d >>= 1
                    k += 1
            else:
                for k in range(w):
                    a, b = val[w - 1 - k], prev[w - 1 - k]
                    if a != b and a in "01" and b in "01":
                        s["cnt"][k] += 1
        s["prev"] = val

# ---------------- output ----------------
if HIGH:                                   # close every signal's last interval at the final timestamp, then
    for s in sigs.values():                # report permille of known time at 1 in place of the toggle count
        if s["prev"] is not None and now > s["t"]:
            for k in range(s["w"]):
                b = s["prev"][s["w"] - 1 - k]
                if b in "01":
                    s["known"][k] += now - s["t"]
                    s["hi"][k] += (now - s["t"]) if b == "1" else 0
        s["cnt"] = [int(round(1000 * h / kn)) if kn else 0 for h, kn in zip(s["hi"], s["known"])]
rows = []
for s in sigs.values():
    w = s["w"]
    for base, hi, lo, is_vec in s["names"]:
        if not is_vec:
            rows.append((base, s["cnt"][0] if w == 1 or HIGH else sum(s["cnt"])))
        else:
            for p in range(w):
                idx = lo + p if hi >= lo else lo - p
                rows.append((f"{base}[{idx}]", s["cnt"][p]))

with open(out_path, "w", newline="") as fo:
    wr = csv.writer(fo)
    wr.writerow(["net", "toggles"])
    wr.writerows(rows)

active = sum(1 for _, t in rows if t > 0)
print(f"{vcd_path}: {n_lines} lines, {n_changes} value changes in scope '{scope_prefix}'")
print(f"{len(rows)} nets/bits written to {out_path}, {active} toggled at least once")
if not rows:
    print("WARNING: no signals matched the scope prefix. Check it against the $scope lines at the top of the VCD:")
    print("         grep -m5 '$scope' " + vcd_path)
