#!/usr/bin/env python3
"""v3 (ht_multi_v3): three Trojan-agnostic feature groups per gate, computed from the design itself (no labels,
no golden reference, no Trojan examples). Adds them to every graph in graphs.pt and writes graphs_v3.pt.

  idea 1  x_sym   symmetry breaking. Repeated hardware (10 AES rounds, 16 S-boxes, 128 bit slices) means almost
                  every gate has many structurally identical twins. Each gate's k-hop neighbourhood is hashed
                  (directed Weisfeiler-Lehman refinement over cell families, k = 0..K), and the number of gates
                  sharing the hash is counted. Columns: log2(count_k) for k = 0..K, and break_k =
                  log2(count_{k-1} / count_k) for k = 1..K (how much of the gate's symmetry is lost at hop k:
                  large when something is attached to one copy that is not attached to the others).
  idea 2  x_flow  security-asset flow. Forward hop distance from the asset inputs (key, plaintext 'state') and
                  backward hop distance to the functional output (ciphertext 'out'), through flops. Columns per
                  distance: log1p(hops) (unreachable -> log1p(--cap)) and an unreachable flag; plus
                  orphan_key = key-reachable but cannot reach 'out', orphan_state = the same for the plaintext.
                  Ports used are ONLY the functional ones (--asset-in, --func-out). The patched 'trojan_obs'
                  output and the Trojan-only 'rst' input are never used: they would give the label away.
  idea 3  x_con   stimulus-contrast activity, from two extra simulations (tb +MODE=1 key only varies, +MODE=2
                  plaintext only varies; run_aes_flow.sh contrast). Columns: percentile rank of the key-only and
                  plaintext-only toggle counts within the gate's own design, contrast c = (Tk - Tp)/(Tk + Tp + 1)
                  in [-1, 1] (+1: responds to the key only), and a silent flag (no toggle in either run).
                  Relative by construction, so it does not depend on whether a Trojan is 'loud' or 'quiet'.

Also scores each idea WITHOUT any training (one label-free score per idea) and writes PR-AUC / R@1% per design to
--report: how far each idea gets on its own, before a GCN is involved.

usage:  python3 scripts/features.py --graphs data/graphs/graphs.pt --out data/graphs/graphs_v3.pt \
                                     --report data/results/v3_unsupervised.csv
"""
import argparse
import re

import numpy as np
import pandas as pd
import scipy.sparse as sp
import torch
from scipy.sparse.csgraph import shortest_path
from sklearn.metrics import average_precision_score

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--graphs", default="data/graphs/graphs.pt")
ap.add_argument("--out", default="data/graphs/graphs_v3.pt")
ap.add_argument("--report", default="data/results/v3_unsupervised.csv")
ap.add_argument("--hops", type=int, default=3, help="idea 1: WL refinement depth K")
ap.add_argument("--asset-in", nargs="*", default=["key", "state"], help="idea 2: security-asset input ports")
ap.add_argument("--func-out", nargs="*", default=["out"], help="idea 2: functional output ports")
ap.add_argument("--host-ports", nargs="*", default=[], metavar="PREFIX:SLOT=p,q;...;out=p,q",
                help="idea 2 for other host circuits: designs whose name starts with PREFIX read their asset slots "
                     "(the --asset-in names) and functional outputs (out) from these ports instead, e.g. "
                     "'BasicRSA:key=inExp;state=indata;out=cypher,ready'. An empty slot (key=) means the circuit "
                     "has no such asset. Default (AES): every slot is the port of the same name.")
ap.add_argument("--cap", type=float, default=1024, help="idea 2: hop distance used for 'unreachable'")
ap.add_argument("--budget", type=float, default=1.0, help="R@budget%%: recall in the top budget%% of gates")
args = ap.parse_args()


def family(c):
    return re.sub(r"_?X(?:\d+|[A-Z]{1,2})$", "", c) or c     # same as build_graphs.family


def csr(src, dst, n):
    """row i -> successors of i (sorted index arrays, duplicates kept: two wires = two edges)"""
    return sp.csr_matrix((np.ones(len(src), np.int8), (src, dst)), shape=(n, n))


