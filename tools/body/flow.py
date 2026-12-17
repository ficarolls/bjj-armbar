"""Solver for long clips: contact on every frame at once. The closest points are remembered and refreshed a few frames at a time."""
import fit2; from fit2 import *
import measure as M
TF={c:torch.tensor(M.tri(BD[c].F)) for c in BD}; SUB={c:torch.tensor(BD[c].ci) for c in BD}
class Full: # the whole skin of one frame, made only when somebody asks
    def __init__(s,c,G): s.c,s.G=c,(G[0].detach(),G[1].detach())if isinstance(G,tuple) else (G[c][0].detach(),G[c][1].detach())
    def __getitem__(s,i): return BD[s.c].skin((s.G[0][i:i+1],s.G[1][i:i+1]))[0]
class Cache:
    def __init__(s,T,step): s.T,s.step,s.pos=T,step,0; s.j={}; s.o={}; s.inn={}
    def refresh(s,S,all_=False,full=None):
        n=s.T if all_ else s.step; f=(torch.arange(n)+s.pos)%s.T; s.pos=(s.pos+n)%s.T
        for c,o in(('A','D'),('D','A')):
            b=BD[c]; P=S[c][0].detach()
            if not hasattr(b,'ban'): b.ban=(~b.cA[b.cD][:,b.cD]).float()*9
            if c not in s.j: s.j[c]=torch.zeros(s.T,len(b.ci),dtype=torch.long); s.o[c]=torch.zeros(s.T,len(b.ci),dtype=torch.long)
            s.j[c][f]=near(P[f],S[o][0].detach()[f])[1]; s.o[c][f]=near(P[f],P[f],b.ban,chunk=4)[1]
            if c not in s.inn: s.inn[c]=torch.zeros(s.T,len(b.ci),dtype=torch.bool)
            if full is not None and s.T>7: # points whose normal does not tell: ask the winding number
                Q,Qn=S[o][0].detach(),S[o][1].detach()
                for i in f.tolist():
                    j=s.j[c][i]; v=P[i]-Q[i][j]; amb=((v*Qn[i][j]).sum(-1)<-.002)&(v.norm(dim=-1)<.06)&((S[c][1].detach()[i]*Qn[i][j]).sum(-1)>=.35)&(v.norm(dim=-1)>.012); k=amb.nonzero()[:,0]; s.inn[c][i]=False
                    if len(k): w=M.wind(P[i][k],full[o][i][TF[o]]); s.inn[c][i][k[w.abs()>.5]]=True
def gap(P,Nn,Q,Qn,j,ma,reach,inn=None):
    g=j[...,None].expand(-1,-1,3); q,n=torch.gather(Q,1,g),torch.gather(Qn,1,g); v=P-q; d=v.norm(dim=-1); sd=(v*n).sum(-1); return torch.relu(ma-sd)*((d<reach)&(((Nn*n).sum(-1)<.35)|(d<.012)|(inn if inn is not None else False)))
def flow(p,goal,iters,lr,smooth,wskin,prior,ks=40,step=14,log=100,hold=None,lr_end=.1):
    Q={c:{k:v.detach().clone().requires_grad_(True) for k,v in BD[c].pack(p[c]).items()} for c in p}; Q0={c:{k:v.detach().clone() for k,v in Q[c].items()} for c in Q}; opt=torch.optim.Adam([v for c in Q for v in Q[c].values()],lr=lr,betas=(.9,.99)); sch=torch.optim.lr_scheduler.LambdaLR(opt,lambda i:(1-(1-lr_end)*i/iters)*min(1,(i+1)/40)); T=len(p['A']['root']); C=Cache(T,min(step,T)); t0=time.time(); m={}; far={}
    for c,b in BD.items(): h=b.cH; m[c]=torch.where(h,.0012,-.0012); m[c][b.cg['trunk']]=-.003; far[c]=torch.randperm(len(b.ci))[:900]
    for it in range(iters):
        G={c:BD[c].fk(Q[c]) for c in Q}; P={c:BD[c].unpack(Q[c]) for c in Q}; S={c:BD[c].skin2(G[c]) for c in Q}; C.refresh(S,it==0,{c:Full(c,G) for c in Q} if it>60 and it%2==0 else None); L={'skin':0,'own':0,'mat':0,'deep':0}; mx=0; ws=wskin*min(1,.15+it/(iters*.35))
        for c,o in(('A','D'),('D','A')):
            b=BD[c]; x=gap(*S[c],*S[o],C.j[c],m[c],.075,C.inn[c]); L['skin']=L['skin']+ws*(torch.where(b.cH,260.,420.)*x**2).sum(1).mean(); mx=max(mx,float((x-m[c]).max())); y=gap(*S[c],*S[c],C.o[c],torch.where(b.cH,.0004,-.006),.05); L['own']=L['own']+min(ws,3.)*(150*y**2).sum(1).mean(); L['mat']=L['mat']+60*(torch.relu(-.003-S[c][0][...,1])**2).sum(1).mean()
            ctr=BD[o].skin(G[o],BD[o].tsc,BD[o].tsw); f=far[c]; d=torch.cdist(S[c][0][:,f],ctr); L['deep']=L['deep']+len(b.ci)/900*ks*(torch.relu(BD[o].tsr[None,None]-.010-d)**2).sum((1,2)).mean()
        L['goal']=goal(G,S,P).mean(); L['lim']=2*sum(BD[c].limits(Q[c]) for c in Q).mean(); L['prior']=prior*sum(((Q[c]['ball']-Q0[c]['ball'])**2).sum((1,2)).mean()+((Q[c]['root']-Q0[c]['root'])**2).sum(1).mean()*10+.3*((Q[c]['sc']-Q0[c]['sc'])**2).sum(1).mean() for c in Q)
        s=0
        for c in Q: g,R=G[c][1],G[c][0]; s=s+((g[2:]-2*g[1:-1]+g[:-2])**2).sum((1,2)).mean()+.015*((R[2:]-2*R[1:-1]+R[:-2])**2).sum((1,2,3)).mean()+.02*((g[1:]-g[:-1])**2).sum((1,2)).mean()
        L['smooth']=smooth*s; L['stick']=smooth*.5*sum(((G['D'][1][1:,D.idx[k]]-G['D'][1][:-1,D.idx[k]])**2).sum(-1).mean() for k in('calf_l','calf_r','foot_l','foot_r'))
        if hold: L['hold']=hold(G)
        l=sum(L.values()); opt.zero_grad(); l.backward(); opt.step(); sch.step()
        if it%log==0 or it==iters-1: print(it,f'{time.time()-t0:.0f}s',' '.join(f'{k}={float(v):.3f}' for k,v in L.items()),'deepest %.1f mm'%(mx*1000),flush=True)
    return {c:{k:v.detach() for k,v in BD[c].unpack(Q[c]).items()} for c in Q}
