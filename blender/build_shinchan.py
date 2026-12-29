"""Sculpt a high-detail 3D Crayon Shin-chan in Blender 4.0 faithfully modeled after the Tripo3D H3.1 reference.

Key fidelity details matched across Front, 3/4, Side Profile, Back, and Clay views:
- Chibi ~2.15-head proportion (head ~45% of total height, compact boxy red tee, wide mustard-yellow shorts)
- Smooth rounded cranium with iconic forward-projecting lower cheek bulge visible in 3/4 & side profile
- Seamless 1024x512 painted head texture (baked into GLB) with:
  * Crisp charcoal-black buzz-cut hair cap, pointed sideburn triangles, clean ear arch & rounded nape
  * Iconic large round black eyes with big bright white circular centers & thin arched upper eyelid creases
  * Centered low-set small dark maroon-brown "o" mouth & subtle warm peach skin AO/grain
- Physically sculpted 3D thick arched black caterpillar eyebrows embossed cleanly on the forehead
- Sculpted ears with recessed inner concha
- Boxy bright-red A-line short-sleeve T-shirt with soft rounded tummy & crisp overhanging hem
- Loose mustard-yellow shorts with wide open cylindrical leg holes
- Short bare A-pose arms with cute stylized mitten-hands (separated inner thumb)
- Bare calves, cuffed off-white ankle socks, and bulbous warm ochre-caramel slip-on shoes
"""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
import bmesh
import numpy as np
from mathutils import Vector

from utils import (
    clear_scene,
    clear_mat_cache,
    make_mat,
    make_textured_mat,
    make_empty,
    assign_mat,
    set_smooth,
    add_sphere,
    add_cylinder,
    add_subsurf,
    export_glb,
)

TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def generate_tripo_head_texture():
    """Generate a razor-sharp 1024x512 equirectangular head texture (skin, hair, eyes, eyelids, mouth)."""
    W, H = 1024, 512
    u = (np.arange(W, dtype=np.float32) + 0.5) / W
    # Blender bpy.data.images pixels are bottom-to-top (v=0 at row 0, v=1 at row H-1)
    v = (np.arange(H, dtype=np.float32) + 0.5) / H
    U, V = np.meshgrid(u, v)

    # Exact spherical angles matching head UV projection:
    # phi = 0 is Front (-Y), +/-pi/2 are Right/Left sides, +/-pi is Back (+Y)
    # theta = 0 is equator, +pi/2 is top crown, -pi/2 is bottom chin
    phi = (U - 0.5) * (2.0 * math.pi)
    theta = (V - 0.5) * math.pi
    abs_phi = np.abs(phi)

    # 1) Base warm peach-tan skin (#F1BA96) with subtle painterly Tripo micro-grain + soft AO
    rng = np.random.default_rng(42)
    grain = rng.normal(0.0, 2.2, (H, W, 1)).astype(np.float32)
    img = np.zeros((H, W, 3), dtype=np.float32)
    img[:, :, 0] = 242.0
    img[:, :, 1] = 186.0
    img[:, :, 2] = 152.0

    # Gentle warm ambient occlusion under chin & jaw
    chin_ao = np.clip((-theta - 0.55) / 0.65, 0.0, 1.0)
    img -= chin_ao[:, :, None] * np.array([22.0, 24.0, 22.0], dtype=np.float32)

    # Very subtle warm cheek glow on front-lower cheeks
    for sgn in (-1.0, 1.0):
        d_cheek = np.sqrt(((phi - sgn * 0.58) / 0.32) ** 2 + ((theta + 0.24) / 0.24) ** 2)
        blush = np.exp(-(d_cheek ** 2)) * 0.14
        img[:, :, 0] += blush * 16.0
        img[:, :, 1] -= blush * 12.0
        img[:, :, 2] -= blush * 6.0

    # 2) Crisp Matte Charcoal-Black Buzz-Cut Hair Cap (front arch, sideburn triangles, ear cutout, rounded nape)
    front_t = np.clip(abs_phi / 0.92, 0.0, 1.0)
    front_curve = 0.61 - 0.24 * (front_t ** 2.2)

    # Sideburn dip in front of ear (peaking down around abs_phi = 1.08 rad)
    sideburn_dip = 0.36 * np.exp(-((abs_phi - 1.08) / 0.13) ** 2)

    # Clean arch up & over the ear (around abs_phi = 1.48 rad)
    ear_arch = 0.22 * np.exp(-((abs_phi - 1.48) / 0.22) ** 2)

    # Back skull sweeps cleanly down behind ears to rounded nape (abs_phi > 1.62 rad -> theta = -0.45)
    back_blend = 1.0 / (1.0 + np.exp(-(abs_phi - 1.72) * 8.5))
    nape_curve = -0.46 + 0.06 * np.cos((abs_phi - math.pi) * 2.0)

    side_line = front_curve - sideburn_dip + ear_arch
    theta_hair = side_line * (1.0 - back_blend) + nape_curve * back_blend

    hair_mask = np.clip((theta - theta_hair) * 55.0 + 0.5, 0.0, 1.0)
    hair_col = np.array([34.0, 33.0, 37.0], dtype=np.float32)
    img = img * (1.0 - hair_mask[:, :, None]) + hair_col * hair_mask[:, :, None]

    # 3) Iconic Tripo3D Large Round Black Eyes with Crisp White Circular Centers + Thin Eyelid Arcs
    eye_phi = 0.265
    eye_theta = 0.065
    for sgn in (-1.0, 1.0):
        ep = phi - sgn * eye_phi
        et = theta - eye_theta

        # Thin curved upper eyelid crease arc floating right above each eye
        lid_r = np.sqrt((ep / 0.175) ** 2 + ((et - 0.015) / 0.195) ** 2)
        lid_ring = np.clip(1.0 - np.abs(lid_r - 1.0) * 18.0, 0.0, 1.0)
        lid_arc_mask = np.clip((et - 0.065) * 32.0, 0.0, 1.0) * np.clip((0.17 - np.abs(ep)) * 30.0, 0.0, 1.0)
        lid_alpha = lid_ring * lid_arc_mask * 0.88
        img = img * (1.0 - lid_alpha[:, :, None]) + np.array([36.0, 30.0, 28.0], dtype=np.float32) * lid_alpha[:, :, None]

        # Large glossy-matte black eye disc (slightly vertical oval, just like step_6!)
        d_eye = np.sqrt((ep / 0.148) ** 2 + (et / 0.168) ** 2)
        eye_black = np.clip((1.0 - d_eye) * 36.0 + 0.5, 0.0, 1.0)
        img = img * (1.0 - eye_black[:, :, None]) + np.array([26.0, 26.0, 30.0], dtype=np.float32) * eye_black[:, :, None]

        # Large crisp white circular center (iconic Crayon Shin-chan style from step_6!)
        d_white = np.sqrt(((ep + sgn * 0.008) / 0.068) ** 2 + ((et - 0.004) / 0.078) ** 2)
        eye_white = np.clip((1.0 - d_white) * 32.0 + 0.5, 0.0, 1.0)
        img = img * (1.0 - eye_white[:, :, None]) + np.array([250.0, 250.0, 252.0], dtype=np.float32) * eye_white[:, :, None]

    # 4) Small Centered Low-Set Dark Maroon-Brown "o" Mouth (step_6 & step_8)
    m_phi = phi
    m_theta = theta + 0.395
    d_mouth = np.sqrt((m_phi / 0.064) ** 2 + (m_theta / 0.056) ** 2)
    mouth_mask = np.clip((1.0 - d_mouth) * 28.0 + 0.5, 0.0, 1.0)
    mouth_rim = np.clip((1.0 - np.abs(d_mouth - 0.92) * 8.0), 0.0, 1.0) * 0.35
    mouth_col = np.array([112.0, 44.0, 38.0], dtype=np.float32)
    lip_col = np.array([175.0, 92.0, 78.0], dtype=np.float32)
    img = img * (1.0 - mouth_rim[:, :, None]) + lip_col * mouth_rim[:, :, None]
    img = img * (1.0 - mouth_mask[:, :, None]) + mouth_col * mouth_mask[:, :, None]

    # Save directly as sRGB PNG using Blender's built-in image API
    rgb = np.clip(img + grain, 0.0, 255.0) / 255.0
    rgba = np.ones((H, W, 4), dtype=np.float32)
    rgba[:, :, :3] = rgb

    out_path = os.path.join(TEX_DIR, "shinchan_head_tripo.png")
    bimg = bpy.data.images.new("ShinHeadGen", width=W, height=H, alpha=False)
    bimg.pixels.foreach_set(rgba.ravel())
    bimg.filepath_raw = out_path
    bimg.file_format = "PNG"
    bimg.save()
    bpy.data.images.remove(bimg)
    return "shinchan_head_tripo.png"


