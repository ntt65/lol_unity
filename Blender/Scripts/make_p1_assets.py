# Mistwood P1 low-poly assets. Real scale: 1 unit = 1 m, hero = 1.8 m.
# Pivot at bottom center, transforms applied, one shared 256px palette, no UCX_ meshes.
# Usage: python make_p1_assets.py OUT_DIR
import bpy, bmesh, random, math, os, sys
from mathutils import Vector, Matrix
OUT = sys.argv[-1] if len(sys.argv) > 1 else "out"
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)

# ---------- palette (8x8 cells of 32 px; only top two rows used) ----------
ROW0 = [(0.18,0.33,0.20),(0.36,0.55,0.30),(0.30,0.30,0.40),(0.45,0.45,0.55),
        (0.62,0.62,0.70),(0.98,0.85,0.45),(0.85,0.88,0.90),(0.42,0.30,0.22)]
ROW1 = [(0.20,0.62,0.60),(0.60,0.95,0.90),(0.16,0.28,0.38),(0.42,0.62,0.70),
        (0.14,0.30,0.26),(0.30,0.48,0.36),(0.45,0.38,0.28),(0.30,0.25,0.20)]
C = dict(moss_d=(0,0),moss_l=(0,1),stone_d=(0,2),stone_m=(0,3),stone_l=(0,4),lantern=(0,5),mist=(0,6),wood=(0,7),
         heart=(1,0),heart_glow=(1,1),water_d=(1,2),water_l=(1,3),leaf_d=(1,4),leaf_l=(1,5),dirt=(1,6),dirt_d=(1,7))
img = bpy.data.images.new("T_Mistwood_Palette", 256, 256)
px = [0.5]*(256*256*4)
for y in range(256):
    for x in range(256):
        row = 0 if y >= 224 else (1 if y >= 192 else None)
        c = (ROW0 if row == 0 else ROW1)[x//32] if row is not None else (0.5,0.5,0.5)
        i = (y*256+x)*4; px[i:i+4] = [c[0],c[1],c[2],1]
img.pixels = px
img.filepath_raw = OUT + "/T_Mistwood_Palette.png"; img.file_format = 'PNG'; img.save(); img.pack()
mat = bpy.data.materials.new("M_Mistwood_Palette"); mat.use_nodes = True
bsdf = mat.node_tree.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = 0.9
tex = mat.node_tree.nodes.new("ShaderNodeTexImage"); tex.image = img; tex.interpolation = 'Closest'
mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

def uv_of(name):
    r, k = C[name]
    return ((k*32+16)/256, (240 - r*32)/256)

# ---------- builder ----------
class B:
    def __init__(s): s.bm = bmesh.new(); s.uv = s.bm.loops.layers.uv.new("UVMap")
    def paint(s, faces, col):
        u = uv_of(col)
        for f in faces:
            for l in f.loops: l[s.uv].uv = u
    def add(s, geom_fn, col, mtx=Matrix(), colfn=None, **kw):
        tmp = bmesh.new(); geom_fn(tmp, **kw); bmesh.ops.transform(tmp, matrix=mtx, verts=tmp.verts)
        me = bpy.data.meshes.new("t"); tmp.to_mesh(me); tmp.free()
        n0 = len(s.bm.faces); s.bm.from_mesh(me); bpy.data.meshes.remove(me)
        s.bm.faces.ensure_lookup_table(); new = s.bm.faces[n0:]
        for f in new:
            f.normal_update(); s.paint([f], colfn if isinstance(colfn, str) else colfn(f) if colfn else col)
        return new
    def finish(s, name):
        bmesh.ops.triangulate(s.bm, faces=s.bm.faces)
        minz = min(v.co.z for v in s.bm.verts)
        for v in s.bm.verts: v.co.z -= minz
        me = bpy.data.meshes.new(name); s.bm.to_mesh(me); s.bm.free()
        for p in me.polygons: p.use_smooth = False
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
        return ob

T = Matrix.Translation
def S(x, y, z): return Matrix.Diagonal((x, y, z, 1))
def cube(bm): bmesh.ops.create_cube(bm, size=1.0)
def cyl(bm, seg=8, r1=1, r2=1, h=1): bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h)
def ico(bm, sub=1, r=1): bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
def by_normal(top, side, bottom=None, t=0.6):
    return lambda f: top if f.normal.z > t else (bottom or side) if f.normal.z < -t else side

