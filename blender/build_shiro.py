"""Sculpt an authentic 3D Shiro (小白) in Blender 4.0 faithfully matching the classic Crayon Shin-chan reference.

Key fidelity details matched to the user's reference image:
- Huge wide cotton-cloud shaped white head (wider than body!) with gentle organic fluffy contour ripples
- Seamless 1024x512 painted head texture (baked into GLB) with:
  * High, wide, thin curved black eyebrow arches (⌒   ⌒)
  * Small wide-set round black dot eyes (•       •)
  * Iconic wide rounded horizontal black nose/mouth bar with subtle central notch
- Playful wavy cloud-shaped white ears flaring outward to the sides
- Classic bright royal-blue collar (no oversized bell)
- Adorable compact sitting puppy body with stubby front legs, plump tucked hind haunches & paws
- Fluffy upward-curled comma-shaped wagging tail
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


def generate_shiro_head_texture():
    """Generate a crisp 1024x512 equirectangular head texture for Shiro's iconic face."""
    W, H = 1024, 512
    u = (np.arange(W, dtype=np.float32) + 0.5) / W
    v = (np.arange(H, dtype=np.float32) + 0.5) / H
    U, V = np.meshgrid(u, v)

    # phi = 0 is Front (-Y), +/-pi/2 are Right/Left sides, +/-pi is Back (+Y)
    # theta = 0 is equator, +pi/2 is crown, -pi/2 is bottom chin
    phi = (U - 0.5) * (2.0 * math.pi)
    theta = (V - 0.5) * math.pi

    # 1) Soft velvety cotton-white fur (#FDFDFC) with ultra-subtle painterly cotton grain + soft chin AO
    rng = np.random.default_rng(77)
    grain = rng.normal(0.0, 1.5, (H, W, 1)).astype(np.float32)
    img = np.zeros((H, W, 3), dtype=np.float32)
    img[:, :, 0] = 252.0
    img[:, :, 1] = 252.0
    img[:, :, 2] = 251.0

    chin_ao = np.clip((-theta - 0.62) / 0.65, 0.0, 1.0)
    img -= chin_ao[:, :, None] * np.array([16.0, 15.0, 12.0], dtype=np.float32)

    ink = np.array([22.0, 22.0, 26.0], dtype=np.float32)

    # 2) Iconic Wide-Set Small Round Black Dot Eyes + Big High Curved Eyebrow Arches (⌒   ⌒)
    # Matching the attached Shiro reference image!
    for sgn in (-1.0, 1.0):
        # Eye dots sit fairly wide apart and slightly below equator
        eye_p = sgn * 0.44
        eye_t = -0.02
        # Account for wide horizontal head aspect ratio (rx > rz -> compress phi slightly so dots look round)
        d_eye = np.sqrt(((phi - eye_p) / 0.068) ** 2 + ((theta - eye_t) / 0.088) ** 2)
        eye_mask = np.clip((1.0 - d_eye) * 28.0 + 0.5, 0.0, 1.0)
        img = img * (1.0 - eye_mask[:, :, None]) + ink * eye_mask[:, :, None]

        # Big high curved eyebrow arch curving gracefully up & over each eye (matches reference!)
        # Center of arch sits slightly above & inward of the eye dot
        arc_p = sgn * 0.42
        arc_t = 0.06
        ap = phi - arc_p
        at = theta - arc_t
        r_arc = np.sqrt((ap / 0.255) ** 2 + (at / 0.345) ** 2)
        ring = np.clip(1.0 - np.abs(r_arc - 1.0) * 14.5, 0.0, 1.0)
        # Keep the top dome arc sweeping higher on the inner side and curving down past the outer side
        ang = np.arctan2(at / 0.345, (sgn * ap) / 0.255)  # 0=outer, pi/2=top, pi=inner
        arc_span = np.clip((ang + 0.12) * 18.0, 0.0, 1.0) * np.clip((2.58 - ang) * 18.0, 0.0, 1.0)
        brow_alpha = ring * arc_span
        img = img * (1.0 - brow_alpha[:, :, None]) + ink * brow_alpha[:, :, None]

    # 3) Iconic Wide Rounded Horizontal Black Nose-Bar / Mouth with Subtle Center Dip (from reference!)
    # Capsule / twin-lobe rounded horizontal bar centered at phi = 0, theta = -0.34
    bar_half_w = 0.175
    bar_t = -0.345
    # Slight cute upward wave at center + rounded ends
    clamped_p = np.clip(phi, -bar_half_w, bar_half_w)
    # Gentle arch curve following the reference's slightly curved black snout bar
    bar_curve_t = bar_t - 0.018 * (clamped_p / bar_half_w) ** 2 + 0.012 * np.exp(-((phi / 0.06) ** 2))
    d_bar = np.sqrt(((phi - clamped_p) / 0.055) ** 2 + ((theta - bar_curve_t) / 0.068) ** 2)
    bar_mask = np.clip((1.0 - d_bar) * 28.0 + 0.5, 0.0, 1.0)
    img = img * (1.0 - bar_mask[:, :, None]) + ink * bar_mask[:, :, None]

    # Save directly via Blender's native image API
    rgb = np.clip(img + grain, 0.0, 255.0) / 255.0
    rgba = np.ones((H, W, 4), dtype=np.float32)
    rgba[:, :, :3] = rgb

    out_path = os.path.join(TEX_DIR, "shiro_head_anime.png")
    bimg = bpy.data.images.new("ShiroHeadGen", width=W, height=H, alpha=False)
    bimg.pixels.foreach_set(rgba.ravel())
    bimg.filepath_raw = out_path
    bimg.file_format = "PNG"
    bimg.save()
    bpy.data.images.remove(bimg)
    return "shiro_head_anime.png"


