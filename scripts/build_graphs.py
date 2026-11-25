#!/usr/bin/env python3
"""Build node-level graphs (gates = nodes, wires = edges) from gate-level netlists, with per-gate power features.

Typical use, from the project root:
  1) where the .lib lives (server):   python3 scripts/build_graphs.py --dump-lib lib/<your>.lib lib/libinfo.json
  2) check the Trojan module:         python3 scripts/build_graphs.py --list-modules netlists/AES-T300.v
  3) build the graphs:                python3 scripts/build_graphs.py --lib lib/libinfo.json --power-dir power
Steps 1 and 2 need only the Python standard library. Step 3 needs numpy, pandas, torch, torch_geometric.

Labels: every gate inside a module/instance whose name matches TROJAN_RE gets label 1 (so the netlist must keep
the hierarchy, i.e. Genus with auto_ungroup none). Default TROJAN_RE covers every Trust-Hub AES benchmark we've
used so far (T300's 'TSC', T500's 'Trojan', ...); pass --trojan-re to override per-run without editing this file,
e.g. if a future benchmark names its trojan module/instance something that doesn't start with 'trojan'.
"""
import argparse
import gzip
import json
import os
import re
import sys
from collections import Counter, defaultdict

DEFAULT_TROJAN_RE = r"^(trojan|tsc)"     # AES-T300: instance 'Trojan' of module 'TSC'; AES-T500 and most others:
                                          # instance 'Trojan' of module 'Trojan' -- both match the 'trojan' branch.
TROJAN_RE = re.compile(DEFAULT_TROJAN_RE, re.I)


