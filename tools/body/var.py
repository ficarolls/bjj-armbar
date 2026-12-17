import terms, seq
from seq import *
p1=loadp('s1.pt'); F0=139; base={c:{k:v[F0:F0+1] for k,v in p1[c].items()} for c in p1}
G0={c:BD[c].fk(base[c]) for c in base}; H0={c:(G0[c][0].detach(),G0[c][1].detach()) for c in G0}
def hold(G,c,ks,w): 
    b=BD[c]; i=[b.idx[k] for k in ks]; return w*((G[c][1][:,i]-H0[c][1][:,i])**2).sum((1,2))
LA=['foot_l','calf_l','thigh_l'];RA=['foot_r','calf_r','thigh_r']; TR=['pelvis','spine_02','neck_01','head']; AR=['upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r']
def wrist(G,w):
    P=0
    for q,u,r in(('r',.95,.031),('l',.72,.036)):
        x0,x1=jt(G['D'],D,'lowerarm_r'),jt(G['D'],D,'hand_r'); ax=N(x1-x0,dim=-1); v=x0+(x1-x0)*u-lm(G['A'],A,'palm_'+q); P=P+w*(30*(v.norm(dim=-1)-r)**2+.4*toward(v,dirv(G['A'],A,'hand_'+q,A.ax['pn_'+q]))+.15*(dirv(G['A'],A,'hand_'+q,A.ax['fd_'+q])*ax).sum(-1)**2)
    return P
def common(G,p):
    L=sum(25*(torch.relu(jt(G['D'],D,'calf_'+q)[:,1]-.075)**2+torch.relu(jt(G['D'],D,'foot_'+q)[:,1]-.09)**2) for q in S2)+hold(G,'D',LA+RA,6)
    return L+.1*sum((p[c][k]-base[c][k])**2 for c in p for k in('curl_l','curl_r','thumb_l','thumb_r'))
ebow=lambda G:(jt(G['D'],D,'lowerarm_r')-lm(G['A'],A,'pubis'))
ext=lambda G:dirv(G['D'],D,'upperarm_r',D.ax['ext_r'])
fx=lambda p:p['D']['elbow_r']+D.ax['el0_r']
def knees(G,p):  # the knees fall open and the elbow slips out
    return common(G,p)+hold(G,'A',['pelvis','spine_02','neck_01','head'],4)+20*((lm(G['A'],A,'kneein_l')-lm(G['A'],A,'kneein_r')).norm(dim=-1)-.50)**2+40*(ebow(G).norm(dim=-1)-.30)**2+3*(fx(p)-95*d2r)**2+10*(lm(G['D'],D,'crown')[:,1]-.92)**2+wrist(G,1.)+hold(G,'A',['foot_r'],1)+8*torch.relu(.17-(lm(G['A'],A,'calfback_l')-at(G['D'],D,'head',D.H['head']+np.array([0,.08,0]))).norm(dim=-1))**2
def hips(G,p):   # the hips lie on the mat far from the shoulder: no lever
    return common(G,p)+hold(G,'A',['neck_01','head'],1)+30*(jt(G['A'],A,'pelvis')[:,1]-.135)**2+40*(ebow(G).norm(dim=-1)-.23)**2+3*(fx(p)-62*d2r)**2+wrist(G,1.)+14*((lm(G['A'],A,'kneein_l')-lm(G['A'],A,'kneein_r')).norm(dim=-1)-.16)**2+hold(G,'D',TR,2)+6*((lm(G['A'],A,'calfback_l')-lm(G['D'],D,'nape')).norm(dim=-1)-.08)**2+14*(jt(G['D'],D,'hand_r')-lm(G['A'],A,'sternum')).norm(dim=-1).sub(.12)**2
def thumb(G,p):  # he turns the arm: the elbow points sideways and bends away from the hips
    side=N(torch.cross(N(jt(G['D'],D,'hand_r')-jt(G['D'],D,'upperarm_r'),dim=-1),N(lm(G['A'],A,'pubis')-jt(G['D'],D,'lowerarm_r'),dim=-1),dim=-1),dim=-1)
    return common(G,p)+hold(G,'A',TR+LA+RA,3)+2.5*toward(ext(G),side)+4*(fx(p)-58*d2r)**2+25*(ebow(G).norm(dim=-1)-.085)**2+wrist(G,1.)+hold(G,'D',TR,2)
out={}
for nm,g in(('knees',knees),('hips',hips),('thumb',thumb)):
    q=solve(base,g,500,lr=.03,wcol=8,selfw=8,log=False); q=solve(q,g,500,lr=.012,wcol=80,selfw=40,log=False); G={c:BD[c].fk(q[c]) for c in q}
    print(nm,'elbow',float(fx(q)/d2r),'gap',float(ebow(G).norm()),'knees',float((lm(G['A'],A,'kneein_l')-lm(G['A'],A,'kneein_r')).norm()),flush=True)
    two={c:{k:torch.cat([base[c][k],q[c][k]]) for k in q[c]} for c in q}; T=27; s,M=interp(two,[0,.2,1.6,1.8],T,[0,0,1,1]); jd={c:{k:v.clone() for k,v in s[c].items()} for c in s}
    Gj={c:BD[c].fk(s[c]) for c in s}; Gj={c:(v[0].detach(),v[1].detach()) for c,v in Gj.items()}
    u=torch.tensor(ease((np.arange(T)/15-.2)/1.4),dtype=torch.float32)
    def goal(G,p): return sum(3*((G[c][1]-Gj[c][1])**2).sum((1,2)) for c in G)+common(G,p)*.3+u*g(G,p)*.5+(1-u)*wrist(G,1.)
    st=lambda i:{c:(G0[c][0][0:1],G0[c][1][0:1]) for c in G0}
    H={c:((torch.cat([G0[c][0]]*2).detach(),torch.cat([G0[c][1]]*2).detach()),None) for c in G0}; H={'idx':[0,1],'A':H['A'],'D':H['D']}
    s=run(s,goal,500,.01,60,60,hold=H,wh=3000.,log=499); out[nm]=s; save(s,f'v_{nm}.pt'); dump(s,f'v_{nm}.npz')