def jitter(faces, amt, rnd, keep=lambda v: False):
    vs = {v for f in faces for v in f.verts}
    for v in vs:
        if keep(v): continue
        v.co += Vector((rnd.uniform(-amt,amt), rnd.uniform(-amt,amt), rnd.uniform(-amt,amt)))

assets = {}

# ---- floor tiles 4 x 4 x 0.2 ----
for nm, top, side in [("Dirt","dirt","dirt_d"),("Moss","moss_l","dirt_d"),("Stone","stone_l","stone_d")]:
    b = B()
    if nm == "Stone":
        rnd = random.Random(3)
        b.add(cube, None, S(4,4,0.12)@T((0,0,0.5)), colfn=by_normal("stone_m","stone_d"))
        for ix in range(2):
            for iy in range(2):
                h = 0.08 + rnd.uniform(0,0.04)
                b.add(cube, None, T((-1+ix*2+rnd.uniform(-0.05,0.05), -1+iy*2+rnd.uniform(-0.05,0.05), 0.12+h/2))@S(1.85,1.85,h),
                      colfn=by_normal(top, side))
    else:
        b.add(cube, None, S(4,4,0.2)@T((0,0,0.5)), colfn=by_normal(top, side))
    assets["Terrain/SM_Floor_Tile_%s_01" % nm] = b.finish("SM_Floor_Tile_%s_01" % nm)

# ---- cliff wall pieces (tile on 4 m grid; end caps kept flat at x = +-2) ----
def wall_block(b, length, depth, height, mtx, seed):
    rnd = random.Random(seed)
    tmp = bmesh.new(); bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.transform(tmp, matrix=S(length, depth, height)@T((0,0,0.5)), verts=tmp.verts)
    bmesh.ops.subdivide_edges(tmp, edges=tmp.edges[:], cuts=2, use_grid_fill=True)
    for v in tmp.verts:
        if v.co.z < 0.01: continue
        endcap = abs(abs(v.co.x) - length/2) < 1e-4
        if not endcap:
            v.co.y += rnd.uniform(-0.18, 0.18); v.co.x += rnd.uniform(-0.15, 0.15)
        v.co.z += rnd.uniform(-0.2, 0.2) if v.co.z > height-0.01 else rnd.uniform(-0.12, 0.12)
    bmesh.ops.transform(tmp, matrix=mtx, verts=tmp.verts)
    me = bpy.data.meshes.new("t"); tmp.to_mesh(me); tmp.free()
    n0 = len(b.bm.faces); b.bm.from_mesh(me); bpy.data.meshes.remove(me)
    b.bm.faces.ensure_lookup_table()
    for f in b.bm.faces[n0:]:
        f.normal_update()
        z = f.calc_center_median().z
        b.paint([f], "moss_l" if f.normal.z > 0.5 else ("moss_d" if z > height*0.8 else ("stone_m" if z > height*0.4 else "stone_d")))

b = B(); wall_block(b, 4.0, 1.5, 3.0, Matrix(), 11)
assets["Terrain/SM_Wall_Straight_01"] = b.finish("SM_Wall_Straight_01")
b = B()   # L corner in a 4 x 4 cell: one arm along +x side, one along +y side
wall_block(b, 4.0, 1.5, 3.0, T((0, 1.25, 0)), 21)
wall_block(b, 2.5, 1.5, 3.0, T((1.25, -0.75, 0))@Matrix.Rotation(math.radians(90), 4, 'Z'), 22)
assets["Terrain/SM_Wall_Corner_01"] = b.finish("SM_Wall_Corner_01")

