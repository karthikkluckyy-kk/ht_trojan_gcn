#!/usr/bin/env python3
"""v3 (ht_multi_v3): cross-Trojan leave-one-out ONLY. For each held-out design, train one GCN on the combined gates
of the other designs (block-diagonal graph, no cross-design edges), then score every gate of the held-out design
with no further training. Same GCN, loss, optimiser and normalisation as train_t300.py (paper Algorithm 2).

One row per feature set, so every idea gets its own ablation line against the paper's two baselines:
    A        structure (one-hot gate type, fan-in, fan-out, sequential flag, depth)      paper set A
    B        A + toggle activity (percentile rank within its own design)                 paper set B
    A+sym    A + idea 1, symmetry breaking            (features.py x_sym)
    A+flow   A + idea 2, security-asset flow          (features.py x_flow)
    A+con    A + idea 3, stimulus-contrast activity   (features.py x_con)
    A+all    A + ideas 1, 2 and 3
    A+all+rare  A+all + signal probability / rare-value features (features.py x_prob)
    B+all    B + ideas 1, 2 and 3

Two protocols (--protocol):
    family  (default, stricter) leave-one-FAMILY-out: every design of the held-out design's payload family leaves
            the training pool with it. Several Trust-Hub benchmarks share one payload and differ only in the
            trigger (e.g. AES-T800/T900/T1100/T1200 all carry the same CDMA leakage circuit, and AES-T700's TSC.v
            is byte-identical to AES-T800's); holding out one of them while its siblings stay in training
            would overstate generalisation to an unseen Trojan. Families: --family, default FAMILY below.
    design  plain leave-one-design-out (paper protocol), for comparison with the paper's Table 7.
Metrics are always reported per held-out design; the average is over designs.

usage:  python3 scripts/train_loo.py --graphs data/graphs/graphs_v3.pt --out data/results/v3_loo.csv --seeds 3
        python3 scripts/train_loo.py ... --sets A A+all          # just some rows
        python3 scripts/train_loo.py ... --protocol design       # paper protocol
"""
import argparse
import os
import time

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from sklearn.metrics import average_precision_score, confusion_matrix, precision_recall_curve
from torch_geometric.utils import to_undirected

# B (A + toggle percentile) and B+all were dropped: B was not better than A, B+all identical to A+all
SETS = {"A": [], "A+sym": ["sym"], "A+flow": ["flow"], "A+con": ["con"], "A+all": ["sym", "flow", "con"],
        "A+all+rare": ["sym", "flow", "con", "prob"]}

# payload families, from the Trust-Hub descriptions AND the RTL (shared modules), see docs/CHANGES.md
FAMILY = {"AES-T100": "cdma", "AES-T700": "cdma", "AES-T800": "cdma", "AES-T900": "cdma", "AES-T1100": "cdma",
          "AES-T1200": "cdma", "AES-T600": "keyshift", "AES-T1600": "keyshift", "AES-T1700": "keyshift",
          "AES-T500": "battery", "AES-T1800": "battery", "AES-T1900": "battery", "AES-T300": "roundkey"}

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--graphs", default="data/graphs/graphs_v3.pt")
ap.add_argument("--out", default="data/results/v3_loo.csv")
ap.add_argument("--designs", nargs="+", default=list(FAMILY))
ap.add_argument("--sets", nargs="+", default=list(SETS), choices=list(SETS))
ap.add_argument("--protocol", choices=["family", "design"], default="family")
ap.add_argument("--family", nargs="*", default=[], metavar="DESIGN=FAMILY", help="override / extend FAMILY")
ap.add_argument("--hold-out", nargs="+", default=[], metavar="DESIGN|FAMILY",
                help="run only the folds that contain these designs or families (training pool is unchanged)")
ap.add_argument("--seeds", type=int, default=3)
ap.add_argument("--seed-start", type=int, default=0, help="first seed (e.g. --seed-start 1 --seeds 2 runs seeds 1 and 2)")
ap.add_argument("--epochs", type=int, default=180, help="paper: 180 for leave-one-out")
ap.add_argument("--hidden", type=int, default=32)
ap.add_argument("--budget", type=float, default=1.0, help="R@budget%%: recall in the top budget%% of gates")
ap.add_argument("--norm", choices=["pool", "design"], default="pool",
                help="pool: standardise with the training pool's mean/std (paper Algorithm 2). design: standardise "
                     "every design with its OWN mean/std, held-out design included (label-free, like the paper's "
                     "within-design toggle percentile): a gate is described relative to its own circuit, which "
                     "removes the shift between host circuits of different size and depth")
