#!/usr/bin/env python3
"""TrojanSAINT (Lashen et al., ISCAS 2023) re-run on our benchmarks, with the same held-out groups as SAFE.

Followed from the released code (github.com/DfX-NYUAD/TrojanSAINT) and its GraphSAINT configuration:
  features   Parser.py: gate type one-hot (function only: drive strength and input count removed), number of inputs
             / 10, number of neighbours / 20, connected-to-primary-input flag, connected-to-primary-output flag,
             undirected BFS distance to the primary inputs and to the primary outputs / 10 (-1 if unreachable).
  graph      undirected, gates = nodes.
  model      GraphSAINT '1-1-0', dim 256, concat aggregation (self || neighbour mean), ReLU, normalisation,
             dropout 0.1, Adam lr 0.01, softmax cross-entropy without class weights.
  sampler    random-walk sampler, 3000 roots, walk length 2; loss normalised by the node sampling frequency
             (GraphSAINT pre-sampling, coverage 50). GraphSAINT's aggregator normalisation is not used.
  split      split3.py: the test group is removed from training; 3 random training designs form the validation set.
  threshold  tuned on the validation set in [0, 0.5] (1000 steps) for the best (TPR + TNR) / 2.
  seeds      3 runs (the paper uses 6); the run with the best validation score is the reported one. Ties in the
             validation score (frequent: AES validation designs are often separated perfectly) are broken by the
             validation PR-AUC, and a later checkpoint wins an exact tie, so training length matters.
Training length: the original 2000 GraphSAINT epochs are replaced by at most --steps mini-batches, keeping the model
with the best validation score (checked every --eval-every steps), as GraphSAINT keeps its best validation model.
"""
import argparse
import os
import re
import time

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from sklearn.metrics import average_precision_score

AES = ["AES-T100", "AES-T700", "AES-T800", "AES-T900", "AES-T1100", "AES-T1200", "AES-T600", "AES-T1600",
       "AES-T1700", "AES-T500", "AES-T1800", "AES-T1900", "AES-T300"]
RSA = ["BasicRSA-T100", "BasicRSA-T200", "BasicRSA-T300", "BasicRSA-T400"]
UART = ["RS232-T100", "RS232-T200", "RS232-T800", "RS232-T500", "RS232-T600", "RS232-T901"]
FAMILY = {**{d: "cdma" for d in AES[:6]}, **{d: "keyshift" for d in AES[6:9]}, **{d: "battery" for d in AES[9:12]},
          "AES-T300": "roundkey", **{d: "rsa" for d in RSA}, **{d: "uart" for d in UART}}

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--graphs", default="data/graphs/graphs_all_v3.pt")
ap.add_argument("--hold-out", required=True, choices=["rsa", "uart", "aes"],
                help="rsa / uart: hold out that circuit, train on all other designs (AES + the other host). "
                     "aes: one model per AES Trojan family, trained on the other AES families (as SAFE)")
ap.add_argument("--seeds", type=int, default=3)
ap.add_argument("--steps", type=int, default=3000)
ap.add_argument("--eval-every", type=int, default=300)
ap.add_argument("--out", required=True)
args = ap.parse_args()


def gate_type(cell):
    return re.sub(r"\d+$", "", cell.rsplit("_X", 1)[0])      # NAND2_X1 -> NAND, AOI21_X2 -> AOI, DFFR_X1 -> DFFR


def bfs(nbr_ptr, nbr_idx, src, n):
    d = np.full(n, -1, dtype=np.int64)
    d[src] = 0
    frontier, k = np.array(sorted(src), dtype=np.int64), 0
    while len(frontier):
        k += 1
        nb = np.concatenate([nbr_idx[nbr_ptr[u]:nbr_ptr[u + 1]] for u in frontier]) if len(frontier) else []
        nb = np.unique(nb)
        nb = nb[d[nb] == -1]
        d[nb] = k
        frontier = nb
    return d


