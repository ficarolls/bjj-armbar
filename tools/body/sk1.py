import bpy,numpy as np
bpy.ops.wm.read_homefile(use_empty=True)
for f in('SkeletalSystem100','Joints100'):
    old=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f'../dl/anat/{f}.fbx'); new=[o for o in bpy.data.objects if o not in old]
    bpy.context.view_layer.update()
    with open(f'out/{f}.txt','w',encoding='utf8') as fh:
        for o in new:
            if o.type=='MESH':
                v=np.array([(o.matrix_world@x.co)[:] for x in o.data.vertices]) if len(o.data.vertices) else np.zeros((1,3)); fh.write(f"{o.name}\t{len(o.data.vertices)}\t{np.round(v.min(0),3)}\t{np.round(v.max(0),3)}\t{o.parent.name if o.parent else ''}\n")
            else: fh.write(f"# {o.name} {o.type}\n")
bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath('//') + 'x' if False else __import__('os').path.abspath('out/anat.blend'))
