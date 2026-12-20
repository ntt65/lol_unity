# Blank 148 x 148 m ground plane, 4 m grid, centered at world origin. 1 unit = 1 m.
import bpy, sys, os
OUT = sys.argv[-1] if len(sys.argv) > 1 else "out"
os.makedirs(OUT, exist_ok=True)
SIZE, CELL = 148.0, 4.0
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system = 'METRIC'
bpy.context.scene.unit_settings.scale_length = 1.0
n = int(SIZE / CELL)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=SIZE, location=(0, 0, 0))
ob = bpy.context.active_object
ob.name = ob.data.name = "SM_Ground_Plane_148"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
mat = bpy.data.materials.new("M_Ground_Blank")
bsdf = mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.36, 0.42, 0.30, 1)
bsdf.inputs["Roughness"].default_value = 1.0
ob.data.materials.append(mat)
print("tris", sum(len(p.vertices) - 2 for p in ob.data.polygons), "size", tuple(round(d, 2) for d in ob.dimensions))
bpy.ops.export_scene.gltf(filepath=OUT + "/SM_Ground_Plane_148.glb", use_selection=True, export_format='GLB')
bpy.ops.export_scene.fbx(filepath=OUT + "/SM_Ground_Plane_148.fbx", use_selection=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', bake_space_transform=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT + "/SM_Ground_Plane_148.blend")
