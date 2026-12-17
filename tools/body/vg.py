import bpy,numpy as np
for c in 'AD':
    bpy.ops.wm.open_mainfile(filepath=f'out/{c}.blend')
    for o in bpy.data.objects:
        if o.type=='MESH' and len(o.data.vertices)>19000:
            G={g.index:g.name for g in o.vertex_groups}; r={k:np.zeros(len(o.data.vertices)) for k in('ears','scalp','lips')}
            for v in o.data.vertices:
                for g in v.groups:
                    if G[g.group] in r: r[G[g.group]][v.index]=g.weight
            np.savez(f'out/{c}_vg.npz',**r); print(c,{k:int((x>0).sum()) for k,x in r.items()})
