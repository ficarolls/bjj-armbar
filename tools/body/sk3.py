from model import *
import re
z=np.load('out/anat.npz'); names=sorted({k[:-2] for k in z.files}); VV={n:Y(z[n+'|V']) for n in names}; n_=lambda v:v/np.linalg.norm(v)
def frame(a,b,x):  # origin a, long axis a->b, side hint x
    y=n_(b-a); x=n_(x-y*(x@y)); return np.stack([x,y,np.cross(x,y)],1)
def ends(v): # ends of a bone along its longest axis
    c=v.mean(0); u=np.linalg.svd(v-c,full_matrices=False)[2][0]; t=(v-c)@u; return v[t>t.max()-.12*np.ptp(t)].mean(0),v[t<t.min()+.12*np.ptp(t)].mean(0)
W2={'first':'thumb','second':'index','third':'middle','fourth':'ring','fifth':'pinky'}
for c in('A','D'):
    b=Body(c); H,T=b.H,b.Tl; oV=[];oF=[];oW=[];tag=[]; idx=b.idx
    def put(n,v,w): 
        F=z[n+'|F']; oF.append(F+sum(len(x) for x in oV)); oV.append(v); ww=np.zeros((len(v),len(b.names)),np.float32)
        for k,x in w.items(): ww[:,idx[k]]+=x
        oW.append(ww/ww.sum(1,keepdims=True)); m=0
        if re.match('Humerus',n): m=1
        elif re.match('Radius',n): m=2
        elif re.match('Ulna\\.',n): m=3
        elif 'igament' in n: m=4 if 'Ulnar' in n else 5
        tag.append(np.full(len(v),m+(10 if n.endswith('.l') else 0)))
    def xf(v,a0,b0,x0,a1,b1,x1,s=None):
        R0,R1=frame(a0,b0,x0),frame(a1,b1,x1); L=np.linalg.norm(b1-a1)/np.linalg.norm(b0-a0); s=L if s is None else s; q=(v-a0)@R0; q=q*np.array([s,L,s]); return a1+q@R1.T
    done=set()
    for q in S2:
        sg=1 if q=='l' else -1; X=np.array([1.,0,0])
        hu=VV[f'Humerus.{q}']; top=hu[hu[:,1]>hu[:,1].max()-.045]; med=top[top[:,0]*sg<np.percentile(top[:,0]*sg,45)]; S0=med.mean(0)
        bot=hu[hu[:,1]<hu[:,1].min()+.022]; E0=(bot.max(0)+bot.min(0))/2; hx=n_(bot[(bot[:,0]*sg).argmax()]-bot[(bot[:,0]*sg).argmin()])*1.0   # medial->lateral
        ra=VV[f'Radius.{q}'];ul=VV[f'Ulna.{q}']; low=np.concatenate([ra,ul]); low=low[low[:,1]<low[:,1].min()+.02]; W0=(low.max(0)+low.min(0))/2
        # rig: lateral side of the elbow. hinge axis el=ua x fa; forearm flexes forward, so lateral = sg*(up x forward)
        ua,fa,el=b.ax['ua_'+q],b.ax['fa_'+q],b.ax['el_'+q]; lat=-el if (np.cross(ua,-el)@np.cross(el,ua))*0==0 and False else el
        fwd=np.cross(el,ua)     # direction the forearm flexes to
        # anatomy: with the arm down (-y), forward +z, lateral = sg*x. cross(lateral*sg, down)= ? keep handedness: lateral = sg*cross(-ua,fwd)
        lat=sg*np.cross(-ua,fwd)
        mk=lambda v:xf(v,S0,E0,hx,H['upperarm_'+q],H['lowerarm_'+q],lat,.96)
        put(f'Humerus.{q}',mk(hu),{'upperarm_'+q:1})
        s2=.96; fx=lambda v:xf(v,E0,W0,hx,H['lowerarm_'+q],H['hand_'+q],lat,s2)
        put(f'Ulna.{q}',fx(ul),{'lowerarm_'+q:1})
        # radius: turn round the line radial head -> ulnar head until the wrist end is on the thumb side
        rv=fx(ra); uv=fx(ul); rh=rv[ra[:,1]>ra[:,1].max()-.02].mean(0); uh=uv[ul[:,1]<ul[:,1].min()+.02].mean(0); ax=n_(uh-rh); re0=rv[ra[:,1]<ra[:,1].min()+.02].mean(0)
        th=b.ax['rd_'+q]; best=max(np.linspace(-np.pi,np.pi,181),key=lambda a:(( _r:=torch.linalg.matrix_exp(skew(torch.tensor(ax*a))).numpy())@(re0-uh))@th-.0*abs(a)); Rr=torch.linalg.matrix_exp(skew(torch.tensor(ax*best))).numpy()
        rv=(rv-rh)@Rr.T+rh; t=np.clip((rv-H['lowerarm_'+q])@fa/np.linalg.norm(H['hand_'+q]-H['lowerarm_'+q]),0,1); t=np.clip((t-.05)/.8,0,1)
        put(f'Radius.{q}',rv,{'lowerarm_'+q:(1-t)**1.0*.0+(t<.5)*(1-2*t),'fa1_'+q:1-abs(2*t-1),'fa2_'+q:np.clip(2*t-1,0,1)})
        print(c,q,'radius turn',round(np.degrees(best)))
        for L in('Ulnar collateral ligament.','Radial collateral ligament.','Annular ligament of radius.'):
            v=VV[L+q]; hv,fv=mk(v),fx(v); t=np.clip((E0[1]+.008-v[:,1])/.016+.5,0,1) if 'Annular' not in L else np.ones(len(v)); put(L+q,hv*(1-t)[:,None]+fv*t[:,None],{'upperarm_'+q:1-t+1e-6,'lowerarm_'+q:t+1e-6})
        # hand
        mc=VV[f'Third metacarpal bone.{q}']; M0=mc[mc[:,1]<mc[:,1].min()+.008].mean(0); i0=VV[f'Second metacarpal bone.{q}'].mean(0)-VV[f'Fifth metacarpal bone.{q}'].mean(0)
        hd=lambda v:xf(v,W0,M0,i0,H['hand_'+q]+b.ax['pn_'+q]*-.004,H['middle_01_'+q]-b.ax['pn_'+q]*.004,b.ax['rd_'+q],.95)
        for n in names:
            if not n.endswith('.'+q): continue
            if re.search('metacarpal|Capitate|Hamate|Lunate|Pisiform|Scaphoid|Trape|Triq',n): 
                if 'First metacarpal' in n:
                    e1,e2=ends(VV[n]); e1,e2=(e1,e2) if np.linalg.norm(e1-W0)<np.linalg.norm(e2-W0) else (e2,e1); put(n,xf(VV[n],e1,e2,i0,H['thumb_01_'+q],H['thumb_02_'+q],b.ax['rd_'+q],.95),{'thumb_01_'+q:1})
                else: put(n,hd(VV[n]),{'hand_'+q:1})
            m=re.match(r'(Proximal|Middle|Distal) phalanx of (\w+) finger of hand',n)
            if m:
                f=W2[m[2]]; i={'Proximal':1,'Middle':2,'Distal':3}[m[1]]
                if f=='thumb': i={1:2,3:3}[i]
                e1,e2=ends(VV[n]); e1,e2=(e1,e2) if np.linalg.norm(e1-W0)<np.linalg.norm(e2-W0) else (e2,e1); k=f'{f}_0{i}_{q}'; a1,b1=H[k],T[k]; 
                if i==3: b1=a1+(b1-a1)*.8
                put(n,xf(VV[n],e1,e2,i0,a1,b1,b.ax['rd_'+q],.95),{k:1})
        # leg
        fe=VV[f'Femur.{q}']; top=fe[fe[:,1]>fe[:,1].max()-.06]; hip0=top[top[:,0]*sg<np.percentile(top[:,0]*sg,35)].mean(0); kn=fe[fe[:,1]<fe[:,1].min()+.03]; K0=(kn.max(0)+kn.min(0))/2
        ti=VV[f'Tibia.{q}']; an=ti[ti[:,1]<ti[:,1].min()+.02]; A0=(an.max(0)+an.min(0))/2
        kx=b.ax['kn_'+q]
        put(f'Femur.{q}',xf(fe,hip0,K0,X,H['thigh_'+q],H['calf_'+q],kx,1.0),{'thigh_'+q:1}); put(f'Patella.{q}',xf(VV[f'Patella.{q}'],hip0,K0,X,H['thigh_'+q],H['calf_'+q],kx,1.0),{'thigh_'+q:.5,'calf_'+q:.5})
        for n in('Tibia','Fibula'): put(f'{n}.{q}',xf(VV[f'{n}.{q}'],K0,A0,X,H['calf_'+q],H['foot_'+q],kx,1.0),{'calf_'+q:1})
        ft=[n for n in names if n.endswith('.'+q) and re.search('foot|metatarsal|Calcaneus|Talus|Cuboid|Navicular|cuneiform',n)]; allf=np.concatenate([VV[n] for n in ft]); my=b.V[(b.V[:,1]<.13)&(b.V[:,0]*sg>0)]
        lo0,hi0=allf.min(0),allf.max(0); lo1,hi1=my.min(0),my.max(0); m=.010; hi1=np.array([hi1[0],lo1[1]+(hi0[1]-lo0[1])*1.05,hi1[2]])
        for n in ft: v=(VV[n]-lo0)/(hi0-lo0)*(hi1-lo1-2*m)+lo1+m; put(n,v,{('ball_' if 'phalanx' in n else 'foot_')+q:1})
    # trunk: a map by height between landmarks, then smooth weights along the spine
    hip0=np.mean([VV[f'Femur.{q}'][VV[f'Femur.{q}'][:,1]>VV[f'Femur.{q}'][:,1].max()-.03].mean(0) for q in S2],0); hip1=(H['thigh_l']+H['thigh_r'])/2
    c7=VV['Vertebra C7'].mean(0); at_=VV['Atlas (C1)'].mean(0); 
    ys0=[hip0[1],c7[1],at_[1]]; ys1=[hip1[1],H['neck_01'][1]-.005,H['head'][1]+.012]
    zc0=[hip0[2],VV['Vertebra T1'].mean(0)[2],at_[2]]; zc1=[hip1[2]-.012,H['neck_01'][2]-.006,H['head'][2]-.012]
    sw=np.linalg.norm(H['upperarm_l']-H['upperarm_r'])/ .318
    def tr(v): 
        y=np.interp(v[:,1],ys0,ys1,left=None); y=np.where(v[:,1]<ys0[0],ys1[0]+(v[:,1]-ys0[0]),np.where(v[:,1]>ys0[2],ys1[2]+(v[:,1]-ys0[2]),y)); dz=np.interp(v[:,1],ys0,np.array(zc1)-np.array(zc0)); u=np.clip((v[:,1]-ys0[0])/(c7[1]-ys0[0]),0,1)
        sx=1+(min(sw,1.12)-1)*np.clip(u*2,0,1)*(v[:,1]<c7[1]); return np.stack([v[:,0]*sx,y,v[:,2]+dz],1)
    js=[H[k][1] for k in('pelvis','spine_01','spine_02','spine_03','neck_01','head')]; kn=('pelvis','spine_01','spine_02','spine_03','neck_01','head')
    mid=[-9]+[js[i] for i in range(1,6)]; 
    def wt(y,blend=.03):
        w={}; e=[1/(1+np.exp(-(y-js[i])/blend*3)) for i in range(1,6)]; prev=np.ones_like(y)
        for i,k in enumerate(kn): hi=e[i] if i<5 else np.zeros_like(y); w[k]=np.clip(prev-hi,0,1); prev=hi
        return w
    for n in names:
        if re.search(r'Humerus|Radius|Ulna|igament|metacarpal|phalanx|Capitate|Hamate|Lunate|Pisiform|Scaphoid|Trape|Triq|Femur|Patella|Tibia|Fibula|metatarsal|Calcaneus|Talus|Cuboid|Navicular|cuneiform|foot',n): continue
        v=tr(VV[n]); 
        if re.search('Hip bone|Sacrum|Coccyx',n): w={'pelvis':1}
        elif re.search('Verteb|Atlas|Axis',n): m=np.full(len(v),v[:,1].mean()); w=wt(m)
        elif re.search(r'[Rr]ib|stern|Xiph',n): w=wt(np.maximum(v[:,1],H['spine_02'][1]+.02),.03); w={k:x for k,x in w.items() if k.startswith('spine')}
        elif re.search('Clavicle|Scapula',n):
            q=n[-1]; sg=1 if q=='l' else -1; v=v.copy(); tgt=H['upperarm_'+q]; gl=tr(VV[f'Humerus.{q}'][VV[f'Humerus.{q}'][:,1]>VV[f'Humerus.{q}'][:,1].max()-.045])
            gl=gl[gl[:,0]*sg<np.percentile(gl[:,0]*sg,45)].mean(0); f=np.clip(v[:,0]*sg/abs(gl[0]),0,1.2)[:,None]; v=v+(tgt-gl)*f; w={'clavicle_'+q:1}
        else: w={'head':1}; v=(v-H['head'])*np.array([1.02,1.0,1.02])+H['head']
        put(n,v,w)
    V=np.concatenate(oV);F=np.concatenate(oF);Wt=np.concatenate(oW);G=np.concatenate(tag); np.savez_compressed(f'out/{c}_sk.npz',V=V.astype(np.float32),F=F,W=Wt,G=G)
    d,_=cKDTree(b.V).query(V); s=((V-b.V[_])*b.N[_]).sum(1); print(c,len(V),len(F),'outside',(s>.002).mean().round(3),s.max().round(3)); np.savez(f'sk_{c}.npz',A=V[None].astype(np.float32),AF=np.concatenate([F,F[:,2:]],1),D=b.V[None].astype(np.float32),DF=b.F)
