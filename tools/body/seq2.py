"""The whole motion and the three mistakes, from the new key poses. python seq2.py seq | var"""
import sys; MODE=sys.argv[1]; sys.argv=['x','none']
import fit2; from fit2 import *; from flow import flow
from scipy.spatial.transform import Rotation as Ro
FPS=15; ease=lambda x:(lambda y:y*y*(3-2*y))(np.clip(x,0,1))
def interp(keys,times,T,ids):
    tt=np.arange(T)/FPS; seg=np.clip(np.searchsorted(times,tt,side='right')-1,0,len(times)-2); u=ease((tt-np.array(times)[seg])/(np.array(times)[seg+1]-np.array(times)[seg])); M=np.zeros((T,keys['A']['root'].shape[0]))
    for i in range(T): M[i,ids[seg[i]]]+=1-u[i]; M[i,ids[seg[i]+1]]+=u[i]
    o={}
    for c in keys:
        o[c]={}
        for k,v in keys[c].items():
            v=v.cpu().numpy()
            if k in BD[c].BALL:
                R=Ro.from_rotvec(v); r=np.zeros((T,3)); prev=None
                for i in range(T):
                    a,b=ids[seg[i]],ids[seg[i]+1]; w=(R[a]*Ro.from_rotvec((R[a].inv()*R[b]).as_rotvec()*u[i])).as_rotvec()
                    if prev is not None and np.linalg.norm(w-prev)>3: n_=np.linalg.norm(w); w2=w*(1-2*np.pi/max(n_,1e-6)); w=w2 if np.linalg.norm(w2-prev)<np.linalg.norm(w-prev) else w
                    prev=w; r[i]=w
                o[c][k]=torch.tensor(r,dtype=torch.float32)
            else: o[c][k]=torch.tensor(M@v,dtype=torch.float32)
    return o,torch.tensor(M,dtype=torch.float32)
if MODE in('seq','polish'):
    k=loadp('n0.pt'); times=[0,.5,2.0,3.4,5.0,6.2,7.3,8.2,9.8,11.6]; T=int(11.6*FPS)+1; p,M=interp(k,times,T,[0,0,1,2,3,4,5,5,6,6]); fit2.KT=M; tt=torch.arange(T)/FPS
    fit2.TAPY=.10*sum(torch.exp(-((tt-c)/.085)**2) for c in (9.68,10.05,10.45))      # the hand is up before each slap and down on it
    over=torch.clamp((tt-8.9)/.9,0,1); f=lambda G,S,P:goals(G,S,P)+6*over*(P['D']['elbow_r']+D.ax['el0_r']+2*d2r*over)**2
    if MODE=='polish':
        p=loadp('n1.pt'); p=flow(p,f,650,.005,55,30.,.01,ks=200,lr_end=.15); save(p,'n2.pt'); dump(p,'n2.npz',4); raise SystemExit
    p=flow(p,f,600,.008,60,.6,.02); save(p,'n1a.pt'); p=flow(p,f,900,.004,80,4.,.01,ks=80); save(p,'n1.pt'); dump(p,'n1.npz',4)
