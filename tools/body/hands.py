"""Second pass for the hands: fingers close around the limb and do not go through it."""
import re
import terms
from seq import *
HB=[A.idx[k] for k in A.names if re.match('hand|index|middle|ring|pinky|thumb',k)]
hv=np.where(A.W[:,HB].sum(1)>.6)[0]; hV,hW=A.tV[hv],A.tW[hv]; hs=np.where(A.sw[:,HB].sum(1)>.6)[0]; hC,hR,hSW=A.tsc[hs],A.tsr[hs],A.tsw[hs]
AB=[D.idx[k] for k in D.names if re.match('lowerarm|fa|upperarm|ua0|hand|index|middle|ring|pinky|thumb|head|neck',k)]; dv=np.where(D.W[:,AB].sum(1)>.6)[0]; rng=np.random.default_rng(3); dv=rng.choice(dv,min(len(dv),2600),replace=False); dV,dW=D.tV[dv],D.tW[dv]; ds=np.where(D.sw[:,AB].sum(1)>.4)[0]
# finer spheres for the arms and hands of D
print('hand verts',len(hv),'spheres',len(hs),'D',len(dv),len(ds))
mask={k:torch.zeros(len(A.BALL) if k=='ball' else len(A.SC)) for k in('ball','sc')}
for q in S2:
    for k,w in(('shoulder',.25),('wrist',1.),('clavicle',.1)): mask['ball'][A.BALL.index(f'{k}_{q}')]=w
    for k in('elbow','pron','curl','thumb'): mask['sc'][A.SC.index(f'{k}_{q}')]=1. if k!='elbow' else .4
def refine(p,wt,iters=700):
    GD=D.fk(p['D']); GD=(GD[0].detach(),GD[1].detach()); dP=D.skin(GD,dV,dW).detach(); dC=D.skin(GD,D.tsc,D.tsw).detach(); Q0={k:v.detach() for k,v in A.pack(p['A']).items()}; d={k:torch.zeros_like(Q0[k],requires_grad=True) for k in('ball','sc')}; opt=torch.optim.Adam(list(d.values()),lr=.012,betas=(.9,.98)); sch=torch.optim.lr_scheduler.LambdaLR(opt,lambda i:1-.9*i/iters); T=len(Q0['root'])
    for it in range(iters):
        Q={'root':Q0['root'],'ball':Q0['ball']+d['ball']*mask['ball'][None,:,None],'sc':Q0['sc']+d['sc']*mask['sc'][None]}; G=A.fk(Q); P=A.unpack(Q); j=torch.randint(0,len(hv),(700,)); k=torch.randint(0,len(dv),(700,))
        x=pen(A.skin(G,hV[j],hW[j]),dC,D.tsr,-.0005); y=pen(dP[:,k],A.skin(G,hC,hSW),hR,-.0005); col=420*(len(hv)/700*(x**2).sum((1,2)).mean()*.4+len(dv)/700*(y**2).sum((1,2)).mean()*.4)
        s=A.skin(G,A.sV,A.sW); c=A.skin(G,A.tsc,A.tsw); sf=30*(pen(s,c,A.tsr,.016,A.selfM)**2).sum((1,2)).mean()
        Gx={'A':G,'D':GD}; g=0
        for q,u,w in wt(T):
            o0,o1='lowerarm_r','hand_r'; 
            if u<0: o0,o1,u='upperarm_r','lowerarm_r',-u
            a,b=jt(GD,D,o0),jt(GD,D,o1); ax=N(b-a,dim=-1); v=a+(b-a)*u-lm(G,A,'palm_'+q); r=.034 if o0!='upperarm_r' else .050; g=g+(w*(60*(v.norm(dim=-1)-r)**2+.5*toward(v,dirv(G,A,'hand_'+q,A.ax['pn_'+q]))+.2*(dirv(G,A,'hand_'+q,A.ax['fd_'+q])*ax).sum(-1)**2)).mean()
            g=g+.10*(w*((P['curl_'+q]-1.35)**2+(P['thumb_'+q]-.75)**2)).mean()
        sm=sum(((z[2:]-2*z[1:-1]+z[:-2])**2).sum((1,)+((2,) if z.dim()==3 else ())).mean() for z in(Q['ball'],Q['sc']))*25; pr=.03*sum((z**2).sum() for z in d.values())/T; lim=2*limits(A,Q).mean()
        L=col+sf+g+sm+pr+lim; opt.zero_grad(); L.backward(); opt.step(); sch.step()
        if it%350==0 or it==iters-1: print(it,'col %.4f self %.4f grip %.4f smooth %.4f pen %.4f %.4f'%(float(col),float(sf),float(g),float(sm),float(x.max()),float(y.max())),flush=True)
    return {'A':{k:v.detach() for k,v in P.items()},'D':p['D']}
t=lambda T:torch.arange(T)/15.
ss=lambda x,a,b:torch.clamp((x-a)/(b-a),0,1)
def main(T): x=t(T); return [('r',.90,ss(x,.9,1.6)*1.),('l',-.82,ss(x,2.7,3.2)*(1-ss(x,6.4,6.9))),('l',.70,ss(x,6.8,7.3))]
def var(T): return [('r',.95,torch.ones(T)),('l',.70,torch.ones(T))]
for f,w in(('s1',main),('v_knees',var),('v_hips',var),('v_thumb',var)):
    import os; src=f+'_0.pt'
    if not os.path.exists(src): import shutil; shutil.copy(f+'.pt',src)
    q=refine(loadp(src),w); save(q,f+'.pt')