ap.add_argument("--group-dropout", type=float, default=0.0, metavar="P",
                help="training only: each epoch, drop every feature group (struct, sym, flow, con, pow) with "
                     "probability P (at least one kept, kept groups scaled by 1/(1-P)), so the model cannot rely "
                     "on a single group")
ap.add_argument("--smooth", type=float, default=0.0, metavar="ALPHA",
                help="also report sm_* metrics for neighbour-smoothed scores s' = (1-ALPHA) s + ALPHA A_hat s "
                     "(same model, no retraining): a Trojan is a connected group, isolated false alarms are not")
ap.add_argument("--shuffle-labels", action="store_true",
                help="sanity check: permute the training labels within each training design (keeps every design's "
                     "Trojan count). A model that still scores well on the held-out design means label leakage.")
ap.add_argument("--importance", type=int, default=0, metavar="N",
                help="permutation importance: per feature group, shuffle its columns across the held-out design's "
                     "gates N times and report the mean drop in PR-AUC and R (columns d_PR_AUC_<group>, d_R_<group>)")
ap.add_argument("--save-dir", default="", metavar="DIR",
                help="also save every trained model (DIR/models/) and the score of every gate of every tested design, "
                     "infected and clean (DIR/gate_scores/, gzipped CSV)")
args = ap.parse_args()


def pct_rank(x):
    """percentile rank (0..1) within the gate's OWN design (paper Section 4.4, cross-design power feature)"""
    x = x.squeeze(-1) if x.dim() > 1 else x
    ranks = torch.empty(len(x))
    ranks[torch.argsort(x)] = torch.arange(len(x), dtype=torch.float)
    return (ranks / max(len(x) - 1, 1)).unsqueeze(1)


def features(g, groups):
    cols = [g.x_struct]
    for k in groups:
        cols.append(pct_rank(g.x_pow) if k == "pow" else getattr(g, f"x_{k}"))
    return torch.cat(cols, 1)


def clean_of(name):
    """name of the held-out design's Trojan-free graph (AES-T300 -> AES-T300-free, BasicRSA-T100 -> BasicRSA-free),
    or None when it is missing or lacks a feature the run uses (all-zero x_con / x_prob = not simulated)"""
    for c in (name + "-free", name.split("-")[0] + "-free"):
        if c in graphs:
            g = graphs[c]
            need = [k for k in ("con", "prob") if any(k in SETS[sn] for sn in args.sets)]
            if all(hasattr(g, f"x_{k}") and getattr(g, f"x_{k}").abs().sum() > 0 for k in need):
                return c
            return None
    return None


def prep(g, groups):
    """features of one design; with --norm design, standardised with that design's own statistics"""
    x = features(g, groups)
    if args.norm == "design":
        sd = x.std(0)
        x = (x - x.mean(0)) / torch.where(sd < 1e-4, torch.ones_like(sd), sd)
    return x


def group_slices(g, groups):
    """column range of each feature group in features(g, groups); 'struct' is set A"""
    out, at = {}, 0
    for k in ["struct"] + list(groups):
        w = 1 if k == "pow" else (g.x_struct if k == "struct" else getattr(g, f"x_{k}")).shape[1]
        out[k] = slice(at, at + w)
        at += w
    return out


def norm_adj(e, n):
    """A_hat = D^-1/2 (A + I) D^-1/2 (Kipf & Welling)"""
    loop = torch.arange(n)
    row, col = torch.cat([e[0], loop]), torch.cat([e[1], loop])
    deg = torch.zeros(n).scatter_add_(0, row, torch.ones(row.numel()))
    dis = deg.pow(-0.5)
    return torch.sparse_coo_tensor(torch.stack([row, col]), dis[row] * dis[col], (n, n)).coalesce().to_sparse_csr()


