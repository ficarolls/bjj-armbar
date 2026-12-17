import numpy as np,torch,json
from scipy.spatial import cKDTree
torch.set_num_threads(12)
def Y(v): v=np.asarray(v,float); return np.stack([v[...,0],v[...,2],-v[...,1]],-1)
def aa(v):  # axis-angle -> R  (...,3)->(...,3,3)
    t=torch.sqrt((v*v).sum(-1,keepdim=True)+1e-12); k=v/t; t=t[...,None]; K=skew(k); I=torch.eye(3,dtype=v.dtype,device=v.device)
    return I+torch.sin(t)*K+(1-torch.cos(t))*(K@K)
def skew(k):
    z=torch.zeros_like(k[...,0]); return torch.stack([z,-k[...,2],k[...,1],k[...,2],z,-k[...,0],-k[...,1],k[...,0],z],-1).reshape(*k.shape[:-1],3,3)
def rotax(a,th): return aa(torch.as_tensor(a,dtype=th.dtype,device=th.device)*th[...,None])
S2=('l','r')
class Body:
    def __init__(s,name):
        z=np.load(f'out/{name}.npz'); m=json.load(open(f'out/{name}.json')); b=m['bones']; s.name=name; s.z=z; s.meta=m
        V=Y(z['body_V']); VID=np.unique(z['body_VID']); s.ids=VID; s.V=V[VID]; re=-np.ones(len(V),int); re[VID]=np.arange(len(VID)); s.F=re[z['body_VID'][z['body_F']]]
        s.VIDr=re[z['body_VID']]; s.fullV=V
        B=list(b); W=z['body_W'][VID]; H={k:Y(b[k]['head']) for k in B}; T={k:Y(b[k]['tail']) for k in B}; par={k:b[k]['parent'] for k in B}
        # extra twist bones: ua0 (shoulder half), fa1, fa2, th0
        names=[k for k in B if k!='Root']; P={k:(par[k] if par[k]!='Root' else None) for k in names}
        Wn={k:W[:,B.index(k)].copy() for k in B}; Wn['pelvis']+=Wn['Root']
        for q in S2:
            for bone,x,n in (('upperarm','ua0',1),('thigh','th0',1),('lowerarm','fa',2)):
                k=f'{bone}_{q}'; ch={'upperarm':'lowerarm','thigh':'calf','lowerarm':'hand'}[bone]+'_'+q
                a,c=H[k],H[ch]; u=((s.V-a)@(c-a))/((c-a)@(c-a)); w=Wn[k].copy()
                if n==1:
                    t=np.clip((.55-u)/.6,0,1); nn=f'{x}_{q}'; Wn[nn]=w*t; Wn[k]=w*(1-t); H[nn]=H[k];T[nn]=T[k]; names.insert(names.index(k),nn); P[nn]=P[k]; P[k]=nn
                else:
                    u=np.clip((u-.08)/.84,0,1)*2; h0=np.clip(1-u,0,1);h2=np.clip(u-1,0,1);h1=1-h0-h2
                    Wn[k]=w*h0
                    for i,hh in ((1,h1),(2,h2)):
                        nn=f'fa{i}_{q}'; Wn[nn]=w*hh; H[nn]=H[k];T[nn]=T[k]; names.insert(names.index(k)+i,nn); P[nn]=k if i==1 else f'fa1_{q}'
                    P[ch]=f'fa2_{q}'
        # order parents first
        done=[]; 
        while len(done)<len(names):
            for k in names:
                if k not in done and (P[k] is None or P[k] in done): done.append(k)
        s.names=done; s.P=P; s.H=H; s.Tl=T; s.W=np.stack([Wn[k] for k in done],1); s.W/=s.W.sum(1,keepdims=True)
        s.idx={k:i for i,k in enumerate(done)}; s.parent=[s.idx[P[k]] if P[k] else -1 for k in done]
        s.J=np.stack([H[k] for k in done])
        n=lambda v:v/np.linalg.norm(v)
        s.ax={}
        for q in S2:
            ua=n(H[f'lowerarm_{q}']-H[f'upperarm_{q}']);fa=n(H[f'hand_{q}']-H[f'lowerarm_{q}'])
            s.ax['el_'+q]=n(np.cross(ua,fa)); s.ax['el0_'+q]=float(np.arccos(ua@fa)); s.ax['ua_'+q]=ua; s.ax['fa_'+q]=fa
            th=n(H[f'calf_{q}']-H[f'thigh_{q}']); s.ax['th_'+q]=th; a=np.array([1.,0,0]); s.ax['kn_'+q]=n(a-th*(a@th))   # + = flex (shin goes back)
            # palm frame
            m1=H[f'middle_01_{q}']; i1=H[f'index_01_{q}'];p1=H[f'pinky_01_{q}'];w=H[f'hand_{q}']; fd=n(m1-w); rd=n(i1-p1); rd=n(rd-fd*(rd@fd)); pn=np.cross(fd,rd); pn=pn if q=='l' else -pn
            # palm normal must point to the side the fingers curl to
            tip=T[f'middle_03_{q}']; pn=n(pn); 
            if (tip-m1)@pn<0: pn=-pn
            s.ax['pn_'+q]=pn; s.ax['fd_'+q]=fd; s.ax['rd_'+q]=rd; s.ax['curl_'+q]=n(np.cross(fd,pn)) # rotate fd towards palm normal
        nr=np.zeros_like(s.V); a,b_,c,d=(s.V[s.F[:,i]] for i in range(4)); fn=np.cross(c-a,d-b_)
        for i in range(4): np.add.at(nr,s.F[:,i],fn)
        s.N=nr/np.linalg.norm(nr,axis=1,keepdims=True)
        s.spheres()
    def spheres(s):
        tr=cKDTree(s.V); rng=np.random.default_rng(0); ids=rng.permutation(len(s.V))[:5000]; C=[];R=[]
        for i in ids:
            p,n=s.V[i],-s.N[i]; r=.16
            for _ in range(30):
                c=p+n*r; d,j=tr.query(c)
                if d>=r-1e-5: break
                q=s.V[j]; v=q-p; den=2*(v@n); 
                if den<=1e-9: break
                r=min((v@v)/den,r*.98)
            C.append(p+n*r);R.append(r)
        C=np.array(C);R=np.array(R); ok=R>.005; C,R,ids=C[ok],R[ok],ids[ok]
        # greedy cover of the surface samples
        S=s.V[ids]; d=np.linalg.norm(S[:,None]-C[None],axis=2); cov=d<R[None]*1.12+.003; left=np.ones(len(S),bool); pick=[]
        while left.mean()>.015 and len(pick)<420:
            g=cov[left].sum(0)*1.0; j=int(g.argmax())
            if g[j]<2: break
            pick.append(j); left&=~cov[:,j]
        s.sc=C[pick]; s.sr=R[pick]
        # skin weights of a sphere = weights of the surface points that touch it
        w=[]
        for j in pick: t=cov[:,j]; w.append(s.W[ids[t]].mean(0))
        s.sw=np.array(w); s.sdom=s.sw.argmax(1)
        print(s.name,'spheres',len(pick),'uncovered',left.mean().round(3),'r',s.sr.min().round(3),s.sr.max().round(3))
    def to(s,dt=torch.float32):
        s.tJ=torch.tensor(s.J,dtype=dt); s.tW=torch.tensor(s.W,dtype=dt); s.tV=torch.tensor(s.V,dtype=dt); s.tsc=torch.tensor(s.sc,dtype=dt);s.tsr=torch.tensor(s.sr,dtype=dt);s.tsw=torch.tensor(s.sw,dtype=dt)
        return s
    # p: dict of tensors with leading T
    BALL=['pelvis','spine_01','spine_02','spine_03','neck_01','head']+[f'{b}_{q}' for b in('clavicle','shoulder','hip','wrist','foot') for q in S2]
    def zero(s,T):
        p={k:torch.zeros(T,3) for k in s.BALL}; p['root']=torch.zeros(T,3)
        for q in S2:
            for k in('knee','kneetw','elbow','pron','ball','curl','thumb'): p[f'{k}_{q}']=torch.zeros(T)
        return p
    SC=[f'{k}_{q}' for k in('knee','kneetw','elbow','pron','ball','curl','thumb') for q in S2]
    def setup(s):
        BI={k:i for i,k in enumerate(s.BALL)}; SI={k:i for i,k in enumerate(s.SC)}; s.BI,s.SI=BI,SI
        ent=[] # (scalar index, axis*coef)
        s.loc={}  # bone -> list of entry ids; balls first
        nb=len(s.BALL)
        def add(k,ax): ent.append((SI[k],np.asarray(ax,float))); return nb+len(ent)-1
        for k in ('pelvis','spine_01','spine_02','spine_03','neck_01','head'): s.loc[k]=BI[k]
        s.kn2={}
        for q in S2:
            s.loc['clavicle_'+q]=BI['clavicle_'+q]; s.loc['hand_'+q]=BI['wrist_'+q]; s.loc['foot_'+q]=BI['foot_'+q]
            s.loc['calf_'+q]=add('knee_'+q,s.ax['kn_'+q]); s.kn2[q]=add('kneetw_'+q,s.ax['th_'+q]); s.loc['lowerarm_'+q]=add('elbow_'+q,s.ax['el_'+q])
            s.loc['fa1_'+q]=s.loc['fa2_'+q]=add('pron_'+q,s.ax['fa_'+q]*.5); s.loc['ball_'+q]=add('ball_'+q,[-1.,0,0])
            for f,m in (('index',.95),('middle',1.),('ring',1.04),('pinky',1.08)):
                for i,g in ((1,1.15),(2,1.35),(3,.85)): s.loc[f'{f}_0{i}_{q}']=add('curl_'+q,s.ax['curl_'+q]*m*g)
            ta=s.ax['rd_'+q]*.35+s.ax['fd_'+q]*.9; ta=ta/np.linalg.norm(ta)*s.thumbsign(q)
            for i,g in ((1,.5),(2,.5),(3,.6)): s.loc[f'thumb_0{i}_{q}']=add('thumb_'+q,ta*g)
        s.entS=torch.tensor([e[0] for e in ent]); s.entA=torch.tensor(np.array([e[1] for e in ent]),dtype=torch.float32); n0=nb+len(ent)
        s.twI=torch.tensor([BI[f'{j}_{q}'] for j in('shoulder','hip') for q in S2]); s.twA=torch.tensor(np.array([s.ax[f'{x}_{q}'] for x in('ua','th') for q in S2]),dtype=torch.float32)
        # rotation bank: [balls+entries | 4 ua0/th0 | 4 ua/th | 2 calves]
        for i,(x0,b) in enumerate((('ua0','upperarm'),('th0','thigh'))):
            for h,q in enumerate(S2): s.loc[f'{x0}_{q}']=n0+i*2+h; s.loc[f'{b}_{q}']=n0+4+i*2+h
        s.kI=torch.tensor([s.loc['calf_'+q] for q in S2]); s.kJ=torch.tensor([s.kn2[q] for q in S2])
        for h,q in enumerate(S2): s.loc['calf_'+q]=n0+8+h
        s.bank=torch.tensor([s.loc[k] for k in s.names]); dep=[]
        for i in range(len(s.names)): dep.append(0 if s.parent[i]<0 else dep[s.parent[i]]+1)
        s.levels=[]; order=[]
        for d in range(1,max(dep)+1):
            ids=[i for i in range(len(dep)) if dep[i]==d]; s.levels.append((torch.tensor(ids),torch.tensor([s.parent[i] for i in ids])))
        # positions inside the concatenated level list
        seq=[i for i in range(len(dep)) if dep[i]==0]; pos={k:n for n,k in enumerate(seq)}; s.lv=[]
        prev={k:n for n,k in enumerate(seq)}
        for ids,pa in s.levels:
            ids=ids.tolist(); pa=pa.tolist(); s.lv.append((torch.tensor(ids),torch.tensor([prev[x] for x in pa]),(s.tJ[ids]-s.tJ[pa])))
            prev={k:n for n,k in enumerate(ids)}; seq+=ids
        inv=[0]*len(seq)
        for n,k in enumerate(seq): inv[k]=n
        s.inv=torch.tensor(inv)
    def pack(s,p): return dict(ball=torch.stack([p[k] for k in s.BALL],1),sc=torch.stack([p[k] for k in s.SC],1),root=p['root'])
    def unpack(s,P): return {**{k:P['ball'][:,i] for i,k in enumerate(s.BALL)},**{k:P['sc'][:,i] for i,k in enumerate(s.SC)},'root':P['root']}
    def fk(s,p):
        if not hasattr(s,'bank'): s.setup()
        if 'sc' not in p: p=s.pack(p)
        ang=p['sc'][:,s.entS][...,None]*s.entA; R=aa(torch.cat([p['ball'],ang],1))
        Rt=R[:,s.twI]; v=torch.stack([Rt[...,2,1]-Rt[...,1,2],Rt[...,0,2]-Rt[...,2,0],Rt[...,1,0]-Rt[...,0,1]],-1); tr=Rt.diagonal(dim1=-2,dim2=-1).sum(-1)
        tw=2*torch.atan2((v*s.twA).sum(-1),(1+tr).clamp(min=1e-3)); h=aa(-.5*tw[...,None]*s.twA); kn=R[:,s.kI]@R[:,s.kJ]
        L=torch.cat([R,Rt@h,h.transpose(-1,-2),kn],1)[:,s.bank]
        r=L[:,:1]; t=(s.tJ[0]+p['root'])[:,None]; Rs=[r];ts=[t]
        for ids,pa,off in s.lv:
            rp=r[:,pa]; t=t[:,pa]+(rp@off[None,...,None])[...,0]; r=rp@L[:,ids]; Rs.append(r);ts.append(t)
        return torch.cat(Rs,1)[:,s.inv],torch.cat(ts,1)[:,s.inv]
    def thumbsign(s,q):
        if not hasattr(s,'_ts'): s._ts={}
        if q not in s._ts:
            n=lambda v:v/np.linalg.norm(v); a=n(s.ax['rd_'+q]*.35+s.ax['fd_'+q]*.9); d=s.Tl[f'thumb_03_{q}']-s.H[f'thumb_01_{q}']; s._ts[q]=1. if np.cross(a,d)@s.ax['pn_'+q]>0 else -1.
        return s._ts[q]
    def skin(s,G,v=None,w=None):
        R,t=G; v=s.tV if v is None else v; w=s.tW if w is None else w
        off=t-(R@s.tJ[None,...,None])[...,0]
        Rw=torch.einsum('vb,tbij->tvij',w,R); tw=torch.einsum('vb,tbi->tvi',w,off)
        return torch.einsum('tvij,vj->tvi',Rw,v)+tw
