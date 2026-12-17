"""The body with real hands: every finger has its own joints. Collisions are measured on the skin itself."""
import re
import torch, numpy as np
torch.set_default_device('cuda' if torch.cuda.is_available() else 'cpu')
import model
from model import *
FING = ('index', 'middle', 'ring', 'pinky')
d2r = np.pi / 180
nrm = lambda v: v / np.linalg.norm(v)
N = torch.nn.functional.normalize
HANDRE = re.compile('hand|index|middle|ring|pinky|thumb')


class Body2(Body):
    SC = [f'{k}_{q}' for q in S2 for k in ('knee', 'kneetw', 'elbow', 'pron', 'ball')] + [f'{f}_{k}_{q}' for q in S2 for f in FING for k in ('mcp', 'pip', 'sp')] + [f'thumb_{k}_{q}' for q in S2 for k in ('a', 'b', 'c', 'mp', 'ip')]

    def setup(s):
        BI = {k: i for i, k in enumerate(s.BALL)}; SI = {k: i for i, k in enumerate(s.SC)}; s.BI, s.SI = BI, SI; nb = len(s.BALL); ent = []; s.loc = {}
        def add(*pairs): ent.append(pairs); return nb + len(ent) - 1
        for k in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head'): s.loc[k] = BI[k]
        s.kn2 = {}
        for q in S2:
            s.loc['clavicle_' + q] = BI['clavicle_' + q]; s.loc['hand_' + q] = BI['wrist_' + q]; s.loc['foot_' + q] = BI['foot_' + q]
            s.loc['calf_' + q] = add(('knee_' + q, s.ax['kn_' + q])); s.kn2[q] = add(('kneetw_' + q, s.ax['th_' + q])); s.loc['lowerarm_' + q] = add(('elbow_' + q, s.ax['el_' + q]))
            s.loc['fa1_' + q] = s.loc['fa2_' + q] = add(('pron_' + q, s.ax['fa_' + q] * .5)); s.loc['ball_' + q] = add(('ball_' + q, np.array([-1., 0, 0])))
            pn, rd, fd = s.ax['pn_' + q], s.ax['rd_' + q], s.ax['fd_' + q]
            for k, f in enumerate(FING):
                J1, J2, J3, T3 = s.H[f'{f}_01_{q}'], s.H[f'{f}_02_{q}'], s.H[f'{f}_03_{q}'], s.Tl[f'{f}_03_{q}']; fl = lambda a, b: nrm(np.cross(nrm(b - a), pn))
                s.loc[f'{f}_01_{q}'] = add((f'{f}_mcp_{q}', fl(J1, J2)), (f'{f}_sp_{q}', nrm(np.cross(fd, rd)))); s.loc[f'{f}_02_{q}'] = add((f'{f}_pip_{q}', fl(J1, J2))); s.loc[f'{f}_03_{q}'] = add((f'{f}_pip_{q}', fl(J1, J2) * .62))
            a, b, c, e = s.H['thumb_01_' + q], s.H['thumb_02_' + q], s.H['thumb_03_' + q], s.Tl['thumb_03_' + q]; td = nrm(c - a); bend = nrm(np.cross(td, nrm(-rd + pn * .35))); opp = fd; out_ = nrm(np.cross(td, pn))
            s.ax['thopp_' + q] = opp; s.loc['thumb_01_' + q] = add(('thumb_a_' + q, opp), ('thumb_b_' + q, out_), ('thumb_c_' + q, nrm(np.cross(opp, out_)))); s.loc['thumb_02_' + q] = add(('thumb_mp_' + q, bend)); s.loc['thumb_03_' + q] = add(('thumb_ip_' + q, bend))
        M = np.zeros((len(ent), 3, len(s.SC)))
        for i, ps in enumerate(ent):
            for k, v in ps: M[i, :, SI[k]] += v
        s.entM = torch.tensor(M, dtype=torch.float32); n0 = nb + len(ent)
        s.twI = torch.tensor([BI[f'{j}_{q}'] for j in ('shoulder', 'hip') for q in S2]); s.twA = torch.tensor(np.array([s.ax[f'{x}_{q}'] for x in ('ua', 'th') for q in S2]), dtype=torch.float32)
        for i, (x0, b) in enumerate((('ua0', 'upperarm'), ('th0', 'thigh'))):
            for h, q in enumerate(S2): s.loc[f'{x0}_{q}'] = n0 + i * 2 + h; s.loc[f'{b}_{q}'] = n0 + 4 + i * 2 + h
        s.kI = torch.tensor([s.loc['calf_' + q] for q in S2]); s.kJ = torch.tensor([s.kn2[q] for q in S2])
        for h, q in enumerate(S2): s.loc['calf_' + q] = n0 + 8 + h
        s.bank = torch.tensor([s.loc[k] for k in s.names]); dep = []
        for i in range(len(s.names)): dep.append(0 if s.parent[i] < 0 else dep[s.parent[i]] + 1)
        seq = [i for i in range(len(dep)) if dep[i] == 0]; prev = {k: n for n, k in enumerate(seq)}; s.lv = []
        for d in range(1, max(dep) + 1):
            ids = [i for i in range(len(dep)) if dep[i] == d]; pa = [s.parent[i] for i in ids]; s.lv.append((torch.tensor(ids), torch.tensor([prev[x] for x in pa]), s.tJ[ids] - s.tJ[pa])); prev = {k: n for n, k in enumerate(ids)}; seq += ids
        inv = [0] * len(seq)
        for n, k in enumerate(seq): inv[k] = n
        s.inv = torch.tensor(inv)

    def fk(s, p):
        if not hasattr(s, 'bank'): s.setup()
        if 'sc' not in p: p = s.pack(p)
        ang = torch.einsum('tc,exc->tex', p['sc'], s.entM); R = aa(torch.cat([p['ball'], ang], 1))
        Rt = R[:, s.twI]; v = torch.stack([Rt[..., 2, 1] - Rt[..., 1, 2], Rt[..., 0, 2] - Rt[..., 2, 0], Rt[..., 1, 0] - Rt[..., 0, 1]], -1); tr = Rt.diagonal(dim1=-2, dim2=-1).sum(-1)
        tw = 2 * torch.atan2((v * s.twA).sum(-1), (1 + tr).clamp(min=1e-3)); h = aa(-.5 * tw[..., None] * s.twA); kn = R[:, s.kI] @ R[:, s.kJ]
        L = torch.cat([R, Rt @ h, h.transpose(-1, -2), kn], 1)[:, s.bank]; r = L[:, :1]; t = (s.tJ[0] + p['root'])[:, None]; Rs = [r]; ts = [t]
        for ids, pa, off in s.lv: rp = r[:, pa]; t = t[:, pa] + (rp @ off[None, ..., None])[..., 0]; r = rp @ L[:, ids]; Rs.append(r); ts.append(t)
        return torch.cat(Rs, 1)[:, s.inv], torch.cat(ts, 1)[:, s.inv]

    def zero(s, T):
        p = {k: torch.zeros(T, 3) for k in s.BALL}; p['root'] = torch.zeros(T, 3); p.update({k: torch.zeros(T) for k in s.SC}); return p

    def upgrade(s, p):  # old parameters: one number for all fingers
        T = p['root'].shape[0]; o = s.zero(T)
        for k in o:
            if k in p: o[k] = p[k].clone()
        for q in S2:
            for f in FING: o[f'{f}_mcp_{q}'] = p['curl_' + q].clamp(0, 1.2) * .7; o[f'{f}_pip_{q}'] = p['curl_' + q].clamp(0, 1.2) * .8
        return o

    def limtab2(s):
        z = lambda: np.zeros((len(s.BALL), 3)); lo, hi, w, l2 = z() - 9999, z() + 9999, z(), z()
        for i, k in enumerate(s.BALL):
            sg = 1 if k.endswith('_l') else -1
            if k in ('spine_01', 'spine_02', 'spine_03'): lo[i] = -20; hi[i] = 20; w[i] = 4; l2[i] = .06
            elif k in ('neck_01', 'head'): lo[i] = -32; hi[i] = 32; w[i] = 4; l2[i] = .05
            elif k[:4] == 'clav': lo[i] = -22; hi[i] = 22; w[i] = 4; l2[i] = .05
            elif k[:4] == 'wris': lo[i] = -55; hi[i] = 55; w[i] = 4; l2[i] = .06
            elif k[:4] == 'foot': lo[i] = -38; hi[i] = 38; w[i] = 3; l2[i] = .02
            elif k[:3] == 'hip': a = sorted((-45 * sg, 70 * sg)); c = sorted((-35 * sg, 62 * sg)); lo[i] = [-128, a[0], c[0]]; hi[i] = [25, a[1], c[1]]; w[i] = [4, 3, 3]
            elif k[:4] == 'shou': l2[i] = .01
        sl, sh, sw, sr, s2 = [], [], [], [], []
        for k in s.SC:
            b = k[:-2]; e0 = s.ax['el0_' + k[-1]] / d2r
            a = dict(knee=(-2, 150, 8, 0, 0), kneetw=(-12, 12, 3, 0, 0), elbow=(-2 - e0, 148 - e0, 8, 0, 0), pron=(-85, 75, 3, 0, .004), ball=(-20, 50, 1, 0, .01), thumb_a=(-40, 45, 5, 0, .05), thumb_b=(-40, 40, 5, 0, .05), thumb_c=(-30, 30, 5, 0, .08), thumb_mp=(-12, 55, 5, 10, .05), thumb_ip=(-12, 72, 5, 14, .05)).get(b)
            if a is None: a = {'mcp': (-14, 88, 6, 22, .035), 'pip': (-2, 104, 6, 30, .035), 'sp': (-12, 12, 6, 0, .3)}[b.split('_')[1]]
            sl.append(a[0]); sh.append(a[1]); sw.append(a[2]); sr.append(a[3]); s2.append(a[4])
        T = lambda x, f=d2r: torch.tensor(np.array(x, float) * f, dtype=torch.float32); s.lt2 = (T(lo), T(hi), T(w, 1), T(l2, 1), T(sl), T(sh), T(sw, 1), T(sr), T(s2, 1), [s.BALL.index('shoulder_l'), s.BALL.index('shoulder_r')])
        # neighbours of a finger bend alike
        s.fi = torch.tensor([[s.SI[f'{f}_{k}_{q}'] for f in FING] for q in S2 for k in ('mcp', 'pip')])

    def limits(s, p):
        if not hasattr(s, 'lt2'): s.fk({k: v[:1] for k, v in p.items()}); s.limtab2()
        lo, hi, w, l2, sl, sh, sw, sr, s2, si = s.lt2; B, c = p['ball'], p['sc']; lm = lambda x, a, b: torch.relu(a - x) ** 2 + torch.relu(x - b) ** 2; f = c[:, s.fi]
        return (w * lm(B, lo, hi) + l2 * B * B).sum((1, 2)) + (sw * lm(c, sl, sh) + s2 * (c - sr) ** 2).sum(1) + 3 * (torch.relu(B[:, si].norm(dim=-1) - 125 * d2r) ** 2).sum(1) + .12 * ((f[..., 1:] - f[..., :-1]) ** 2).sum((1, 2))

    def skinset(s, seed=5, hand=1, rest=3):
        """points of the skin used for contact: fingers densely, the rest thinner"""
        dom = s.W.argmax(1); s.isH = np.array([bool(HANDRE.match(n)) for n in s.names])[dom]; r = np.random.default_rng(seed); keep = np.where(s.isH, r.random(len(dom)) < 1 / hand, r.random(len(dom)) < 1 / rest); ids = np.where(keep)[0]
        o = np.argsort(-s.W[ids], 1)[:, :4]; w = np.take_along_axis(s.W[ids], o, 1); w /= w.sum(1, keepdims=True)
        s.ci = ids; s.cB = torch.tensor(o); s.cW = torch.tensor(w, dtype=torch.float32); s.cV = torch.tensor(s.V[ids], dtype=torch.float32); s.cN = torch.tensor(s.N[ids], dtype=torch.float32); s.cH = torch.tensor(s.isH[ids]); s.cdom = dom[ids]
        sd = np.array([s.names[i] for i in s.cdom]); s.cg = {}
        for q in S2:
            s.cg['fore_' + q] = torch.tensor([bool(re.match('lowerarm|fa', n)) and n[-1] == q for n in sd]); s.cg['upper_' + q] = torch.tensor([bool(re.match('upperarm|ua0|lowerarm', n)) and n[-1] == q for n in sd])
        s.cg['neck'] = torch.tensor([bool(re.match('neck|head|spine_03', n)) for n in sd]); s.cg['trunk'] = torch.tensor([bool(re.match('spine|pelvis|thigh|th0', n)) for n in sd])
        # which pairs of one body can touch: far apart in the rest pose and not neighbours
        g = lambda k: 'hand' + k[-2:] if re.match('hand', k) else re.sub('ua0', 'upperarm', re.sub('th0', 'thigh', re.sub(r'fa\d', 'lowerarm', k))); gi = [g(k) for k in s.names]; par = {gi[i]: gi[p] for i, p in enumerate(s.parent) if p >= 0 and gi[p] != gi[i]}; tr = {'pelvis', 'spine_01', 'spine_02', 'spine_03'}
        def adj(x, y):
            if x == y or par.get(x) == y or par.get(y) == x or (x in tr and y in tr): return True
            if par.get(par.get(x)) == y or par.get(par.get(y)) == x: return not (x[:5] in ('lower', 'calf_') or y[:5] in ('lower', 'calf_'))
            return {x[:5], y[:5]} <= {'clavi', 'neck_', 'spine', 'head', 'upper'}
        n = len(s.names); s.cA = torch.tensor(np.array([[not adj(gi[i], gi[j]) for j in range(n)] for i in range(n)])); s.cD = torch.tensor(s.cdom); return s

    def skin2(s, G, idx=None):
        R, t = G; B, W, V, Nn = (s.cB, s.cW, s.cV, s.cN) if idx is None else (s.cB[idx], s.cW[idx], s.cV[idx], s.cN[idx]); off = t - (R @ s.tJ[None, ..., None])[..., 0]
        Rw = (R[:, B] * W[None, ..., None, None]).sum(2); tw = (off[:, B] * W[None, ..., None]).sum(2); return (Rw @ V[None, ..., None])[..., 0] + tw, N((Rw @ Nn[None, ..., None])[..., 0], dim=-1)


def near(P, Q, ban=None, chunk=6):
    """for every point of P the closest point of Q, no gradient"""
    o = []
    with torch.no_grad():
        for i in range(0, len(P), chunk):
            d = torch.cdist(P[i:i + chunk], Q[i:i + chunk])
            if ban is not None: d = d + ban
            o.append(d.min(2))
    return torch.cat([x.values for x in o]), torch.cat([x.indices for x in o])


def touch(Pa, Na, Pb, Nb, ma, reach=.075, ban=None):
    """signed distance from the points Pa to the skin b; returns the depth under the margin ma"""
    d, j = near(Pa, Pb, ban); g = j[..., None].expand(-1, -1, 3); q, n = torch.gather(Pb, 1, g), torch.gather(Nb, 1, g); sd = ((Pa - q) * n).sum(-1); face = ((Na * n).sum(-1) < .35) | (d < .012); ok = (d < reach) & face
    return torch.relu(ma - sd) * ok, sd, d
