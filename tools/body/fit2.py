"""Second solver: clear grips with real fingers, and no skin inside other skin. Stages: keys | seq | var"""
import sys, time
import terms as old, solve as osol
from body2 import *
A, D = (Body2(c).to().skinset() for c in 'AD'); BD = {'A': A, 'D': D}
for c, b in BD.items(): b.lm = dict(osol.BD[c].lm); b.ax['ext_r'] = -np.cross(b.ax['el_r'], b.ax['ua_r']); b.ax['ext_l'] = -np.cross(b.ax['el_l'], b.ax['ua_l'])
at, dirv, jt, lm, toward, GW, GMF, GJ, gmpts = osol.at, osol.dirv, osol.jt, osol.lm, old.toward, osol.GW, osol.GMF, osol.GJ, osol.gmpts
A.lm['flank_r'] = ('spine_01', max((v for v in A.V if abs(v[0] + .105) < .02 and abs(v[1] - A.H['spine_01'][1]) < .02), key=lambda v: v[2]))
for b in BD.values():
    dom = b.W.argmax(1)
    for q in S2:
        for f in FING + ('thumb',):
            k = f'{f}_03_{q}'; i = np.where(dom == b.idx[k])[0]; a, t = b.H[k], b.Tl[k]; dr = nrm(t - a); pn = b.ax['pn_' + q] if f != 'thumb' else nrm(-b.ax['rd_' + q] * .6 + b.ax['pn_' + q] * .8); side = nrm(pn - dr * (pn @ dr)); v = b.V[i]; u = (v - a) @ dr / np.linalg.norm(t - a); ok = (u > .45) & (u < .95); b.lm[f'pad_{f}_{q}'] = (k, v[ok][((v[ok] - a) @ side).argmax()])
UP = torch.tensor([0., 1., 0.]); FL = torch.tensor([1., 0, 1.])
KT = None
def val(x): x = torch.tensor(x, dtype=torch.float32); return x if KT is None else KT @ x
def n2(x, y, d): return ((x - y).norm(dim=-1) - d) ** 2

def kit(g, S, T):
    """S: posed contact points {'A': (P, N), 'D': (P, N)}; the terms go to the list T"""
    a, d = g['A'], g['D']; J = jt; t = lambda w, v: T.append((w, v)); surf = lambda c, k: S[c][0][:, BD[c].cg[k]]
    def close(x, Q): # distance of points x (T, n, 3) to a patch of skin
        with torch.no_grad(): j = torch.cdist(x, Q).argmin(2)
        return (x - torch.gather(Q, 1, j[..., None].expand(-1, -1, 3))).norm(dim=-1)
    def grasp(w, q, o0, o1, patch, u, tips=1.):
        x0, x1 = J(d, D, o0), J(d, D, o1); ax = N(x1 - x0, dim=-1); L = (x1 - x0).norm(dim=-1); u = val(u) if isinstance(u, list) else u; pal = lm(a, A, 'palm_' + q); s = ((pal - x0) * ax).sum(-1); v = x0 + ax * s[:, None] - pal; Q = surf('D', patch)
        pads = torch.stack([lm(a, A, f'pad_{f}_{q}') for f in FING + ('thumb',)], 1); c = close(torch.cat([pal[:, None], pads], 1), Q); rad = lambda y: N(y - x0 - ax * ((y - x0) * ax).sum(-1, keepdim=True), dim=-1); th, mi = rad(pads[:, 4]), rad(pads[:, 1])
        t(w, 70 * (c[:, 0] - .003) ** 2 + 45 * (s - u * L) ** 2 + .5 * toward(v, dirv(a, A, 'hand_' + q, A.ax['pn_' + q])) + .35 * (dirv(a, A, 'hand_' + q, A.ax['fd_' + q]) * ax).sum(-1) ** 2 + tips * (26 * ((c[:, 1:5] - .002) ** 2).sum(1) + 34 * (c[:, 5] - .002) ** 2 + .25 * torch.relu((th * mi).sum(-1) + .35) ** 2)); return v
    def plant(w, c, q, Q, y=None): # a flat hand: on a body (Q) or on the mat
        b = BD[c]; G = g[c]; pts = torch.stack([lm(G, b, 'palm_' + q)] + [lm(G, b, f'pad_{f}_{q}') for f in FING + ('thumb',)], 1)
        if Q is None: h = pts[..., 1] - (.004 if y is None else .004 + y[:, None]); t(w, 60 * h[:, 0] ** 2 + 22 * (h[:, 1:] ** 2).sum(1) + .6 * toward(dirv(G, b, 'hand_' + q, b.ax['pn_' + q]), -UP.expand(len(h), 3)))
        else: h = close(pts, Q) - .003; t(w, 60 * h[:, 0] ** 2 + 18 * (h[:, 1:] ** 2).sum(1))
    return t, surf, close, grasp, plant