def pct_rank(v):
    from scipy.stats import rankdata
    return (rankdata(v, method="average") - 1) / max(len(v) - 1, 1)


# ============================================================ idea 1: symmetry breaking
def symmetry(g):
    N = g.num_nodes
    e = g.edge_index.numpy()
    out_a, in_a = csr(e[0], e[1], N), csr(e[1], e[0], N)
    fams = {}
    lab = np.array([fams.setdefault(family(c), len(fams)) for c in g.cell_types])
    counts = [np.bincount(lab)[lab]]
    for _ in range(args.hops):
        ids, new = {}, np.empty(N, np.int64)
        for i in range(N):
            pi = in_a.indices[in_a.indptr[i]:in_a.indptr[i + 1]]
            so = out_a.indices[out_a.indptr[i]:out_a.indptr[i + 1]]
            key = (lab[i], tuple(np.sort(lab[pi])), tuple(np.sort(lab[so])))
            new[i] = ids.setdefault(key, len(ids))
        lab = new
        counts.append(np.bincount(lab)[lab])
    lc = np.log2(np.column_stack(counts).astype(float))
    brk = lc[:, :-1] - lc[:, 1:]
    # label-free scores: fewer structural twins = more suspect. 'mean' (fixed in advance, used as THE idea-1 score)
    # averages hops 1..K; each single hop is reported too, so no hop is picked after looking at the labels
    scores = {"mean": -lc[:, 1:].mean(1), **{f"k{k}": -lc[:, k] for k in range(1, args.hops + 1)}}
    return np.column_stack([lc, brk]), scores


# ============================================================ idea 2: security-asset flow
def hop_dist(adj, sources):
    """multi-source BFS hop distance over adj (rows = edge tails); +inf where unreachable"""
    N = adj.shape[0]
    if len(sources) == 0:
        return np.full(N, np.inf)
    s = sp.csr_matrix((np.ones(len(sources)), (np.full(len(sources), N), sources)), shape=(N + 1, N + 1))
    big = sp.bmat([[adj, None], [None, sp.csr_matrix((1, 1))]]).tocsr() + s
    d = shortest_path(big, directed=True, unweighted=True, indices=N)[:N]
    return np.maximum(d - 1, 0)                              # sources themselves are at distance 0


def slot_ports(name):
    """asset slot / 'out' -> port names of this design (--host-ports; default: the port named like the slot)"""
    ports = {a: [a] for a in args.asset_in} | {"out": list(args.func_out)}
    for spec in args.host_ports:
        prefix, body = spec.split(":", 1)
        if name.startswith(prefix):
            for item in body.split(";"):
                slot, _, ps = item.partition("=")
                ports[slot.strip()] = [p for p in ps.split(",") if p]
    return ports


def asset_flow(g, name):
    N = g.num_nodes
    e = g.edge_index.numpy()
    fwd, bwd = csr(e[0], e[1], N), csr(e[1], e[0], N)
    ports = slot_ports(name)
    reads = lambda ps: np.unique(np.concatenate([g.port_reads[p].numpy() for p in ps if p in g.port_reads] or [np.zeros(0, int)]))
    drives = np.unique(np.concatenate([g.port_drives[p].numpy() for p in ports["out"] if p in g.port_drives] or [np.zeros(0, int)]))
    missing = [p for a in args.asset_in for p in ports[a] if p not in g.port_reads] + \
              [p for p in ports["out"] if p not in g.port_drives]
    cols, reach = [], {}
    for nm, d in [(a, hop_dist(fwd, reads(ports[a]))) for a in args.asset_in] + [("out", hop_dist(bwd, drives))]:
        un = ~np.isfinite(d)
        reach[nm] = ~un
        cols += [np.log1p(np.where(un, args.cap, d)), un.astype(float)]
    orphan = [(reach[p] & ~reach["out"]).astype(float) for p in args.asset_in]
    x = np.column_stack(cols + orphan)
    return x, np.max(np.column_stack(orphan), 1), missing  # label-free score: reads an asset, never reaches 'out'


