#!/usr/bin/env python3
"""Reload one saved SAFE model, score a held-out design again, and compare with the saved gate scores and the
reported PR-AUC. Shows that the saved models produce the paper's results.

  python3 scripts/check_saved_model.py --model seed0__heldout_rsa.pt --design BasicRSA-T100
"""
import argparse

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from sklearn.metrics import average_precision_score
from torch_geometric.utils import to_undirected

D = "data/results/5_trained_models_and_gate_scores"
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--model", default="seed0__heldout_rsa.pt", help=f"file in {D}/models/")
ap.add_argument("--design", default="BasicRSA-T100", help="a design the model held out (or its Trojan-free version)")
ap.add_argument("--graphs", default="data/graphs/graphs_all_v3.pt")
args = ap.parse_args()


def norm_adj(e, n):                                    # same as train_loo.py
    loop = torch.arange(n)
    row, col = torch.cat([e[0], loop]), torch.cat([e[1], loop])
    deg = torch.zeros(n).scatter_add_(0, row, torch.ones(row.numel()))
    dis = deg.pow(-0.5)
    return torch.sparse_coo_tensor(torch.stack([row, col]), dis[row] * dis[col], (n, n)).coalesce().to_sparse_csr()


class GCNLayer(torch.nn.Module):
    def __init__(s, i, o):
        super().__init__()
        s.lin = torch.nn.Linear(i, o, bias=False)
        s.b = torch.nn.Parameter(torch.zeros(o))

    def forward(s, x, A):
        return torch.sparse.mm(A, s.lin(x)) + s.b


class GCN(torch.nn.Module):
    def __init__(s, d, h=32):
        super().__init__()
        s.c1, s.c2, s.c3 = GCNLayer(d, h), GCNLayer(h, h), GCNLayer(h, 2)

    def forward(s, x, A):
        return s.c3(F.relu(s.c2(F.relu(s.c1(x, A)), A)), A)          # eval mode: no dropout


ck = torch.load(f"{D}/models/{args.model}", weights_only=False)
print(f"model {args.model}: trained on {len(ck['train_designs'])} designs, held out {', '.join(ck['held_out'])}")
g = torch.load(args.graphs, weights_only=False)[args.design]
x = torch.cat([g.x_struct] + [getattr(g, f"x_{k}") for k in ck["groups"]], 1)
if ck["norm"] == "design":
    sd = x.std(0)
    x = (x - x.mean(0)) / torch.where(sd < 1e-4, torch.ones_like(sd), sd)
m = GCN(x.shape[1], ck["hidden"])
m.load_state_dict(ck["state_dict"])
m.eval()
A = norm_adj(to_undirected(g.edge_index, num_nodes=g.num_nodes), g.num_nodes)
with torch.no_grad():
    s = F.softmax(m((x - ck["mu"]) / ck["sd"], A), 1)[:, 1].numpy()
saved = pd.read_csv(f"{D}/gate_scores/{args.design}__seed{ck['seed']}.csv.gz")
print(f"gates {len(s)} | largest difference from saved gate scores: {np.abs(np.round(s, 4) - saved.score).max():.4f}")
y = g.y.numpy()
if y.sum():
    print(f"PR-AUC {average_precision_score(y, s):.3f} | Trojan gates {int(y.sum())} | flagged (>0.5) {int((s > 0.5).sum())}")
print("top 10 gates:")
print(saved.assign(score=np.round(s, 4)).sort_values("score", ascending=False).head(10).to_string(index=False))
