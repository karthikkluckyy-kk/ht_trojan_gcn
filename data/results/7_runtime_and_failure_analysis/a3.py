import torch, numpy as np, pandas as pd, gzip, warnings; warnings.filterwarnings("ignore")
from sklearn.metrics import average_precision_score as ap
G=torch.load('data/graphs/graphs_all_v3.pt',weights_only=False)  # run from the repo root
GS='data/results/5_trained_models_and_gate_scores/gate_scores/'
rows=[]
for d in ['RS232-T100','RS232-T200','RS232-T500','RS232-T600','RS232-T800','RS232-T901','BasicRSA-T100','BasicRSA-T200','BasicRSA-T300','BasicRSA-T400']:
    g=G[d]; y=g.y.numpy().astype(bool)
    f=g.x_flow.numpy(); c=g.x_con.numpy(); p=g.x_prob.numpy(); s=g.x_sym.numpy()
    orph=(f[:,6]>0)|(f[:,7]>0); unreach_out=f[:,5]>0; reads_key=f[:,1]==0; reads_dat=f[:,3]==0
    silent=c[:,3]>0; stuck=p[:,3]>0
    sc=np.mean([pd.read_csv(GS+f'{d}__seed{k}.csv.gz')['score'].values for k in range(3)],axis=0)
    def fr(m): return f"{m[y].mean():.2f}/{m[~y].mean():.2f}"
    # rank of trojan gates
    order=np.argsort(-sc); rank=np.empty(len(sc),int); rank[order]=np.arange(len(sc))
    rows.append(dict(design=d,gates=len(y),troj=int(y.sum()),
      orphan=fr(orph), outunreach=fr(unreach_out), readskey=fr(reads_key), readsdat=fr(reads_dat),
      silent=fr(silent), stuck=fr(stuck), contrast=f"{c[y,2].mean():.2f}/{c[~y,2].mean():.2f}",
      twins_k3=f"{s[y,3].mean():.1f}/{s[~y,3].mean():.1f}", twins_k0=f"{s[y,0].mean():.1f}/{s[~y,0].mean():.1f}",
      score=f"{sc[y].mean():.2f}/{sc[~y].mean():.2f}", troj_flag=f"{(sc[y]>0.5).mean():.2f}",
      clean_flag=int((sc[~y]>0.5).sum()), prauc=round(ap(y,sc),3), med_rank=int(np.median(rank[y]))))
pd.set_option('display.width',250); print(pd.DataFrame(rows).to_string(index=False))
for d in ['RS232-T100','RS232-T800','BasicRSA-T100','BasicRSA-T200']:
    g=G[d]; y=g.y.numpy().astype(bool); ct=np.array(g.cell_types)
    print(d, pd.Series(ct[y]).str.replace(r'_X\d+','',regex=True).value_counts().head(8).to_dict())
