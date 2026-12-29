"""Sculpt an authentic, high-detail chibi 3D Crayon Shin-chan in Blender 4.0.

Directly modeled after official 3D Crayon Shin-chan proportions:
- Chibi ~2.2-head proportion (big iconic peanut/potato head, compact boxy red tee & yellow shorts)
- Narrow rounded upper cranium pinching slightly at eyes, flaring into huge wide bulbous lower cheeks
- Short buzz-cut black hair cap with crisp curved hairline & sideburn tabs above low-set ears
- Chunky curved arched caterpillar eyebrows + delicate curved upper eyelid arcs
- Large close-set vertical-oval anime eyes with black outline rims, bright white sclera, big pupils & sparkle dots
- Cute low-set circular "O" mouth nestled between the plump cheeks
"""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
import bmesh
from mathutils import Vector, Matrix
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
    add_subsurf,
    export_glb,
)


def create_curved_tube(name, points, radii, segments=14, mat=None, parent=None):
    """Build a smooth capped 3D curved tube along a sequence of 3D points (for curved brows, eyelids, smile)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    rings = []
    n = len(points)
    for i, p in enumerate(points):
        p_vec = Vector(p)
        if i == 0:
            tangent = (Vector(points[1]) - p_vec).normalized()
        elif i == n - 1:
            tangent = (p_vec - Vector(points[i - 1])).normalized()
        else:
            tangent = (Vector(points[i + 1]) - Vector(points[i - 1])).normalized()

        up = Vector((0, 0, 1))
        if abs(tangent.dot(up)) > 0.92:
            up = Vector((1, 0, 0))
        side = tangent.cross(up).normalized()
        normal = side.cross(tangent).normalized()

        r = radii[i] if isinstance(radii, (list, tuple)) else radii
        ring = []
        for s in range(segments):
            ang = (2.0 * math.pi * s) / segments
            offset = (side * math.cos(ang) + normal * math.sin(ang)) * r
            ring.append(bm.verts.new(p_vec + offset))
        rings.append(ring)

    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segments):
            sn = (s + 1) % segments
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

    # Smooth hemispherical end caps
    start_tip = bm.verts.new(Vector(points[0]) - (Vector(points[1]) - Vector(points[0])).normalized() * (radii[0] if isinstance(radii, (list, tuple)) else radii) * 0.65)
    end_tip = bm.verts.new(Vector(points[-1]) + (Vector(points[-1]) - Vector(points[-2])).normalized() * (radii[-1] if isinstance(radii, (list, tuple)) else radii) * 0.65)
    for s in range(segments):
        sn = (s + 1) % segments
        bm.faces.new((rings[0][sn], rings[0][s], start_tip))
        bm.faces.new((rings[-1][s], rings[-1][sn], end_tip))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    if mat:
        assign_mat(obj, mat)
    if parent:
        obj.parent = parent
    set_smooth(obj, True)
    return obj


def create_shinchan_peanut_head(name, mat, parent):
    """Sculpt Shin-chan's unmistakable peanut/potato head with huge bulbous lower cheeks."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=1.0)

    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        # Base scale: height ~ 0.42m (z in [-0.20, 0.22])
        x = nx * 0.162
        y = ny * 0.155
        z = nz * 0.208

        # 1) Upper skull: slightly narrower & gently flat-topped dome
        if nz > 0.15:
            top_f = (nz - 0.15) / 0.85
            x *= 1.0 - 0.08 * top_f
            z *= 1.0 - 0.05 * (top_f ** 2)

        # 2) Subtle peanut pinch right around eye level (nz around 0.18)
        eye_band = math.exp(-((nz - 0.18) / 0.24) ** 2)
        x *= 1.0 - 0.07 * eye_band

        # 3) HUGE ICONIC BULBOUS LOWER CHEEKS (peaking around nz = -0.34!)
        cheek_bell = math.exp(-((nz + 0.34) / 0.36) ** 2)
        # Wide marshmallow cheeks flaring dramatically sideways!
        x *= 1.0 + 0.48 * cheek_bell
        # Plump forward cheek puff on front (-Y) face, slightly softer at nose bridge
        if ny < 0.15:
            front_w = max(0.0, (-ny + 0.15) / 1.15)
            # Slightly fuller cheeks on sides & lower front
            y -= 0.068 * cheek_bell * (front_w ** 0.85)
        else:
            # Slight back-of-head roundness
            y *= 1.0 + 0.08 * cheek_bell

        # 4) Soft flat minimal chin at very bottom
        if nz < -0.72:
            chin_f = (-nz - 0.72) / 0.28
            z += 0.025 * (chin_f ** 1.6)
            x *= 1.0 - 0.14 * chin_f

        # Slight authentic cartoon cheek asymmetry (classic Shin-chan silhouette!)
        if nx > 0 and nz < 0.05:
            x += 0.012 * cheek_bell * nx

        v.co = Vector((x, y, z))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj.location = (0.0, 0.0, 0.205)
    assign_mat(obj, mat)
    obj.parent = parent
    set_smooth(obj, True)
    return obj


