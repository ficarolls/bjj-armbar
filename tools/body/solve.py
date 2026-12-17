import torch,numpy as np,sys,time
torch.set_default_device('cuda' if torch.cuda.is_available() else 'cpu')
from model import *
from gm import load,J as GJ
d2r=np.pi/180
A=Body('A').to();D=Body('D').to(); BD={'A':A,'D':D}
GMF=load('../ref/GrappleMap/GrappleMap.txt')[693]['frames']      # frames, player(0=D top,1=A bottom), joints, xyz
def pt(b,bone,v): return (b,b.idx[bone],torch.tensor(np.asarray(v),dtype=torch.float32))
def at(G,b,bone,v):   # rest-space point v carried by a bone
    i=b.idx[bone]; return G[1][:,i]+G[0][:,i]@(torch.as_tensor(np.asarray(v),dtype=torch.float32)-b.tJ[i])
def dirv(G,b,bone,v): return G[0][:,b.idx[bone]]@torch.as_tensor(np.asarray(v),dtype=torch.float32)
for b in BD.values():
    n=lambda v:v/np.linalg.norm(v)
    b.lm={}
    for q in S2:
        w,m=b.H['hand_'+q],b.H['middle_01_'+q]; b.lm['palm_'+q]=('hand_'+q,w+(m-w)*.75+b.ax['pn_'+q]*.022)
        ft=b.H['foot_'+q]; heel=b.V[(np.abs(b.V[:,0]-ft[0])<.05)&(b.V[:,1]<.05)]; heel=heel[heel[:,2].argmin()]; b.lm['heel_'+q]=('foot_'+q,heel); b.lm['toe_'+q]=('ball_'+q,b.Tl['ball_'+q])
        b.lm['sole_'+q]=('foot_'+q,np.array([ft[0],.0,ft[2]+.06]))
    def surf(p,dr,rad=.04):  # furthest surface point in direction dr around p
        dr=n(np.array(dr,float)); r=b.V-np.array(p); t=r@dr; o=np.linalg.norm(r-t[:,None]*dr,axis=1); k=np.where((o<rad)&(t>0))[0]; return b.V[k[t[k].argmax()]] if len(k) else np.array(p)
    pel=b.H['pelvis']; b.lm['pubis']=('pelvis',surf((0,pel[1]-.03,0),(0,0,1))); b.lm['sternum']=('spine_03',surf((0,b.H['spine_03'][1]+.12,0),(0,0,1)))
    b.lm['belly']=('spine_01',surf((0,b.H['spine_01'][1],0),(0,0,1))); b.lm['crown']=('head',b.V[b.V[:,1].argmax()]); 
    nk=b.H['neck_01']; b.lm['nape']=('neck_01',surf((0,nk[1]+.04,0),(0,0,-1),.03)); b.lm['chin']=('head',surf((0,b.H['head'][1]+.01,0),(0,0,1),.02)); b.lm['face']=('head',surf((0,b.H['head'][1]+.07,0),(0,0,1),.02))
def lm(G,b,k): return at(G,b,*b.lm[k])
def jt(G,b,k): return G[1][:,b.idx[k]]
MAP=[('Toe','toe',.6),('Heel','heel',.6),('Ankle','foot',1.),('Knee','calf',1.2),('Hip','thigh',1.),('Shoulder','upperarm',1.2),('Elbow','lowerarm',1.2),('Wrist','hand',1.),('Hand','middle_01',.4)]
def gmpts(G,b):
    o={}
    for g,m,_ in MAP:
        for s,q in (('Left','l'),('Right','r')): o[s+g]=lm(G,b,f'{m}_{q}') if m in('toe','heel') else jt(G,b,f'{m}_{q}')
    o['Core']=(jt(G,b,'spine_02')+jt(G,b,'spine_03'))/2; o['Neck']=jt(G,b,'neck_01'); o['Head']=at(G,b,'head',b.H['head']+np.array([0,.08,.02])); return o
