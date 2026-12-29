"""Sculpt an adorable, smooth anime Shiro (小白) in Blender 4.0 inspired by official 3D Crayon Shin-chan art."""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
import bmesh
from mathutils import Vector
from utils import (
    clear_scene,
    clear_mat_cache,
    make_mat,
    make_empty,
    assign_mat,
    set_smooth,
    add_sphere,
    add_cylinder,
    export_glb,
)


def create_smooth_dog_head(name, mat, parent):
    """Sculpt Shiro's smooth organic white anime puppy head with gentle snout & plump cheeks."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=36, v_segments=24, radius=1.0)
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        x = nx * 0.142
        y = ny * 0.135
        z = nz * 0.122
        # Cute wide lower puppy cheeks
        if nz < 0.05:
            cf = math.exp(-((nz + 0.25) / 0.45) ** 2)
            x *= 1.0 + 0.18 * cf
        # Soft protruding anime dog snout toward -Y (front)
        if ny < -0.25 and abs(nx) < 0.65 and nz < 0.35 and nz > -0.55:
            sf = max(0.0, (-ny - 0.25) / 0.75) * max(0.0, 1.0 - (abs(nx) / 0.65) ** 2)
            y -= 0.068 * sf
            z -= 0.015 * sf
        v.co = Vector((x, y, z))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj.location = (0, 0, 0.05)
    assign_mat(obj, mat)
    obj.parent = parent
    set_smooth(obj, True)
    return obj


def build_shiro():
    clear_scene()
    clear_mat_cache()

    mat_fur = make_mat("Shiro_Fur", "#FFFFFF", roughness=0.78)
    mat_fur_soft = make_mat("Shiro_FurSoft", "#F6F8FC", roughness=0.82)
    mat_collar = make_mat("Shiro_Collar", "#2E86DE", roughness=0.45)
    mat_tag = make_mat("Shiro_Tag", "#FFD23F", roughness=0.28, metallic=0.45)
    mat_black = make_mat("Shiro_Black", "#15161A", roughness=0.20)
    mat_blush = make_mat("Shiro_Blush", "#FFB3BC", roughness=0.75)

    root = make_empty("Shiro_Root", (0, 0, 0))
    body_grp = make_empty("Shiro_Body", (0, 0, 0.165), parent=root)

    # Smooth elongated jellybean white anime puppy body
    add_sphere("Body_Core", 0.142, location=(0, 0.01, 0.0), scale=(0.94, 1.38, 0.88), mat=mat_fur, parent=body_grp)
    add_sphere("Body_Chest", 0.115, location=(0, -0.105, 0.025), scale=(0.98, 0.92, 0.96), mat=mat_fur, parent=body_grp)

    # Sky-blue collar + golden bell tag
    add_cylinder(
        "Collar",
        radius=0.092,
        depth=0.028,
        location=(0, -0.115, 0.092),
        rotation=(0.48, 0, 0),
        mat=mat_collar,
        parent=body_grp,
    )
    add_sphere("Collar_Tag", 0.022, location=(0, -0.192, 0.052), mat=mat_tag, parent=body_grp)

    # 4 smooth tapered cute puppy legs
    paw_coords = [
        ("FL", -0.072, -0.102),
        ("FR", 0.072, -0.102),
        ("BL", -0.072, 0.108),
        ("BR", 0.072, 0.108),
    ]
    for pname, px, py in paw_coords:
        add_cylinder(f"Leg_{pname}", 0.030, 0.135, radius_top=0.042, location=(px, py, -0.095), mat=mat_fur, parent=body_grp)
        add_sphere(f"Paw_{pname}", 0.036, location=(px, py - 0.016, -0.150), scale=(0.96, 1.25, 0.65), mat=mat_fur_soft, parent=body_grp)

    # --- SMOOTH SCULPTED ANIME PUPPY HEAD ---
    head = make_empty("Shiro_Head", (0, -0.148, 0.132), parent=body_grp)
    create_smooth_dog_head("Head_Sculpt", mat_fur, head)

    # Cute tapered floppy anime puppy ears (angled slightly outward)
    add_sphere("Shiro_Ear_L", 0.048, location=(-0.145, 0.015, 0.075), scale=(0.48, 0.72, 1.55), rotation=(0.15, 0.42, 0.12), mat=mat_fur_soft, parent=head)
    add_sphere("Shiro_Ear_R", 0.048, location=(0.145, 0.015, 0.075), scale=(0.48, 0.72, 1.55), rotation=(0.15, -0.42, -0.12), mat=mat_fur_soft, parent=head)

    # Expressive glossy black oval puppy eyes + button nose + rosy cheeks
    add_sphere("Eye_L", 0.017, location=(-0.054, -0.128, 0.088), scale=(0.85, 0.55, 1.15), mat=mat_black, parent=head)
    add_sphere("Eye_R", 0.017, location=(0.054, -0.128, 0.088), scale=(0.85, 0.55, 1.15), mat=mat_black, parent=head)
    add_sphere("Nose", 0.023, location=(0, -0.198, 0.050), scale=(1.25, 0.80, 0.85), mat=mat_black, parent=head)
    add_sphere("Blush_L", 0.022, location=(-0.095, -0.115, 0.048), scale=(1.2, 0.35, 0.65), mat=mat_blush, parent=head)
    add_sphere("Blush_R", 0.022, location=(0.095, -0.115, 0.048), scale=(1.2, 0.35, 0.65), mat=mat_blush, parent=head)

    # --- HAPPY CURVED PUPPY TAIL ---
    tail = make_empty("Shiro_Tail", (0, 0.195, 0.045), parent=body_grp)
    add_sphere("Tail_Base", 0.042, location=(0, 0.032, 0.045), scale=(0.78, 0.88, 1.55), rotation=(0.55, 0, 0), mat=mat_fur, parent=tail)
    add_sphere("Tail_Tip", 0.034, location=(0, 0.068, 0.105), scale=(0.85, 0.95, 1.15), mat=mat_fur, parent=tail)

    out_dir = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "public", "models"))
    os.makedirs(out_dir, exist_ok=True)
    export_glb(os.path.join(out_dir, "shiro.glb"))


if __name__ == "__main__":
    build_shiro()
