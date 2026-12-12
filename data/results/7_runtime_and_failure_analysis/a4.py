import torch, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
G=torch.load('data/graphs/graphs_all_v3.pt',weights_only=False)  # run from the repo root
GS='data/results/5_trained_models_and_gate_scores/gate_scores/'
for d in ['BasicRSA-free','RS232-free']:
    g=G[d]; f=g.x_flow.numpy(); c=g.x_con.numpy(); p=g.x_prob.numpy(); s=g.x_sym.numpy()
    for k in range(3):
        df=pd.read_csv(GS+f'{d}__seed{k}.csv.gz')
        assert len(df)==g.num_nodes
        sc=df.score.values; top=np.argsort(-sc)[:8]
        print(d,'seed',k,'max',sc.max().round(3),'n>0.5',(sc>0.5).sum(),'n>0.9',(sc>0.9).sum())
        if k==0:
            for i in top: print('  ',df.gate[i],df.cell[i],round(sc[i],3),'silent',int(c[i,3]>0),'stuck',int(p[i,3]>0),'p1',round(p[i,0],2),'orph',int(f[i,6]+f[i,7]>0),'twins_k3',round(s[i,3],1),'fanout',None)
    print(' all silent frac',(c[:,3]>0).mean().round(3),'stuck frac',(p[:,3]>0).mean().round(3))
