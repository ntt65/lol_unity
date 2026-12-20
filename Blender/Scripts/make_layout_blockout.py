# Mistwood original 3-lane layout blockout on the 148 x 148 m plane (1 unit = 1 m, map centered at origin).
# Teams: SW base (Blue side) and NE base (point-symmetric). Writes an editable SVG and a .blend/.glb blockout.
# Usage: python make_layout_blockout.py OUT_DIR [P1_ASSETS_BLEND]
import sys, os, math
from shapely.geometry import Point, LineString, Polygon, box, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity
OUT = sys.argv[1]; P1 = sys.argv[2] if len(sys.argv) > 2 else None
os.makedirs(OUT, exist_ok=True)
H = 74.0

def bez(p0, p1, p2, n=40):
    return [((1-t)**2*p0[0]+2*(1-t)*t*p1[0]+t*t*p2[0], (1-t)**2*p0[1]+2*(1-t)*t*p1[1]+t*t*p2[1]) for t in [i/n for i in range(n+1)]]
def both_teams(geoms):  # point symmetry (x, y) -> (-x, -y)
    return geoms + [affinity.rotate(g, 180, origin=(0, 0)) for g in geoms]

BASE_SW = (-57, -57)
lanes = {
    "top": LineString(bez((-57, -45), (-66, 66), (45, 57))),   # bowed arc, no right-angle corner
    "mid": LineString([(-47, -47), (47, 47)]),
    "bot": LineString(bez((-45, -57), (66, -66), (57, 45))),
}
river = LineString([(-50, 50), (50, -50)])

# one quadrant designed by hand (SW team, top side); bottom side mirrored across y = x; NE team by point symmetry
q1_paths = [[(-55, 3), (-41, -1)], [(-41, -1), (-27, -24)], [(-41, -1), (-29, 15), (-20, 22)],
            [(-41, -1), (-51, -18)], [(-29, 15), (-46, 15)], [(-27, -24), (-38, -36)],
            [(-41, -1), (-31, -6)], [(-31, -6), (-20, -9), (-14, -14)], [(-46, 15), (-52, 22)]]
q1_camps = {"buff": (-51, -18), "medium": (-46, 15), "small": (-31, -6)}
q1_pools = [(-41, -1), (-36, -30)]
def mirror_xy(p): return (p[1], p[0])

paths, camps, pools = [], [], []
for pts in q1_paths:
    paths += [LineString(pts), LineString([mirror_xy(p) for p in pts])]
for k, p in q1_camps.items():
    camps += [(k, p), (k, mirror_xy(p))]
pools += q1_pools + [mirror_xy(p) for p in q1_pools]
paths = both_teams(paths)
camps = camps + [(k, (-p[0], -p[1])) for k, p in camps]
pools = pools + [(-p[0], -p[1]) for p in pools]
objectives = {"MistSpiritNest": (-20, 20), "ElderGuardian": (20, -20)}  # river widenings

walk = [l.buffer(4.0, cap_style=1) for l in lanes.values()]
walk += [river.buffer(4.0)]
walk += [p.buffer(2.5) for p in paths]
walk += [Point(p).buffer(5.0 if k == "buff" else 4.0) for k, p in camps]
walk += [Point(p).buffer(4.5) for p in pools]
walk += [Point(p).buffer(8.0) for p in objectives.values()]
walk += [Point(BASE_SW).buffer(15.0), Point((-BASE_SW[0], -BASE_SW[1])).buffer(15.0)]
walkable = unary_union(walk).intersection(box(-H+3, -H+3, H-3, H-3))
walls = box(-H, -H, H, H).difference(walkable)
walls = [g.simplify(0.4) for g in (walls.geoms if isinstance(walls, MultiPolygon) else [walls]) if g.area > 8]

# towers: per lane per team, outer + inner + root seal, by arc-length from own base end
def along(line, f, from_start=True):
    return line.interpolate(f if from_start else 1 - f, normalized=True).coords[0]
towers = []
for name, ln in lanes.items():
    for f, kind in [(0.42, "outer"), (0.27, "inner"), (0.12, "seal")]:
        towers.append((kind, name, "SW", along(ln, f, True)))
        towers.append((kind, name, "NE", along(ln, f, False)))
