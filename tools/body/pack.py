import re,gzip,json,sys
from model import *
from scipy.spatial import cKDTree as KD
z=np.load('bake.npz'); B={c:Body(c) for c in 'AD'}; buf=bytearray(); head={}
def add(name,a,dt,scale=None,tdelta=False,planes=False):
    a=np.asarray(a,float if scale else None)
    if scale: a=np.round(a/scale)
    a=a.astype(dt); sh=list(a.shape); 
    if tdelta: a=np.concatenate([a[:1],np.diff(a,axis=0)]).astype(dt)
    b=a.tobytes()
    if planes or (a.dtype.itemsize==2): x=np.frombuffer(b,np.uint8).reshape(-1,a.dtype.itemsize); b=x.T.tobytes()
    while len(buf)%4: buf.append(0)
    head[name]=dict(o=len(buf),s=sh,t=np.dtype(dt).name,**({'k':scale} if scale else {}),**({'d':1} if tdelta else {})); buf.extend(b); sizes.append((name,len(gzip.compress(b,9))))
sizes=[]; b=B['A']
meta=dict(names=b.names,parent=b.parent,fps=15)
EX={'A':[('blink',{'eye-left-closure':1,'eye-right-closure':1}),('effort',{'eyebrows-left-down':.8,'eyebrows-right-down':.8,'eye-left-slit':.5,'eye-right-slit':.5,'mouth-compression':.55,'nose-compression':.25}),('open',{'mouth-open':.45,'mouth-parling':.4})],
    'D':[('blink',{'eye-left-closure':1,'eye-right-closure':1}),('effort',{'eyebrows-left-down':.9,'eyebrows-right-down':.9,'eyebrows-left-inner-up':.35,'eyebrows-right-inner-up':.35,'eye-left-slit':.75,'eye-right-slit':.75,'mouth-retraction':.7,'nose-compression':.6,'neck-platysma':.8}),('open',{'mouth-open':.4,'mouth-parling':.6,'mouth-depression-retraction':.5})]}
for c in 'AD':
    b=B[c]; f=np.load(f'out/{c}.npz'); V=z[c+'/V']; nb=len(b.V); re_=-np.ones(len(b.fullV),int); re_[b.ids]=np.arange(nb)
    add(c+'.V',V,'int16',6e-5); add(c+'.F',b.F,'uint16'); vid=re_[f['body_VID']]; add(c+'.RF',f['body_F'],'uint16'); add(c+'.vid',vid,'uint16'); add(c+'.uv',f['body_UV'],'uint16',1/65535)
    add(c+'.bi',z[c+'/bi'],'uint8'); add(c+'.bw',z[c+'/bw'],'uint8'); add(c+'.J',b.J,'float32')
    for k in('rash','low','hair'): add(f'{c}.{k}',z[f'{c}/{k}'],'int8',1/127)
    for cl in('main','knees','hips','thumb'):
        add(f'{c}.{cl}.q',z[f'{c}/{cl}_q'],'int16',1/32767,True); add(f'{c}.{cl}.r',z[f'{c}/{cl}_r'],'float32'); add(f'{c}.{cl}.dk',z[f'{c}/{cl}_dk'],'uint16'); add(f'{c}.{cl}.d',z[f'{c}/{cl}_d'],'int16',1e-4,True)
    add(c+'.ball.c',b.sc,'float32'); add(c+'.ball.r',b.sr,'float32'); add(c+'.ball.b',b.sw.argmax(1),'uint8')
    E=[]; 
    for n,d in EX[c]: E.append(sum(w*Y(f['ex_'+k])[b.ids] for k,w in d.items()))
    E=np.stack(E); on=np.where(np.abs(E).max((0,2))>1e-4)[0]; add(c+'.exi',on,'uint16'); add(c+'.ex',E[:,on],'int16',2e-5); meta['ex']=[n for n,_ in EX[c]]
    tr=KD(b.V); parts=[p for p in('brow','lash') if p+'_V' in f.files]
    for p in parts:
        X=Y(f[p+'_V']); vi=f[p+'_VID']; add(f'{c}.{p}.V',X[vi],'int16',6e-5); add(f'{c}.{p}.F',f[p+'_F'],'uint16'); add(f'{c}.{p}.uv',np.clip(f[p+'_UV'],0,1),'uint16',1/65535); d,j=tr.query(X[vi],k=3); w=1/(d+1e-4); w/=w.sum(1,keepdims=True); add(f'{c}.{p}.n',j,'uint16'); add(f'{c}.{p}.w',w,'uint8',1/255)
    X=Y(f['eyes_V']); vi=f['eyes_VID']
    add(c+'.eyes.V',X[vi],'int16',6e-5); add(c+'.eyes.F',f['eyes_F'],'uint16'); add(c+'.eyes.uv',np.clip(f['eyes_UV'],0,1),'uint16',1/65535)
    meta[c]=dict(eyes=[X[X[:,0]>0].mean(0).tolist(),X[X[:,0]<0].mean(0).tolist()])
    # anatomical skeleton
    s=np.load(f'out/{c}_sk.npz'); W=s['W']; o=np.argsort(-W,1)[:,:2]; w=np.take_along_axis(W,o,1); w/=w.sum(1,keepdims=True)
    add(c+'.sk.V',s['V'],'int16',6e-5); add(c+'.sk.bi',o,'uint8'); add(c+'.sk.bw',w,'uint8',1/255)
    if c=='A': add('sk.F',s['F'],'uint16'); add('sk.g',s['G'],'uint8')
add('D.su',z['D/su'],'uint16'); add('D.SF',z['D/SF'],'uint16'); add('D.sh',z['D/sh'],'uint8',1/255)
# landmarks: nearest body vertex
sys.argv=[sys.argv[0],'none',*sys.argv[1:]]
from fit2 import *  # noqa
for c in 'AD':
    bb=BD[c]; tr=KD(bb.V); meta[c]['lm']={k:[bb.idx[v[0]],[round(float(x),5) for x in v[1]]] for k,v in bb.lm.items()}; meta[c]['ax']={k:(v.tolist() if hasattr(v,'tolist') else v) for k,v in bb.ax.items()}
meta['arrays']=head; h=json.dumps(meta,separators=(',',':')).encode(); raw=len(h).to_bytes(4,'little')+h+b'\0'*((-len(h))%4); raw+=bytes(buf); g=gzip.compress(raw,9); open(sys.argv[2]+'/src/data/fight.bin','wb').write(g)
print('raw %.2f MB gz %.2f MB'%(len(raw)/1e6,len(g)/1e6)); print(sorted(sizes,key=lambda x:-x[1])[:14])
