"""Shared Blender 4.0 helper utilities for building stylized anime 3D assets."""
import math
import bpy
import bmesh
from mathutils import Vector, Euler


def clear_scene():
    """Reset the Blender scene completely."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def srgb_to_linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_to_rgba(hex_str, alpha=1.0):
    hex_str = hex_str.lstrip("#")
    r = srgb_to_linear(int(hex_str[0:2], 16) / 255.0)
    g = srgb_to_linear(int(hex_str[2:4], 16) / 255.0)
    b = srgb_to_linear(int(hex_str[4:6], 16) / 255.0)
    return (r, g, b, alpha)


_MAT_CACHE = {}


def make_mat(
    name,
    color_hex,
    roughness=0.65,
    metallic=0.0,
    alpha=1.0,
    emission_hex=None,
    emission_strength=0.0,
):
    """Create or reuse a Principled BSDF material compatible with Blender 4.0 + glTF."""
    if name in _MAT_CACHE and name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    rgba = hex_to_rgba(color_hex, alpha)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        mat.blend_method = "BLEND"

    if emission_hex and emission_strength > 0.0:
        em_rgba = hex_to_rgba(emission_hex, 1.0)
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = em_rgba
            bsdf.inputs["Emission Strength"].default_value = emission_strength

    _MAT_CACHE[name] = mat
    return mat


def clear_mat_cache():
    _MAT_CACHE.clear()


def make_empty(name, location=(0, 0, 0), parent=None):
    obj = bpy.data.objects.new(name, None)
    obj.location = location
    bpy.context.scene.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def set_smooth(obj, smooth=True):
    if not obj.data or not hasattr(obj.data, "polygons"):
        return
    for poly in obj.data.polygons:
        poly.use_smooth = smooth


def add_box(
    name,
    size,
    location=(0, 0, 0),
    rotation=(0, 0, 0),
    mat=None,
    parent=None,
    bevel=0.0,
    bevel_segments=2,
):
    """Add a box of exact dimensions (sx, sy, sz) centered at location."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]

    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel,
            segments=bevel_segments,
            affect="EDGES",
            clamp_overlap=True,
        )

    bm.to_mesh(mesh)
    bm.free()

    obj.location = location
    obj.rotation_euler = rotation
    if mat:
        assign_mat(obj, mat)
    if parent:
        obj.parent = parent
    if bevel > 0.0:
        set_smooth(obj, False)
    return obj


def add_box_bounds(
    name,
    x0,
    x1,
    y0,
    y1,
    z0,
    z1,
    mat=None,
    parent=None,
    bevel=0.0,
):
    """Add a box specified by min/max bounds."""
    sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    return add_box(name, (sx, sy, sz), (cx, cy, cz), mat=mat, parent=parent, bevel=bevel)


def add_cylinder(
    name,
    radius,
    depth,
    location=(0, 0, 0),
    rotation=(0, 0, 0),
    segments=20,
    mat=None,
    parent=None,
    radius_top=None,
    smooth=True,
):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    r2 = radius if radius_top is None else radius_top
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=r2,
        depth=depth,
    )
    bm.to_mesh(mesh)
    bm.free()

    obj.location = location
    obj.rotation_euler = rotation
    if mat:
        assign_mat(obj, mat)
    if parent:
        obj.parent = parent
    set_smooth(obj, smooth)
    return obj


def add_sphere(
    name,
    radius,
    location=(0, 0, 0),
    scale=(1, 1, 1),
    rotation=(0, 0, 0),
    segments=24,
    rings=16,
    mat=None,
    parent=None,
    smooth=True,
):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=radius)
    for v in bm.verts:
        v.co.x *= scale[0]
        v.co.y *= scale[1]
        v.co.z *= scale[2]
    bm.to_mesh(mesh)
    bm.free()

    obj.location = location
    obj.rotation_euler = rotation
    if mat:
        assign_mat(obj, mat)
    if parent:
        obj.parent = parent
    set_smooth(obj, smooth)
    return obj


def add_prism_roof(
    name,
    width_x,
    depth_y,
    height_z,
    location=(0, 0, 0),
    mat=None,
    parent=None,
    hip_inset_x=0.0,
    hip_inset_y=0.0,
):
    """Create a Japanese hipped or gabled roof prism with optional ridge inset."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    hx = width_x * 0.5
    hy = depth_y * 0.5
    rx = max(0.02, hx - hip_inset_x)
    ry = max(0.02, hy - hip_inset_y)

    verts = [
        (-hx, -hy, 0.0),  # 0 bottom FL
        (hx, -hy, 0.0),   # 1 bottom FR
        (hx, hy, 0.0),    # 2 bottom BR
        (-hx, hy, 0.0),   # 3 bottom BL
        (-rx, -ry, height_z),  # 4 top FL
        (rx, -ry, height_z),   # 5 top FR
        (rx, ry, height_z),    # 6 top BR
        (-rx, ry, height_z),   # 7 top BL
    ]
    faces = [
        (0, 3, 2, 1),  # bottom
        (4, 5, 6, 7),  # top
        (0, 1, 5, 4),  # front slope
        (1, 2, 6, 5),  # right slope
        (2, 3, 7, 6),  # back slope
        (3, 0, 4, 7),  # left slope
    ]
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    obj.location = location
    if mat:
        assign_mat(obj, mat)
    if parent:
        obj.parent = parent
    return obj


def add_gable_roof(
    name,
    width_x,
    depth_y,
    height_z,
    ridge_along="X",
    location=(0, 0, 0),
    mat=None,
    parent=None,
):
    """Create a solid triangular gable roof prism."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    hx = width_x * 0.5
    hy = depth_y * 0.5
    if ridge_along == "X":
        verts = [
            (-hx, -hy, 0.0),
            (hx, -hy, 0.0),
            (hx, hy, 0.0),
            (-hx, hy, 0.0),
            (-hx, 0.0, height_z),
            (hx, 0.0, height_z),
        ]
        faces = [
            (0, 3, 2, 1),
            (0, 1, 5, 4),
            (2, 3, 4, 5),
            (0, 4, 3),
            (1, 2, 5),
        ]
    else:
        verts = [
            (-hx, -hy, 0.0),
            (hx, -hy, 0.0),
            (hx, hy, 0.0),
            (-hx, hy, 0.0),
            (0.0, -hy, height_z),
            (0.0, hy, height_z),
        ]
        faces = [
            (0, 3, 2, 1),
            (0, 4, 5, 3),
            (1, 2, 5, 4),
            (0, 1, 4),
            (2, 3, 5),
        ]
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    obj.location = location
    if mat:
        assign_mat(obj, mat)
    if parent:
        obj.parent = parent
    return obj


def export_glb(filepath, draco=False):
    """Export entire scene to a lightweight glTF 2.0 binary (.glb)."""
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
        export_draco_mesh_compression_enable=draco,
    )
    print(f"[Blender] Exported GLB -> {filepath}")