def create_curved_tube(name, points, radii, segments=16, mat=None, parent=None):
    """Build a smooth capped 3D curved tube along a list of 3D points (for sculpted eyebrows)."""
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

    r_start = radii[0] if isinstance(radii, (list, tuple)) else radii
    r_end = radii[-1] if isinstance(radii, (list, tuple)) else radii
    t_start = (Vector(points[1]) - Vector(points[0])).normalized()
    t_end = (Vector(points[-1]) - Vector(points[-2])).normalized()
    start_tip = bm.verts.new(Vector(points[0]) - t_start * r_start * 0.72)
    end_tip = bm.verts.new(Vector(points[-1]) + t_end * r_end * 0.72)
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


def _deform_tripo_head_point(nx, ny, nz):
    """Exact analytical Tripo3D Shin-chan head sculpt matching Front, 3/4, Side Profile & Back views."""
    # Broad smooth chibi skull (height ~0.43m, width ~0.42m)
    x = nx * 0.194
    y = ny * 0.198
    z = nz * 0.214

    # Slight soft top dome flattening
    if nz > 0.35:
        tf = (nz - 0.35) / 0.65
        z -= 0.012 * (tf ** 1.8)

    # Iconic forward-projecting lower cheek bulge (clearly visible in Tripo3D 3/4 & side profile!)
    cheek_z = math.exp(-((nz + 0.26) / 0.34) ** 2)
    if ny < 0.15:
        front_f = max(0.0, (-ny + 0.15) / 1.15)
        y -= 0.072 * cheek_z * (front_f ** 1.15)

    # Soft full cheeks widening slightly in front view (NOT pinched!)
    x *= 1.0 + 0.14 * cheek_z

    # Gentle round chin tuck into the neck at bottom
    if nz < -0.68:
        cf = (-nz - 0.68) / 0.32
        z += 0.024 * (cf ** 1.6)
        x *= 1.0 - 0.16 * cf
        y *= 1.0 - 0.10 * cf

    return Vector((x, y, z))


