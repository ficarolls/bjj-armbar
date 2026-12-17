import bpy,numpy as np,re,bmesh
bpy.ops.wm.open_mainfile(filepath='out/anat.blend')
bad=re.compile(r'\.(e\d?|o\d?|i|j|s|t|g)[lr]?$|cells|Sinus|concha|Vomer|Palatine|Lacrimal|Ethmoid|Incus|Malleus|Stapes|Hyoid|[Nn]asal sep|alar|Arytenoid|Cricoid|Thyroid|Corniculate|Sesamoid|muscle|^\(')
good=re.compile(r'bone|rib|Rib|Verteb|Atlas|Axis|phalanx|Femur|Tibia|Fibula|Patella|Humerus|Radius\.|Ulna\.|Scapula|Clavicle|sternum|Xiphoid|Sacrum|Coccyx|Mandible|Maxilla|Talus|Calcaneus|canine|molar|premolar|incisor')
lig=('Ulnar collateral ligament.r','Ulnar collateral ligament.l','Radial collateral ligament.r','Radial collateral ligament.l','Annular ligament of radius.r','Annular ligament of radius.l')
out={}; tot=0
for o in bpy.data.objects:
    if o.type!='MESH': continue
    n=o.name
    if n not in lig and (bad.search(n) or not good.search(n) or len(o.data.vertices)<60): continue
    arm=bool(re.search('Humerus|Radius|Ulna',n)) or n in lig; hand='hand' in n or 'metacarpal' in n or re.search('Capitate|Hamate|Lunate|Pisiform|Scaphoid|Trape|Triq',n)
    cap=700 if arm else 70 if hand else 210 if re.search('rib|Verteb|Scap|Femur|Tibia|Hip bone|Sacrum|Mandible|Maxilla|bone$|Frontal|Parietal|Temporal|Occipital|Sphenoid',n) else 70
    if re.search('canine|molar|incisor',n): cap=36
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); bmesh.ops.triangulate(bm,faces=bm.faces); me=bpy.data.meshes.new('t'); bm.to_mesh(me); bm.free()
    q=bpy.data.objects.new('t',me); bpy.context.scene.collection.objects.link(q)
    tris=len(me.polygons)
    if arm and tris<900: m=q.modifiers.new('s','SUBSURF'); m.levels=1
    elif tris>cap*2: m=q.modifiers.new('d','DECIMATE'); m.ratio=cap*2/tris
    e=q.evaluated_get(bpy.context.evaluated_depsgraph_get()); m=e.to_mesh(); m.calc_loop_triangles()
    V=np.array([v.co[:] for v in m.vertices]); F=np.array([t.vertices[:] for t in m.loop_triangles]); out[n+'|V']=V; out[n+'|F']=F; tot+=len(F); e.to_mesh_clear(); bpy.data.objects.remove(q)
print('parts',len(out)//2,'tris',tot); np.savez_compressed('out/anat.npz',**out)
