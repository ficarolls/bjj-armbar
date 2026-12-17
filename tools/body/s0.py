from solve import *
fr=list(range(7)); p=initroot({c:BD[c].zero(7) for c in BD},fr); t=time.time()
g=gmloss(fr,[6.]*7)
p=solve(p,lambda G,p:g(G,p),400,lr=.05,wcol=0,selfw=0); p=solve(p,lambda G,p:g(G,p),500,lr=.02,wcol=25,selfw=25)
save(p,'k0.pt'); dump(p,'k0.npz'); print(time.time()-t)
G={c:BD[c].fk(p[c]) for c in p}
for c in G:
    o=gmpts(G[c],BD[c]); print(c,{k:round(float((v-torch.tensor(GMF[:7,0 if c=='D' else 1,GJ.index(k)],dtype=torch.float32)).norm(dim=-1).mean()),3) for k,v in o.items()})