def create_fluffy_cloud_head(name, mat, parent):
    """Sculpt Shiro's signature huge wide fluffy cotton-cloud head with gentle organic puff ripples."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=60, v_segments=40, radius=1.0)
    uv_layer = bm.loops.layers.uv.verify()

    vert_uvs = {}
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        phi = math.atan2(nx, -ny)
        theta = math.asin(max(-1.0, min(1.0, nz)))
        u = 0.5 + phi / (2.0 * math.pi)
        vv = 0.5 + theta / math.pi
        vert_uvs[v] = (u, vv)

        # Wide cotton-cloud silhouette (much wider than tall — classic Shiro!)
        x = nx * 0.178
        y = ny * 0.132
        z = nz * 0.124

        # Extra plump rounded lower cheeks (matches attached reference silhouette!)
        if nz < 0.15:
            cheek_f = math.exp(-((nz + 0.25) / 0.45) ** 2)
            x *= 1.0 + 0.10 * cheek_f
            if ny < 0:
                y -= 0.014 * cheek_f * (-ny)

        # Gentle, organic cotton-ball fluff undulations around the outer perimeter (NOT on center eyes!)
        perim = max(0.0, 1.0 - max(0.0, -ny) * 0.65)
        fluff = (
            0.0055 * math.sin(phi * 7.0 + nz * 4.0)
            + 0.0040 * math.cos(phi * 5.0 - nz * 6.0)
        ) * perim
        r_len = math.sqrt(x * x + y * y + z * z) + 1e-6
        x += (x / r_len) * fluff
        y += (y / r_len) * fluff
        z += (z / r_len) * fluff

        v.co = Vector((x, y, z))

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

    obj.location = (0.0, 0.0, 0.105)
    assign_mat(obj, mat)
    obj.parent = parent
    set_smooth(obj, True)
    return obj


def create_fluffy_ear(name, side_sign, mat, parent):
    """Create Shiro's playful outward-flaring wavy cloud-paddle ear (matching the attached image)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    segs = 20
    # Ear sweeps outward along side_sign * X with a cute wavy cloud-paddle profile!
    # (x_dist, z_offset, r_y, r_z)
    slices = [
        (0.000, 0.000, 0.022, 0.024),
        (0.032, 0.012, 0.026, 0.030),
        (0.068, 0.004, 0.024, 0.026),  # slight adorable wavy pinch
        (0.106, 0.016, 0.030, 0.038),  # wider rounded cloud tip!
        (0.138, 0.012, 0.026, 0.034),
    ]
    rings = []
    for xd, zd, ry, rz in slices:
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            px = side_sign * xd
            py = math.cos(ang) * ry
            pz = zd + math.sin(ang) * rz
            ring.append(bm.verts.new((px, py, pz)))
        rings.append(ring)

    for r_i in range(len(rings) - 1):
        r0, r1 = rings[r_i], rings[r_i + 1]
        for i in range(segs):
            inext = (i + 1) % segs
            if side_sign > 0:
                bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
            else:
                bm.faces.new((r0[inext], r0[i], r1[i], r1[inext]))

    # Rounded ear tip dome cap
    tip_pt = bm.verts.new((side_sign * 0.156, 0.0, 0.008))
    root_pt = bm.verts.new((0.0, 0.0, 0.0))
    for i in range(segs):
        inext = (i + 1) % segs
        if side_sign > 0:
            bm.faces.new((rings[-1][i], rings[-1][inext], tip_pt))
            bm.faces.new((rings[0][inext], rings[0][i], root_pt))
        else:
            bm.faces.new((rings[-1][inext], rings[-1][i], tip_pt))
            bm.faces.new((rings[0][i], rings[0][inext], root_pt))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    # Attach at upper-outer sides of the cloud head, flaring playfully outward & slightly up!
    obj.location = (side_sign * 0.148, 0.005, 0.172)
    obj.rotation_euler = (0.0, side_sign * -0.22, side_sign * -0.10)
    assign_mat(obj, mat)
    obj.parent = parent
    set_smooth(obj, True)
    return obj