# ---- heart stone (base core) 6 x 6 x 7 ----
b = B()
b.add(cyl, None, T((0,0,0.4)), colfn=by_normal("stone_l","stone_d"), seg=8, r1=3.0, r2=2.8, h=0.8)
b.add(cyl, None, T((0,0,1.05)), colfn=by_normal("moss_l","stone_m"), seg=8, r1=2.3, r2=2.1, h=0.5)
b.add(cyl, None, T((0,0,1.6)), "heart_glow", seg=6, r1=0.15, r2=1.0, h=0.6)
b.add(cyl, None, T((0,0,3.35)), colfn=lambda f: "heart", seg=6, r1=1.0, r2=1.15, h=2.9)
b.add(cyl, None, T((0,0,5.6)), colfn=lambda f: "heart_glow", seg=6, r1=1.15, r2=0.0, h=1.6)
for i in range(4):   # roots hugging the crystal
    a = math.radians(45 + 90*i)
    R = Matrix.Rotation(a, 4, 'Z')
    b.add(cube, None, R@T((1.75,0,1.6))@Matrix.Rotation(math.radians(-25),4,'Y')@S(1.6,0.35,0.35), colfn=by_normal("moss_l","wood"))
    b.add(cube, None, R@T((1.25,0,2.6))@Matrix.Rotation(math.radians(-65),4,'Y')@S(1.4,0.3,0.3), colfn=by_normal("moss_l","wood"))
for i in range(3):   # small floating shards
    a = math.radians(30 + 120*i)
    b.add(cyl, None, T((2.0*math.cos(a), 2.0*math.sin(a), 4.2 + 0.4*i))@S(0.35,0.35,0.9), "heart", seg=4, r1=1, r2=0, h=1)
assets["Structures/SM_HeartStone_01"] = b.finish("SM_HeartStone_01")

# ---- lantern tower 3 x 3 x 8 ----
b = B()
b.add(cyl, None, T((0,0,0.5)), colfn=by_normal("moss_l","stone_d"), seg=8, r1=1.5, r2=1.35, h=1.0)
b.add(cyl, None, T((0,0,3.25)), colfn=by_normal("stone_l","stone_m"), seg=8, r1=1.0, r2=0.75, h=4.5)
b.add(cyl, None, T((0,0,2.2)), colfn=by_normal("moss_l","moss_d"), seg=8, r1=1.02, r2=0.98, h=0.35)
b.add(cyl, None, T((0,0,5.6)), colfn=by_normal("stone_l","stone_d"), seg=8, r1=1.1, r2=1.1, h=0.2)
for i in range(4):
    a = math.radians(45 + 90*i)
    b.add(cube, None, T((0.85*math.cos(a), 0.85*math.sin(a), 6.3))@S(0.16,0.16,1.2), "wood")
b.add(ico, None, T((0,0,6.3)), "lantern", sub=1, r=0.55)
b.add(cyl, None, T((0,0,7.35)), colfn=by_normal("stone_d","stone_d","wood", t=0.9), seg=8, r1=1.35, r2=0.0, h=1.3)
assets["Structures/SM_LanternTower_01"] = b.finish("SM_LanternTower_01")

# ---- mist tree, large 4 x 4 x 9 ----
b = B(); rnd = random.Random(5)
b.add(cyl, None, T((0,0,2.0)), colfn=by_normal("wood","wood"), seg=6, r1=0.45, r2=0.28, h=4.0)
b.add(cyl, None, T((0.15,0,4.9))@Matrix.Rotation(math.radians(10),4,'Y'), "wood", seg=6, r1=0.28, r2=0.18, h=2.0)
for i in range(3):   # root flares
    a = math.radians(120*i + 20)
    b.add(cube, None, Matrix.Rotation(a,4,'Z')@T((0.55,0,0.18))@Matrix.Rotation(math.radians(20),4,'Y')@S(0.9,0.22,0.3), "wood")
for (x,y,z,r) in [(0,0,6.6,1.9),(1.0,0.5,5.8,1.3),(-0.9,-0.6,6.0,1.3),(0.2,-0.2,8.0,1.1)]:
    fs = b.add(ico, None, T((x,y,z))@S(r,r,r*0.8), colfn=by_normal("leaf_l","leaf_d", t=0.3), sub=1, r=1.0)
    jitter(fs, 0.18, rnd)
assets["Nature/SM_Tree_Mist_L_01"] = b.finish("SM_Tree_Mist_L_01")