def build(g, types):
    """TrojanSAINT feature matrix and undirected CSR neighbour lists of one design"""
    n = g.num_nodes
    e = g.edge_index.numpy()
    und = np.unique(np.concatenate([e, e[::-1]], 1), axis=1)
    und = und[:, und[0] != und[1]]
    order = np.argsort(und[0], kind="stable")
    src, dst = und[0][order], und[1][order]
    ptr = np.zeros(n + 1, dtype=np.int64)
    np.add.at(ptr, src + 1, 1)
    ptr = np.cumsum(ptr)
    x = np.zeros((n, len(types) + 6), dtype=np.float32)
    x[np.arange(n), [types.index(gate_type(c)) for c in g.cell_types]] = 1
    x[:, -6] = np.bincount(e[1], minlength=n) / 10                  # inputs of the gate
    x[:, -5] = np.diff(ptr) / 20                                    # neighbours
    pi = sorted({int(v) for k, vs in g.port_reads.items() if g.port_kinds.get(k) == "input" for v in vs})
    po = sorted({int(v) for k, vs in g.port_drives.items() if g.port_kinds.get(k) == "output" for v in vs})
    x[pi, -4], x[po, -3] = 1, 1
    x[:, -2] = bfs(ptr, dst, pi, n) / 10
    x[:, -1] = bfs(ptr, dst, po, n) / 10
    return dict(x=torch.tensor(x), ptr=ptr, nbr=dst, y=g.y.numpy().astype(np.int64), n=n)


def mean_adj(ptr, nbr, nodes=None):
    """row-normalised neighbour-mean operator (no self loop), on the subgraph induced by nodes if given"""
    n = len(ptr) - 1
    if nodes is None:
        rows, cols = np.repeat(np.arange(n), np.diff(ptr)), nbr
    else:                                       # only the neighbour lists of the sampled nodes are touched
        deg = ptr[nodes + 1] - ptr[nodes]
        start = np.repeat(ptr[nodes] - np.concatenate([[0], np.cumsum(deg)[:-1]]), deg)
        cols = nbr[start + np.arange(deg.sum())]
        rows = np.repeat(np.arange(len(nodes)), deg)
        pos = np.full(n, -1, dtype=np.int64)
        pos[nodes] = np.arange(len(nodes))
        keep = pos[cols] >= 0
        rows, cols, n = rows[keep], pos[cols[keep]], len(nodes)
    deg = np.bincount(rows, minlength=n).astype(np.float32)
    val = 1.0 / np.maximum(deg[rows], 1)
    return torch.sparse_coo_tensor(torch.tensor(np.stack([rows, cols])), torch.tensor(val), (n, n)).coalesce()


class Layer(torch.nn.Module):
    def __init__(s, i, o, order):
        super().__init__()
        s.order = order
        s.self_lin = torch.nn.Linear(i, o)
        s.nbr_lin = torch.nn.Linear(i, o) if order else None
        s.norm = torch.nn.LayerNorm(o * (2 if order else 1))

    def forward(s, x, A):
        h = F.relu(s.self_lin(x))
        if s.order:
            h = torch.cat([h, F.relu(s.nbr_lin(torch.sparse.mm(A, x)))], 1)
        return F.dropout(s.norm(h), 0.1, s.training)


class SAINT(torch.nn.Module):                       # GraphSAINT arch '1-1-0', dim 256, concat
    def __init__(s, d):
        super().__init__()
        s.l1, s.l2, s.l3 = Layer(d, 256, 1), Layer(512, 256, 1), Layer(512, 256, 0)
        s.out = torch.nn.Linear(256, 2)

    def forward(s, x, A):
        return s.out(s.l3(s.l2(s.l1(x, A), A), A))


def rw_sample(ptr, nbr, roots, rng, depth=2):
    nodes, cur = [roots], roots
    for _ in range(depth):
        deg = ptr[cur + 1] - ptr[cur]
        step = ptr[cur] + (rng.random(len(cur)) * np.maximum(deg, 1)).astype(np.int64)
        nxt = np.where(deg > 0, nbr[np.minimum(step, len(nbr) - 1)], cur)
        nodes.append(nxt)
        cur = nxt
    return np.unique(np.concatenate(nodes))


def scores(m, d):
    m.eval()
    with torch.no_grad():
        return F.softmax(m(d["x"], d["A"]), 1)[:, 1].numpy()


def tpr_tnr(y, s, t):
    p = s > t
    return (p & (y == 1)).sum() / max((y == 1).sum(), 1), (~p & (y == 0)).sum() / max((y == 0).sum(), 1)


def best_threshold(y, s):
    best = (-1, 0.5)
    for t in np.linspace(0, 0.5, 1001)[1:]:
        tp, tn = tpr_tnr(y, s, t)
        best = max(best, ((tp + tn) / 2, t))
    return best


G = torch.load(args.graphs, weights_only=False)
designs = AES if args.hold_out == "aes" else AES + RSA + UART
types = sorted({gate_type(c) for d in designs for c in G[d].cell_types})
D = {d: build(G[d], types) for d in designs}
del G
for d in D.values():
    d["A"] = mean_adj(d["ptr"], d["nbr"])
if args.hold_out == "aes":
    folds = [[d for d in AES if FAMILY[d] == f] for f in ["cdma", "keyshift", "battery", "roundkey"]]