else:
    p1=loadp('n1.pt'); F0=139; base={c:{k:v[F0:F0+1] for k,v in p1[c].items()} for c in p1}; G0={c:BD[c].fk(base[c]) for c in base}; G0={c:(v[0].detach(),v[1].detach()) for c,v in G0.items()}
    def hold(G,c,ks,w): i=[BD[c].idx[k] for k in ks]; return w*((G[c][1][:,i]-G0[c][1][:,i])**2).sum((1,2))
    LA=['foot_l','calf_l','thigh_l'];RA=['foot_r','calf_r','thigh_r'];TR=['pelvis','spine_02','neck_01','head']; J=jt; eb=lambda G:(J(G['D'],D,'lowerarm_r')-lm(G['A'],A,'pubis')); ext=lambda G:dirv(G['D'],D,'upperarm_r',D.ax['ext_r']); fx=lambda P:P['D']['elbow_r']+D.ax['el0_r']; kn=lambda G:(lm(G['A'],A,'kneein_l')-lm(G['A'],A,'kneein_r')).norm(dim=-1)
    def common(G,S,P,l=.5):
        n=len(P['A']['root']); T=[]; t,surf,close,grasp,plant=kit(G,S,T); one=torch.ones(n); grasp(one*1.3,'r','lowerarm_r','hand_r','fore_r',.90); grasp(one*1.3,'l','lowerarm_r','hand_r','fore_r',.5); plant(one,'D','l',None)
        L=sum(w*v for w,v in T)+sum(25*(torch.relu(J(G['D'],D,'calf_'+q)[:,1]-.075)**2+torch.relu(J(G['D'],D,'foot_'+q)[:,1]-.09)**2) for q in S2)+hold(G,'D',LA+RA,6)
        return L+6*(((lm(G['D'],D,'palm_l')-lm(G0['D'],D,'palm_l'))*FL)**2).sum(-1)+sum(.05*(P['D'][f'{f}_{k}_r']-base['D'][f'{f}_{k}_r'])**2 for f in FING for k in('mcp','pip'))+20*(lm(G['A'],A,'backhi')[:,1]-.012)**2+.5*toward(lm(G['D'],D,'pad_thumb_r')-J(G['D'],D,'thumb_01_r'),dirv(G['D'],D,'hand_r',D.ax['rd_r']))
    def knees(G,S,P): return common(G,S,P)+hold(G,'A',TR,4)+20*(kn(G)-.50)**2+40*(eb(G).norm(dim=-1)-.30)**2+3*(fx(P)-95*d2r)**2+10*(lm(G['D'],D,'crown')[:,1]-.92)**2+hold(G,'A',['foot_r'],1)
    def hips(G,S,P): return common(G,S,P)+hold(G,'A',['neck_01','head'],1)+30*(J(G['A'],A,'pelvis')[:,1]-.125)**2+40*(eb(G).norm(dim=-1)-.23)**2+3*(fx(P)-62*d2r)**2+14*(kn(G)-.18)**2+hold(G,'D',TR,2)+14*((J(G['D'],D,'hand_r')-lm(G['A'],A,'sternum')).norm(dim=-1)-.13)**2
    def thumb(G,S,P):
        s=N(torch.cross(N(J(G['D'],D,'hand_r')-J(G['D'],D,'upperarm_r'),dim=-1),N(lm(G['A'],A,'pubis')-J(G['D'],D,'lowerarm_r'),dim=-1),dim=-1),dim=-1); rd=dirv(G['D'],D,'hand_r',D.ax['rd_r']); return common(G,S,P)+hold(G,'A',TR+LA+RA,3)+3.*(rd[:,1]-.05)**2+2.*toward(ext(G),s)+4*(fx(P)-58*d2r)**2+25*(eb(G).norm(dim=-1)-.095)**2+hold(G,'D',TR,2)
    import os
    for nm,g in [x for x in(('knees',knees),('hips',hips),('thumb',thumb)) if x[0] in os.environ.get('V','knees,hips,thumb')]:
        q=run(base,g,350,.03,wskin=.06,ks=12,prior=0,log=349); q=run(q,g,450,.012,wskin=1.5,ks=80,prior=0,log=449); two={c:{k:torch.cat([base[c][k],q[c][k]]) for k in q[c]} for c in q}; s,M=interp(two,[0,.2,1.6,1.8],27,[0,0,1,1]); Gj={c:BD[c].fk(s[c]) for c in s}; Gj={c:v[1].detach() for c,v in Gj.items()}; u=torch.tensor(ease((np.arange(27)/15-.2)/1.4),dtype=torch.float32)
        f=lambda G,S,P:sum(3*((G[c][1]-Gj[c])**2).sum((1,2)) for c in G)+common(G,S,P)*(1-.5*u)+u*g(G,S,P)*.5; pin=lambda G:300*sum(((G[c][1][:2]-G0[c][1])**2).sum()+.02*((G[c][0][:2]-G0[c][0])**2).sum() for c in G)
        s=flow(s,f,380,.006,55,20.,.004,ks=150,hold=pin,step=9,log=190); save(s,f'nv_{nm}.pt'); dump(s,f'nv_{nm}.npz',4); G={c:BD[c].fk(s[c]) for c in s}; print(nm,'elbow',round(float(fx(s)[-1]/d2r)),'gap',round(float(eb(G)[-1].norm()),3),'knees',round(float(kn(G)[-1]),2),flush=True)
