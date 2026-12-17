import re
import scipy.sparse as sp, gzip, struct, json
import sys; sys.argv=['x','none']
from fit2 import *
import measure as MS
TF={c:torch.tensor(MS.tri(BD[c].F)) for c in BD}
from scipy.spatial import cKDTree
STEP=1
import os
clips={'main':loadp('n1.pt')}
if not os.environ.get('ONLY'): clips.update({k:loadp(f'nv_{k}.pt') for k in('knees','hips','thumb')})
def nrm_(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
class M: pass
R={}
for c in('A','D'):
    b=BD[c]; m=M(); R[c]=m; V=b.V.copy(); W=b.W.copy(); F=b.F; N=b.N; H=b.H; nb=len(V); bi=b.idx
    arm={}; 
    aw={q:sum(W[:,bi[k]] for k in b.names if k.endswith('_'+q) and re.match('upper|ua0|lower|fa|hand|index|middle|ring|pinky|thumb',k)) for q in S2} if True else 0
    sl=np.full(nb,9.); an=np.full(nb,9.)
    for q in S2:
        S_,E_,W_=H['upperarm_'+q],H['lowerarm_'+q],H['hand_'+q]; L1=np.linalg.norm(E_-S_);L2=np.linalg.norm(W_-E_); ua,fa=b.ax['ua_'+q],b.ax['fa_'+q]
        hw=W[:,[bi[k] for k in b.names if k.endswith('_'+q) and re.match('hand|index|middle|ring|pinky|thumb',k)]].sum(1); fw=hw+W[:,[bi[k] for k in('lowerarm_'+q,'fa1_'+q,'fa2_'+q)]].sum(1)
        s1=(V-S_)@ua; s2=L1+(V-E_)@fa; s=np.where(fw>.5,s2,np.minimum(s1,L1+.02)); on=(aw[q]>.3)
        cut=(L1+L2-.022) if c=='A' else L1*.60
        sl=np.where(on,np.minimum(sl,cut-s),sl)
        K_,A_=H['calf_'+q],H['foot_'+q]; on=(V[:,1]<.5)&((V[:,0]>0)==(q=='l')); an=np.where(on,np.minimum(an,V[:,1]-.105),an)
    nk=H['neck_01']; ny=nk[1]+.012+.30*(nk[2]-V[:,2])*.9   # collar: lower in front, higher at the back
    neck=ny-V[:,1]; ar=(aw['l']+aw['r'])>.3; neck=np.where(ar,9,neck)
    wy=H['pelvis'][1]+.055; waist=np.where(ar,9,V[:,1]-wy)
    rash=np.minimum(np.minimum(neck,sl),np.where(V[:,1]<wy+.2,waist,9)); rash=np.where(ar,np.minimum(sl,9),rash)
    low=np.minimum(np.where(ar,-9,wy-V[:,1]+.012),an) if c=='A' else np.where(ar,-9,-np.ones(nb))
    cl=lambda x:np.clip(x/.1,-1,1)
    # compression cloth has a thickness
    off=np.clip(rash/.004,0,1)*.0022
    if c=='A': off=np.maximum(off,np.clip(low/.004,0,1)*.0028)
    V=V+N*off[:,None]
    # fur: scalp and beard densities
    fz=np.load(f'out/{c}.npz'); hair=np.zeros(nb); fur=[]
    vg={k:x[b.ids] for k,x in np.load(f'out/{c}_vg.npz').items()}
    hd=W[:,bi['head']]>.5
    if c=='A':
        hair=vg['scalp'].copy()
    else:
        nose=b.V[np.where(hd)[0][b.V[hd][:,2].argmax()]]; x=np.abs(b.V[:,0]); y=b.V[:,1]-nose[1]; zb=nose[2]-b.V[:,2]
        ss=lambda a,b_,v:(lambda t:t*t*(3-2*t))(np.clip((v-a)/(b_-a),0,1)); line=-.030+.012*ss(.03,.06,zb)+.062*ss(.085,.110,zb)
        cheek=ss(0,.012,line-y); jaw=ss(-.118,-.100,y+.030*ss(.05,.12,zb)); back=ss(.135,.118,zb); beard=cheek*jaw*back*ss(.35,.8,W[:,bi['head']])*ss(.018,.026,np.maximum(x,np.where(y<-.052,.03,0)))
        mou=ss(.036,.028,x)*ss(-.010,-.015,y)*ss(-.0285,-.0235,y+.30*x*0)*(zb<.04); hair=np.where(hd|(W[:,bi['neck_01']]>.3),np.maximum(beard,mou),0); hair*=1-np.clip(vg['lips']*1.5,0,1)
    # smooth the density a little
    E=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,3]],F[:,[3,0]]]); E=E[E[:,0]!=E[:,1]]; Adj=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(nb,nb)).tocsr(); Adj.data[:]=1; Lp=sp.diags(1/np.maximum(np.asarray(Adj.sum(1))[:,0],1))@Adj
    for _ in range(3): hair=.5*hair+.5*(Lp@hair)
    hair=np.where(hd|(W[:,bi['neck_01']]>.3),hair,0)*(1-vg['ears'])
    m.Vb=V; m.rash=cl(rash); m.low=cl(low); m.hair=hair
    # shorts for D: an offset of the body from the waist to the middle of the thigh
    ex=np.zeros((0,3)); 
    if c=='D':
        y0=H['pelvis'][1]+.075; y1=H['thigh_l'][1]-.215; inz=(b.V[:,1]<y0)&(b.V[:,1]>y1)&~ar; fs=F[inz[F].all(1)]; used=np.unique(fs); mp=-np.ones(nb,int); mp[used]=np.arange(len(used)); SF=mp[fs]
        P=b.V[used].copy(); Ns=N[used].copy(); h=np.clip((y0-P[:,1])/(y0-y1),0,1); Es=np.concatenate([SF[:,[0,1]],SF[:,[1,2]],SF[:,[2,3]],SF[:,[3,0]]]); Es=Es[Es[:,0]!=Es[:,1]]; As=sp.coo_matrix((np.ones(len(Es)*2),(np.r_[Es[:,0],Es[:,1]],np.r_[Es[:,1],Es[:,0]])),shape=(len(used),)*2).tocsr(); As.data[:]=1; Ls=sp.diags(1/np.asarray(As.sum(1))[:,0])@As
        for _ in range(12): Ns=Ls@Ns
        Ns=nrm_(Ns); P=P+Ns*(.0045+.013*h**1.2)[:,None]; keep=P[:,1].copy()
        for _ in range(10): P=.5*P+.5*(Ls@P)
        P=P+Ns*(.004+.006*h)[:,None]; P[:,1]=np.where(h<.04,keep,P[:,1]); bd=(np.abs(b.V[used][:,1]-y1)<.03); 
        # wrinkles
        a=np.arctan2(P[:,2],P[:,0]*1.0); P=P+Ns*(.0022*np.sin(a*9+P[:,1]*38)*h)[:,None]
        ws=W[used]; 
        for _ in range(6): ws=.5*ws+.5*(Ls@ws)
        ws/=ws.sum(1,keepdims=True); m.su=used; m.SF=SF; m.sh=h; m.Ls=Ls; ex=P
        V=V-N*(np.clip((b.V[:,1]-y1-.02)/.02,0,1)*np.clip((y0-.012-b.V[:,1])/.01,0,1)*(~ar)*.004)[:,None]; W=np.concatenate([W,ws])
    m.V=np.concatenate([V,ex]); m.W=W; m.nb=nb; m.Lp=Lp; m.F=F; m.b=b; m.Nr=N
    # four weights per vertex
    o=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,o,1); w/=w.sum(1,keepdims=True); m.bi=o; m.bw=np.round(w*255).astype(int); m.bw[:,0]+=255-m.bw.sum(1); W4=np.zeros_like(W); np.put_along_axis(W4,o,m.bw/255.,1); m.W4=W4
