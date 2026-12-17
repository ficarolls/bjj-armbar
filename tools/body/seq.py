import terms, solve
from terms import *
from scipy.spatial.transform import Rotation as Ro, Slerp
FPS=15
def ease(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def interp(keys,times,T,ids):
    """keys: params with K poses; ids: which pose at each time; returns params (T) and the weight matrix"""
    tt=np.arange(T)/FPS; seg=np.clip(np.searchsorted(times,tt,side='right')-1,0,len(times)-2); u=ease((tt-np.array(times)[seg])/(np.array(times)[seg+1]-np.array(times)[seg]))
    M=np.zeros((T,keys['A']['root'].shape[0]))
    for i in range(T): M[i,ids[seg[i]]]+=1-u[i]; M[i,ids[seg[i]+1]]+=u[i]
    o={}
    for c in keys:
        o[c]={}
        for k,v in keys[c].items():
            v=v.cpu().numpy()
            if k in BD[c].BALL:
                R=Ro.from_rotvec(v); r=np.zeros((T,3)); prev=None
                for i in range(T):
                    a,b=ids[seg[i]],ids[seg[i]+1]; q=R[a]*Ro.from_rotvec((R[a].inv()*R[b]).as_rotvec()*u[i]); w=q.as_rotvec()
                    if prev is not None and np.linalg.norm(w-prev)>3: # keep the same branch
                        n_=np.linalg.norm(w); w2=w*(1-2*np.pi/max(n_,1e-6)); w=w2 if np.linalg.norm(w2-prev)<np.linalg.norm(w-prev) else w
                    prev=w; r[i]=w
                o[c][k]=torch.tensor(r,dtype=torch.float32)
            else: o[c][k]=torch.tensor(M@v,dtype=torch.float32)
    return o,torch.tensor(M,dtype=torch.float32)
def run(p,goal,iters,lr,wcol,smooth,ns=650,soft=.006,log=200,selfw=30,hold=None,wh=200.):
    Q={c:{k:v.detach().clone().requires_grad_(True) for k,v in BD[c].pack(p[c]).items()} for c in p}; P0={c:{k:v.detach().clone() for k,v in Q[c].items()} for c in Q}
    P=[v for c in Q for v in Q[c].values()]; opt=torch.optim.Adam(P,lr=lr,betas=(.9,.98)); sch=torch.optim.lr_scheduler.LambdaLR(opt,lambda i:(1-.9*i/iters)*min(1,(i+1)/20)); t0=time.time()
    for it in range(iters):
        G={c:BD[c].fk(Q[c]) for c in Q}; p={c:BD[c].unpack(Q[c]) for c in Q}; parts={'goal':goal(G,p).mean(),'lim':2*sum(limits(BD[c],Q[c]) for c in Q).mean()}
        j=torch.randint(0,NS,(ns,)); f=NS/ns; s={c:BD[c].skin(G[c],BD[c].sV[j],BD[c].sW[j]) for c in Q}; ctr={c:BD[c].skin(G[c],BD[c].tsc,BD[c].tsw) for c in Q}
        x=pen(s['A'],ctr['D'],D.tsr,soft); y=pen(s['D'],ctr['A'],A.tsr,soft); parts['col']=f*wcol*((x**2).sum((1,2))+(y**2).sum((1,2))).mean()
        parts['self']=f*selfw*sum((pen(s[c],ctr[c],BD[c].tsr,.018,BD[c].selfM[j])**2).sum((1,2)) for c in Q).mean(); parts['floor']=f*20*sum((torch.relu(-.012-s[c][...,1])**2).sum(1) for c in Q).mean()
        sm=0
        for c in Q:
            g=G[c][1]; R=G[c][0]; a=g[2:]-2*g[1:-1]+g[:-2]; b=R[2:]-2*R[1:-1]+R[:-2]; v=g[1:]-g[:-1]; sm=sm+smooth*((a**2).sum((1,2)).mean()+.015*(b**2).sum((1,2,3)).mean()+.02*(v**2).sum((1,2)).mean())
        kv=sum(((G['D'][1][1:,D.idx[k]]-G['D'][1][:-1,D.idx[k]])**2).sum(-1).mean() for k in('calf_l','calf_r','foot_l','foot_r')); parts['smooth']=sm; parts['stick']=smooth*.5*kv
        parts['prior']=.02*sum(((Q[c]['ball']-P0[c]['ball'])**2).sum((1,2)).mean() for c in Q)
        if hold is not None: parts['hold']=wh*sum(((G[c][1][i]-hold[c][0][1][n_])**2).sum()+.02*((G[c][0][i]-hold[c][0][0][n_])**2).sum() for c in Q for n_,i in enumerate(hold['idx']))/len(hold['idx'])/10
        L=sum(parts.values()); opt.zero_grad(); L.backward(); opt.step(); sch.step()
        if it%log==0 or it==iters-1: print(it,f'{time.time()-t0:.0f}s',' '.join(f'{k}={float(v):.3f}' for k,v in parts.items()),'maxpen %.3f %.3f'%(float(x.max()),float(y.max())),flush=True)
    return {c:{k:v.detach() for k,v in BD[c].unpack(Q[c]).items()} for c in Q}
if __name__=='__main__':
    k=loadp('k3.pt'); times=[0,.5,2.0,3.4,5.0,6.2,7.3,8.2,9.8,11.6]; ids=[0,0,1,2,3,4,5,5,6,6]; T=int(11.6*FPS)+1; p,M=interp(k,times,T,ids); terms.KT=M
    tt=torch.arange(T)/FPS
    # three taps after the arm is straight; a little over-extension
    pulse=sum(torch.exp(-((tt-c)/.085)**2) for c in (9.85,10.25,10.65)); 
    over=torch.clamp((tt-8.9)/.9,0,1)
    def goal(G,p):
        L=goals2(G,p); a,d=G['A'],G['D']
        lift=jt(a,A,'thigh_r')*.5+jt(a,A,'calf_r')*.5; P=lm(d,D,'palm_l'); up=N(P-lift,dim=-1).detach(); tgt=.085+.13*pulse
        L=L+40*(pulse*((P-lift).norm(dim=-1)-tgt)**2)+6*over*(p['D']['elbow_r']+D.ax['el0_r']+2*d2r*over)**2; return L
    p=run(p,goal,900,.02,10,60); p=run(p,goal,1300,.010,70,90); save(p,'s1.pt'); np.save('s1_t.npy',np.array(times)); dump(p,'s1.npz')