# ---- moss rocks S / M / L ----
def rock(name, seed, sx, sy, sz):
    rnd = random.Random(seed); b = B()
    fs = b.add(ico, None, Matrix(), "stone_m", sub=2 if sx > 1 else 1, r=1.0)
    for v in {v for f in fs for v in f.verts}:
        v.co *= 1 + rnd.uniform(-0.18, 0.18)
        v.co.z = max(v.co.z, -0.35)
        v.co.x *= sx/2; v.co.y *= sy/2; v.co.z *= sz/1.35
    for f in fs:
        f.normal_update(); up = f.normal.z
        k = ("moss_l" if rnd.random() < 0.75 else "moss_d") if up > 0.6 else \
            ("moss_d" if rnd.random() < 0.5 else "stone_m") if up > 0.25 else \
            ("stone_m" if rnd.random() < 0.7 else "stone_l") if up > -0.3 else "stone_d"
        b.paint([f], k)
    return b.finish(name)
assets["Nature/SM_Rock_Moss_S_01"] = rock("SM_Rock_Moss_S_01", 31, 0.6, 0.5, 0.4)
assets["Nature/SM_Rock_Moss_L_01"] = rock("SM_Rock_Moss_L_01", 32, 3.0, 2.4, 1.8)

# ---- mist pool (brush replacement) 6 x 4 x 1.2 ----
b = B(); rnd = random.Random(9)
b.add(cyl, None, T((0,0,0.03))@S(3.0,2.0,1), colfn=by_normal("mist","water_l"), seg=12, r1=1.0, r2=1.0, h=0.06)
for i in range(10):   # rim stones
    a = 2*math.pi*i/10 + rnd.uniform(-0.1,0.1)
    s = rnd.uniform(0.25,0.45)
    fs = b.add(ico, None, T((3.0*math.cos(a), 2.0*math.sin(a), s*0.3))@S(s,s,s*0.6), colfn=by_normal("moss_l","stone_m", t=0.5), sub=1, r=1.0)
for i in range(14):   # reed tufts (two crossed blades each)
    a = 2*math.pi*rnd.random(); rr = rnd.uniform(0.55, 0.9)
    x, y = 3.0*rr*math.cos(a), 2.0*rr*math.sin(a); h = rnd.uniform(0.8, 1.2)
    for rot in (0, 90):
        b.add(cube, None, T((x,y,h/2))@Matrix.Rotation(math.radians(rot + rnd.uniform(-20,20)),4,'Z')@Matrix.Rotation(math.radians(rnd.uniform(-8,8)),4,'X')@S(0.35,0.02,h),
              colfn=lambda f: "leaf_l" if f.calc_center_median().z > 0.5 else "leaf_d")
assets["Jungle/SM_MistPool_01"] = b.finish("SM_MistPool_01")

# ---------- export ----------
for path, ob in assets.items():
    folder = os.path.join(OUT, os.path.dirname(path)); os.makedirs(folder, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    base = os.path.join(OUT, path)
    bpy.ops.export_scene.fbx(filepath=base + ".fbx", use_selection=True, apply_scale_options='FBX_SCALE_UNITS',
                             axis_forward='-Z', axis_up='Y', bake_space_transform=True, path_mode='COPY',
                             embed_textures=True, mesh_smooth_type='FACE')
    bpy.ops.export_scene.gltf(filepath=base + ".glb", use_selection=True, export_format='GLB')
    print("%-34s tris %5d  size %s" % (ob.name, len(ob.data.polygons), tuple(round(d,2) for d in ob.dimensions)))

# ---------- layout for the .blend and the preview ----------
x = 0.0
for path, ob in assets.items():
    w = ob.dimensions.x
    ob.location.x = x + w/2; x += w + 1.5
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/Mistwood_P1_Assets.blend")
# hero-height reference (preview only, not saved)
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.35, depth=1.8, location=(-1.2, 0, 0.9))
ref = bpy.context.active_object; rm = bpy.data.materials.new("ref"); rm.use_nodes = True
rm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.85,0.25,0.25,1); ref.data.materials.append(rm)
cx = x/2
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.scene.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = x + 4
cam.location = (cx, -40, 22); cam.rotation_euler = (math.radians(62), 0, 0)
bpy.context.scene.camera = cam
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 4
sun.rotation_euler = (math.radians(40), 0, math.radians(30)); bpy.context.scene.collection.objects.link(sun)
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w
w.node_tree.nodes["Background"].inputs[0].default_value = (0.78,0.82,0.86,1)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.cycles.device = 'CPU'
sc.render.resolution_x = 1800; sc.render.resolution_y = 520; sc.render.filepath = OUT + "/preview_p1.png"
bpy.ops.render.render(write_still=True)
