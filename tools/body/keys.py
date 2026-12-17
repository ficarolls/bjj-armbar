from solve import *
# 0 posture up | 1 broken down, closed guard | 2 arm trapped, foot on hip | 3 angle cut, right leg high | 4 left leg in the air | 5 locked, knees pinched | 6 hips up, arm straight
NAMES=['posture','break','foot','angle','swing','lock','finish']; GF=[0,0,1,3,5,6,6]; GWT=[1.2,3,3,3,2.5,2.0,1.4]
k=loadp('k0.pt'); src={'A':[0,0,1,3,5,6,6],'D':[0,0,1,3,3,3,3]}
p={c:{n:v[src[c]].clone() for n,v in k[c].items()} for c in k}
g0=gmloss(GF,GWT); N=torch.nn.functional.normalize
def fr(G,i): return {c:(G[c][0][i:i+1],G[c][1][i:i+1]) for c in G}
def near(a,b,d,w): return w*((a-b).norm(dim=-1)-d)**2
def toward(x,y): return 1-(N(x,dim=-1)*N(y,dim=-1)).sum(-1)
UP=torch.tensor([[0.,1.,0.]])
for q in S2: D.ax['ext_'+q]=-np.cross(D.ax['el_'+q],D.ax['ua_'+q])   # back of the elbow
n=lambda v:v/np.linalg.norm(v)
for b in BD.values():
    b.lm['backhi']=('spine_03',b.V[np.where((np.linalg.norm(b.V[:,:2]-np.array([0,b.H['spine_03'][1]+.1]),axis=1)<.02))[0]][lambda v:v[:,2].argmin()] if False else min((v for v in b.V if abs(v[0])<.03 and abs(v[1]-b.H['spine_03'][1]-.12)<.02),key=lambda v:v[2]))
    b.lm['backlo']=('pelvis',min((v for v in b.V if abs(v[0])<.03 and abs(v[1]-b.H['pelvis'][1]-.06)<.02),key=lambda v:v[2]))
    for q,sg in(('l',1),('r',-1)):
        h=b.H['thigh_'+q]; b.lm['hipbone_'+q]=('pelvis',min((v for v in b.V if abs(v[1]-h[1]-.05)<.02 and abs(v[0]-h[0]*.95)<.02),key=lambda v:-v[2]))
        kn=b.H['calf_'+q]; b.lm['kneein_'+q]=('thigh_'+q,min((v for v in b.V if abs(v[1]-kn[1]-.05)<.02 and abs(v[2]-kn[2])<.03 and v[0]*sg>0),key=lambda v:v[0]*sg))
        b.lm['calfback_'+q]=('calf_'+q,min((v for v in b.V if abs(v[1]-kn[1]+.17)<.02 and abs(v[0]-(kn[0]*.65+b.H['foot_'+q][0]*.35))<.02),key=lambda v:v[2]))
        b.lm['ham_'+q]=('thigh_'+q,min((v for v in b.V if abs(v[1]-kn[1]-.1)<.02 and abs(v[0]-kn[0])<.02),key=lambda v:v[2]))
def rr(G,b,q,o,bone0,bone1,u,r,w=1.): return grip(G,b,q,o,bone0,bone1,u,r,w)
def kneel(g,w=3.):
    L=0
    for q in S2: L=L+w*(torch.relu(jt(g['D'],D,'calf_'+q)[:,1]-.075)**2+torch.relu(jt(g['D'],D,'foot_'+q)[:,1]-.09)**2)*8
    return L
