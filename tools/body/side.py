import sys; SIDE=sys.argv[1:]; sys.argv=['x','none']
from fit2 import *
def rep(nm,hipA,kn,ank,kr,ar,head,neck,shR,shL,face):
    # where the left leg passes the head: closest point of the leg to the middle of the head
    def cl(a,b,p): u=np.clip((p-a)@(b-a)/((b-a)@(b-a)),0,1); return a+(b-a)*u
    c=[cl(hipA,kn,head),cl(kn,ank,head)]; p=min(c,key=lambda q:np.linalg.norm(q-head)); v=p-head; n=lambda x:x/np.linalg.norm(x); cr=n(head-neck); lf=n(shL-shR); lf=n(lf-cr*(lf@cr)); fr=np.cross(lf,cr)
    print(nm.ljust(10),'leg from the head: cranial %.2f left %.2f face %.2f | knees apart %.2f | dist %.2f'%(v@cr,v@lf,v@fr,np.linalg.norm(kn-kr),np.linalg.norm(v)))
g=lambda f,p,n:GMF[f][p][GJ.index(n)]
for f in(3,4,5,6): rep('GM %d'%f,g(f,1,'LeftHip'),g(f,1,'LeftKnee'),g(f,1,'LeftAnkle'),g(f,1,'RightKnee'),g(f,1,'RightAnkle'),g(f,0,'Head'),g(f,0,'Neck'),g(f,0,'RightShoulder'),g(f,0,'LeftShoulder'),None)
import os
for fn in SIDE:
    p=osol.loadp(fn); p={c:(BD[c].upgrade(p[c]) if 'curl_l' in p[c] else p[c]) for c in p}; G={c:BD[c].fk(p[c]) for c in p}; J=lambda c,k,i:G[c][1][i,BD[c].idx[k]].cpu().numpy(); H=at(G['D'],D,'head',D.H['head']+np.array([0,.09,.02])).cpu().numpy()
    for i in(range(7) if fn.startswith('n0') else (75,93,100,110,123,139,147,155)): rep(f'{fn[:2]} {i/15:.1f}',J('A','thigh_l',i),J('A','calf_l',i),J('A','foot_l',i),J('A','calf_r',i),J('A','foot_r',i),H[i],J('D','neck_01',i),J('D','upperarm_r',i),J('D','upperarm_l',i),None)
