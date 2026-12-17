from keys import *
for q,sg in(('l',1),('r',-1)):
    b=D; y=b.H['spine_03'][1]; b.lm['lat_'+q]=('spine_02',min((v for v in b.V if abs(v[0]-sg*.10)<.02 and abs(v[1]-y+.02)<.02),key=lambda v:v[2]))
    b.lm['scap_'+q]=('spine_03',min((v for v in b.V if abs(v[0]-sg*.09)<.02 and abs(v[1]-y-.12)<.02),key=lambda v:v[2]))
A.lm['occ']=('head',min((v for v in A.V if abs(v[0])<.02 and abs(v[1]-A.H['head'][1]-.07)<.02),key=lambda v:v[2]))
#            K0  K1  K2  K3  K4  K5  K6     targets may also be 7-lists
def table(g,p):
    a,d=g['A'],g['D']; J_=lambda G,b,k:jt(G,b,k); T=[]
    def t(w,v): T.append((w,v))
    def n2(x,y,ds): return ((x-y).norm(dim=-1)-ds)**2
    fa,fd=(J_(a,A,'foot_l')+J_(a,A,'foot_r'))/2,J_(d,D,'hand_r'); pal=lambda G,b,q:lm(G,b,'palm_'+q); pnv=lambda G,b,q:dirv(G,b,'hand_'+q,b.ax['pn_'+q])
    # guard
    t([8,8,0,0,0,0,0],n2(J_(a,A,'foot_l'),J_(a,A,'foot_r'),.10)); t([12,12,0,0,0,0,0],n2(fa,lm(d,D,'backlo')+torch.tensor([0,.03,0.]),.11))
    t([24,10,0,0,0,0,0],torch.relu(.18-J_(a,A,'foot_l')[:,1])**2)
    t([14,10,0,0,0,0,0],(lm(d,D,'crown')[:,1]-val([1.10,.80,0,0,0,0,0]))**2)
    # his hands
    t([8,6,6,0,0,0,0],n2(pal(d,D,'l'),lm(a,A,'belly'),.05)); t([.4,.4,.3,0,0,0,0],toward(pnv(d,D,'l'),lm(a,A,'belly')-pal(d,D,'l')))
    t([10,0,0,0,0,0,0],n2(pal(d,D,'r'),lm(a,A,'sternum'),.03)); t([.4,0,0,0,0,0,0],toward(pnv(d,D,'r'),lm(a,A,'sternum')-pal(d,D,'r')))
    thr=J_(a,A,'thigh_r')*.5+J_(a,A,'calf_r')*.5; t([0,0,0,8,8,8,14],n2(pal(d,D,'l'),thr,.085)); t([0,0,0,.35,.35,.35,.4],toward(pnv(d,D,'l'),thr-pal(d,D,'l')))
    t([0,14,16,16,16,16,18],n2(fd,lm(a,A,'sternum'),val([.1,.10,.09,.09,.09,.10,.10])))
    # grips
    def gr(w,q,o0,o1,u,r):
        x0,x1=J_(d,D,o0),J_(d,D,o1); ax=N(x1-x0,dim=-1); u=val(u)[:,None] if isinstance(u,list) else u; x=x0+(x1-x0)*u; v=x-pal(a,A,q)
        t(w,30*(v.norm(dim=-1)-r)**2+.4*toward(v,pnv(a,A,q))+.15*(dirv(a,A,'hand_'+q,A.ax['fd_'+q])*ax).sum(-1)**2); return v
    gr([1.5,1.5,1.5,1.5,1.5,1.5,1.5],'r','lowerarm_r','hand_r',[.80,.88,.90,.90,.92,.95,.95],.031)
    gr([1.2,0,0,0,0,0,0],'l','lowerarm_l','hand_l',.80,.031)
    v=gr([0,0,1.3,1.3,1.3,0,0],'l','upperarm_r','lowerarm_r',.82,.048); t([0,0,.25,.25,.25,0,0],toward(v,-dirv(d,D,'upperarm_r',D.ax['ext_r'])))
    gr([0,0,0,0,0,1.4,1.4],'l','lowerarm_r','hand_r',.70,.036)
    t([0,16,0,0,0,0,0],n2(pal(a,A,'l'),lm(d,D,'nape')+dirv(d,D,'neck_01',[0,.03,0]),.015)); t([0,.4,0,0,0,0,0],toward(pnv(a,A,'l'),J_(d,D,'neck_01')-pal(a,A,'l')))
    # foot on the hip, then the angle
    t([0,0,16,0,0,0,0],n2(lm(a,A,'sole_l'),lm(d,D,'hipbone_r'),.02)); t([0,0,.4,0,0,0,0],toward(-dirv(a,A,'foot_l',[0,1.,0]),lm(d,D,'backlo')-lm(d,D,'hipbone_r')))
    t([0,0,0,8,0,0,0],n2(lm(a,A,'sole_l'),lm(d,D,'hipbone_r'),.04))
    fl=torch.tensor([1.,0,1.]); sa=N((J_(a,A,'neck_01')-J_(a,A,'pelvis'))*fl,dim=-1); sd=N((J_(d,D,'neck_01')-J_(d,D,'pelvis'))*fl,dim=-1); t([.6,.6,.8,2.5,3,3.5,3.5],((sa*sd).sum(-1)-val([1,.97,.80,.25,.08,0,0]))**2)
    # right leg: across the back, heel pulled down
    t([0,0,4,10,10,12,12],n2(lm(a,A,'calfback_r'),lm(d,D,'scap_l'),val([.1,.1,.12,.05,.05,.04,.04]))); t([0,0,0,5,5,6,6],n2(lm(a,A,'heel_r'),lm(d,D,'lat_l'),.16))
    # hips glued to the elbow
    t([0,0,0,14,16,34,40],n2(J_(d,D,'lowerarm_r'),lm(a,A,'pubis'),val([.1,.1,.1,.09,.08,.052,.052])))
    t([0,0,0,6,8,8,8],n2(J_(d,D,'upperarm_r'),J_(a,A,'pelvis'),val([.1,.1,.1,.30,.28,.26,.26])))
    # left leg: up, over the head, down
    hd=at(d,D,'head',D.H['head']+np.array([0,.10,0])); t([0,0,0,0,7,0,0],n2(lm(a,A,'calfback_l'),hd+torch.tensor([0,.17,0]),.05))
    t([0,0,0,0,0,20,20],n2(lm(a,A,'calfback_l'),lm(d,D,'nape')+dirv(d,D,'neck_01',[0,.04,0]),.05)); t([0,0,0,0,0,5,5],n2(lm(a,A,'heel_l'),lm(a,A,'heel_r'),.20))
    t([0,0,0,0,0,16,18],n2(lm(a,A,'kneein_l'),lm(a,A,'kneein_r'),.11))
    e=J_(d,D,'lowerarm_r'); t([0,0,0,.3,.6,1.8,2.2],toward(dirv(d,D,'upperarm_r',D.ax['ext_r']),lm(a,A,'pubis')-e)); t([0,0,0,0,.2,.8,1.],toward(dirv(d,D,'hand_r',D.ax['rd_r']),dirv(a,A,'spine_03',[0,0,1.])))
    f=p['D']['elbow_r']+D.ax['el0_r']; t([0,0,.4,1.5,1.5,3,6],(f-val([80,85,75,60,45,32,0])*d2r)**2)
    t([0,0,0,0,0,6,16],(J_(a,A,'pelvis')[:,1]-val([0,0,0,0,0,.19,.28]))**2)
    t([1,1,1,1,1,1,1],sum(25*(torch.relu(J_(d,D,'calf_'+q)[:,1]-.075)**2+torch.relu(J_(d,D,'foot_'+q)[:,1]-.09)**2) for q in S2))
    # the attacker lies on the mat: shoulder blades always, the hips until the bridge
    t([60,60,60,60,60,60,50],(lm(a,A,'backhi')[:,1]-val([.004,.004,.004,.004,.004,.006,.012]))**2); t([40,40,30,30,20,16,10],(lm(a,A,'backlo')[:,1]-val([.02,.035,.03,.02,.05,.10,.17]))**2); t([12]*7,(lm(a,A,'occ')[:,1]-val([.07,.06,.05,.05,.05,.05,.04]))**2)
    # head looks at the opponent
    t([.15]*7,toward(dirv(a,A,'head',[0,0,1.]),J_(d,D,'head')-J_(a,A,'head'))); t([.12,.12,.1,.1,.05,0,0],toward(dirv(d,D,'head',[0,0,1.]),J_(a,A,'head')-J_(d,D,'head')))
    c=0
    for q in S2: c=c+.25*(p['A'][f'curl_{q}']-1.25)**2+.25*(p['A'][f'thumb_{q}']-.8)**2+.1*(p['D'][f'thumb_{q}']-.4)**2
    c=c+.2*(p['D']['curl_l']-val([.35,.35,.5,.5,.5,.4,.25]))**2+.2*(p['D']['curl_r']-val([.35,.9,1.2,1.2,1.2,1.2,.8]))**2; t([1]*7,c)
    return T
KT=None   # interpolation matrix keys->frames
def val(x):
    x=torch.tensor(x,dtype=torch.float32); return x if KT is None else KT@x
def goals2(G,p,gm=True):
    L=0
    for w,v in table(G,p): L=L+val(w)*v
    return L
GW2=[.35,.45,.6,.6,.6,.3,.25]
if __name__=='__main__':
    t0=time.time(); p=loadp('k2.pt'); g1=gmloss(GF,GW2); f=lambda G,p:goals2(G,p)+g1(G,p,skip=SKIP)
    p=solve(p,f,900,lr=.04,wcol=6,selfw=6); p=solve(p,f,900,lr=.015,wcol=80,selfw=40); save(p,'k3.pt'); dump(p,'k3.npz'); print(time.time()-t0)
    G={c:BD[c].fk(p[c]) for c in p}; r=[(i,[round(float(x),2) for x in val(w)*v]) for i,(w,v) in enumerate(table(G,p))]
    for i,x in r:
        if max(x)>.08: print(i,x)
