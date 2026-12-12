import time, torch, numpy as np, torch.nn.functional as F, warnings; warnings.filterwarnings("ignore")
from torch_geometric.utils import to_undirected
import sys; sys.argv=['x']
D="data/results/5_trained_models_and_gate_scores"  # run from the repo root
exec(open('scripts/check_saved_model.py').read().split('ck = torch.load')[0].split('args = ap.parse_args()')[1])
G=torch.load('data/graphs/graphs_all_v3.pt',weights_only=False)
for design, model in [("RS232-T100","seed0__heldout_uart.pt"),("BasicRSA-T100","seed0__heldout_rsa.pt"),("AES-T100","seed0__heldout_cdma.pt")]:
    ck=torch.load(f"{D}/models/{model}",weights_only=False); g=G[design]
    ts=[]
    for rep in range(5):
        t0=time.perf_counter()
        x=torch.cat([g.x_struct]+[getattr(g,f"x_{k}") for k in ck["groups"]],1)
        sd=x.std(0); x=(x-x.mean(0))/torch.where(sd<1e-4,torch.ones_like(sd),sd)
        m=GCN(x.shape[1],ck["hidden"]); m.load_state_dict(ck["state_dict"]); m.eval()
        A=norm_adj(to_undirected(g.edge_index,num_nodes=g.num_nodes),g.num_nodes)
        with torch.no_grad(): s=F.softmax(m((x-ck["mu"])/ck["sd"],A),1)[:,1]
        ts.append(time.perf_counter()-t0)
    print(f"{design}\t{g.num_nodes} gates\tinference median {np.median(ts):.3f} s (5 runs)")