guards = [(-52, -47), (-47, -52)]
guards += [(-x, -y) for x, y in guards]

# ---------- SVG (1 px = 1 m, y flipped so north is up) ----------
def P(x, y): return "%.2f,%.2f" % (x + H, H - y)
def poly_d(g):
    d = ""
    for ring in [g.exterior] + list(g.interiors):
        c = list(ring.coords); d += "M" + " L".join(P(*p) for p in c) + " Z "
    return d
svg = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="148mm" height="148mm" viewBox="0 0 148 148">',
       '<g inkscape:groupmode="layer" inkscape:label="ground"><rect x="0" y="0" width="148" height="148" fill="#5c6b4d"/></g>',
       '<g inkscape:groupmode="layer" inkscape:label="walls">' + "".join('<path d="%s" fill="#3d4256" fill-rule="evenodd"/>' % poly_d(g) for g in walls) + '</g>',
       '<g inkscape:groupmode="layer" inkscape:label="river"><path d="%s" fill="#6a9fb2" opacity="0.6"/></g>' % poly_d(river.buffer(4.0).intersection(walkable).convex_hull if False else river.buffer(4.0)),
       '<g inkscape:groupmode="layer" inkscape:label="mist_pools">' + "".join('<circle cx="%.1f" cy="%.1f" r="4.5" fill="#d9e0e6" opacity="0.7"/>' % (x+H, H-y) for x, y in pools) + '</g>',
       '<g inkscape:groupmode="layer" inkscape:label="camps">' + "".join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="#e0b84a" stroke-width="0.6"><title>%s</title></circle>' % (p[0]+H, H-p[1], 5 if k == "buff" else 4, k) for k, p in camps) + '</g>',
       '<g inkscape:groupmode="layer" inkscape:label="objectives">' + "".join('<circle cx="%.1f" cy="%.1f" r="8" fill="none" stroke="#9be3dc" stroke-width="0.8"><title>%s</title></circle>' % (p[0]+H, H-p[1], k) for k, p in objectives.items()) + '</g>',
       '<g inkscape:groupmode="layer" inkscape:label="towers">' + "".join('<circle cx="%.1f" cy="%.1f" r="1.5" fill="%s"><title>%s %s %s</title></circle>' % (p[0]+H, H-p[1], "#7fb2ff" if t == "SW" else "#ff8a7a", k, n, t) for k, n, t, p in towers) + "".join('<circle cx="%.1f" cy="%.1f" r="1.5" fill="#ffffff"/>' % (x+H, H-y) for x, y in guards) + '</g>',
       '<g inkscape:groupmode="layer" inkscape:label="bases">' + "".join('<circle cx="%.1f" cy="%.1f" r="3" fill="#2fb3a8"/>' % (x+H, H-y) for x, y in [BASE_SW, (-BASE_SW[0], -BASE_SW[1])]) + '</g>',
       '</svg>']
open(os.path.join(OUT, "mistwood_layout.svg"), "w").write("\n".join(svg))
print("walls", len(walls), "walkable m2", round(walkable.area), "towers", len(towers))

# ---------- Blender blockout ----------
import bpy, bmesh
bpy.ops.wm.read_factory_settings(use_empty=True)
pal = None
if P1:
    with bpy.data.libraries.load(P1, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in ("SM_LanternTower_01", "SM_HeartStone_01")]
        dst.materials = [n for n in src.materials if n == "M_Mistwood_Palette"]
    pal = bpy.data.materials.get("M_Mistwood_Palette")
def col_mat(name, rgb):
    m = bpy.data.materials.new(name); m.diffuse_color = (*rgb, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb, 1); return m
M_WALL, M_GROUND, M_RIVER, M_POOL = col_mat("M_Block_Wall", (0.24,0.26,0.34)), col_mat("M_Block_Ground", (0.36,0.42,0.30)), col_mat("M_Block_River", (0.42,0.62,0.70)), col_mat("M_Block_Mist", (0.85,0.88,0.90))

