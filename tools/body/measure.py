"""True penetration between the two skins that are drawn (after baking), and inside one body. Inside = generalized winding number."""
import numpy as np, torch, sys, re, json
from model import *
from scipy.spatial.transform import Rotation as Ro
dev='cuda'; B={c:Body(c) for c in 'AD'}
def posed(z,c,clip,every):
    b=B[c]; V=z[f'{c}/V']; bi=z[f'{c}/bi']; bw=z[f'{c}/bw']/255.; q=z[f'{c}/{clip}_q']; r=z[f'{c}/{clip}_r']; dk=z[f'{c}/{clip}_dk']; d=z[f'{c}/{clip}_d']; par=b.parent; J=b.J; out=[]; fr=list(range(0,len(q),every))
    for f in fr:
        L=Ro.from_quat(q[f]).as_matrix(); R=[None]*len(par); t=[None]*len(par)
        for i,p in enumerate(par):
            if p<0: R[i]=L[i]; t[i]=r[f]
            else: R[i]=R[p]@L[i]; t[i]=t[p]+R[p]@(J[i]-J[p])
        R=np.array(R); t=np.array(t); k=min(np.searchsorted(dk,f,side='right')-1,len(dk)-2); u=(f-dk[k])/(dk[k+1]-dk[k]); v=V+d[k]*(1-u)+d[k+1]*u; off=t-np.einsum('bij,bj->bi',R,J)
        out.append(np.einsum('vk,vkij,vj->vi',bw,R[bi],v)+np.einsum('vk,vki->vi',bw,off[bi]))
    return fr,np.array(out,np.float32)
def tri(F): F=np.concatenate([F[:,:3],F[:,[0,2,3]]]); return F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])]
def wind(P,T):  # P n,3  T m,3,3
    o=torch.zeros(len(P),device=dev)
    for i in range(0,len(P),1200):
        a=T[None,:,0]-P[i:i+1200,None]; b=T[None,:,1]-P[i:i+1200,None]; c=T[None,:,2]-P[i:i+1200,None]; la,lb,lc=a.norm(dim=-1),b.norm(dim=-1),c.norm(dim=-1)
        o[i:i+1200]=torch.atan2((a*torch.cross(b,c,dim=-1)).sum(-1),la*lb*lc+(a*b).sum(-1)*lc+(b*c).sum(-1)*la+(c*a).sum(-1)*lb).sum(1)/(2*np.pi)
    return o
def depth(P,Vt,F):  # depth of points of P under the closed surface (Vt,F); 0 outside
    lo,hi=Vt.amin(0)-.001,Vt.amax(0)+.001; k=((P>lo)&(P<hi)).all(1).nonzero()[:,0]; o=torch.zeros(len(P),device=dev)
    if len(k)==0: return o
    q=P[k]; near=torch.cdist(q,Vt).amin(1); w=wind(q,Vt[F]); ins=w.abs()>.5; o[k[ins]]=near[ins]; return o
part=lambda n: 'hand' if re.match('hand',n) else 'fingers' if re.match('index|middle|ring|pinky|thumb',n) else 'forearm' if re.match('lowerarm|fa',n) else 'upperarm' if re.match('upperarm|ua0',n) else 'shin' if n[:4]=='calf' else 'foot' if re.match('foot|ball',n) else 'thigh' if re.match('thigh|th0',n) else 'head' if re.match('head|neck',n) else 'trunk'
if __name__=='__main__':
    z=np.load(sys.argv[1] if len(sys.argv)>1 else 'bake.npz'); nb={c:len(B[c].V) for c in B}; F={c:torch.tensor(tri(B[c].F),device=dev) for c in B}; dom={c:np.array([part(B[c].names[i])+('.'+B[c].names[i][-1] if B[c].names[i][-2:] in('_l','_r') else '') for i in B[c].W.argmax(1)]) for c in B}
    for clip in [c for c in ('main','knees','hips','thumb') if f'A/{c}_q' in z.files]:
        fr,PA=posed(z,'A',clip,int(__import__('os').environ.get('EV','5'))); _,PD=posed(z,'D',clip,int(__import__('os').environ.get('EV','5'))); res={}; worst=[]
        for n,f in enumerate(fr):
            a=torch.tensor(PA[n][:nb['A']],device=dev); d=torch.tensor(PD[n][:nb['D']],device=dev); x=depth(a,d,F['D']).cpu().numpy(); y=depth(d,a,F['A']).cpu().numpy(); worst.append(max(x.max(),y.max())*100)
            for who,v,p,o,op in(('A',x,a,d,'D'),('D',y,d,a,'A')):
                k=np.where(v>.004)[0]
                if len(k):
                    j=torch.cdist(p[k],o).argmin(1).cpu().numpy()
                    for i,jj in zip(k,j): key=(who+':'+dom[who][i],op+':'+dom[op][jj]); r=res.setdefault(key,[0,0,set()]); r[0]=max(r[0],v[i]*100); r[1]+=1; r[2].add(round(f/15,1))
        own=[]
        for n in range(0,len(fr),4): # inside the own body: wound twice
            for c,P in(('A',PA),('D',PD)):
                v=torch.tensor(P[n][:nb[c]],device=dev); h=torch.tensor([p.startswith(('hand','fingers','forearm')) for p in dom[c]],device=dev).nonzero()[:,0]; w=wind(v[h]+0,v[F[c]]).abs(); own.append((int((w>1.6).sum()),c,round(fr[n]/15,1)))
        print(clip,'own body, points of arms inside:',[o for o in sorted(own,reverse=True)[:5] if o[0]])
        print(clip,'points deeper than 2 mm in all frames:',sum(r[1] for r in res.values()),'worst depth per time, cm:',' '.join(f'{f/15:.1f}:{w:.1f}' for f,w in zip(fr,worst)))
        for k,r in sorted(res.items(),key=lambda x:-x[1][0])[:22]: print('   %-16s in %-16s %.1f cm  points %d  t %s..%s'%(k[0],k[1],r[0],r[1],min(r[2]),max(r[2])))