GW={**{s+g:w for g,_,w in MAP for s in('Left','Right')},'Core':.6,'Neck':1.,'Head':.8}
# surface samples + self collision masks
NS=1700
for b in BD.values():
    rng=np.random.default_rng(1); fing=np.array([any(x in n_ for x in('index','middle','ring','pinky','thumb')) for n_ in b.names]); dom=b.W.argmax(1)
    prob=np.where(fing[dom],.35,1.); ids=rng.choice(len(b.V),NS,replace=False,p=prob/prob.sum()); b.si=ids; b.sV=b.tV[ids]; b.sW=b.tW[ids]
    d=np.linalg.norm(b.V[ids][:,None]-b.sc[None],axis=2)-b.sr[None]
    grp=lambda k: k.replace('ua0','upperarm').replace('th0','thigh').replace('fa1','lowerarm').replace('fa2','lowerarm')
    gi=[grp(k) for k in b.names]; hand=lambda k: 'hand'+k[-2:] if any(x in k for x in('index','middle','ring','pinky','thumb','hand')) else k
    gi=[hand(k) for k in gi]; par={}
    for i,k in enumerate(b.names):
        p=b.parent[i]
        if p>=0 and gi[p]!=gi[i]: par[gi[i]]=gi[p]
    trunk={'pelvis','spine_01','spine_02','spine_03'}
    def adj(x,y):
        if x==y or par.get(x)==y or par.get(y)==x: return True
        if x in trunk and y in trunk: return True
        if {x[:5],y[:5]}<= {'clavi','neck_','spine','head','upper'}: return True
        return False
    sd=b.sw.argmax(1); M=np.array([[not adj(gi[i],gi[j]) for j in sd] for i in dom[ids]]); b.selfM=torch.tensor(M&(d>.03),dtype=torch.float32)
def pen(P,C,r,soft,M=None):
    d=torch.cdist(P,C); x=torch.relu(r[None,None]-soft-d)
    if M is not None: x=x*M
    return x
KEY=A.BALL+['root']+[f'{k}_{q}' for q in S2 for k in('knee','kneetw','elbow','pron','ball','curl','thumb')]
def lim(x,a,b): return torch.relu(a-x)**2+torch.relu(x-b)**2
def limtab(b):
    z=lambda:np.zeros((len(b.BALL),3)); lo,hi,w,l2=z()-9,z()+9,z(),z()
    for k in b.BALL:
        i=b.BALL.index(k); sg=1 if k.endswith('_l') else -1
        if k in('spine_01','spine_02','spine_03'): lo[i]=-20;hi[i]=20;w[i]=4;l2[i]=.06
        elif k in('neck_01','head'): lo[i]=-30;hi[i]=30;w[i]=4;l2[i]=.06
        elif k[:4]=='clav': lo[i]=-22;hi[i]=22;w[i]=4;l2[i]=.05
        elif k[:4]=='wris': lo[i]=-50;hi[i]=50;w[i]=3;l2[i]=.03
        elif k[:4]=='foot': lo[i]=-38;hi[i]=38;w[i]=3;l2[i]=.02
        elif k[:3]=='hip': a=sorted((-45*sg,70*sg)); c=sorted((-35*sg,62*sg)); lo[i]=[-128,a[0],c[0]];hi[i]=[25,a[1],c[1]];w[i]=[4,3,3]
        elif k[:4]=='shou': lo[i]=-999;hi[i]=999;l2[i]=.01
        else: lo[i]=-9999;hi[i]=9999
    sl,sh,sw=[],[],[]
    for k in b.SC:
        e0=b.ax['el0_'+k[-1]]/d2r; a=dict(knee=(-2,150,8),kneetw=(-12,12,3),elbow=(-2-e0,148-e0,8),pron=(-85,75,3),ball=(-20,50,1),curl=(0,83,5),thumb=(-12,57,5))[k[:-2]]; sl.append(a[0]);sh.append(a[1]);sw.append(a[2])
    T=lambda x,f=d2r: torch.tensor(np.array(x)*f,dtype=torch.float32)
    b.lt=(T(lo),T(hi),T(w,1),T(l2,1),T(sl),T(sh),T(sw,1),[b.BALL.index('shoulder_l'),b.BALL.index('shoulder_r')])
def limits(b,p,ext=None):
    if not hasattr(b,'lt'): limtab(b)
    if 'sc' not in p: p=b.pack(p)
    lo,hi,w,l2,sl,sh,sw,si=b.lt; B=p['ball']; return (w*lim(B,lo,hi)+l2*B*B).sum((1,2))+(sw*lim(p['sc'],sl,sh)).sum(1)+3*(torch.relu(B[:,si].norm(dim=-1)-125*d2r)**2).sum(1)
def grip(G,b,q,o,bone0,bone1,u,r,w=1.,up=None):
    """hand q of b holds the limb of o between two joints at fraction u, limb radius r"""
    a,c=jt(G,o,bone0),jt(G,o,bone1); ax=torch.nn.functional.normalize(c-a,dim=-1); x=a+(c-a)*u; P=lm(G,b,'palm_'+q); pn=dirv(G,b,'hand_'+q,b.ax['pn_'+q]); fd=dirv(G,b,'hand_'+q,b.ax['fd_'+q])
    v=x-P; ds=v.norm(dim=-1); dirn=v/(ds[:,None]+1e-6)
    return w*(30*(ds-r)**2+.12*(1-(dirn*pn).sum(-1))+.06*(fd*ax).sum(-1)**2)
