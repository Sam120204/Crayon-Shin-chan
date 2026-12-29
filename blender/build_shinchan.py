"""Build an articulated, anime-faithful 3D Crayon Shin-chan character in Blender 4.0."""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
import bmesh
from utils import (
    clear_scene,
    clear_mat_cache,
    make_mat,
    make_empty,
    assign_mat,
    set_smooth,
    add_sphere,
    add_cylinder,
    add_box,
    export_glb,
)


def create_potato_head(name, mat, parent):
    """Create Shin-chan's iconic asymmetric chubby-cheeked potato-shaped head."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=24, radius=0.175)

    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Slightly wider and slightly taller oval cranium
        x *= 1.12
        y *= 0.96
        z *= 1.04

        # Iconic chubby lower cheeks puffing outward (especially on sides & front-bottom)
        if z < 0.03:
            lower_factor = max(0.0, (-z + 0.03) / 0.21)
            cheek_bulge = math.sin(min(1.0, lower_factor) * math.pi * 0.85)
            # Asymmetric slight cartoon cheek puff on sides
            x *= 1.0 + 0.24 * cheek_bulge
            if y < 0:  # front face (-Y is front in Blender)
                y -= 0.038 * cheek_bulge * (1.0 - min(1.0, abs(x) / 0.24))

        # Slight jaw taper at very bottom
        if z < -0.11:
            taper = (-z - 0.11) / 0.08
            x *= max(0.76, 1.0 - 0.22 * taper)
            y *= max(0.80, 1.0 - 0.16 * taper)

        # Gentle forehead slope
        if z > 0.06 and y < 0:
            y *= 0.94

        v.co.x, v.co.y, v.co.z = x, y, z

    bm.to_mesh(mesh)
    bm.free()

    obj.location = (0.0, 0.0, 0.17)
    assign_mat(obj, mat)
    obj.parent = parent
    set_smooth(obj, True)
    return obj


def create_hair_cap(name, mat, parent):
    """Create Shin-chan's iconic buzz-cut dark hair cap with clean hairline."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=24, radius=0.181)

    verts_to_remove = []
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        x *= 1.13
        y *= 0.99
        z *= 1.06

        # Cut out front face area so hair sits like a crisp buzz-cut cap
        # Front is -Y; hairline is high in front, dips lower on sides & back
        hairline_z = 0.075 if y < -0.02 else (-0.015 if y > 0.04 else 0.045)
        if y < -0.045 and z < 0.082:
            verts_to_remove.append(v)
        elif y < 0.02 and z < 0.035 and abs(x) < 0.17:
            verts_to_remove.append(v)
        elif z < -0.055:
            verts_to_remove.append(v)
        else:
            v.co.x, v.co.y, v.co.z = x, y, z

    if verts_to_remove:
        bmesh.ops.delete(bm, geom=verts_to_remove, context="VERTS")

    bm.to_mesh(mesh)
    bm.free()

    obj.location = (0.0, 0.008, 0.176)
    assign_mat(obj, mat)
    obj.parent = parent
    set_smooth(obj, True)

    # Add a solidify modifier so hair has crisp stylized thickness
    mod = obj.modifiers.new(name="Solidify", type="SOLIDIFY")
    mod.thickness = 0.014
    mod.offset = 1.0
    return obj


