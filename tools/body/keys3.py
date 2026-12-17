import sys; sys.argv=['x','none']
from fit2 import *
p=loadp('n0.pt')
# the finish is the lock with the hips raised: start it from the lock
o=osol.loadp('k3.pt'); o={c:BD[c].upgrade(o[c]) for c in o}
for c in p:      # the lock and the finish start from the earlier solution, where the head was on the right side of the leg; the hands stay
    for k in p[c]:
        b=k[:-2].split('_')[0]; hand=b in FING+('thumb',) or b in('wrist','pron')
        if not hand:
            for i in(5,6): p[c][k][i]=o[c][k][i]
DJ=[D.idx[k] for k in D.names if re.match('pelvis|thigh|calf|foot',k)]; DT=[D.idx[k] for k in D.names if re.match('spine|neck|head',k)]; AJ=[A.idx[k] for k in A.names if re.match('calf|foot|neck|head|upperarm',k)]; DK=[D.idx[k] for k in D.names if re.match('pelvis|calf|foot',k)]
def tie(G):
    L=torch.zeros(7); g,a=G['D'][1],G['A'][1]; x=((g[6,DJ]-g[5,DJ])**2).sum()*1.1+((g[6,DT]-g[5,DT])**2).sum()*.12+((a[6,AJ]-a[5,AJ])**2).sum()*.35; L=L+torch.tensor([0,0,0,0,0,1.,1.])*x*.5
    for i,w in((4,.5),(3,.35)): y=((g[i+1,DK]-g[i,DK])**2).sum()*w; L=L+torch.nn.functional.one_hot(torch.tensor(i),7)*y
    return L
w=torch.tensor(GW2); w[5:]=w[5:]*.5; osolg=gm
f=lambda G,S,P: goals(G,S,P)+gm(G)+tie(G)
p=run(p,f,450,.022,wskin=.04,ks=10,prior=0); p=run(p,f,550,.016,wskin=.4,ks=50,prior=0); p=run(p,f,650,.009,wskin=1.6,ks=90,prior=0); save(p,'n0.pt'); dump(p,'n0.npz')
G={c:BD[c].fk(p[c]) for c in p}; S={c:BD[c].skin2(G[c]) for c in p}
for i,(w_,v) in enumerate(table(G,S,p)):
    x=[round(float(a),2) for a in val(w_)*v]
    if max(x)>.08: print(i,x)