def table(g, S, p):
    a, d = g['A'], g['D']; T = []; J = jt; t, surf, close, grasp, plant = kit(g, S, T)
    # ---- closed guard
    t([8, 8, 0, 0, 0, 0, 0], n2(J(a, A, 'foot_l'), J(a, A, 'foot_r'), .11)); fa = (J(a, A, 'foot_l') + J(a, A, 'foot_r')) / 2; t([10, 10, 0, 0, 0, 0, 0], n2(fa, lm(d, D, 'backlo') + torch.tensor([0, .03, 0.]), .13)); t([24, 10, 0, 0, 0, 0, 0], torch.relu(.18 - J(a, A, 'foot_l')[:, 1]) ** 2)
    t([14, 10, 0, 0, 0, 0, 0], (lm(d, D, 'crown')[:, 1] - val([1.12, .80, 0, 0, 0, 0, 0])) ** 2)
    # ---- his right hand: planted on the chest, then caught and kept there
    plant([1, 0, 0, 0, 0, 0, 0], 'D', 'r', surf('A', 'trunk')); t([12, 0, 0, 0, 0, 0, 0], n2(lm(d, D, 'palm_r'), lm(a, A, 'sternum') + torch.tensor([-.02, .0, 0]), .03))
    t([0, 14, 16, 16, 16, 16, 18], n2(J(d, D, 'hand_r'), lm(a, A, 'sternum'), val([.1, .12, .12, .12, .12, .125, .125])))
    # ---- his left hand: on your side, later on the mat, far from the other hands
    plant([1, 1, 1, 0, 0, 0, 0], 'D', 'l', surf('A', 'trunk')); t([12, 12, 10, 0, 0, 0, 0], n2(lm(d, D, 'palm_l'), lm(a, A, 'flank_r'), .03))
    plant([0, 0, 0, 3, 3, 3.5, 3.5], 'D', 'l', None, TAPY); sl, sr_ = J(d, D, 'upperarm_l'), J(d, D, 'upperarm_r'); lf = N((sl - sr_) * FL, dim=-1); fw = torch.stack([-lf[:, 2], lf[:, 1] * 0, lf[:, 0]], -1); fw = fw * torch.sign((fw * (J(d, D, 'head') - J(d, D, 'pelvis'))).sum(-1, keepdim=True)); t([0, 0, 0, 1, 1, .8, .8], (((lm(d, D, 'palm_l') - (sl + lf * .15 + fw * .12)) * FL) ** 2).sum(-1))
    # ---- your grips: the right hand owns the wrist, the left hand comes from behind the elbow
    grasp([1, 0, 0, 0, 0, 0, 0], 'r', 'lowerarm_l', 'hand_l', 'fore_l', .55); v = grasp([0, 1.2, 1.3, 1.3, 1.3, 1.4, 1.4], 'r', 'lowerarm_r', 'hand_r', 'fore_r', [.80, .86, .88, .88, .88, .90, .90])
    # the palm stays on one side of the wrist all the time: the inner side for the right hand, the outer side for the left one; the fingers go over the top
    vol, top = dirv(d, D, 'fa2_r', D.ax['pn_r']), dirv(d, D, 'fa2_r', D.ax['rd_r']); t([0, 1, 1, 1, 1, 1, 1], .9 * toward(-v, vol) + .4 * toward(dirv(a, A, 'hand_r', A.ax['fd_r']), top))
    v = grasp([.8, 0, 1.2, 1.2, 1.2, 0, 0], 'l', 'upperarm_r', 'lowerarm_r', 'upper_r', [.78, .8, .86, .86, .86, .86, .86], .5); t([.15, 0, .35, .35, .35, 0, 0], toward(v, -dirv(d, D, 'upperarm_r', D.ax['ext_r'])))
    v = grasp([0, 0, 0, 0, 0, 1.4, 1.4], 'l', 'lowerarm_r', 'hand_r', 'fore_r', .50); t([0, 0, 0, 0, 0, 1, 1], .9 * toward(-v, -vol) + .4 * toward(dirv(a, A, 'hand_l', A.ax['fd_l']), top))
    plant([0, 1.2, 0, 0, 0, 0, 0], 'A', 'l', surf('D', 'neck')); t([0, 16, 0, 0, 0, 0, 0], n2(lm(a, A, 'palm_l'), lm(d, D, 'nape') + dirv(d, D, 'neck_01', [0, .03, 0]), .01)); t([0, .5, 0, 0, 0, 0, 0], toward(dirv(a, A, 'hand_l', A.ax['pn_l']), J(d, D, 'neck_01') - lm(a, A, 'palm_l')))
    # ---- foot on the hip, the angle
    t([0, 0, 16, 0, 0, 0, 0], n2(lm(a, A, 'sole_l'), lm(d, D, 'hipbone_r'), .02)); t([0, 0, .4, 0, 0, 0, 0], toward(-dirv(a, A, 'foot_l', [0, 1., 0]), lm(d, D, 'backlo') - lm(d, D, 'hipbone_r'))); t([0, 0, 0, 6, 0, 0, 0], n2(lm(a, A, 'sole_l'), lm(d, D, 'hipbone_r'), .05))
    sa, sd = N((J(a, A, 'neck_01') - J(a, A, 'pelvis')) * FL, dim=-1), N((J(d, D, 'neck_01') - J(d, D, 'pelvis')) * FL, dim=-1); t([.6, .6, .8, 2.5, 3, 3.5, 3.5], ((sa * sd).sum(-1) - val([1, .97, .80, .25, .08, 0, 0])) ** 2)
    # ---- right leg over his back
    t([0, 0, 3, 8, 8, 9, 9], n2(lm(a, A, 'calfback_r'), lm(d, D, 'scap_l'), val([.1, .1, .12, .06, .06, .05, .05]))); t([0, 0, 0, 4, 4, 5, 5], n2(lm(a, A, 'heel_r'), lm(d, D, 'lat_l'), .18))
    # ---- hips glued to the elbow
    t([0, 0, 0, 14, 16, 34, 40], n2(J(d, D, 'lowerarm_r'), lm(a, A, 'pubis'), val([.1, .1, .1, .09, .08, .056, .056]))); t([0, 0, 0, 6, 8, 8, 8], n2(J(d, D, 'upperarm_r'), J(a, A, 'pelvis'), val([.1, .1, .1, .31, .29, .27, .27])))
    # ---- left leg: up, over the head, against the side of the neck
    # the leg crosses over the head and lands on the other side of it: the head stays outside the legs
    hc = at(d, D, 'head', D.H['head'] + np.array([0, .09, .02])); cr = N(hc - J(d, D, 'neck_01'), dim=-1); lh = J(d, D, 'upperarm_l') - J(d, D, 'upperarm_r'); lh = N(lh - cr * (lh * cr).sum(-1, keepdim=True), dim=-1); fc = torch.cross(lh, cr, dim=-1)
    def seg(x, y): u = (((hc - x) * (y - x)).sum(-1) / ((y - x) ** 2).sum(-1)).clamp(0, 1).detach()[:, None]; return x + (y - x) * u
    k_ = J(a, A, 'calf_l'); q1, q2 = seg(J(a, A, 'thigh_l'), k_), seg(k_, J(a, A, 'foot_l')); c1 = ((q1 - hc).norm(dim=-1) < (q2 - hc).norm(dim=-1)).float()[:, None]; leg = q1 * c1 + q2 * (1 - c1) - hc; loc = torch.stack([(leg * x).sum(-1) for x in (cr, lh, fc)], 1)
    t([0, 0, 0, 0, 9, 0, 0], ((loc - torch.tensor([.20, 0, .02])) ** 2).sum(-1)); t([0, 0, 0, 0, 0, 34, 34], ((loc - torch.tensor([-.06, .155, .04])) ** 2).sum(-1)); t([0, 0, 0, 0, 0, 6, 6], torch.relu(.12 - loc[:, 1]) * 4)
    t([0, 0, 0, 0, 0, 4, 4], n2(lm(a, A, 'heel_l'), lm(a, A, 'heel_r'), .22)); t([0, 0, 0, 0, 0, 26, 30], n2(lm(a, A, 'kneein_l'), lm(a, A, 'kneein_r'), .13))
    # ---- the arm: back of the elbow to your hips, thumb to the ceiling
    e = J(d, D, 'lowerarm_r'); t([0, 0, 0, .3, .6, 1.8, 2.2], toward(dirv(d, D, 'upperarm_r', D.ax['ext_r']), lm(a, A, 'pubis') - e)); rd = dirv(d, D, 'hand_r', D.ax['rd_r']); t([0, .35, .5, .6, .8, 1., 1.1], toward(rd, UP.expand_as(rd)))
    tb = lm(d, D, 'pad_thumb_r') - J(d, D, 'thumb_01_r'); t([0, .1, .15, .3, .45, .6, .6], toward(tb, rd)); t([0, 0, .4, 1.5, 1.5, 3, 6], (p['D']['elbow_r'] + D.ax['el0_r'] - val([80, 85, 75, 60, 45, 32, 0]) * d2r) ** 2)
    fist = sum((p['D'][f'{f}_mcp_r'] - 58 * d2r) ** 2 + (p['D'][f'{f}_pip_r'] - 74 * d2r) ** 2 for f in FING); t([0, .10, .14, .14, .14, .14, .14], fist)
    # ---- hips, knees, backs
    t([0, 0, 0, 0, 0, 14, 40], (J(a, A, 'pelvis')[:, 1] - val([0, 0, 0, 0, 0, .17, .30])) ** 2); t([1] * 7, sum(25 * (torch.relu(J(d, D, 'calf_' + q)[:, 1] - .075) ** 2 + torch.relu(J(d, D, 'foot_' + q)[:, 1] - .09) ** 2) for q in S2))
    t([60, 60, 60, 60, 60, 60, 50], (lm(a, A, 'backhi')[:, 1] - val([.006, .006, .006, .006, .006, .008, .012])) ** 2); t([40, 40, 30, 30, 20, 16, 10], (lm(a, A, 'backlo')[:, 1] - val([.02, .035, .03, .02, .05, .08, .20])) ** 2); t([12] * 7, (lm(a, A, 'occ')[:, 1] - val([.07, .06, .05, .05, .05, .05, .04])) ** 2)
    t([.15] * 7, toward(dirv(a, A, 'head', [0, 0, 1.]), J(d, D, 'head') - J(a, A, 'head'))); t([.12, .12, .1, .1, .05, 0, 0], toward(dirv(d, D, 'head', [0, 0, 1.]), J(a, A, 'head') - J(d, D, 'head')))
    return T
