import bpy, bmesh, random, math, os
from mathutils import Vector
OUT="/mnt/project-files/mistwood-assets"
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(7)
# palette 256px, 8x8 cells of 32px
pal = [(0.18,0.33,0.20),(0.36,0.55,0.30),(0.30,0.30,0.40),(0.45,0.45,0.55),(0.62,0.62,0.70),(0.98,0.85,0.45),(0.85,0.88,0.90),(0.42,0.30,0.22)]
img = bpy.data.images.new("T_Mistwood_Palette",256,256)
px=[0.0]*(256*256*4)
for y in range(256):
    for x in range(256):
        c=pal[(x//32)%8] if y>=224 else (0.5,0.5,0.5)
        i=(y*256+x)*4; px[i:i+4]=[c[0],c[1],c[2],1]
img.pixels=px
img.filepath_raw=OUT+"/T_Mistwood_Palette.png"; img.file_format='PNG'; img.save()
def cell_uv(k): return ((k*32+16)/256, (240)/256)
# rock mesh
bm=bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
for v in bm.verts:
    n=v.co.normalized()
    v.co = v.co*(1+random.uniform(-0.18,0.18))
    v.co.x*=1.0; v.co.y*=0.8; v.co.z*=0.85
    if v.co.z< -0.35: v.co.z=-0.35
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
# shift so bottom at z=0
minz=min(v.co.z for v in bm.verts)
for v in bm.verts: v.co.z-=minz
bmesh.ops.triangulate(bm, faces=bm.faces)
uv=bm.loops.layers.uv.new("UVMap")
for f in bm.faces:
    f.normal_update()
    up=f.normal.z
    if up>0.6: k = 1 if random.random()<0.75 else 0
    elif up>0.25: k = 0 if random.random()<0.5 else 3
    elif up>-0.3: k = 3 if random.random()<0.7 else 4
    else: k = 2
    for l in f.loops: l[uv].uv=cell_uv(k)
me=bpy.data.meshes.new("SM_Rock_Moss_M_01"); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth=False
ob=bpy.data.objects.new("SM_Rock_Moss_M_01", me); bpy.context.scene.collection.objects.link(ob)
ob.scale=(0.75,0.75,0.75)  # ~1.5m wide
bpy.context.view_layer.objects.active=ob; ob.select_set(True)
bpy.ops.object.transform_apply(scale=True)
mat=bpy.data.materials.new("M_Mistwood_Palette"); mat.use_nodes=True
bsdf=mat.node_tree.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value=0.9
tex=mat.node_tree.nodes.new("ShaderNodeTexImage"); tex.image=img; tex.interpolation='Closest'
mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
me.materials.append(mat)
# collider
xs=[v.co for v in me.vertices]
mn=Vector((min(v.x for v in xs),min(v.y for v in xs),0)); mx=Vector((max(v.x for v in xs),max(v.y for v in xs),max(v.z for v in xs)))
bpy.ops.mesh.primitive_cube_add(size=1)
col=bpy.context.active_object; col.name="UCX_SM_Rock_Moss_M_01_00"
col.scale=(mx-mn)*0.9; col.location=(mn+mx)/2
bpy.ops.object.transform_apply(scale=True, location=True)
col.data.materials.clear()
print("tris", len(me.polygons), "size", [round(a,2) for a in (mx-mn)])
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.fbx(filepath=OUT+"/SM_Rock_Moss_M_01.fbx", use_selection=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', bake_space_transform=True, path_mode='COPY', embed_textures=True, mesh_smooth_type='FACE')
# GLB without collider
col.select_set(False)
bpy.ops.export_scene.gltf(filepath=OUT+"/SM_Rock_Moss_M_01.glb", use_selection=True, export_format='GLB')
bpy.ops.wm.save_as_mainfile(filepath=OUT+"/SM_Rock_Moss_M_01.blend")
# preview render
col.hide_render=True
cam=bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.scene.collection.objects.link(cam)
cam.location=(2.4,-2.4,2.6); cam.rotation_euler=(math.radians(60),0,math.radians(45))
bpy.context.scene.camera=cam
sun=bpy.data.objects.new("sun", bpy.data.lights.new("sun","SUN")); sun.data.energy=4; sun.rotation_euler=(math.radians(40),0,math.radians(30)); bpy.context.scene.collection.objects.link(sun)
w=bpy.data.worlds.new("w"); bpy.context.scene.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.75,0.8,0.85,1)
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=32; s.cycles.device='CPU'
s.render.resolution_x=640; s.render.resolution_y=480; s.render.filepath=OUT+"/preview_rock.png"
bpy.ops.render.render(write_still=True)