def create_curved_fluffy_tail(name, mat, parent):
    """Create Shiro's iconic fluffy upward-curled comma tail (matching the attached image)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    segs = 18
    # Tail extends back (+Y) and curls cheerfully up & slightly forward like a fluffy comma!
    pts = [
        (0.00, 0.000, 0.000),
        (0.01, 0.048, 0.014),
        (0.02, 0.088, 0.052),
        (0.02, 0.096, 0.102),
        (0.01, 0.068, 0.132),
        (0.00, 0.042, 0.128),
    ]
    radii = [0.024, 0.032, 0.040, 0.042, 0.034, 0.022]

    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        pv = Vector(p)
        if i == 0:
            tan = (Vector(pts[1]) - pv).normalized()
        elif i == n - 1:
            tan = (pv - Vector(pts[i - 1])).normalized()
        else:
            tan = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        ref = Vector((1, 0, 0))
        side = tan.cross(ref).normalized()
        up = side.cross(tan).normalized()
        r = radii[i]
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            ring.append(bm.verts.new(pv + (side * math.cos(ang) + up * math.sin(ang)) * r))
        rings.append(ring)

    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

    tip = bm.verts.new(Vector(pts[-1]) + (Vector(pts[-1]) - Vector(pts[-2])).normalized() * 0.018)
    root = bm.verts.new(Vector(pts[0]))
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((rings[-1][s], rings[-1][sn], tip))
        bm.faces.new((rings[0][sn], rings[0][s], root))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    assign_mat(obj, mat)
    obj.parent = parent
    set_smooth(obj, True)
    return obj


def build_shiro():
    clear_scene()
    clear_mat_cache()

    head_tex_file = generate_shiro_head_texture()

    mat_head = make_textured_mat("Shiro_AnimeHead", head_tex_file, roughness=0.80)
    mat_fur = make_mat("Shiro_Fur", "#FCFCFB", roughness=0.80)
    mat_collar = make_mat("Shiro_BlueCollar", "#2678D0", roughness=0.52)

    root = make_empty("Shiro_Root", (0, 0, 0))

    # --- COMPACT FLUFFY SITTING BODY (matches user's attached Shiro sitting pose!) ---
    body_grp = make_empty("Shiro_Body", (0, 0, 0.0), parent=root)

    # Plump pear-shaped sitting torso (resting cleanly on Z = 0)
    torso = add_cylinder(
        "Body_Torso",
        radius=0.112,
        radius_top=0.072,
        depth=0.205,
        location=(0, 0.015, 0.112),
        mat=mat_fur,
        parent=body_grp,
    )
    add_subsurf(torso, 1)
    # Soft rounded sitting belly/rump cushion
    add_sphere("Body_Rump", 0.118, location=(0, 0.032, 0.095), scale=(1.08, 1.05, 0.82), mat=mat_fur, parent=body_grp)

    # Two cute stubby straight front legs & rounded paws planted in front
    for side, lx in [("FL", -0.044), ("FR", 0.044)]:
        add_cylinder(f"Leg_{side}", 0.026, 0.115, radius_top=0.030, location=(lx, -0.058, 0.062), mat=mat_fur, parent=body_grp)
        add_sphere(f"Paw_{side}", 0.030, location=(lx, -0.072, 0.022), scale=(0.95, 1.22, 0.72), mat=mat_fur, parent=body_grp)

    # Cute tucked bent hind haunches & side paws (signature sitting Shiro pose from reference!)
    for side, hx in [("BL", -0.095), ("BR", 0.095)]:
        add_sphere(f"Haunch_{side}", 0.064, location=(hx, 0.020, 0.062), scale=(0.82, 1.15, 0.94), mat=mat_fur, parent=body_grp)
        add_sphere(f"Paw_{side}", 0.032, location=(hx * 1.05, -0.038, 0.024), scale=(0.92, 1.28, 0.74), mat=mat_fur, parent=body_grp)

    # Classic bright royal-blue collar around Shiro's fluffy neck (matches attached image!)
    collar = add_cylinder(
        "Collar",
        radius=0.074,
        radius_top=0.070,
        depth=0.034,
        location=(0, -0.008, 0.214),
        rotation=(0.14, 0, 0),
        mat=mat_collar,
        parent=body_grp,
    )
    add_subsurf(collar, 1)

    # --- HUGE WIDE FLUFFY COTTON-CLOUD HEAD (with slight adorable head tilt like reference!) ---
    head = make_empty("Shiro_Head", (0, -0.015, 0.218), parent=body_grp)
    head.rotation_euler = (0.0, 0.0, 0.0)  # subtle tilt animated in ShiroController!
    create_fluffy_cloud_head("Head_Sculpt", mat_head, head)
    create_fluffy_ear("Shiro_Ear_L", -1.0, mat_fur, head)
    create_fluffy_ear("Shiro_Ear_R", 1.0, mat_fur, head)

    # --- ICONIC FLUFFY UPWARD-CURLED COMMA TAIL ---
    tail = make_empty("Shiro_Tail", (0.02, 0.125, 0.055), parent=body_grp)
    create_curved_fluffy_tail("Tail_Fluff", mat_fur, tail)

    out_dir = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "public", "models"))
    os.makedirs(out_dir, exist_ok=True)
    export_glb(os.path.join(out_dir, "shiro.glb"))


if __name__ == "__main__":
    build_shiro()