# ============================================================ idea 3: stimulus contrast
def contrast(g):
    if not (hasattr(g, "x_pow_keyvar") and hasattr(g, "x_pow_ptvar")):
        return None, None
    tk = np.expm1(g.x_pow_keyvar[:, 0].numpy())
    tp = np.expm1(g.x_pow_ptvar[:, 0].numpy())
    c = (tk - tp) / (tk + tp + 1)
    x = np.column_stack([pct_rank(tk), pct_rank(tp), c, ((tk + tp) == 0).astype(float)])
    return x, c                                              # label-free score: responds to the key, not the data


# ============================================================ v3 rarity: signal probability (vcd_toggles.py --high)
def rarity(g):
    if not hasattr(g, "x_pow_high"):
        return None, None
    p = np.expm1(g.x_pow_high[:, 0].numpy()) / 1000                # fraction of simulated time at 1
    r = 1 - 2 * np.minimum(p, 1 - p)                               # 0 = balanced, 1 = constant (never/always 1)
    t = np.expm1(g.x_pow[:, 0].numpy()) if hasattr(g, "x_pow") else np.zeros(g.num_nodes)
    x = np.column_stack([p, r, pct_rank(r), ((r > 0.99) & (t == 0)).astype(float)])
    return x, r                                                    # label-free score: rare / stuck output value


def score_row(name, idea, y, s):
    k = max(1, int(round(len(y) * args.budget / 100)))
    top = np.argsort(-s, kind="stable")[:k]
    return dict(design=name, idea=idea, trojan_gates=int(y.sum()), PR_AUC=average_precision_score(y, s),
                R_at_budget=float(y[top].sum() / max(y.sum(), 1)), base_rate=float(y.mean()))


graphs = torch.load(args.graphs, weights_only=False)
rows = []
for name, g in graphs.items():
    if not hasattr(g, "port_reads"):
        raise SystemExit(f"{name}: graphs.pt has no port connectivity -- rebuild it with the v3 build_graphs.py")
    y = g.y.numpy()
    xs_, s1 = symmetry(g)
    xf, s2, missing = asset_flow(g, name)
    xc, s3 = contrast(g)
    xr, s4 = rarity(g)
    g.x_sym = torch.tensor(xs_, dtype=torch.float)
    g.x_flow = torch.tensor(xf, dtype=torch.float)
    g.x_con = torch.tensor(xc if xc is not None else np.zeros((g.num_nodes, 4)), dtype=torch.float)
    g.x_prob = torch.tensor(xr if xr is not None else np.zeros((g.num_nodes, 4)), dtype=torch.float)
    msg = f"{name}: x_sym {tuple(g.x_sym.shape)}, x_flow {tuple(g.x_flow.shape)}, x_con " + \
          ("missing (no keyvar/ptvar toggles)" if xc is None else str(tuple(g.x_con.shape)))
    if missing:
        msg += f" | WARNING: ports not found: {missing}"
    print(msg, flush=True)
    if y.sum() == 0:
        continue
    ideas = [(f"1 symmetry {k}" + ("" if k == "mean" else " (diagnostic)"), v) for k, v in s1.items()]
    for idea, s in ideas + [("2 asset orphan", s2), ("3 key-vs-plaintext contrast", s3), ("4 rare signal", s4)]:
        if s is None:
            continue
        rows.append(score_row(name, idea, y, s))
        r = rows[-1]
        print(f"  label-free {idea:32s} PR-AUC {r['PR_AUC']:.3f} (chance {r['base_rate']:.4f}) | "
              f"R@{args.budget:g}% {r['R_at_budget']:.3f}", flush=True)
    orph = s2 > 0
    print(f"  asset orphans: {int(orph.sum())} gates, of which {int(y[orph].sum())} Trojan "
          f"({100 * y[orph].sum() / max(y.sum(), 1):.1f}% of the Trojan, {100 * (1 - y[orph].mean()) if orph.any() else 0:.1f}% "
          f"of orphans are clean)", flush=True)

torch.save(graphs, args.out)
pd.DataFrame(rows).to_csv(args.report, index=False)
print("saved", args.out, "and", args.report)