def goals(G,p):
    L=g0(G,p,skip=SKIP); L=L.clone(); out=[]
    for i in range(7):
        g=fr(G,i); a,d=g['A'],g['D']; l=kneel(g)
        if i<=1:   # closed guard: ankles crossed behind the back
            l=l+near(jt(a,A,'foot_l'),jt(a,A,'foot_r'),.10,8)+near((jt(a,A,'foot_l')+jt(a,A,'foot_r'))/2,lm(d,D,'backlo')+torch.tensor([0,.02,0.]),.12,10)
            l=l+3*torch.relu(.16-jt(a,A,'foot_l')[:,1])**2*8
        if i==0:
            l=l+12*(lm(d,D,'crown')[:,1]-1.12)**2+near(lm(d,D,'palm_l'),lm(a,A,'belly'),.10,6)+near(lm(d,D,'palm_r'),lm(a,A,'sternum'),.10,8)+.5*toward(dirv(d,D,'hand_l',D.ax['pn_l']),-dirv(a,A,'spine_02',[0,0,1.]))+.5*toward(dirv(d,D,'hand_r',D.ax['pn_r']),-dirv(a,A,'spine_02',[0,0,1.]))
            l=l+rr(a,A,'l',D,'lowerarm_r','hand_r',.55,.055,.0) if False else l
        if i==1:
            l=l+8*(lm(d,D,'crown')[:,1]-.80)**2+near(lm(d,D,'palm_l'),lm(a,A,'belly')+torch.tensor([.0,0,0]),.13,4)
        if 1<=i<=4:  # right hand: his wrist. left hand: behind his elbow
            l=l+gripx(g,'r','lowerarm_r','hand_r',.90,.050)+gripx(g,'l','upperarm_r','lowerarm_r',.80,.068,post=True)
        if i in(1,2,3,4): l=l+near(jt(d,D,'hand_r'),lm(a,A,'sternum'),.09,14 if i>1 else 8)
        if i==2: l=l+near(lm(a,A,'sole_l'),lm(d,D,'hipbone_r'),.02,14)+.4*toward(-dirv(a,A,'foot_l',[0,1.,0]),lm(d,D,'backlo')-lm(d,D,'hipbone_r'))
        if i>=2:    # right leg high across his back, under the left armpit
            l=l+near(lm(a,A,'calfback_r'),lm(d,D,'backhi'),.07 if i>2 else .12,7 if i>2 else 3)
        if i>=3:    # his elbow close to the hips
            l=l+near(jt(d,D,'lowerarm_r'),lm(a,A,'pubis'),.055 if i>4 else .09,30 if i>4 else 12)
            # 90 degrees between the spines, seen from above
            sa=jt(a,A,'neck_01')-jt(a,A,'pelvis'); sd=jt(d,D,'neck_01')-jt(d,D,'pelvis'); flat=torch.tensor([1.,0,1.]); l=l+.6*(N(sa*flat,dim=-1)*N(sd*flat,dim=-1)).sum(-1)**2
        if i==4:    # left leg clears the head
            l=l+near(lm(a,A,'calfback_l'),at(d,D,'head',D.H['head']+np.array([0,.12,0]))+torch.tensor([0,.16,0]),.07,5)
        if i>=5:
            l=l+near(lm(a,A,'calfback_l'),lm(d,D,'nape'),.055,18)+near(lm(a,A,'kneein_l'),lm(a,A,'kneein_r'),.10,14)
            # the back of the elbow looks at the pubic bone, thumb side points to the ceiling
            e=jt(d,D,'lowerarm_r'); l=l+1.6*toward(dirv(d,D,'upperarm_r',D.ax['ext_r']),lm(a,A,'pubis')-e)+.5*toward(dirv(d,D,'hand_r',D.ax['rd_r']),dirv(a,A,'spine_03',[0,0,1.]))
            l=l+gripx(g,'r','lowerarm_r','hand_r',.97,.048)+gripx(g,'l','lowerarm_r','hand_r',.72,.052)
            l=l+near(jt(d,D,'hand_r'),lm(a,A,'sternum'),.11,14)+2*(lm(a,A,'heel_l')[:,1]-.62)**2*(1 if i==5 else .7)
            f=p['D']['elbow_r'][i]+D.ax['el0_r']; l=l+3*(f-(28*d2r if i==5 else 0.))**2
        if i==6: l=l+3*torch.relu(.30-jt(a,A,'pelvis')[:,1])**2*6+gripx2(g,'l')
        out.append(l)
    cur=0
    for c in('A','D'):
        for q in S2: pass
    cu=sum(.25*(p['A'][f'curl_{q}']-1.05)**2+.25*(p['A'][f'thumb_{q}']-.7)**2 for q in S2)+sum(.15*(p['D'][f'curl_{q}']-.45)**2+.1*(p['D'][f'thumb_{q}']-.2)**2 for q in S2)
    return L+torch.cat(out)+cu
def gripx(g,q,b0,b1,u,r,post=False):
    l=grip(g['A'],A,q,g['D'],b0,b1,u,r) if False else _grip(g['A'],A,q,g['D'],D,b0,b1,u,r)
    if post: # come from behind the elbow
        x=dirv(g['D'],D,'upperarm_r',D.ax['ext_r']); e=jt(g['D'],D,b0)+(jt(g['D'],D,b1)-jt(g['D'],D,b0))*u; l=l+.15*toward(lm(g['A'],A,'palm_'+q)-e,x)
    return l
def _grip(Gb,b,q,Go,o,b0,b1,u,r):
    a,c=jt(Go,o,b0),jt(Go,o,b1); ax=N(c-a,dim=-1); x=a+(c-a)*u; P=lm(Gb,b,'palm_'+q); pn=dirv(Gb,b,'hand_'+q,b.ax['pn_'+q]); fd=dirv(Gb,b,'hand_'+q,b.ax['fd_'+q]); v=x-P
    return 30*(v.norm(dim=-1)-r)**2+.35*toward(v,pn)+.15*(fd*ax).sum(-1)**2
def gripx2(g,q):  # the tap: left palm on the thigh
    P=lm(g['D'],D,'palm_l'); t=(jt(g['A'],A,'thigh_r')*.45+jt(g['A'],A,'calf_r')*.55); pn=dirv(g['D'],D,'hand_l',D.ax['pn_l']); return 10*((t-P).norm(dim=-1)-.10)**2+.3*toward(t-P,pn)
SKIP={('A',f'{s}{j}') for s in('Left','Right') for j in('Wrist','Hand')}|{('D','RightWrist'),('D','RightHand'),('D','LeftHand')}
if __name__=='__main__':
    t=time.time(); p=solve(p,goals,700,lr=.035,wcol=8,selfw=8); p=solve(p,goals,700,lr=.015,wcol=70,selfw=40)
    save(p,'k1.pt'); dump(p,'k1.npz'); print(time.time()-t)
    G={c:BD[c].fk(p[c]) for c in p}; f=lambda x:[round(float(v),3) for v in x]
    print('elbow flex',f((p['D']['elbow_r']+D.ax['el0_r'])/d2r)); print('elbow-pubis',f((jt(G['D'],D,'lowerarm_r')-lm(G['A'],A,'pubis')).norm(dim=-1))); print('knees',f((lm(G['A'],A,'kneein_l')-lm(G['A'],A,'kneein_r')).norm(dim=-1)))
    print('calf-nape',f((lm(G['A'],A,'calfback_l')-lm(G['D'],D,'nape')).norm(dim=-1)),'wrist-sternum',f((jt(G['D'],D,'hand_r')-lm(G['A'],A,'sternum')).norm(dim=-1)))