class SymMM(torch.autograd.Function):
    """A @ H for a SYMMETRIC sparse A: the gradient w.r.t. H is A @ grad_out (no transpose needed)"""
    @staticmethod
    def forward(ctx, A, H):
        ctx.A = A
        return torch.sparse.mm(A, H)

    @staticmethod
    def backward(ctx, go):
        return None, torch.sparse.mm(ctx.A, go.contiguous())


class GCNLayer(torch.nn.Module):
    def __init__(s, i, o):
        super().__init__()
        s.lin = torch.nn.Linear(i, o, bias=False)
        s.b = torch.nn.Parameter(torch.zeros(o))

    def forward(s, x, A):
        return SymMM.apply(A, s.lin(x)) + s.b


class GCN(torch.nn.Module):
    def __init__(s, d, h=32):
        super().__init__()
        s.c1, s.c2, s.c3 = GCNLayer(d, h), GCNLayer(h, h), GCNLayer(h, 2)

    def forward(s, x, A):
        x = F.dropout(F.relu(s.c1(x, A)), 0.5, s.training)
        x = F.dropout(F.relu(s.c2(x, A)), 0.5, s.training)
        return s.c3(x, A)


def metrics(y, score):
    """P is NaN (not 0) when nothing is flagged; R@budget is threshold-free"""
    pred = (score > 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    pc, rc, _ = precision_recall_curve(y, score)
    k = max(1, int(round(len(y) * args.budget / 100)))
    top = np.argsort(-score, kind="stable")[:k]
    return dict(P=tp / (tp + fp) if tp + fp else float("nan"), R=tp / (tp + fn), F1=2 * tp / (2 * tp + fp + fn),
                PR_AUC=average_precision_score(y, score),
                F1_best=float(np.max(2 * pc * rc / np.maximum(pc + rc, 1e-12))),
                R_at_budget=float(y[top].sum() / y.sum()), TP=int(tp), FP=int(fp), FN=int(fn))


graphs = torch.load(args.graphs, weights_only=False)
for n in args.designs:
    if n not in graphs:
        raise SystemExit(f"{n} not in {args.graphs}; found {list(graphs)}")
    if not hasattr(graphs[n], "x_sym"):
        raise SystemExit(f"{n}: no v3 features -- run features.py first")
    if graphs[n].x_con.abs().sum() == 0 and any("con" in SETS[s] for s in args.sets):
        raise SystemExit(f"{n}: x_con is all zero -- run 'run_aes_flow.sh contrast' and rebuild the graphs")
FAMILY.update(dict(f.split("=", 1) for f in args.family))
if args.protocol == "family":
    missing = [n for n in args.designs if n not in FAMILY]
    if missing:
        raise SystemExit(f"no family for {missing}: add --family NAME=FAMILY")
    fams = list(dict.fromkeys(FAMILY[n] for n in args.designs))
    folds = [[n for n in args.designs if FAMILY[n] == f] for f in fams]
else:
    folds = [[n] for n in args.designs]
if args.hold_out:
    folds = [f for f in folds if any(n in args.hold_out or FAMILY.get(n) in args.hold_out for n in f)]
print(f"protocol {args.protocol}: " + " | ".join("held out together: " + ", ".join(f) for f in folds), flush=True)
A_of = {n: to_undirected(graphs[n].edge_index, num_nodes=graphs[n].num_nodes) for n in args.designs}

rows, t0 = [], time.time()
for seed in range(args.seed_start, args.seed_start + args.seeds):
    for fold in folds:
        src = [n for n in args.designs if n not in fold]
        offs = np.cumsum([0] + [graphs[n].num_nodes for n in src])
        A_tr = norm_adj(torch.cat([A_of[n] + int(o) for n, o in zip(src, offs)], 1), int(offs[-1]))
        A_te = {h: norm_adj(A_of[h], graphs[h].num_nodes) for h in fold}
        y_tr = torch.cat([graphs[n].y for n in src])
        if args.shuffle_labels:
            gen = torch.Generator().manual_seed(seed)
            y_tr = torch.cat([graphs[n].y[torch.randperm(graphs[n].num_nodes, generator=gen)] for n in src])
        for set_name in args.sets:
            X = torch.cat([prep(graphs[n], SETS[set_name]) for n in src])
            mu, sd = X.mean(0), X.std(0)                            # training pool only, applied unchanged to held
            # a column that is constant in the training pool (e.g. a cell type no training design uses, DFFS_X1 when
            # the battery family is held out) would otherwise be divided by 1e-6 and reach ~1e6 on the held-out
            # design. Leave such columns unscaled. Columns that do vary are scaled exactly as before.
            sd = torch.where(sd < 1e-4, torch.ones_like(sd), sd) + 1e-6
            Xn = (X - mu) / sd
            pos = int(y_tr.sum())
            w = torch.tensor([1.0, min((len(y_tr) - pos) / max(pos, 1), 200.0)])
            torch.manual_seed(seed)
            m = GCN(X.shape[1], args.hidden)
            opt = torch.optim.Adam(m.parameters(), lr=1e-3, weight_decay=5e-4)
            slices = list(group_slices(graphs[src[0]], SETS[set_name]).values())
            for _ in range(args.epochs):
                m.train()
                opt.zero_grad()
                Xe = Xn
                if args.group_dropout > 0:
                    keep = torch.rand(len(slices)) >= args.group_dropout
                    if not keep.any():
                        keep[torch.randint(len(slices), (1,))] = True
                    mask = torch.zeros(Xn.shape[1])
                    for k, sl in zip(keep, slices):
                        if k:
                            mask[sl] = 1 / (1 - args.group_dropout)
                    Xe = Xn * mask
                F.cross_entropy(m(Xe, A_tr), y_tr, weight=w).backward()
                opt.step()
            m.eval()
            sfx = f"__{set_name}" if len(args.sets) > 1 else ""    # one feature set: no set name in file names
            tag = f"seed{seed}__heldout_{FAMILY.get(fold[0], fold[0])}{sfx}"
            if args.save_dir:
                os.makedirs(f"{args.save_dir}/models", exist_ok=True)
                torch.save(dict(state_dict=m.state_dict(), mu=mu, sd=sd, features=set_name, groups=SETS[set_name],
                                hidden=args.hidden, norm=args.norm, group_dropout=args.group_dropout, seed=seed,
                                train_designs=src, held_out=fold, epochs=args.epochs),
                           f"{args.save_dir}/models/{tag}.pt")

            def save_scores(name, g, raw, smooth):
                if args.save_dir:
                    os.makedirs(f"{args.save_dir}/gate_scores", exist_ok=True)
                    d = pd.DataFrame(dict(gate=g.inst_names, cell=g.cell_types, is_trojan=g.y.numpy(),
                                          score=np.round(raw, 4)))
                    if smooth is not None:
                        d["score_smoothed"] = np.round(smooth, 4)
                    d.to_csv(f"{args.save_dir}/gate_scores/{name}__seed{seed}{sfx}.csv.gz", index=False)

            for held in fold:
                Xh = (prep(graphs[held], SETS[set_name]) - mu) / sd
                yh = graphs[held].y.numpy()
                with torch.no_grad():
                    s = F.softmax(m(Xh, A_te[held]), 1)[:, 1].numpy()
                r = metrics(yh, s)
                final = s
                ss = None
                if args.smooth > 0:
                    st = torch.tensor(s, dtype=torch.float).unsqueeze(1)
                    ss = ((1 - args.smooth) * st + args.smooth * torch.sparse.mm(A_te[held], st)).squeeze(1).numpy()
                    r.update({f"sm_{k}": v for k, v in metrics(yh, ss).items() if k in ("P", "R", "F1", "PR_AUC", "F1_best")})
                    final = ss
                # design-adaptive cut-off (label-free, fixed in advance): flag the gates whose (smoothed, if --smooth)
                # score is a 3-sigma outlier within their own design, instead of the fixed 0.5 learned on AES
                flag = final > final.mean() + 3 * final.std()
                tp_, fp_ = int((flag & (yh == 1)).sum()), int((flag & (yh == 0)).sum())
                r.update(ad_P=tp_ / (tp_ + fp_) if tp_ + fp_ else float("nan"), ad_R=tp_ / max(int(yh.sum()), 1),
                         ad_F1=2 * tp_ / (int(flag.sum()) + int(yh.sum())), ad_flagged=int(flag.sum()))
                if args.importance:
                    gen = torch.Generator().manual_seed(seed)
                    for k, sl in group_slices(graphs[held], SETS[set_name]).items():
                        drop = []
                        for _ in range(args.importance):
                            Xp = Xh.clone()
                            Xp[:, sl] = Xh[torch.randperm(len(Xh), generator=gen)][:, sl]
                            with torch.no_grad():
                                rp = metrics(yh, F.softmax(m(Xp, A_te[held]), 1)[:, 1].numpy())
                            drop.append((r["PR_AUC"] - rp["PR_AUC"], r["R"] - rp["R"]))
                        r[f"d_PR_AUC_{k}"], r[f"d_R_{k}"] = np.mean(drop, 0).tolist()
                save_scores(held, graphs[held], s, ss)
                r["max_score"] = float(final.max())
                r["max_raw"] = float(s.max())
                # design level ("is this chip infected?", Yasaei et al.): score the held-out design's own Trojan-free
                # version with the same model, exactly as the infected chip (raw and, with --smooth, smoothed).
                # Skipped when that clean graph lacks a feature the set uses.
                cn = clean_of(held)
                if cn is not None:
                    gc = graphs[cn]
                    A_c = norm_adj(to_undirected(gc.edge_index, num_nodes=gc.num_nodes), gc.num_nodes)
                    with torch.no_grad():
                        sc = F.softmax(m((prep(gc, SETS[set_name]) - mu) / sd, A_c), 1)[:, 1].numpy()
                    fc = sc
                    if args.smooth > 0:
                        st = torch.tensor(sc, dtype=torch.float).unsqueeze(1)
                        fc = ((1 - args.smooth) * st + args.smooth * torch.sparse.mm(A_c, st)).squeeze(1).numpy()
                    if not os.path.exists(f"{args.save_dir}/gate_scores/{cn}__seed{seed}{sfx}.csv.gz"):
                        save_scores(cn, gc, sc, fc if args.smooth > 0 else None)   # RSA/UART clean chip: once per seed
                    r.update(clean_design=cn, clean_flagged=int((sc > 0.5).sum()), clean_max_score=float(fc.max()),
                             clean_max_raw=float(sc.max()), flagged=int((s > 0.5).sum()))
                rows.append(dict(held_out=held, family=FAMILY.get(held, held), protocol=args.protocol,
                                 features=set_name, seed=seed, shuffled=args.shuffle_labels,
                                 norm=args.norm, group_dropout=args.group_dropout,
                                 chance=float(yh.mean()), **r))
                os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
                pd.DataFrame(rows).to_csv(args.out, index=False)      # after every model: a crash loses nothing
                p = "  n/a" if np.isnan(r["P"]) else f"{r['P']:.3f}"
                print(f"[{time.time() - t0:6.0f}s] seed {seed} | test={held:9s} | {set_name:7s} | P {p} R {r['R']:.3f} "
                      f"F1 {r['F1']:.3f} PR-AUC {r['PR_AUC']:.3f} R@{args.budget:g}% {r['R_at_budget']:.3f} | "
                      f"TP {r['TP']} FP {r['FP']} FN {r['FN']}", flush=True)

df = pd.DataFrame(rows)
os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
df.to_csv(args.out, index=False)
COLS = ["P", "R", "F1", "PR_AUC", "R_at_budget", "F1_best"]
per = df.groupby(["features", "held_out"], sort=False)[COLS].agg(["mean", "std"]).round(3)
avg = df.groupby(["features", "held_out"], sort=False)[COLS].mean().groupby(level=0, sort=False).agg(["mean", "std"]).round(3)
stem = os.path.splitext(args.out)[0]
per.to_csv(stem + "_per_design.csv")
avg.to_csv(stem + "_average.csv")
pd.set_option("display.width", 200)
print("\n=== per held-out design (mean / std over seeds) ===")
print(per.to_string())
print("\n=== leave-one-out average over held-out designs (mean = headline, std = spread across designs) ===")
print(avg.to_string())
print(f"\nsaved {args.out}, {stem}_per_design.csv, {stem}_average.csv")