TAPY = None
def contact(S, ctr, sel, ks, nq=2300):
    """all collisions of the chosen frames: skin against skin, spheres for the deep ones, own body, the mat"""
    L = {}; mx = 0; m = {}
    for c, b in BD.items(): h = b.cH; m[c] = torch.where(h, .0012, -.0015); m[c][b.cg['trunk']] = -.0035
    for c, o in (('A', 'D'), ('D', 'A')):
        b, B = BD[c], BD[o]; j = torch.randperm(len(b.ci))[:nq]; f = len(b.ci) / nq; P, Nn = S[c]; x, sd, dd = touch(P[sel][:, j], Nn[sel][:, j], S[o][0][sel], S[o][1][sel], m[c][j]); w = torch.where(b.cH[j], 260., 420.); L['skin'] = L.get('skin', 0) + f * (w * x ** 2).sum(1).mean(); mx = max(mx, float((x - m[c][j]).max()))
        k = torch.randperm(len(b.ci))[:nq // 2]; x2, _, _ = touch(P[sel][:, k], Nn[sel][:, k], P[sel], Nn[sel], torch.where(b.cH[k], .0004, -.006), .05, ban=(~b.cA[b.cD[k]][:, b.cD]).float() * 9); L['own'] = L.get('own', 0) + len(b.ci) / (nq // 2) * (150 * x2 ** 2).sum(1).mean()
        L['mat'] = L.get('mat', 0) + 60 * (torch.relu(-.003 - P[..., 1]) ** 2).sum(1).mean()
        d = torch.cdist(P[sel][:, j], ctr[o][sel]); L['deep'] = L.get('deep', 0) + f * ks * (torch.relu(B.tsr[None, None] - .010 - d) ** 2).sum((1, 2)).mean()
    return L, mx
def run(p, goal, iters, lr, smooth=0., batch=None, prior=.02, log=200, hold=None, wskin=1., ks=60, free=None):
    Q = {c: {k: v.detach().clone().requires_grad_(True) for k, v in BD[c].pack(p[c]).items()} for c in p}; Q0 = {c: {k: v.detach().clone() for k, v in Q[c].items()} for c in Q}; opt = torch.optim.Adam([v for c in Q for v in Q[c].values()], lr=lr, betas=(.9, .98)); sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda i: (1 - .92 * i / iters) * min(1, (i + 1) / 25)); t0 = time.time(); T = len(p['A']['root'])
    for it in range(iters):
        G = {c: BD[c].fk(Q[c]) for c in Q}; P = {c: BD[c].unpack(Q[c]) for c in Q}; S = {c: BD[c].skin2(G[c]) for c in Q}; ctr = {c: BD[c].skin(G[c], BD[c].tsc, BD[c].tsw) for c in Q}; sel = torch.arange(T) if batch is None or batch >= T else torch.randperm(T)[:batch]
        L, mx = contact(S, ctr, sel, ks); L = {k: v * (wskin if k in ('skin', 'own') else 1) for k, v in L.items()}; L['goal'] = goal(G, S, P).mean(); L['lim'] = 2 * sum(BD[c].limits(Q[c]) for c in Q).mean(); L['prior'] = prior * sum(((Q[c]['ball'] - Q0[c]['ball']) ** 2).sum((1, 2)).mean() + ((Q[c]['root'] - Q0[c]['root']) ** 2).sum(1).mean() * 10 for c in Q)
        if smooth:
            s = 0
            for c in Q: g, R = G[c][1], G[c][0]; s = s + ((g[2:] - 2 * g[1:-1] + g[:-2]) ** 2).sum((1, 2)).mean() + .015 * ((R[2:] - 2 * R[1:-1] + R[:-2]) ** 2).sum((1, 2, 3)).mean() + .02 * ((g[1:] - g[:-1]) ** 2).sum((1, 2)).mean()
            L['smooth'] = smooth * s; L['stick'] = smooth * .5 * sum(((G['D'][1][1:, D.idx[k]] - G['D'][1][:-1, D.idx[k]]) ** 2).sum(-1).mean() for k in ('calf_l', 'calf_r', 'foot_l', 'foot_r'))
        if hold: L['hold'] = hold(G)
        l = sum(L.values()); opt.zero_grad(); l.backward(); opt.step(); sch.step()
        if it % log == 0 or it == iters - 1: print(it, f'{time.time() - t0:.0f}s', ' '.join(f'{k}={float(v):.3f}' for k, v in L.items()), 'deepest %.1f mm' % (mx * 1000), flush=True)
    return {c: {k: v.detach() for k, v in BD[c].unpack(Q[c]).items()} for c in Q}
