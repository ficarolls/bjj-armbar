import bpy,sys,os,json,numpy as np,glob
import importlib
M='bl_ext.blender_org.mpfb'
HS=importlib.import_module(M+'.services.humanservice').HumanService
TS=importlib.import_module(M+'.services.targetservice').TargetService
OS=importlib.import_module(M+'.services.objectservice').ObjectService
LS=importlib.import_module(M+'.services.locationservice').LocationService
DATA=LS.get_user_data(); TG=LS.get_mpfb_data('targets')
OUT=os.path.join(os.getcwd(),'out')
C={
 'A':dict(macro=dict(gender=1.0,age=0.5,muscle=0.82,weight=0.42,proportions=0.8,height=0.47,cupsize=.5,firmness=.5,race=dict(asian=.0,caucasian=.25,african=.75)),
     skin='young_african_male/young_african_male.mhmat',hair='hair/short02/short02.mhclo',brow='eyebrows/eyebrow002/eyebrow002.mhclo',extra={}),
 'D':dict(macro=dict(gender=1.0,age=0.56,muscle=0.95,weight=0.72,proportions=0.55,height=0.56,cupsize=.5,firmness=.5,race=dict(asian=.0,caucasian=1.,african=.0)),
     skin='middleage_caucasian_male/middleage_caucasian_male.mhmat',hair=None,brow='eyebrows/eyebrow010/eyebrow010.mhclo',beard='clothes/wdg_scruffy_beard/wdg_scruffy_beard.mhclo',extra={}),
}
EX=['eye-left-closure','eye-right-closure','eye-left-slit','eye-right-slit','eyebrows-left-down','eyebrows-right-down','eyebrows-left-inner-up','eyebrows-right-inner-up','mouth-compression','mouth-open','mouth-retraction','mouth-corner-puller','mouth-depression-retraction','mouth-parling','neck-platysma','nose-compression','mouth-elevation','mouth-upward-retraction']
def evalmesh(o):
    dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); m=e.to_mesh(); v=np.array([x.co[:] for x in m.vertices]); e.to_mesh_clear(); return v
def coords(o):
    return np.array([(o.matrix_world@x.co)[:] for x in o.data.vertices])
for n in (sys.argv[sys.argv.index('--')+1:] or ['A','D']):
    c=C[n]; bpy.ops.wm.read_homefile(use_empty=True)
    b=HS.create_human(mask_helpers=False,feet_on_ground=True,scale=0.1,macro_detail_dict=c['macro'])
    for k,v in c['extra'].items(): TS.load_target(b,os.path.join(TG,k+'.target.gz'),weight=v)
    TS.bake_targets(b)
    parts={'body':b}
    sk=os.path.join(DATA,'skins',c['skin']); 
    for k,t in (('hair','Hair'),('brow','Eyebrows'),('beard','Clothes')):
        if c.get(k): parts[k]=HS.add_mhclo_asset(os.path.join(DATA,c[k]),b,asset_type=t,subdiv_levels=0,material_type='MAKESKIN')
    parts['lash']=HS.add_mhclo_asset(os.path.join(DATA,'eyelashes/eyelashes01/eyelashes01.mhclo'),b,asset_type='Eyelashes',subdiv_levels=0,material_type='MAKESKIN')
    parts['eyes']=HS.add_mhclo_asset(os.path.join(DATA,'eyes/high-poly/high-poly.mhclo'),b,asset_type='Eyes',subdiv_levels=0,material_type='MAKESKIN')
    HS.set_character_skin(sk,b,skin_type='MAKESKIN')
    rig=HS.add_builtin_rig(b,'game_engine')
    bpy.context.view_layer.update()
    bones={x.name:dict(head=(rig.matrix_world@x.head_local)[:],tail=(rig.matrix_world@x.tail_local)[:],x=x.matrix_local.col[0][:3],y=x.matrix_local.col[1][:3],z=x.matrix_local.col[2][:3],parent=x.parent.name if x.parent else None) for x in rig.data.bones}
    npz={}; meta=dict(bones=bones,parts={})
    vg={g.index:g.name for g in b.vertex_groups}; bodyidx=[g for g,k in vg.items() if k=='body'][0]
    for k,o in parts.items():
        if o is None: print('MISSING',k); continue
        me=o.data; V=coords(o); tri=[];uv=[];vid=[]
        keep=set(range(len(V)))
        if k=='body': keep={v.index for v in me.vertices if any(g.group==bodyidx and g.weight>.5 for g in v.groups)}
        uvl=me.uv_layers.active.data
        polys=[[(me.loops[l].vertex_index,uvl[l].uv[:]) for l in p.loop_indices] for p in me.polygons if all(me.loops[l].vertex_index in keep for l in p.loop_indices)]
        key={};F=[];VID=[];UV=[]
        for p in polys:
            f=[]
            for vi,u in p:
                q=(vi,round(u[0],5),round(u[1],5))
                if q not in key: key[q]=len(VID);VID.append(vi);UV.append(u)
                f.append(key[q])
            F.append(f if len(f)==4 else f+[f[-1]])
        npz[k+'_V']=V;npz[k+'_F']=np.array(F);npz[k+'_VID']=np.array(VID);npz[k+'_UV']=np.array(UV)
        if k=='body':
            W=np.zeros((len(V),len(bones)),np.float32); bn=list(bones)
            for v in me.vertices:
                for g in v.groups:
                    if vg[g.group] in bones: W[v.index,bn.index(vg[g.group])]=g.weight
            npz['body_W']=W; print(n,'height',V[sorted(keep)][:,2].max(),'verts',len(keep),'unweighted',int((W[sorted(keep)].sum(1)<.01).sum()))
        tex=[nd.image.filepath for m in me.materials if m and m.use_nodes for nd in m.node_tree.nodes if nd.type=='TEX_IMAGE' and nd.image]
        meta['parts'][k]=dict(tex=tex,n=len(V)); print(k,len(V),tex)
    # expressions on the whole mesh, as deltas
    base=coords(b)
    for e in EX:
        TS.load_target(b,os.path.join(TG,'expression','units','caucasian',e+'.target.gz'),weight=1.0,name=e)
        sh=b.data.shape_keys.key_blocks[e]; bs=b.data.shape_keys.key_blocks[0]
        npz['ex_'+e]=np.array([(x.co-y.co)[:] for x,y in zip(sh.data,bs.data)],np.float32); sh.value=0
    np.savez_compressed(f'{OUT}/{n}.npz',**npz); json.dump(meta,open(f'{OUT}/{n}.json','w'))
    bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/{n}.blend')
    # look
    s=bpy.context.scene; s.render.engine='BLENDER_EEVEE'; s.render.resolution_x=700;s.render.resolution_y=1000
    w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.5,.5,.55,1)
    from mathutils import Vector
    for i,(p,e) in enumerate((((2,-3,3),250),((-3,-1,2),80))):
        l=bpy.data.lights.new('l','AREA');l.energy=e;l.size=1.5;o=bpy.data.objects.new('l',l);o.location=p;o.rotation_euler=(Vector((0,0,1))-Vector(p)).to_track_quat('-Z','Y').to_euler();s.collection.objects.link(o)
    cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);s.collection.objects.link(co);s.camera=co;cam.lens=60
    b.modifiers.new('m','MASK').vertex_group='body'; rig.hide_render=True
    for q,(p,t) in {'full':((1.6,-4.2,1.2),(0,0,.88)),'face':((.35,-1.0,1.65),(0,0,1.6))}.items():
        co.location=p;co.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler(); s.render.filepath=f'{OUT}/{n}_{q}.png'; bpy.ops.render.render(write_still=True)