# ============================================================ liberty
def _read_text(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", errors="ignore") as f:
        return f.read()


def read_lib_file(path):
    txt = re.sub(r"/\*.*?\*/", "", _read_text(path), flags=re.S)
    parts = re.split(r'\bcell\s*\(\s*"?([^")\s]+)"?\s*\)\s*\{', txt)
    cells = {}
    for name, body in zip(parts[1::2], parts[2::2]):
        pm = list(re.finditer(r'\bpin\s*\(\s*"?([^")\s]+)"?\s*\)\s*\{', body))
        pins = {}
        for k, m in enumerate(pm):
            end = pm[k + 1].start() if k + 1 < len(pm) else len(body)
            d = re.search(r'\bdirection\s*:\s*"?(\w+)"?', body[m.end():end])
            if d:
                pins[m.group(1)] = d.group(1)
        cells[name] = (pins, bool(re.search(r"\b(ff|latch|statetable)\s*\(", body)))
    return cells


def read_lib(spec):
    cells = {}
    for p in spec.split(","):
        p = p.strip()
        if not p:
            continue
        if p.endswith(".json"):
            for k, v in json.load(open(p)).items():
                cells[k] = (v["pins"], v["seq"])
        else:
            cells.update(read_lib_file(p))
    if not cells:
        sys.exit(f"no cells read from --lib '{spec}'. Give a .lib/.lib.gz (comma separated for several) or the libinfo.json")
    return cells


# ============================================================ verilog
def strip_comments(t):
    t = re.sub(r"/\*.*?\*/", "", t, flags=re.S)
    t = re.sub(r"\(\*.*?\*\)", "", t, flags=re.S)
    return re.sub(r"//[^\n]*", "", t)


MOD = re.compile(r"\bmodule\s+(\w+)\s*(?:\([^;]*?\))?\s*;(.*?)\bendmodule", re.S)
DECL = re.compile(r"\b(input|output|inout|wire|reg)\s+(?:\[\s*(\d+)\s*:\s*(\d+)\s*\]\s*)?([^;]+);")
INST = re.compile(r"^\s*(\w+)\s+(\\\S+|\w+)\s*\(([^;]*?)\)\s*;", re.M)
PIN = re.compile(r"\.(\w+)\s*\(\s*([^()]*?)\s*\)")
ASSIGN = re.compile(r"\bassign\s+([^;=]+?)\s*=\s*([^;]+?)\s*;")
KEYWORDS = {"module", "input", "output", "inout", "wire", "reg", "assign", "endmodule", "supply0", "supply1"}


def clean(n):
    return n.replace("\\", "").strip()


def parse_module(body):
    body = re.sub(r"\b(output|input|inout)\s+(reg|wire)\b", r"\1", body)
    widths = {}
    for kind, hi, lo, names in DECL.findall(body):
        for n in names.split(","):
            n = clean(n)
            if n:
                widths[n] = (int(hi), int(lo)) if hi else None
    items = []
    for cell, name, conns in INST.findall(body):
        if cell in KEYWORDS:
            continue
        items.append((cell, clean(name), [(p, e) for p, e in PIN.findall(conns)]))
    assigns = [(l.strip(), r.strip()) for l, r in ASSIGN.findall(body)]
    return widths, items, assigns


def read_modules(path):
    txt = strip_comments(_read_text(path))
    return {n: parse_module(b) for n, b in MOD.findall(txt)}


def split_top(s):
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    return out + [cur]


def bits(expr, widths, g):
    """connection / assign expression -> list of global net names, MSB first"""
    e = expr.strip()
    if not e:
        return []
    if e.startswith("{") and e.endswith("}"):
        return [b for part in split_top(e[1:-1]) for b in bits(part, widths, g)]
    if e.startswith("\\"):
        return [g(e)]
    m = re.fullmatch(r"(\d+)?\s*'[sS]?[bBhHdDoO]\s*[0-9a-fA-FxXzZ_?]+", e)
    if m:
        return ["CONST_" + e] * (int(m.group(1)) if m.group(1) else 1)
    m = re.fullmatch(r"([\w$]+)\s*\[\s*(\d+)\s*:\s*(\d+)\s*\]", e)
    if m:
        hi, lo = int(m.group(2)), int(m.group(3))
        step = -1 if hi >= lo else 1
        return [g(f"{m.group(1)}[{i}]") for i in range(hi, lo + step, step)]
    m = re.fullmatch(r"([\w$]+)\s*\[\s*(\d+)\s*\]", e)
    if m:
        return [g(f"{m.group(1)}[{m.group(2)}]")]
    w = widths.get(e)
    if w:
        hi, lo = w
        step = -1 if hi >= lo else 1
        return [g(f"{e}[{i}]") for i in range(hi, lo + step, step)]
    return [g(e)]


def flat_counts(mods):
    memo = {}

    def count(m):
        if m not in memo:
            memo[m] = sum(count(c) if c in mods else 1 for c, _, _ in mods[m][1])
        return memo[m]

    return {m: count(m) for m in mods}


def find_top(mods):
    used = {c for (_, items, _) in mods.values() for c, _, _ in items}
    roots = [m for m in mods if m not in used]
    if not roots:
        sys.exit("no top module found (every module is instantiated by another one)")
    if len(roots) > 1:
        fc = flat_counts(mods)
        roots.sort(key=lambda m: -fc[m])
    return roots[0]


def flatten(mods, top, cells):
    """-> leaf instances [(path, cell, {pin: net}, is_trojan)], alias pairs [(net, net)], skipped-cell counter"""
    insts, aliases, skipped = [], [], Counter()

    def rec(mname, prefix, netmap, in_troj):
        widths, items, assigns = mods[mname]

        def g(local):
            local = clean(local)
            return netmap.get(local, prefix + local)

        for lhs, rhs in assigns:
            L, R = bits(lhs, widths, g), bits(rhs, widths, g)
            for l, r in zip(reversed(L), reversed(R)):
                if not l.startswith("CONST_") and not r.startswith("CONST_"):
                    aliases.append((l, r))

        for cell, nm, pins in items:
            troj = in_troj or bool(TROJAN_RE.search(nm)) or bool(TROJAN_RE.search(cell))
            if cell in cells:
                conn = {}
                for p, e in pins:
                    b = bits(e, widths, g)
                    if b:
                        conn[p] = b[-1]
                insts.append((prefix + nm, cell, conn, int(troj)))
            elif cell in mods:
                cw = mods[cell][0]
                cmap = {}
                for p, e in pins:
                    exp = bits(e, widths, g)
                    w = cw.get(p)
                    if w is None:
                        if exp:
                            cmap[p] = exp[-1]
                    else:
                        hi, lo = w
                        step = -1 if hi >= lo else 1
                        idx = list(range(hi, lo + step, step))
                        exp = (["CONST_0"] * len(idx) + exp)[-len(idx):]
                        cmap.update({f"{p}[{i}]": n for i, n in zip(idx, exp)})
                rec(cell, prefix + nm + "/", cmap, troj)
            else:
                skipped[cell] += 1

    rec(top, "", {}, False)
    return insts, aliases, skipped


def top_ports(path, top):
    """v3: top-level ports of the netlist -> {base name: (direction, [bit net names as flatten() names them])}"""
    txt = strip_comments(_read_text(path))
    for n, body in MOD.findall(txt):
        if n != top:
            continue
        body = re.sub(r"\b(output|input|inout)\s+(reg|wire)\b", r"\1", body)
        out = {}
        for kind, hi, lo, names in DECL.findall(body):
            if kind not in ("input", "output", "inout"):
                continue
            for nm in names.split(","):
                nm = clean(nm)
                if not nm:
                    continue
                if hi:
                    h, l = int(hi), int(lo)
                    step = -1 if h >= l else 1
                    out[nm] = (kind, [f"{nm}[{i}]" for i in range(h, l + step, step)])
                else:
                    out[nm] = (kind, [nm])
        return out
    return {}


def family(c):
    return re.sub(r"_?X(?:\d+|[A-Z]{1,2})$", "", c) or c


def canon(n):
    return re.sub(r"[\\\s]", "", n).replace("/", ".")


# ============================================================ graph + features
def to_data(name, insts, aliases, cells, vocab, power_dir, ports=None, extra_power=None):
    import numpy as np
    import pandas as pd
    import torch
    from torch_geometric.data import Data

    # ---- merge nets connected by 'assign' ----
    parent = {}

    def find(x):
        r = x
        while r in parent and parent[r] != r:
            r = parent[r]
        while x != r:
            nxt = parent.get(x, r)
            parent[x] = r
            x = nxt
        return r

    for a, b in aliases:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    members = defaultdict(set)
    for n in list(parent):
        members[find(n)].add(n)
    for r in list(members):
        members[r].add(r)

    N = len(insts)
    conns = [{p: find(n) for p, n in conn.items()} for _, _, conn, _ in insts]
    driver, outs, unk_pins = {}, [[] for _ in range(N)], Counter()
    for i, ((_, c, _, _), conn) in enumerate(zip(insts, conns)):
        for p, net in conn.items():
            d = cells[c][0].get(p)
            if d is None:
                unk_pins[(c, p)] += 1
            elif d == "output":
                driver[net] = i
                outs[i].append(net)
    edges = []
    for i, ((_, c, _, _), conn) in enumerate(zip(insts, conns)):
        for p, net in conn.items():
            if cells[c][0].get(p) == "input" and net in driver:
                edges.append((driver[net], i))

    fan_in, fan_out = np.zeros(N), np.zeros(N)
    for s, d in edges:
        fan_out[s] += 1
        fan_in[d] += 1
    seq = np.array([float(cells[c][1]) for _, c, _, _ in insts])
    succ, indeg = [[] for _ in range(N)], np.zeros(N, int)
    for s, d in edges:
        if seq[d]:
            continue                                   # cut at flop/latch inputs so depth is well defined
        succ[s].append(d)
        indeg[d] += 1
    depth, q = np.zeros(N), [i for i in range(N) if indeg[i] == 0]
    while q:
        u = q.pop()
        for v in succ[u]:
            depth[v] = max(depth[v], depth[u] + 1)
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    onehot = np.zeros((N, len(vocab)))
    for i, (_, c, _, _) in enumerate(insts):
        onehot[i, vocab[family(c)]] = 1
    x_struct = np.column_stack([onehot, fan_in, fan_out, seq, depth])
    y = np.array([t for _, _, _, t in insts])

    # ---- power features ----
    x_pow, cov, kind = np.zeros((N, 1)), None, "none"
    pf = os.path.join(power_dir, name + ".csv")
    if os.path.exists(pf):
        df = pd.read_csv(pf)
        lower = {c: str(c).lower() for c in df.columns}
        inst_col = next((c for c, l in lower.items() if "inst" in l or l in ("cell", "name")), None)
        if inst_col is not None:                              # Voltus per-instance power
            kind = "voltus"
            cols = []                                         # tolerant of 'Total Power', 'switching_power', ...
            for key in ("total", "internal", "switch", "leak"):
                c = next((c for c, l in lower.items() if key in l and c != inst_col), None)
                if c is not None:
                    cols.append(c)
            if not cols:
                sys.exit(f"{pf}: found instance column '{inst_col}' but no total/internal/switching/leakage power column; "
                         f"columns are {list(df.columns)}")
            d = {canon(str(k)): i for i, k in enumerate(df[inst_col])}
            rowi = [d.get(canon(p), -1) for p, _, _, _ in insts]
            found = np.array(rowi) >= 0
            vals = np.zeros((N, len(cols)))
            num = df[cols].apply(pd.to_numeric, errors="coerce").fillna(0).values
            vals[found] = num[np.array(rowi)[found]]
            x_pow, cov = np.log10(np.abs(vals) + 1e-12), found.mean()
            print(f"  power columns used: {cols} (instance column '{inst_col}')")
            if cov < 0.9:
                print(f"  instance names in {pf} do not match the netlist:")
                print("    netlist e.g.:", [p for p, _, _, _ in insts[:3]])
                print("    csv     e.g.:", list(df[inst_col][:3]))
        elif "net" in df.columns:                             # VCD toggle counts (fallback)
            kind = "toggles"
            t = {canon(str(k)): int(v) for k, v in zip(df["net"], df["toggles"])}
            vals, found = np.zeros(N), np.zeros(N, bool)
            for i in range(N):
                for net in outs[i]:
                    for m in members.get(net, {net}):
                        if canon(m) in t:
                            vals[i] += t[canon(m)]
                            found[i] = True
                            break
            x_pow, cov = np.log1p(vals)[:, None], found.mean()
            if cov < 0.9:
                print(f"  net names in {pf} do not match the netlist (scope prefix of vcd_toggles.py?):")
                print("    netlist e.g.:", [canon(next(iter(o))) for o in outs[:3] if o])
                print("    csv     e.g.:", list(df["net"][:3]))
        else:
            sys.exit(f"{pf}: need a column 'inst' (Voltus) or 'net' (toggle counts); columns are {list(df.columns)}")

    # ---- v3: extra toggle-count sets (stimulus-contrast simulations, idea 3), one column each, log(1+x) ----
    x_extra = {}
    for tag, d in (extra_power or {}).items():
        ef = os.path.join(d, name + ".csv")
        if not os.path.exists(ef):
            continue
        df = pd.read_csv(ef)
        t = {canon(str(k)): int(v) for k, v in zip(df["net"], df["toggles"])}
        vals, found = np.zeros(N), np.zeros(N, bool)
        for i in range(N):
            for net in outs[i]:
                for m in members.get(net, {net}):
                    if canon(m) in t:
                        vals[i] += t[canon(m)]
                        found[i] = True
                        break
        x_extra[tag] = np.log1p(vals)[:, None]
        print(f"  extra toggles '{tag}': matched {100 * found.mean():.1f}% of gates ({ef})")

    # ---- v3: top-level port connectivity (asset-flow features, idea 2) ----
    # port base name -> gates reading one of its bits / gates driving one of its bits (nets merged through 'assign')
    port_reads, port_drives = defaultdict(list), defaultdict(list)
    if ports:
        root2port = {}
        for base, (kind_, bitnets) in ports.items():
            for b in bitnets:
                root2port[find(b)] = (base, kind_)
        for i, ((_, c, _, _), conn) in enumerate(zip(insts, conns)):
            for p, net in conn.items():
                hit = root2port.get(net)
                if hit is None:
                    continue
                d = cells[c][0].get(p)
                if d == "input":
                    port_reads[hit[0]].append(i)
                elif d == "output":
                    port_drives[hit[0]].append(i)

    g = Data(x_struct=torch.tensor(x_struct, dtype=torch.float), x_pow=torch.tensor(x_pow, dtype=torch.float),
             edge_index=torch.tensor(edges, dtype=torch.long).t().contiguous() if edges else torch.zeros((2, 0), dtype=torch.long),
             y=torch.tensor(y), num_nodes=N)
    g.inst_names = [p for p, _, _, _ in insts]
    g.cell_types = [c for _, c, _, _ in insts]
    for tag, v in x_extra.items():
        setattr(g, f"x_pow_{tag}", torch.tensor(v, dtype=torch.float))
    g.port_reads = {k: torch.tensor(sorted(set(v)), dtype=torch.long) for k, v in port_reads.items()}
    g.port_drives = {k: torch.tensor(sorted(set(v)), dtype=torch.long) for k, v in port_drives.items()}
    g.port_kinds = {k: v[0] for k, v in (ports or {}).items()}
    info = dict(edges=len(edges), power=kind, coverage=cov, unk_pins=unk_pins)
    return g, info


# ============================================================ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dump-lib", nargs=2, metavar=("LIB", "JSON"), help="read .lib (comma separated list ok) and write a small json")
    ap.add_argument("--list-modules", metavar="NETLIST", help="print modules, instance counts and the detected top")
    ap.add_argument("--lib", default=os.environ.get("LIB", "lib/libinfo.json"))
    ap.add_argument("--netlists", default="netlists")
    ap.add_argument("--power-dir", default="power")
    ap.add_argument("--extra-power", nargs="*", default=[], metavar="TAG=DIR",
                    help="v3: further toggle-count folders (e.g. keyvar=data/power_keyvar), stored as g.x_pow_<TAG>")
    ap.add_argument("--out", default="graphs/graphs.pt")
    ap.add_argument("--trojan-re", default=os.environ.get("TROJAN_RE", DEFAULT_TROJAN_RE),
                     help=f"regex (case-insensitive) matched against module AND instance names to label trojan "
                          f"gates; default covers T300/T500-style naming: {DEFAULT_TROJAN_RE!r}")
    a = ap.parse_args()

    global TROJAN_RE
    TROJAN_RE = re.compile(a.trojan_re, re.I)

    if a.dump_lib:
        cells = read_lib(a.dump_lib[0])
        json.dump({k: {"pins": v[0], "seq": v[1]} for k, v in cells.items()}, open(a.dump_lib[1], "w"))
        print(f"{len(cells)} cells ({sum(1 for v in cells.values() if v[1])} sequential) written to {a.dump_lib[1]}")
        return

    if a.list_modules:
        mods = read_modules(a.list_modules)
        fc = flat_counts(mods)
        top = find_top(mods)
        print(f"top module (auto-detected): {top}   total cells when flattened: {fc[top]}")
        for m in mods:
            flag = "   <-- matches TROJAN_RE" if TROJAN_RE.search(m) else ""
            print(f"  module {m}: {len(mods[m][1])} direct instances, {fc[m]} cells flattened{flag}")
        for m in mods:
            for c, nm, _ in mods[m][1]:
                # match on instance name OR module name -- same check the real label-building flatten() uses,
                # so this preview doesn't miss a benchmark like AES-T700 where the Trojan is split across
                # multiple files and only the MODULE name (not every instance name) matches TROJAN_RE
                if (TROJAN_RE.search(nm) or TROJAN_RE.search(c)) and c in mods:
                    print(f"  instance '{nm}' of module {c} inside {m}  -> labelled Trojan ({fc[c]} cells)")
        if not any(TROJAN_RE.search(m) for m in mods) and not any(TROJAN_RE.search(nm) for m in mods for _, nm, _ in mods[m][1]):
            print("  NOTE: no module or instance matches TROJAN_RE (fine for the clean design; for a Trojan design the hierarchy was")
            print("        flattened or TROJAN_RE is wrong).")
        return

    import torch
    cells = read_lib(a.lib)
    files = sorted(f for f in os.listdir(a.netlists) if f.endswith(".v"))
    if not files:
        sys.exit(f"no .v files in {a.netlists}")
    flat = {}
    for f in files:
        name = f[:-2]
        mods = read_modules(os.path.join(a.netlists, f))
        top = find_top(mods)
        insts, aliases, skipped = flatten(mods, top, cells)
        flat[name] = (top, insts, aliases, skipped, top_ports(os.path.join(a.netlists, f), top))
    vocab = {fam: i for i, fam in enumerate(sorted({family(c) for _, ins, _, _, _ in flat.values() for _, c, _, _ in ins}))}
    graphs = {}
    extra = dict(e.split("=", 1) for e in a.extra_power)
    for name, (top, insts, aliases, skipped, ports) in flat.items():
        g, info = to_data(name, insts, aliases, cells, vocab, a.power_dir, ports, extra)
        graphs[name] = g
        ny = int(g.y.sum())
        print(f"{name}: top={top}, {g.num_nodes} gates, {info['edges']} wires, {ny} Trojan gates "
              f"({100 * ny / max(g.num_nodes, 1):.2f}%), power={info['power']}"
              + (f" (matched {100 * info['coverage']:.1f}% of gates)" if info["coverage"] is not None else ""))
        print("   ports: " + ", ".join(f"{k}({v}) read by {len(g.port_reads.get(k, []))} / driven by "
                                    f"{len(g.port_drives.get(k, []))} gates" for k, v in g.port_kinds.items()))
        if ny:
            fams = Counter(family(c) for c, t in zip(g.cell_types, g.y.tolist()) if t)
            print("   Trojan gate types:", dict(fams.most_common(8)))
        if skipped:
            print(f"   WARNING: {sum(skipped.values())} instances of cells not in the library were skipped: {dict(skipped.most_common(5))}")
        if info["unk_pins"]:
            print(f"   WARNING: pins not found in the library, e.g. {list(info['unk_pins'])[:3]}")
        if "T" in name.split("-")[-1][:1] and ny == 0:
            print("   WARNING: 0 Trojan gates. Genus removed the Trojan, flattened the hierarchy, or TROJAN_RE is wrong.")
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    torch.save(graphs, a.out)
    print("saved", a.out)


if __name__ == "__main__":
    main()
