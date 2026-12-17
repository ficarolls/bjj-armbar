import numpy as np,re
J="LeftToe RightToe LeftHeel RightHeel LeftAnkle RightAnkle LeftKnee RightKnee LeftHip RightHip LeftShoulder RightShoulder LeftElbow RightElbow LeftWrist RightWrist LeftHand RightHand LeftFingers RightFingers Core Neck Head".split()
B="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
def dec(s):
    v=np.array([B.index(c) for c in s]).reshape(-1,2); x=(v[:,0]*62+v[:,1])/1000
    p=x.reshape(2,23,3); p=p.copy(); p[...,0]-=2; p[...,2]-=2; return p
def load(path):
    out=[];desc=[];pos=''; ln0=0
    def flush():
        if pos: out.append(dict(line=ln0,desc=desc,frames=np.stack([dec(pos[i:i+276]) for i in range(0,len(pos),276)])))
    for n,l in enumerate(open(path,encoding='utf8').read().split('\n'),1):
        if l.startswith('    '): pos+=l.strip()
        else:
            if pos: flush(); desc=[];pos='';ln0=n
            if not desc: ln0=n
            desc=desc+[l]
    flush(); return out