def build_shinchan():
    clear_scene()
    clear_mat_cache()

    # Iconic Crayon Shin-chan Anime Color Palette
    mat_skin = make_mat("Shin_Skin", "#FFDFC0", roughness=0.72)
    mat_hair = make_mat("Shin_Hair", "#1E1F24", roughness=0.82)
    mat_brow = make_mat("Shin_Brow", "#16171A", roughness=0.78)
    mat_eye_black = make_mat("Shin_EyeBlack", "#121317", roughness=0.18)
    mat_white = make_mat("Shin_White", "#FFFFFF", roughness=0.35)
    mat_blush = make_mat("Shin_Blush", "#FF9A9E", roughness=0.75)
    mat_mouth = make_mat("Shin_Mouth", "#B52B3B", roughness=0.55)
    mat_tongue = make_mat("Shin_Tongue", "#F27988", roughness=0.55)
    mat_shirt = make_mat("Shin_RedShirt", "#E63935", roughness=0.68)
    mat_shirt_trim = make_mat("Shin_RedTrim", "#C92A26", roughness=0.72)
    mat_shorts = make_mat("Shin_YellowShorts", "#FCD12A", roughness=0.68)
    mat_sock = make_mat("Shin_WhiteSock", "#F7F8FA", roughness=0.75)
    mat_shoe = make_mat("Shin_YellowShoe", "#F7C91E", roughness=0.52)
    mat_sole = make_mat("Shin_ShoeSole", "#EFEFEF", roughness=0.75)

    root = make_empty("Shinchan_Root", (0, 0, 0))

    # --- PELVIS & SHORTS (Z = 0.29) ---
    pelvis = make_empty("Pelvis", (0, 0, 0.29), parent=root)
    add_cylinder(
        "Shorts_Waist",
        radius=0.132,
        radius_top=0.122,
        depth=0.13,
        location=(0, 0, 0.0),
        mat=mat_shorts,
        parent=pelvis,
    )
    # Cute rounded rear for Butt Dance (屁屁舞)
    add_sphere("Butt_L", 0.068, location=(-0.052, 0.068, -0.015), scale=(0.95, 0.9, 0.9), mat=mat_shorts, parent=pelvis)
    add_sphere("Butt_R", 0.068, location=(0.052, 0.068, -0.015), scale=(0.95, 0.9, 0.9), mat=mat_shorts, parent=pelvis)
    # Shorts cuffs
    add_cylinder("Shorts_LegL", 0.068, 0.075, location=(-0.068, 0, -0.055), mat=mat_shorts, parent=pelvis)
    add_cylinder("Shorts_LegR", 0.068, 0.075, location=(0.068, 0, -0.055), mat=mat_shorts, parent=pelvis)

    # --- LEGS (pivoted at hips Z = 0.24) ---
    for side, sx in [("L", -0.068), ("R", 0.068)]:
        leg = make_empty(f"Leg_{side}", (sx, 0.0, 0.24), parent=root)
        # Bare leg
        add_cylinder(f"Thigh_{side}", 0.044, 0.12, location=(0, 0, -0.065), mat=mat_skin, parent=leg)
        # White sock
        add_cylinder(f"Sock_{side}", 0.047, 0.065, location=(0, 0, -0.145), mat=mat_sock, parent=leg)
        # Yellow cartoon shoe (resting on Z=0 -> local z=-0.24)
        add_sphere(
            f"Shoe_{side}",
            0.055,
            location=(0, -0.028, -0.20),
            scale=(1.02, 1.48, 0.72),
            mat=mat_shoe,
            parent=leg,
        )
        add_cylinder(
            f"ShoeSole_{side}",
            0.054,
            0.018,
            location=(0, -0.025, -0.231),
            mat=mat_sole,
            parent=leg,
        )
        # Cute shoe toe cap accent
        add_sphere(
            f"ShoeToe_{side}",
            0.042,
            location=(0, -0.072, -0.204),
            scale=(1.0, 0.9, 0.65),
            mat=mat_white,
            parent=leg,
        )

    # --- TORSO (pivoted at waist Z = 0.34, child of Pelvis offset +0.05) ---
    torso = make_empty("Torso", (0, 0, 0.05), parent=pelvis)
    # Iconic bright red T-shirt
    add_cylinder(
        "Shirt_Body",
        radius=0.138,
        radius_top=0.118,
        depth=0.25,
        location=(0, 0, 0.125),
        mat=mat_shirt,
        parent=torso,
    )
    add_sphere(
        "Shirt_Belly",
        0.132,
        location=(0, -0.015, 0.08),
        scale=(1.02, 0.92, 0.85),
        mat=mat_shirt,
        parent=torso,
    )
    # Collar ring
    add_cylinder("Shirt_Collar", 0.088, 0.032, location=(0, 0, 0.252), mat=mat_shirt_trim, parent=torso)
    # Short neck
    add_cylinder("Neck", 0.055, 0.06, location=(0, 0, 0.275), mat=mat_skin, parent=torso)

    # --- ARMS (pivoted at shoulders relative to Torso) ---
    for side, sx in [("L", -0.142), ("R", 0.142)]:
        arm = make_empty(f"Arm_{side}", (sx, 0.0, 0.225), parent=torso)
        # Red short sleeve
        tilt = 0.35 if side == "L" else -0.35
        add_cylinder(
            f"Sleeve_{side}",
            0.052,
            0.095,
            location=(sx * 0.18, 0, -0.03),
            rotation=(0, tilt, 0),
            mat=mat_shirt,
            parent=arm,
        )
        # Bare arm
        add_cylinder(
            f"Forearm_{side}",
            0.035,
            0.14,
            location=(sx * 0.42, 0, -0.11),
            rotation=(0, tilt * 0.65, 0),
            mat=mat_skin,
            parent=arm,
        )
        # Chubby round cartoon hand
        add_sphere(
            f"Hand_{side}",
            0.044,
            location=(sx * 0.56, -0.008, -0.185),
            scale=(1.0, 0.95, 1.05),
            mat=mat_skin,
            parent=arm,
        )

    # --- HEAD (pivoted at neck top relative to Torso, world Z ~ 0.63) ---
    head = make_empty("Head", (0, 0, 0.295), parent=torso)
    create_potato_head("Head_Skin", mat_skin, head)
    create_hair_cap("Head_Hair", mat_hair, head)

    # Side ears
    add_sphere("Ear_L", 0.046, location=(-0.212, 0.015, 0.145), scale=(0.55, 0.85, 1.05), mat=mat_skin, parent=head)
    add_sphere("Ear_R", 0.046, location=(0.212, 0.015, 0.145), scale=(0.55, 0.85, 1.05), mat=mat_skin, parent=head)

    # --- ICONIC THICK BLACK EYEBROWS ---
    # Chunky curved caterpillar eyebrows — Shin-chan's #1 trademark!
    add_box(
        "Eyebrow_L",
        (0.088, 0.028, 0.034),
        location=(-0.068, -0.168, 0.228),
        rotation=(0.12, 0.08, -0.16),
        mat=mat_brow,
        parent=head,
        bevel=0.012,
    )
    add_box(
        "Eyebrow_R",
        (0.088, 0.028, 0.034),
        location=(0.068, -0.168, 0.228),
        rotation=(0.12, -0.08, 0.16),
        mat=mat_brow,
        parent=head,
        bevel=0.012,
    )

    # --- BIG EXPRESSIVE CARTOON EYES ---
    for side, ex in [("L", -0.064), ("R", 0.064)]:
        # White outer eye ring
        add_sphere(
            f"EyeWhite_{side}",
            0.038,
            location=(ex, -0.162, 0.162),
            scale=(1.05, 0.55, 1.08),
            mat=mat_white,
            parent=head,
        )
        # Glossy black pupil
        add_sphere(
            f"EyePupil_{side}",
            0.029,
            location=(ex, -0.178, 0.162),
            scale=(1.0, 0.45, 1.05),
            mat=mat_eye_black,
            parent=head,
        )
        # Cute anime highlight dot
        add_sphere(
            f"EyeHighlight_{side}",
            0.009,
            location=(ex - 0.010, -0.192, 0.172),
            scale=(1.0, 0.6, 1.0),
            mat=mat_white,
            parent=head,
        )

    # --- ROSY CHEEK BLUSHES ---
    add_sphere("Blush_L", 0.028, location=(-0.128, -0.162, 0.105), scale=(1.25, 0.35, 0.72), mat=mat_blush, parent=head)
    add_sphere("Blush_R", 0.028, location=(0.128, -0.162, 0.105), scale=(1.25, 0.35, 0.72), mat=mat_blush, parent=head)

    # --- PLAYFUL OVAL MOUTH ---
    add_sphere("Mouth_Open", 0.030, location=(0.0, -0.184, 0.072), scale=(1.05, 0.42, 0.92), mat=mat_mouth, parent=head)
    add_sphere("Mouth_Tongue", 0.019, location=(0.0, -0.190, 0.060), scale=(0.95, 0.38, 0.62), mat=mat_tongue, parent=head)

    out_dir = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "public", "models"))
    os.makedirs(out_dir, exist_ok=True)
    export_glb(os.path.join(out_dir, "shinchan.glb"))


if __name__ == "__main__":
    build_shinchan()