def solve(p,loss,iters=500,lr=.03,wcol=60,soft=.006,smooth=0,gmw=None,dt=1/12,log=True,selfw=40,fix=(),lr_end=.15):
    """p: {'A':params,'D':params}; loss(G,p)->scalar per frame"""
    Q={c:{k:v.detach().clone().requires_grad_(True) for k,v in BD[c].pack(p[c]).items()} for c in p}; P=[v for c in Q for v in Q[c].values()]
    opt=torch.optim.Adam(P,lr=lr,betas=(.9,.98)); sch=torch.optim.lr_scheduler.LambdaLR(opt,lambda i:(1-(1-lr_end)*i/iters)*min(1,(i+1)/20))
    for it in range(iters):
        p={c:BD[c].unpack(Q[c]) for c in Q}; G={c:BD[c].fk(Q[c]) for c in p}; L=0; parts={}
        l=loss(G,p); parts['goal']=l.mean(); 
        lm_=sum(limits(BD[c],Q[c]) for c in p); parts['lim']=lm_.mean()*2
        s={c:BD[c].skin(G[c],BD[c].sV,BD[c].sW) for c in p}; ctr={c:BD[c].skin(G[c],BD[c].tsc,BD[c].tsw) for c in p}
        x=pen(s['A'],ctr['D'],D.tsr,soft); y=pen(s['D'],ctr['A'],A.tsr,soft); parts['col']=wcol*((x**2).sum((1,2))+(y**2).sum((1,2))).mean()
        parts['self']=selfw*sum((pen(s[c],ctr[c],BD[c].tsr,.018,BD[c].selfM)**2).sum((1,2)) for c in p).mean()
        parts['floor']=20*sum((torch.relu(-.012-s[c][...,1])**2).sum(1) for c in p).mean()
        if smooth:
            t=0
            for c in p:
                g=G[c][1]; a=g[2:]-2*g[1:-1]+g[:-2]; t=t+(a**2).sum((1,2)).mean()*smooth; R=G[c][0]; a=R[2:]-2*R[1:-1]+R[:-2]; t=t+(a**2).sum((1,2,3)).mean()*smooth*.02
            parts['smooth']=t
        L=sum(parts.values()); opt.zero_grad(); L.backward()
        opt.step(); sch.step()
        if log and (it%100==0 or it==iters-1): print(it,' '.join(f'{k}={float(v):.4f}' for k,v in parts.items()),'maxpen %.3f %.3f'%(float(x.max()),float(y.max())),flush=True)
    return {c:{k:v.detach() for k,v in BD[c].unpack(Q[c]).items()} for c in p}
def gmloss(fr,w):
    tgt={}
    for c,pl in(('D',0),('A',1)): tgt[c]=torch.tensor(np.stack([GMF[f][pl] for f in fr]),dtype=torch.float32)
    w=torch.tensor(w,dtype=torch.float32)
    def f(G,p,skip=()):
        L=0
        for c in G:
            o=gmpts(G[c],BD[c])
            for k,v in o.items():
                if (c,k) in skip: continue
                L=L+GW[k]*((v-tgt[c][:,GJ.index(k)])**2).sum(-1)
        return L*w
    return f
def initroot(p,fr):
    for c,pl in(('D',0),('A',1)):
        b=BD[c]
        for i,f in enumerate(fr):
            g=GMF[f][pl]; j=lambda n_:g[GJ.index(n_)]; n=lambda v:v/np.linalg.norm(v)
            x=n(j('LeftHip')-j('RightHip')); hc=(j('LeftHip')+j('RightHip'))/2; y=j('Core')-hc; y=n(y-x*(x@y)); R=np.stack([x,y,np.cross(x,y)],1)
            from scipy.spatial.transform import Rotation as Ro
            p[c]['pelvis'][i]=torch.tensor(Ro.from_matrix(R).as_rotvec(),dtype=torch.float32); 
            h=(b.H['thigh_l']+b.H['thigh_r'])/2; p[c]['root'][i]=torch.tensor(hc-b.H['pelvis']-R@(h-b.H['pelvis']),dtype=torch.float32)
            for q in S2: p[c]['knee_'+q][i]=.9;p[c]['elbow_'+q][i]=.6;p[c]['hip_'+q][i,0]=-1.1; p[c]['curl_'+q][i]=.4
    return p
def save(p,f): torch.save({c:{k:v.cpu() for k,v in p[c].items()} for c in p},f)
def loadp(f): return {c:{k:v.to(torch.get_default_device()) for k,v in d.items()} for c,d in torch.load(f).items()}
def dump(p,f):
    o={}
    for c in p:
        b=BD[c]; o[c]=b.skin(b.fk(p[c])).cpu().numpy().astype(np.float32); o[c+'F']=b.F
    np.savez(f,**o)