def vn(P,F):
    a,b_,c_,d=(P[F[:,i]] for i in range(4)); fn=np.cross(c_-a,d-b_); n=np.zeros_like(P)
    for i in range(4): np.add.at(n,F[:,i],fn)
    return nrm_(n)
def smooth(m,P,k=14):
    for _ in range(k): P=.5*P+.5*(m.Lp@P)
    return P
def tangent(m,P):
    n=vn(P,m.F); t=P[m.t1]-P; t=nrm_(t-n*(t*n).sum(1,keepdims=True)); return np.stack([t,n,np.cross(t,n)],2)
out={c:{} for c in R}
for c,m in R.items():
    m.t1=m.Lp.tocsr().indices[m.Lp.tocsr().indptr[:-1]]; B0=m.V[:m.nb]; S0=smooth(m,B0); T0=tangent(m,S0); m.d0=np.einsum('vji,vj->vi',T0,B0-S0)
def lbs(m,G):
    Rr,t=G; off=t-np.einsum('bij,bj->bi',Rr,m.b.J); Rw=np.einsum('vb,bij->vij',m.W4,Rr); return np.einsum('vij,vj->vi',Rw,m.V)+m.W4@off,Rw
def resolve(B,rounds=16):
    hk={c:torch.tensor(BD[c].isH) for c in B}; tt=lambda x:torch.tensor(x,dtype=torch.float32); dep={}
    for it in range(rounds):  # soft contact: both skins give way until nothing is inside
        X={c:tt(B[c]) for c in B}; Nn={c:tt(vn(B[c],R[c].F)) for c in B}; new={}; worst=0
        for c,o in(('A','D'),('D','A')):
            dd,j=torch.cdist(X[c],X[o]).min(1); sd=((X[c]-X[o][j])*Nn[o][j]).sum(1); d=torch.zeros_like(sd); kk=((sd<.0008)&(dd<.06)).nonzero()[:,0]
            if len(kk): # exact: is the point inside the other body?
                ins=MS.wind(X[c][kk],X[o][TF[o]]).abs()>.5; d[kk]=torch.where(ins,torch.maximum(.0008-sd[kk],dd[kk]+.0008),torch.where(((Nn[c][kk]*Nn[o][j[kk]]).sum(1)<.2)&(dd[kk]<.006),(.0008-sd[kk]).clamp(0,.0016),0.))
            d=d.clamp(max=.03); push=(Nn[o][j]*d[:,None]*.6).cpu().numpy(); dep[c]=d.cpu().numpy(); worst=max(worst,float(d.max())); sm=push.copy(); on=(dep[c]>0)[:,None]
            for _ in range(2): sm=np.where(on,.75*push+.25*(R[c].Lp@sm),.8*(R[c].Lp@sm))
            new[c]=sm
        for c in B: B[c]=B[c]+new[c]; y=B[c][:,1]; B[c][:,1]=np.where(y<-.003,-.003+(y+.003)*.1,y)
        if worst<.0012: break
    return B,worst