def create_tripo_sculpted_head(name, mat, parent):
    """Create the smooth sculpted Tripo3D head with seam-free spherical UV mapping."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=44, radius=1.0)
    uv_layer = bm.loops.layers.uv.verify()

    # Store original unit sphere directions for exact UV projection before deforming
    vert_uvs = {}
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        phi = math.atan2(nx, -ny)
        theta = math.asin(max(-1.0, min(1.0, nz)))
        u = 0.5 + phi / (2.0 * math.pi)
        vv = 0.5 + theta / math.pi
        vert_uvs[v] = (u, vv)
        v.co = _deform_tripo_head_point(nx, ny, nz)

    # Assign seam-free UVs (fix back wrap-around seam where u crosses 0/1)
    for face in bm.faces:
        us = [vert_uvs[loop.vert][0] for loop in face.loops]
        crosses_seam = (max(us) - min(us)) > 0.5
        for loop in face.loops:
            u, vv = vert_uvs[loop.vert]
            if crosses_seam and u < 0.5:
                u += 1.0
            loop[uv_layer].uv = (u, vv)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj.location = (0.0, 0.0, 0.215)
    assign_mat(obj, mat)
    obj.parent = parent
    set_smooth(obj, True)
    return obj


def create_sculpted_ear(name, side_sign, mat, parent):
    """Create a rounded chibi ear with subtle sculpted inner concha depression (matches clay view step_18)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        x = nx * 0.036
        y = ny * 0.046
        z = nz * 0.062
        # Subtle inner concha scoop facing slightly forward-outward
        if ny < -0.15 and abs(nz) < 0.65:
            scoop = max(0.0, (-ny - 0.15) / 0.85) * (1.0 - (nz / 0.65) ** 2)
            y += 0.015 * scoop
        v.co = Vector((x, y, z))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj.location = (side_sign * 0.208, 0.018, 0.180)
    obj.rotation_euler = (0.0, side_sign * 0.14, side_sign * -0.15)
    assign_mat(obj, mat)
    obj.parent = parent
    set_smooth(obj, True)
    return obj