def extrude_polys(name, polys, h, mat, z0=0.0):
    bm = bmesh.new()
    for g in polys:
        rings = [g.exterior] + list(g.interiors)
        edges = []
        for r in rings:
            vs = [bm.verts.new((x, y, z0)) for x, y in list(r.coords)[:-1]]
            edges += [bm.edges.new((vs[i], vs[(i+1) % len(vs)])) for i in range(len(vs))]
        res = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
        faces = [f for f in res["geom"] if isinstance(f, bmesh.types.BMFace)]
        for f in faces:
            if f.normal.z < 0: f.normal_flip()
        if h > 0:
            ext = bmesh.ops.extrude_face_region(bm, geom=faces)
            top = [v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)]
            bmesh.ops.translate(bm, vec=(0, 0, h), verts=top)
            for f in faces: f.normal_flip()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob

ground = extrude_polys("Ground_148", [box(-H, -H, H, H)], 0, M_GROUND)
wall_ob = extrude_polys("Walls_Blockout", walls, 3.0, M_WALL)
river_ob = extrude_polys("River_Blockout", [river.buffer(4.0).intersection(box(-H, -H, H, H))], 0, M_RIVER, z0=0.02)
pool_ob = extrude_polys("MistPools_Blockout", [Point(p).buffer(4.5, 8) for p in pools], 0, M_POOL, z0=0.03)
coll = bpy.data.collections.new("Markers"); bpy.context.scene.collection.children.link(coll)
def place(src_name, name, xy, z_rot=0.0, fallback=(1.5, 8)):
    src = bpy.data.objects.get(src_name)
    if src:
        ob = bpy.data.objects.new(name, src.data)
    else:
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=fallback[0], depth=fallback[1]); ob = bpy.context.active_object
        bpy.context.scene.collection.objects.unlink(ob); ob.name = name; ob.location.z = fallback[1]/2
    ob.location.x, ob.location.y = xy; ob.rotation_euler.z = z_rot
    if ob.name not in coll.objects: coll.objects.link(ob)
    return ob
for k, n, t, p in towers:
    o = place("SM_LanternTower_01", "Tower_%s_%s_%s" % (t, n, k), p)
    if k == "seal": o.scale = (0.8, 0.8, 0.45)
for i, p in enumerate(guards):
    place("SM_LanternTower_01", "Tower_%s_guard_%d" % ("SW" if p[0] < 0 else "NE", i % 2), p)
place("SM_HeartStone_01", "HeartStone_SW", BASE_SW); place("SM_HeartStone_01", "HeartStone_NE", (-BASE_SW[0], -BASE_SW[1]))
for k, p in camps:
    e = bpy.data.objects.new("Camp_%s_%d_%d" % (k, p[0], p[1]), None); e.empty_display_type = 'CIRCLE'
    e.empty_display_size = 5 if k == "buff" else 4; e.rotation_euler.x = math.pi/2; e.location = (p[0], p[1], 0.1); coll.objects.link(e)
for k, p in objectives.items():
    e = bpy.data.objects.new("Objective_" + k, None); e.empty_display_type = 'CIRCLE'; e.empty_display_size = 8
    e.rotation_euler.x = math.pi/2; e.location = (p[0], p[1], 0.1); coll.objects.link(e)
for o in list(bpy.data.objects):
    if o.users_collection == () and o.name in ("SM_LanternTower_01", "SM_HeartStone_01"): pass
img = bpy.data.images.get("T_Mistwood_Palette")
if img:
    img.filepath = os.path.join(os.path.dirname(os.path.abspath(P1)), "..", "..", "Assets", "Mistwood", "Textures", "T_Mistwood_Palette.png")
    img.reload(); img.pack()
print("wall tris", sum(len(p.vertices)-2 for p in wall_ob.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Mistwood_Layout_Blockout.blend"))
bpy.ops.object.select_all(action='DESELECT')
for o in (ground, wall_ob, river_ob, pool_ob): o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "SM_Mistwood_Layout_Blockout.glb"), use_selection=True, export_format='GLB')

# preview (top-down ortho)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.scene.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 150; cam.location = (0, 0, 100); bpy.context.scene.camera = cam
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 3.5
sun.rotation_euler = (math.radians(35), 0, math.radians(-30)); bpy.context.scene.collection.objects.link(sun)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.device = 'CPU'
sc.render.resolution_x = sc.render.resolution_y = 1000; sc.render.filepath = os.path.join(OUT, "preview_layout.png")
bpy.ops.render.render(write_still=True)