def save(p, f): torch.save({c: {k: v.cpu() for k, v in p[c].items()} for c in p}, f)
def loadp(f): return {c: {k: v.to(torch.get_default_device()) for k, v in d.items()} for c, d in torch.load(f).items()}
def dump(p, f, every=1):
    o = {}
    for c in p: b = BD[c]; G = b.fk(p[c]); G = (G[0][::every], G[1][::every]); o[c] = np.concatenate([b.skin((G[0][i:i + 4], G[1][i:i + 4])).cpu().numpy() for i in range(0, len(G[0]), 4)]).astype(np.float32); o[c + 'F'] = b.F
    np.savez(f, **o)
GF = [0, 0, 1, 3, 5, 6, 6]; GW2 = [.35, .45, .6, .6, .5, .25, .2]; SKIP = {(c, f'{s}{j}') for c in 'AD' for s in ('Left', 'Right') for j in ('Wrist', 'Hand')} | {('D', 'LeftElbow')}
tgt = {c: torch.tensor(np.stack([GMF[f][pl] for f in GF]), dtype=torch.float32) for c, pl in (('D', 0), ('A', 1))}
def goals(G, S, p):
    L = 0
    for w, v in table(G, S, p): L = L + val(w) * v
    return L
def gm(G):
    L = 0
    for c in G:
        for k, v in gmpts(G[c], BD[c]).items():
            if (c, k) not in SKIP: L = L + GW[k] * ((v - tgt[c][:, GJ.index(k)]) ** 2).sum(-1)
    return L * torch.tensor(GW2)
if __name__ == '__main__' and sys.argv[1] == 'keys':
    k = osol.loadp('k3.pt'); p = {c: BD[c].upgrade(k[c]) for c in k}; f = lambda G, S, P: goals(G, S, P) + gm(G)
    p = run(p, f, 700, .035, wskin=.06, ks=12, prior=0); p = run(p, f, 900, .016, wskin=.5, ks=60, prior=0); p = run(p, f, 900, .008, wskin=1.5, ks=90, prior=0); save(p, 'n0.pt'); dump(p, 'n0.npz')
    G = {c: BD[c].fk(p[c]) for c in p}; S = {c: BD[c].skin2(G[c]) for c in p}
    for i, (w, v) in enumerate(table(G, S, p)):
        x = [round(float(a), 2) for a in val(w) * v]
        if max(x) > .06: print(i, x)