def create_boxy_red_shirt(name, mat, parent):
    """Sculpt Tripo3D's smooth boxy A-line red T-shirt with cute belly curve and overhanging straight hem."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    segs = 36
    # Profile slices from bottom hem (z=0.0) to collar (z=0.255): (z, rx, ry, y_shift)
    slices = [
        (0.000, 0.156, 0.132, -0.008),  # straight overhanging hem
        (0.018, 0.158, 0.136, -0.010),
        (0.075, 0.154, 0.142, -0.016),  # soft cute baby tummy curve in profile!
        (0.145, 0.144, 0.132, -0.010),
        (0.205, 0.132, 0.118, -0.004),
        (0.242, 0.112, 0.102, 0.000),   # rounded shoulder top
        (0.258, 0.074, 0.070, 0.000),   # crew collar opening
    ]

    rings = []
    for z, rx, ry, ysh in slices:
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            # Slightly boxy rounded-rectangle cross-section
            ca, sa = math.cos(ang), math.sin(ang)
            px = math.copysign(abs(ca) ** 0.88, ca) * rx
            py = math.copysign(abs(sa) ** 0.90, sa) * ry + ysh
            ring.append(bm.verts.new((px, py, z)))
        rings.append(ring)

    for r_i in range(len(rings) - 1):
        r0, r1 = rings[r_i], rings[r_i + 1]
        for i in range(segs):
            inext = (i + 1) % segs
            bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))

    # Cap bottom hem cleanly so overhang looks solid from below
    bot_center = bm.verts.new((0.0, -0.008, 0.012))
    top_center = bm.verts.new((0.0, 0.0, 0.254))
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((rings[0][inext], rings[0][i], bot_center))
        bm.faces.new((rings[-1][i], rings[-1][inext], top_center))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    assign_mat(obj, mat)
    obj.parent = parent
    set_smooth(obj, True)
    return obj


def build_shinchan():
    clear_scene()
    clear_mat_cache()

    head_tex_file = generate_tripo_head_texture()

    # Exact Tripo3D H3.1 Color Palette
    mat_head = make_textured_mat("Shin_TripoHead", head_tex_file, roughness=0.76)
    mat_skin = make_mat("Shin_Skin", "#F1BA96", roughness=0.76)
    mat_brow = make_mat("Shin_Brow", "#201F23", roughness=0.82)
    mat_shirt = make_mat("Shin_RedShirt", "#D63B34", roughness=0.72)
    mat_shorts = make_mat("Shin_MustardShorts", "#DFBF67", roughness=0.74)
    mat_sock = make_mat("Shin_WhiteSock", "#F4F3EE", roughness=0.78)
    mat_shoe = make_mat("Shin_OchreShoe", "#C67E2B", roughness=0.58)
    mat_sole = make_mat("Shin_ShoeSole", "#A6651F", roughness=0.76)

    root = make_empty("Shinchan_Root", (0, 0, 0))

    # --- PELVIS & LOOSE MUSTARD-YELLOW SHORTS (Z = 0.27) ---
    pelvis = make_empty("Pelvis", (0, 0, 0.27), parent=root)
    shorts_top = add_cylinder(
        "Shorts_Waist",
        radius=0.148,
        radius_top=0.140,
        depth=0.115,
        location=(0, -0.006, 0.012),
        mat=mat_shorts,
        parent=pelvis,
    )
    add_subsurf(shorts_top, 1)

    # Wide loose cylindrical shorts leg openings (iconic gap around bare calves, matching step_6 & step_18!)
    for side, sx in [("L", -0.072), ("R", 0.072)]:
        sleg = add_cylinder(
            f"Shorts_Leg{side}",
            radius=0.078,
            radius_top=0.074,
            depth=0.105,
            location=(sx, -0.005, -0.052),
            rotation=(0, 0.08 if side == "L" else -0.08, 0),
            mat=mat_shorts,
            parent=pelvis,
        )
        add_subsurf(sleg, 1)

    # Subtle rounded bottom for Butt Dance animation
    add_sphere("Butt_L", 0.062, location=(-0.052, 0.070, -0.005), scale=(0.95, 0.85, 0.88), mat=mat_shorts, parent=pelvis)
    add_sphere("Butt_R", 0.062, location=(0.052, 0.070, -0.005), scale=(0.95, 0.85, 0.88), mat=mat_shorts, parent=pelvis)

    # --- STRAIGHT BARE CALVES, CUFFED WHITE SOCKS & BULBOUS OCHRE SLIP-ON SHOES (Pivot Z = 0.20) ---
    for side, sx in [("L", -0.074), ("R", 0.074)]:
        leg = make_empty(f"Leg_{side}", (sx, 0.0, 0.20), parent=root)
        toe_yaw = 0.24 if side == "L" else -0.24  # cute relaxed standing toe-out stance (step_6!)

        # Bare leg / calf
        add_cylinder(f"Thigh_{side}", 0.031, 0.095, radius_top=0.038, location=(0, 0, -0.048), mat=mat_skin, parent=leg)
        # Cuffed off-white ankle sock
        add_cylinder(f"Sock_{side}", 0.032, 0.062, radius_top=0.036, location=(0, 0, -0.118), mat=mat_sock, parent=leg)
        add_cylinder(f"SockCuff_{side}", 0.038, 0.012, location=(0, 0, -0.090), mat=mat_sock, parent=leg)

        # Warm ochre-caramel rounded bulbous slip-on shoe (flat sole planted at Z=0 -> local z=-0.20)
        shoe_grp = make_empty(f"ShoeGrp_{side}", (0, -0.026, -0.168), parent=leg)
        shoe_grp.rotation_euler = (0, 0, toe_yaw)
        add_sphere(
            f"Shoe_{side}",
            0.044,
            location=(0, 0, 0.0),
            scale=(0.96, 1.54, 0.70),
            mat=mat_shoe,
            parent=shoe_grp,
        )
        # Slightly upturned rounded toe bump
        add_sphere(
            f"ShoeToe_{side}",
            0.034,
            location=(0, -0.044, 0.006),
            scale=(0.96, 1.05, 0.64),
            mat=mat_shoe,
            parent=shoe_grp,
        )
        add_cylinder(
            f"ShoeSole_{side}",
            0.042,
            0.014,
            location=(0, -0.006, -0.025),
            mat=mat_sole,
            parent=shoe_grp,
        )

    # --- BOXY BRIGHT-RED T-SHIRT TORSO (Child of Pelvis at +0.035 -> world Z = 0.305) ---
    torso = make_empty("Torso", (0, 0, 0.035), parent=pelvis)
    create_boxy_red_shirt("Shirt_Body", mat_shirt, torso)
    # Solid tucked neck connecting torso collar cleanly into the head base
    add_cylinder("Neck", 0.056, 0.105, location=(0, 0, 0.270), mat=mat_skin, parent=torso)

    # --- SHORT STUBBY A-POSE ARMS & CUTE MITTEN-THUMB HANDS (step_6, step_8, step_18) ---
    for side, sx in [("L", -0.128), ("R", 0.128)]:
        arm = make_empty(f"Arm_{side}", (sx, -0.012, 0.212), parent=torso)
        sign = -1.0 if side == "L" else 1.0
        tilt = -sign * 0.42  # relaxed natural downward A-pose!

        # Seamless flared red short sleeve
        sleeve = add_cylinder(
            f"Sleeve_{side}",
            radius=0.046,
            radius_top=0.040,
            depth=0.105,
            location=(sign * 0.028, 0, -0.035),
            rotation=(0, tilt, 0),
            mat=mat_shirt,
            parent=arm,
        )
        add_subsurf(sleeve, 1)

        # Short stubby bare forearm
        add_cylinder(
            f"Forearm_{side}",
            radius=0.027,
            radius_top=0.032,
            depth=0.115,
            location=(sign * 0.062, -0.006, -0.112),
            rotation=(0.06, tilt * 0.65, 0),
            mat=mat_skin,
            parent=arm,
        )

        # Stylized simplified rounded mitten-hand with distinct inner thumb (step_6 & step_18!)
        hx, hy, hz = sign * 0.082, -0.012, -0.174
        add_sphere(f"Hand_{side}", 0.034, location=(hx, hy, hz), scale=(0.94, 0.86, 1.08), mat=mat_skin, parent=arm)
        add_sphere(
            f"Thumb_{side}",
            0.016,
            location=(hx - sign * 0.024, hy - 0.014, hz + 0.008),
            scale=(0.88, 1.15, 0.95),
            mat=mat_skin,
            parent=arm,
        )

    # --- TRIPO3D-FAITHFUL HEAD + SCULPTED EARS + 3D ARCHED CATERPILLAR EYEBROWS ---
    head = make_empty("Head", (0, 0, 0.242), parent=torso)
    create_tripo_sculpted_head("Head_Skin", mat_head, head)
    create_sculpted_ear("Ear_L", -1.0, mat_skin, head)
    create_sculpted_ear("Ear_R", 1.0, mat_skin, head)

    # Sculpted 3D thick arched black caterpillar eyebrows embossed cleanly onto the forehead (step_6, step_8, step_18!)
    def brow_point(phi_deg, theta_deg, lift=0.008):
        p = math.radians(phi_deg)
        t = math.radians(theta_deg)
        nx = math.cos(t) * math.sin(p)
        ny = -math.cos(t) * math.cos(p)
        nz = math.sin(t)
        pt = _deform_tripo_head_point(nx, ny, nz)
        # Offset outward slightly along surface direction and add head mesh center Z (0.215)
        out = Vector((nx, ny, nz)).normalized() * lift
        return (pt.x + out.x, pt.y + out.y, pt.z + out.z + 0.215)

    brow_r_pts = [
        brow_point(7.5, 21.5, 0.009),
        brow_point(14.0, 26.8, 0.010),
        brow_point(22.5, 27.5, 0.010),
        brow_point(30.5, 22.8, 0.009),
        brow_point(36.0, 17.5, 0.008),
    ]
    brow_l_pts = [(-x, y, z) for (x, y, z) in brow_r_pts]
    brow_radii = [0.017, 0.022, 0.022, 0.019, 0.014]
    create_curved_tube("Eyebrow_R", brow_r_pts, brow_radii, mat=mat_brow, parent=head)
    create_curved_tube("Eyebrow_L", brow_l_pts, brow_radii, mat=mat_brow, parent=head)

    out_dir = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "public", "models"))
    os.makedirs(out_dir, exist_ok=True)
    export_glb(os.path.join(out_dir, "shinchan.glb"))


if __name__ == "__main__":
    build_shinchan()