for name,p in clips.items():
    T=p['A']['root'].shape[0]; G={c:[x.cpu().numpy().astype(float) for x in BD[c].fk(p[c])] for c in p}; ks=list(range(0,T,STEP)); 
    if ks[-1]!=T-1: ks.append(T-1)
    res={c:[] for c in R}; mx=0
    for k in ks:
        P={};Rw={};B={}
        for c,m in R.items():
            P[c],Rw[c]=lbs(m,(G[c][0][k],G[c][1][k])); b0=P[c][:m.nb]; s=smooth(m,b0); dm=s+np.einsum('vij,vj->vi',tangent(m,s),m.d0)
            # fingers, toes and the face keep the plain skinning
            kw=m.W[:m.nb][:,[i for i,n in enumerate(m.b.names) if re.match('index|middle|ring|pinky|thumb|hand|ball|foot|head|neck',n)]].sum(1); dm=b0*kw[:,None]+dm*(1-kw[:,None]); B[c]=dm
        B,worst=resolve(B)
        mx=max(mx,worst)
        for c,m in R.items():
            full=P[c].copy(); full[:m.nb]=B[c]
            if c=='D': # shorts: follow the body, keep inside the gap to the other body
                un=m.su; base=lbs(m,(G[c][0][k],G[c][1][k]))[0]; mv=B[c][un]-base[:m.nb][un]; mv0=mv
                for _ in range(4): mv0=.5*mv0+.5*(m.Ls@mv0)
                q=base[m.nb:]+mv0; nb_=vn(B[c],m.F)[un]; tr=cKDTree(B['A']); nA=vn(B['A'],R['A'].F)
                for _ in range(5):
                    d,j=tr.query(q,distance_upper_bound=.06); ok=np.isfinite(d); jj=np.where(ok,j,0); s=((q-B['A'][jj])*nA[jj]).sum(1); dep=np.where(ok&(s<.0025),np.minimum(.0025-s,.03),0); q=q+nA[jj]*dep[:,None]
                    h=((q-B[c][un])*nb_).sum(1); q=q+nb_*np.maximum(.0022-h,0)[:,None]; g=(q[:,1]<.002); q[g,1]=.002
                full[m.nb:]=q
            dl=np.einsum('vji,vj->vi',np.linalg.inv(Rw[c]).transpose(0,2,1),full-P[c]); res[c].append(np.clip(dl,-.06,.06))
    # keep only the frames that are needed: the ones between must come out right to a millimetre
    X={c:np.stack(res[c]) for c in R}; jit={c:np.abs(X[c][2:]-2*X[c][1:-1]+X[c][:-2]).max((1,2)).mean()*1000 for c in R}
    for _ in range(2): X={c:np.concatenate([x[:1],.25*x[:-2]+.5*x[1:-1]+.25*x[2:],x[-1:]]) for c,x in X.items()}
    must=set()
    for k in range(T): # smoothing may have put something back inside: take it out again, only there
        P={};Rw={}
        for c,m in R.items(): P[c],Rw[c]=lbs(m,(G[c][0][k],G[c][1][k]))
        B0={c:(P[c]+np.einsum('vij,vj->vi',Rw[c],X[c][k]))[:R[c].nb] for c in R}; B1,w=resolve({c:B0[c].copy() for c in R},24); ch=max(np.abs(B1[c]-B0[c]).max() for c in R)
        if ch>.0015: must.add(k)
        for c,m in R.items(): X[c][k][:m.nb]+=np.einsum('vji,vj->vi',np.linalg.inv(Rw[c][:m.nb]).transpose(0,2,1),B1[c]-B0[c])
    print(name,'frames touched again',len(must))
    print(name,'shake of the skin before/after, mm',{c:(round(jit[c],1),round(np.abs(X[c][2:]-2*X[c][1:-1]+X[c][:-2]).max((1,2)).mean()*1000,1)) for c in R}); pick=sorted(set(range(0,T,5))|{T-1}|must)
    while True:
        bad=None
        for a,b in zip(pick,pick[1:]):
            if b-a<2: continue
            u=((np.arange(a+1,b)-a)/(b-a))[:,None,None]; e=max(np.abs(X[c][a]*(1-u)+X[c][b]*u-X[c][a+1:b]).max((1,2)) for c in R if True) if False else np.max([np.abs(X[c][a]*(1-u)+X[c][b]*u-X[c][a+1:b]).max((1,2)) for c in R],0)
            if e.max()>.0022 and (bad is None or e.max()>bad[0]): bad=(e.max(),a+1+int(e.argmax()))
        if bad is None: break
        pick=sorted(pick+[bad[1]])
    ks=pick
    for c in R:
        x=X[c][pick]; out[c][name+'_dk']=np.array(ks,np.uint16); out[c][name+'_d']=x; print(name,c,'frames',len(ks),'of',T,'max delta %.3f'%np.abs(x).max(),'left pen %.4f'%mx,flush=True)
        from scipy.spatial.transform import Rotation as Ro
        # local rotations
        g=G[c][0]; par=BD[c].parent; L=np.stack([g[:,i] if par[i]<0 else np.einsum('tji,tjk->tik',g[:,par[i]],g[:,i]) for i in range(len(par))],1); qn=Ro.from_matrix(L.reshape(-1,3,3)).as_quat().reshape(T,-1,4)
        for t in range(1,T): qn[t]*=np.where((qn[t]*qn[t-1]).sum(-1,keepdims=True)<0,-1,1)
        out[c][name+'_q']=qn; out[c][name+'_r']=G[c][1][:,0]
import pickle; pickle.dump((R,out),open('bake.pkl','wb')) if False else None
np.savez_compressed(os.environ.get('ONLY') or 'bake.npz',**{f'{c}/{k}':v for c in out for k,v in out[c].items()},**{f'{c}/{k}':getattr(m,k) for c,m in R.items() for k in('V','rash','low','hair','bi','bw','Nr')},**{'D/su':R['D'].su,'D/SF':R['D'].SF,'D/sh':R['D'].sh})
# preview with the contact
o={}
for c,m in R.items():
    fr=[]
    for i,k in enumerate(out[c]['main_dk']):
        g=[x.cpu().numpy().astype(float)[k] for x in BD[c].fk(clips['main'][c])]; keep=m.V; m.V=keep+out[c]['main_d'][i]; fr.append(lbs(m,g)[0]); m.V=keep
    o[c]=np.array(fr,np.float32); o[c+'F']=m.F if c=='A' else np.concatenate([m.F,m.SF+m.nb])
np.savez('b2.npz',**o)