else:
    folds = [RSA if args.hold_out == "rsa" else UART]
print(f"features: {len(types)} gate types + 6 = {len(types) + 6}", flush=True)

rows, t0 = [], time.time()
for fold in folds:
    pool = [d for d in designs if d not in fold]
    for seed in range(args.seeds):
        rng = np.random.default_rng(seed)
        torch.manual_seed(seed)
        val = list(rng.choice(pool, 3, replace=False))              # split3.py: 3 random training designs
        train = [d for d in pool if d not in val]
        offs = np.cumsum([0] + [D[d]["n"] for d in train])
        ptr = np.concatenate([D[train[0]]["ptr"][:1]] + [D[d]["ptr"][1:] + int(np.sum([len(D[t]["nbr"]) for t in train[:i]]))
                                                          for i, d in enumerate(train)])
        nbr = np.concatenate([D[d]["nbr"] + int(o) for d, o in zip(train, offs)])
        X = torch.cat([D[d]["x"] for d in train])
        Y = np.concatenate([D[d]["y"] for d in train])
        N = int(offs[-1])
        # GraphSAINT pre-sampling: node sampling frequency -> loss normalisation
        cnt, sub_sizes, k = np.zeros(N), [], 0
        while k < 50 * N:
            nodes = rw_sample(ptr, nbr, rng.integers(0, N, 3000), rng)
            cnt[nodes] += 1
            k += len(nodes)
            sub_sizes.append(len(nodes))
        lam = torch.tensor(1.0 / np.maximum(cnt, 1), dtype=torch.float)
        m = SAINT(X.shape[1])
        opt = torch.optim.Adam(m.parameters(), lr=0.01)
        best = ((-1, -1), None, 0.5)
        for step in range(1, args.steps + 1):
            m.train()
            nodes = rw_sample(ptr, nbr, rng.integers(0, N, 3000), rng)
            A = mean_adj(ptr, nbr, nodes)
            loss = F.cross_entropy(m(X[nodes], A), torch.tensor(Y[nodes]), reduction="none")
            w = lam[nodes]
            loss = (loss * w).sum() / w.sum()
            opt.zero_grad()
            loss.backward()
            opt.step()
            if step % args.eval_every == 0 or step == args.steps:
                vy = np.concatenate([D[d]["y"] for d in val])
                vs = np.concatenate([scores(m, D[d]) for d in val])
                sc, th = best_threshold(vy, vs)
                key = (round(sc, 6), average_precision_score(vy, vs))  # ties (often 1.0 on AES): higher val PR-AUC
                if key >= best[0]:
                    best = (key, {k: v.clone() for k, v in m.state_dict().items()}, th)
        m.load_state_dict(best[1])
        for held in fold:
            s, y = scores(m, D[held]), D[held]["y"]
            tp, tn = tpr_tnr(y, s, best[2])
            flag = s > best[2]
            P = (flag & (y == 1)).sum() / flag.sum() if flag.sum() else float("nan")
            rows.append(dict(held_out=held, family=FAMILY[held], seed=seed, val_designs="+".join(val),
                             val_score=best[0][0], val_pr_auc=best[0][1], threshold=best[2], chance=y.mean(), PR_AUC=average_precision_score(y, s),
                             TPR=tp, TNR=tn, P=P, R=tp, flagged=int(flag.sum()), gates=len(y)))
            print(f"[{time.time() - t0:6.0f}s] seed {seed} test {held:14s} val {best[0][0]:.3f}/{best[0][1]:.3f} th {best[2]:.4f} | "
                  f"PR-AUC {rows[-1]['PR_AUC']:.3f} TPR {tp:.3f} TNR {tn:.3f} P {P:.3f} flagged {flag.sum()}", flush=True)
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        pd.DataFrame(rows).to_csv(args.out, index=False)

df = pd.DataFrame(rows)
df["selected"] = False
for (fam,), g in df.groupby(["family"]):
    v = g.groupby("seed")[["val_score", "val_pr_auc"]].first()
    df.loc[g.index[g.seed == v.sort_values(["val_score", "val_pr_auc"]).index[-1]], "selected"] = True
df.to_csv(args.out, index=False)
sel = df[df.selected]
print("\nselected run (best validation score) per held-out group:")
print(sel[["held_out", "seed", "PR_AUC", "TPR", "TNR", "P"]].round(3).to_string(index=False))
print(f"mean: PR-AUC {sel.PR_AUC.mean():.3f} TPR {sel.TPR.mean():.3f} TNR {sel.TNR.mean():.3f} P {sel.P.mean():.3f}")