def create_shinchan_hair_cap(name, mat, parent):
    """Create Shin-chan's crisp short black buzz-cut hair cap with curved forehead hairline & sideburn tabs."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=1.0)

    remove_verts = []
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        # Match upper head deformation with slight +0.008m shell expansion
        x = nx * 0.168
        y = ny * 0.162
        z = nz * 0.214
        if nz > 0.15:
            top_f = (nz - 0.15) / 0.85
            x *= 1.0 - 0.08 * top_f
            z *= 1.0 - 0.05 * (top_f ** 2)
        eye_band = math.exp(-((nz - 0.18) / 0.24) ** 2)
        x *= 1.0 - 0.06 * eye_band
        cheek_bell = math.exp(-((nz + 0.34) / 0.36) ** 2)
        x *= 1.0 + 0.25 * cheek_bell

        # Crisp curved forehead hairline: high across forehead (-Y), drops neatly on sides & back (+Y)
        if ny < -0.10:
            # Front forehead curve (slightly arched upward in middle)
            min_nz = 0.56 + 0.06 * math.cos(nx * math.pi)
        elif ny < 0.22:
            # Temple & sideburn transition
            t = (ny + 0.10) / 0.32
            min_nz = 0.56 * (1.0 - t) + 0.08 * t
        else:
            # Back buzz-cut hairline
            min_nz = -0.14

        if nz < min_nz:
            remove_verts.append(v)
        else:
            v.co = Vector((x, y, z))

    if remove_verts:
        bmesh.ops.delete(bm, geom=remove_verts, context="VERTS")

    bm.to_mesh(mesh)
    bm.free()

    obj.location = (0.0, 0.004, 0.209)
    assign_mat(obj, mat)
    obj.parent = parent
    set_smooth(obj, True)

    mod = obj.modifiers.new(name="Solidify", type="SOLIDIFY")
    mod.thickness = 0.012
    mod.offset = 1.0
    return obj


def build_shinchan():
    clear_scene()
    clear_mat_cache()

    # Authentic TV Anime / Shiro of Coal Town Color Palette
    mat_skin = make_mat("Shin_Skin", "#FFE2C4", roughness=0.72)
    mat_hair = make_mat("Shin_Hair", "#18191D", roughness=0.85)
    mat_black = make_mat("Shin_InkBlack", "#121316", roughness=0.28)
    mat_white = make_mat("Shin_White", "#FFFFFF", roughness=0.22)
    mat_blush = make_mat("Shin_Blush", "#FF9DA4", roughness=0.78)
    mat_mouth_in = make_mat("Shin_MouthDark", "#9E2430", roughness=0.45)
    mat_mouth_lip = make_mat("Shin_MouthLip", "#E24D5A", roughness=0.52)
    mat_shirt = make_mat("Shin_RedShirt", "#E6332D", roughness=0.66)
    mat_shirt_trim = make_mat("Shin_RedCollar", "#C9241F", roughness=0.72)
    mat_shorts = make_mat("Shin_YellowShorts", "#FFD72E", roughness=0.66)
    mat_sock = make_mat("Shin_WhiteSock", "#FAFBFD", roughness=0.78)
    mat_shoe = make_mat("Shin_YellowShoe", "#FFCE22", roughness=0.45)
    mat_sole = make_mat("Shin_ShoeSole", "#F2F0EA", roughness=0.72)

    root = make_empty("Shinchan_Root", (0, 0, 0))

    # --- PELVIS & BOXY YELLOW SHORTS (Z = 0.26) ---
    pelvis = make_empty("Pelvis", (0, 0, 0.26), parent=root)
    shorts = add_cylinder(
        "Shorts_Waist",
        radius=0.132,
        radius_top=0.122,
        depth=0.125,
        location=(0, 0, 0.0),
        mat=mat_shorts,
        parent=pelvis,
    )
    add_subsurf(shorts, 1)
    # Cute rounded cheeks for Butt Dance (屁屁舞)
    add_sphere("Butt_L", 0.064, location=(-0.052, 0.068, -0.015), scale=(0.95, 0.9, 0.9), mat=mat_shorts, parent=pelvis)
    add_sphere("Butt_R", 0.064, location=(0.052, 0.068, -0.015), scale=(0.95, 0.9, 0.9), mat=mat_shorts, parent=pelvis)
    add_cylinder("Shorts_LegL", 0.068, 0.072, radius_top=0.074, location=(-0.068, 0, -0.052), mat=mat_shorts, parent=pelvis)
    add_cylinder("Shorts_LegR", 0.068, 0.072, radius_top=0.074, location=(0.068, 0, -0.052), mat=mat_shorts, parent=pelvis)

    # --- STUBBY CHIBI LEGS, WHITE SOCKS & YELLOW SNEAKERS (Pivot Z = 0.21) ---
    for side, sx in [("L", -0.068), ("R", 0.068)]:
        leg = make_empty(f"Leg_{side}", (sx, 0.0, 0.21), parent=root)
        add_cylinder(f"Thigh_{side}", 0.036, 0.105, radius_top=0.042, location=(0, 0, -0.055), mat=mat_skin, parent=leg)
        # Cute rolled white sock
        add_cylinder(f"Sock_{side}", 0.040, 0.058, radius_top=0.044, location=(0, 0, -0.125), mat=mat_sock, parent=leg)
        # Sculpted rounded yellow slip-on shoe (resting cleanly on Z=0 -> local z=-0.21)
        add_sphere(
            f"Shoe_{side}",
            0.050,
            location=(0, -0.030, -0.174),
            scale=(0.96, 1.52, 0.72),
            mat=mat_shoe,
            parent=leg,
        )
        add_cylinder(
            f"ShoeSole_{side}",
            0.048,
            0.018,
            location=(0, -0.026, -0.201),
            mat=mat_sole,
            parent=leg,
        )
        add_sphere(
            f"ShoeToe_{side}",
            0.036,
            location=(0, -0.078, -0.180),
            scale=(1.0, 0.85, 0.62),
            mat=mat_white,
            parent=leg,
        )

    # --- BOXY BRIGHT RED T-SHIRT TORSO (Child of Pelvis) ---
    torso = make_empty("Torso", (0, 0, 0.045), parent=pelvis)
    shirt = add_cylinder(
        "Shirt_Body",
        radius=0.148,
        radius_top=0.114,
        depth=0.255,
        location=(0, 0, 0.128),
        mat=mat_shirt,
        parent=torso,
    )
    add_subsurf(shirt, 1)
    add_sphere("Shirt_Belly", 0.138, location=(0, -0.012, 0.078), scale=(1.04, 0.94, 0.82), mat=mat_shirt, parent=torso)
    # Crew collar & short neck
    add_cylinder("Shirt_Collar", 0.082, 0.030, location=(0, 0, 0.252), mat=mat_shirt_trim, parent=torso)
    add_cylinder("Neck", 0.048, 0.055, location=(0, 0, 0.275), mat=mat_skin, parent=torso)

    # --- ARMS WITH CHUBBY LITTLE HANDS & FINGERS ---
    for side, sx in [("L", -0.135), ("R", 0.135)]:
        arm = make_empty(f"Arm_{side}", (sx, 0.0, 0.218), parent=torso)
        sign = -1.0 if side == "L" else 1.0
        tilt = 0.52 * (-sign)  # arms angled playfully outward
        # Red short sleeve
        add_cylinder(
            f"Sleeve_{side}",
            0.048,
            0.095,
            radius_top=0.054,
            location=(sign * 0.035, 0, -0.028),
            rotation=(0, tilt, 0),
            mat=mat_shirt,
            parent=arm,
        )
        # Smooth skin arm
        add_cylinder(
            f"Forearm_{side}",
            0.029,
            0.135,
            radius_top=0.033,
            location=(sign * 0.088, 0, -0.102),
            rotation=(0, tilt * 0.72, 0),
            mat=mat_skin,
            parent=arm,
        )
        # Cute chubby hand + thumb + fingers
        hx, hy, hz = sign * 0.122, -0.008, -0.168
        add_sphere(f"Hand_{side}", 0.034, location=(hx, hy, hz), scale=(1.05, 0.88, 1.02), mat=mat_skin, parent=arm)
        add_sphere(f"Thumb_{side}", 0.015, location=(hx - sign * 0.016, hy - 0.020, hz + 0.008), scale=(0.9, 1.3, 0.9), mat=mat_skin, parent=arm)
        for fi, foff in enumerate([-0.016, 0.0, 0.016]):
            add_sphere(f"Finger_{side}_{fi}", 0.011, location=(hx + sign * 0.018, hy + foff * 0.7, hz - 0.022), scale=(0.8, 0.8, 1.4), mat=mat_skin, parent=arm)

    # --- ICONIC PEANUT-CHEEK HEAD (Pivot at neck top, world Z ~ 0.59) ---
    head = make_empty("Head", (0, 0, 0.285), parent=torso)
    create_shinchan_peanut_head("Head_Skin", mat_skin, head)
    create_shinchan_hair_cap("Head_Hair", mat_hair, head)

    # Low-set cute round ears (classic Shin-chan ear placement!)
    add_sphere("Ear_L", 0.046, location=(-0.188, 0.015, 0.195), scale=(0.55, 0.88, 1.12), mat=mat_skin, parent=head)
    add_sphere("Ear_R", 0.046, location=(0.188, 0.015, 0.195), scale=(0.55, 0.88, 1.12), mat=mat_skin, parent=head)
    # Crisp sideburn tabs in front of ears
    add_box("Sideburn_L", (0.016, 0.030, 0.048), (-0.166, -0.025, 0.242), mat=mat_hair, parent=head, bevel=0.006)
    add_box("Sideburn_R", (0.016, 0.030, 0.048), (0.166, -0.025, 0.242), mat=mat_hair, parent=head, bevel=0.006)

    # --- CHUNKY CURVED ARCHED CATERPILLAR EYEBROWS (Signature #1!) ---
    # Curved 3D arches following the forehead contour!
    brow_pts_r = [
        (0.016, -0.158, 0.308),
        (0.044, -0.161, 0.326),
        (0.076, -0.154, 0.325),
        (0.106, -0.136, 0.304),
    ]
    brow_pts_l = [(-x, y, z) for (x, y, z) in brow_pts_r]
    brow_radii = [0.018, 0.021, 0.020, 0.016]
    create_curved_tube("Eyebrow_R", brow_pts_r, brow_radii, mat=mat_black, parent=head)
    create_curved_tube("Eyebrow_L", brow_pts_l, brow_radii, mat=mat_black, parent=head)

    # --- DELICATE CURVED UPPER EYELID ARCS (Signature #2 — makes it unmistakably Shin-chan!) ---
    lid_pts_r = [
        (0.022, -0.160, 0.270),
        (0.056, -0.166, 0.285),
        (0.092, -0.152, 0.271),
    ]
    lid_pts_l = [(-x, y, z) for (x, y, z) in lid_pts_r]
    create_curved_tube("Eyelid_R", lid_pts_r, 0.0055, mat=mat_black, parent=head)
    create_curved_tube("Eyelid_L", lid_pts_l, 0.0055, mat=mat_black, parent=head)

    # --- LARGE CLOSE-SET VERTICAL-OVAL ANIME EYES (Signature #3!) ---
    for side, ex in [("L", -0.056), ("R", 0.056)]:
        yaw = 0.20 if side == "L" else -0.20
        # Bold black outer eye border
        add_sphere(
            f"EyeRim_{side}",
            0.044,
            location=(ex, -0.152, 0.228),
            scale=(0.94, 0.42, 1.12),
            rotation=(0, 0, yaw),
            mat=mat_black,
            parent=head,
        )
        # Pure bright white vertical-oval sclera
        add_sphere(
            f"EyeWhite_{side}",
            0.038,
            location=(ex, -0.162, 0.228),
            scale=(0.90, 0.36, 1.08),
            rotation=(0, 0, yaw),
            mat=mat_white,
            parent=head,
        )
        # Huge glossy black oval pupil
        add_sphere(
            f"EyePupil_{side}",
            0.028,
            location=(ex * 0.96, -0.172, 0.224),
            scale=(0.92, 0.32, 1.08),
            rotation=(0, 0, yaw),
            mat=mat_black,
            parent=head,
        )
        # Crisp bright white anime sparkle highlight!
        add_sphere(
            f"EyeHighlight_{side}",
            0.011,
            location=(ex - 0.008, -0.181, 0.236),
            scale=(1.0, 0.45, 1.0),
            mat=mat_white,
            parent=head,
        )

    # --- SOFT PINK CHEEK BLUSH ACCENTS ---
    add_sphere("Blush_L", 0.032, location=(-0.155, -0.172, 0.145), scale=(1.25, 0.28, 0.65), rotation=(0, 0, 0.48), mat=mat_blush, parent=head)
    add_sphere("Blush_R", 0.032, location=(0.155, -0.172, 0.145), scale=(1.25, 0.28, 0.65), rotation=(0, 0, -0.48), mat=mat_blush, parent=head)

    # --- CUTE LOW-SET CIRCULAR "O" MOUTH NESTLED BETWEEN THE BULBOUS CHEEKS ---
    add_sphere("Mouth_Rim", 0.027, location=(0.0, -0.194, 0.088), scale=(1.05, 0.36, 0.96), mat=mat_mouth_lip, parent=head)
    add_sphere("Mouth_Inner", 0.021, location=(0.0, -0.200, 0.088), scale=(1.0, 0.32, 0.90), mat=mat_mouth_in, parent=head)

    out_dir = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "public", "models"))
    os.makedirs(out_dir, exist_ok=True)
    export_glb(os.path.join(out_dir, "shinchan.glb"))


if __name__ == "__main__":
    build_shinchan()
