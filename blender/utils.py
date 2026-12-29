"""Shared Blender 4.0 helper utilities with UV mapping, textured Principled BSDF, subdivision, and glTF export."""
import math
import os
import bpy
import bmesh
from mathutils import Vector

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")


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


def clear_mat_cache():
    _MAT_CACHE.clear()


def make_mat(
    name,
    color_hex,
    roughness=0.68,
    metallic=0.0,
    alpha=1.0,
    emission_hex=None,
    emission_strength=0.0,
):
    """Create or reuse a Principled BSDF solid-color material compatible with Blender 4.0 + glTF."""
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


def make_textured_mat(name, texture_filename, roughness=0.78, metallic=0.0, uv_scale=(1.0, 1.0)):
    """Create a Principled BSDF material backed by a packed PNG texture with optional UV tiling."""
    if name in _MAT_CACHE and name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    img_path = os.path.join(TEX_DIR, texture_filename)
    img = bpy.data.images.load(img_path, check_existing=True)
    img.pack()

    tex_node = nodes.new("ShaderNodeTexImage")
    tex_node.image = img
    links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])

    if uv_scale != (1.0, 1.0):
        tc = nodes.new("ShaderNodeTexCoord")
        mp = nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
        links.new(tc.outputs["UV"], mp.inputs["Vector"])
        links.new(mp.outputs["Vector"], tex_node.inputs["Vector"])

    _MAT_CACHE[name] = mat
    return mat


def make_pbr_mat(name, base_name, normal_strength=0.85, uv_scale=(1.0, 1.0)):
    """Create a full coupled PBR Principled BSDF material (Albedo + Normal + glTF ORM) with zero hardcoded roughness constants."""
    if name in _MAT_CACHE and name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")

    vec_out = None
    if uv_scale != (1.0, 1.0):
        tc = nodes.new("ShaderNodeTexCoord")
        mp = nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
        links.new(tc.outputs["UV"], mp.inputs["Vector"])
        vec_out = mp.outputs["Vector"]

    def _load_tex(fname, colorspace="sRGB"):
        img = bpy.data.images.load(os.path.join(TEX_DIR, fname), check_existing=True)
        img.colorspace_settings.name = colorspace
        img.pack()
        node = nodes.new("ShaderNodeTexImage")
        node.image = img
        if vec_out is not None:
            links.new(vec_out, node.inputs["Vector"])
        return node

    # 1) Albedo (Base Color)
    alb_node = _load_tex(f"{base_name}.png", "sRGB")
    links.new(alb_node.outputs["Color"], bsdf.inputs["Base Color"])

    # 2) Packed glTF ORM (R=AO, G=Roughness, B=Metallic)
    orm_path = os.path.join(TEX_DIR, f"{base_name}_orm.png")
    if os.path.exists(orm_path):
        orm_node = _load_tex(f"{base_name}_orm.png", "Non-Color")
        sep = nodes.new("ShaderNodeSeparateColor")
        links.new(orm_node.outputs["Color"], sep.inputs["Color"])
        links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    # 3) Coupled Tangent-Space Normal Map
    nrm_path = os.path.join(TEX_DIR, f"{base_name}_normal.png")
    if os.path.exists(nrm_path):
        nrm_node = _load_tex(f"{base_name}_normal.png", "Non-Color")
        nrm_map = nodes.new("ShaderNodeNormalMap")
        nrm_map.inputs["Strength"].default_value = normal_strength
        links.new(nrm_node.outputs["Color"], nrm_map.inputs["Color"])
        links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])

    _MAT_CACHE[name] = mat
    return mat


def apply_box_uv(obj, scale=0.5):
    """Apply clean world-proportional cubic/box UV projection onto any mesh via bmesh."""
    mesh = obj.data
    if not mesh or not hasattr(mesh, "polygons"):
        return
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay and ax >= az:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(mesh)
    bm.free()


def apply_planar_face_uv(obj):
    """Map [0..1] UVs onto a rectangular sign/plaque box cleanly."""
    mesh = obj.data
    if not mesh or not hasattr(mesh, "polygons"):
        return
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    xs = [v.co.x for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    min_x, max_x = min(xs), max(xs)
    min_z, max_z = min(zs), max(zs)
    dx = max(0.0001, max_x - min_x)
    dz = max(0.0001, max_z - min_z)
    for face in bm.faces:
        for loop in face.loops:
            co = loop.vert.co
            u = (co.x - min_x) / dx
            v = (co.z - min_z) / dz
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(mesh)
    bm.free()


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


def add_subsurf(obj, levels=2):
    mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    set_smooth(obj, True)
    return mod


def add_box(
    name,
    size,
    location=(0, 0, 0),
    rotation=(0, 0, 0),
    mat=None,
    parent=None,
    bevel=0.0,
    bevel_segments=2,
    uv_scale=0.5,
):
    """Add a UV-mapped box of exact dimensions (sx, sy, sz) centered at location."""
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

    apply_box_uv(obj, scale=uv_scale)
    obj.location = location
    obj.rotation_euler = rotation
    if mat:
        assign_mat(obj, mat)
    if parent:
        obj.parent = parent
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
    uv_scale=0.5,
):
    sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    return add_box(
        name, (sx, sy, sz), (cx, cy, cz), mat=mat, parent=parent, bevel=bevel, uv_scale=uv_scale
    )


def add_cylinder(
    name,
    radius,
    depth,
    location=(0, 0, 0),
    rotation=(0, 0, 0),
    segments=24,
    mat=None,
    parent=None,
    radius_top=None,
    smooth=True,
    uv_scale=0.5,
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

    apply_box_uv(obj, scale=uv_scale)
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
    segments=28,
    rings=18,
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
    uv_scale=0.45,
):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    hx = width_x * 0.5
    hy = depth_y * 0.5
    rx = max(0.02, hx - hip_inset_x)
    ry = max(0.02, hy - hip_inset_y)

    verts = [
        (-hx, -hy, 0.0),
        (hx, -hy, 0.0),
        (hx, hy, 0.0),
        (-hx, hy, 0.0),
        (-rx, -ry, height_z),
        (rx, -ry, height_z),
        (rx, ry, height_z),
        (-rx, ry, height_z),
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    apply_box_uv(obj, scale=uv_scale)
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
    uv_scale=0.5,
):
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

    apply_box_uv(obj, scale=uv_scale)
    obj.location = location
    if mat:
        assign_mat(obj, mat)
    if parent:
        obj.parent = parent
    return obj


def export_glb(filepath, draco=False, **options):
    """Export entire scene to a lightweight glTF 2.0 binary (.glb)."""
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
        export_draco_mesh_compression_enable=draco,
        **options,
    )
    print(f"[Blender] Exported GLB -> {filepath}")
