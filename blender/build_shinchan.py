"""Shin-chan. Section heights are measured up from the soles in the standing pose."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from character_shapes import (
    Face, SIDES, export_character, joint, loft, mesh, join_rings, power, sweep,
)
from utils import clear_mat_cache, clear_scene, make_mat, make_textured_mat

SKIN = '#F3B697'
INK = '#100D14'


def scalp_material():
    """The UV seam runs down the nape. The hairline is indexed by azimuth and height."""
    width, height = 1024, 512
    angle = np.abs(np.linspace(-180, 180, width, dtype=np.float32))
    z = np.linspace(150, 296, height, dtype=np.float32)[:, None]
    line = np.interp(angle, [0, 16, 34, 48, 54, 58, 60, 62, 65, 72, 83, 94, 123, 150, 180],
                     [285, 284, 280, 274, 269, 259, 242, 205, 218, 213, 196, 168, 169, 168, 168])
    mask = np.clip((z-line+0.4)/0.8, 0, 1)
    rgba = np.ones((height, width, 4), dtype=np.float32)
    rgba[:, :, :3] = (np.array([243, 182, 151]) + mask[:, :, None] *
                      np.array([-229, -170, -134])) / 255
    texture = bpy.data.images.new('Scalp', width=width, height=height, alpha=False)
    texture.pixels.foreach_set(rgba.ravel())
    texture.filepath_raw = str(HERE / 'textures' / 'shinchan_head_tripo.png')
    texture.file_format = 'PNG'
    texture.save()
    bpy.data.images.remove(texture)
    return make_textured_mat('Shin_Head', 'shinchan_head_tripo.png')


def build_head(torso, skin, ink):
    pivot = joint('Head', torso, (0, 0, 93))
    head = joint('Face_Origin', pivot, (0, 0, -183))
    # Independent front/back depths leave a round skull behind the protruding cheek.
    # The lower edge rises towards the ear instead of forming a central pointed chin.
    sections = [
        # z, half-width, front, back, vertical rise at rear
        (159,  8,  45, -36,  0),
        (160, 35,  67,  -4,  2),
        (163, 55,  81,  28,  4),
        (170, 69,  86,  50,  4),
        (181, 76,  92,  64,  3),
        (193, 79,  94,  72,  1),
        (205, 78,  91,  76,  0),
        (213, 76,  85,  77,  0),
        (216, 75,  77,  77,  0),
        (219, 74,  75,  77,  0),
        (228, 73,  74,  76,  0),
        (239, 72,  72,  73,  0),
        (252, 69,  68,  67,  0),
        (268, 61,  58,  57,  0),
        (281, 47,  44,  44,  0),
        (290, 28,  26,  26,  0),
        (294,  8,   8,   8,  0),
    ]
    rows, uv = [], []
    count = 80
    for z, width, front, back, rise in sections:
        ring = []
        for i in range(count):
            a = math.tau * (i / count - 0.5)
            c = math.cos(a)
            x = width * math.sin(a)
            y = (back-front)/2 - (back+front)/2 * c
            height = z + rise * (1-c) * 0.5
            ring.append((x, y, height))
            uv.append((i/count, (height-150)/146))
        rows.append(ring)
    skull = mesh('Head_Skin', head, scalp_material(), *join_rings(rows), smooth=1)
    layer = skull.data.uv_layers.new(name='Scalp')
    for poly in skull.data.polygons:
        wrap = max(uv[i][0] for i in poly.vertices) - min(uv[i][0] for i in poly.vertices) > 0.5
        for loop in poly.loop_indices:
            u,v = uv[skull.data.loops[loop].vertex_index]
            layer.data[loop].uv = (u + int(wrap and u < 0.5), v)

    face = Face(skull)
    white = make_mat('Shin_Highlight', '#FFFDF9')
    for side, sign in SIDES:
        loft('Ear_' + side, head, skin, [
            (184, 3, 3, sign*77, -28), (187, 8, 6, sign*79, -26),
            (193, 11, 10, sign*79, -19), (201, 12, 12, sign*78, -14),
            (211, 11, 9, sign*76, -17), (221, 7, 7, sign*74, -22),
            (224, 3, 3, sign*72, -24),
        ], smooth=2)
        sweep('Ink_EarFold_' + side, head, ink, [
            (sign*84,-19,215,.35,.35), (sign*88,-13,208,1,1),
            (sign*90,-11,200,1,1), (sign*90,-17,196,1,1), (sign*89,-23,192,.55,.55)
        ], ref=(1,0,0))
        x = sign*23.5
        face.oval('Eye_' + side, ink, x, 231.5, 14.6, 14.3)
        face.oval('Eye_Light_' + side, white, x-0.5, 231.7, 5.5, 5.1, 1.4)

        face.line('Eye_Rest_' + side, ink, [
            (x+15*u, 231-1.5*u*u, .5+.58*(1-u*u)) for u in (i/8 for i in range(-8,9))
        ]).scale = (0.001,)*3
        lid, brow = [], []
        for i in range(25):
            t = i/24
            lid.append((sign*(5+40*t), 244-3*t+16*math.sin(math.pi*t)**0.8,
                        0.42+0.58*math.sin(math.pi*t)**0.45))
            # Two blunt, high peaks and rounded tips, following the forehead curvature.
            peak = 1 - math.sqrt((2*t-1)**2 + 0.026)
            brow.append((sign*(12+31*t), 269+14.5*peak-4*t, 5.1+1.3*math.sin(math.pi*t)))
        face.line('Eye_Lid_' + side, ink, lid)
        for index, direction in [(0, -1), (-1, 1)]:
            x, z, r = brow[index]
            cap = [(x+sign*direction*d, z-d*0.85, radius) for d,radius in [(2,4.1),(3.3,2.5),(3.8,0.8)]]
            brow = list(reversed(cap))+brow if index == 0 else brow+cap
        face.line('Eyebrow_' + side, ink, brow, 1.5)

    # The resting arc opens into the large oval seen in the standing reference.
    def arc(u, v):
        return -1 + u*8.3, 172.0 + 1.8*(1-u*u) + v*1.12
    face.oval('Mouth_Rim', ink, -1, 178, 13.2, 14.0, 0.9, arc)
    face.oval('Mouth_Inside', make_mat('Shin_Mouth', '#873D49'), -1, 178, 11.1, 11.8, 1.7,
              lambda u, v: (-1+u*6, 173+v*0.01))


def edge_band(name, parent, ink, section, exponent, warp):
    """Trace the fabric edge with a narrow rolled seam, including at grazing angles."""
    z,w,d,x,y = section
    rows = []
    samples = 80
    for j in range(8):
        t = math.tau*j/8
        row = []
        for i in range(samples):
            a = math.tau*i/samples
            px = x + (w+math.cos(t))*power(math.sin(a), exponent)
            py = y - (d+math.cos(t))*power(math.cos(a), exponent)
            row.append(warp(px, py, z+math.sin(t), a))
        rows.append(row)
    verts, faces = join_rings(rows)
    faces = faces[1:-1]
    last = len(verts) - samples
    for i in range(samples):
        j = (i+1)%samples
        faces.append((last+i, last+j, j, i))
    mesh('Ink_' + name, parent, ink, verts, faces)


def build_shorts(pelvis, yellow, ink):
    # Broad, almost straight hems folded around a shallow V at the inner seam.
    def cuff(x, y, z, angle):
        fold = max(0, 1-abs(x)/7.8) * max(0, 1-(z+27)/24)
        return x, y*(1-0.22*fold), z+12*fold+0.6*math.cos(6*angle)

    shorts = loft('Shorts', pelvis, yellow, [
        (-27, 61, 39, 0, 0), (-27, 65, 43, 0, 0), (-24, 65, 43, 0, 0),
        (4, 62, 42, 0, 0), (21, 59, 40, 0, 0), (25, 55, 38, 0, 0)
    ], exponent=0.75, steps=96, warp=cuff)
    # Bridge front to back across the V instead of spanning both cuffs with one cap.
    bm = bmesh.new()
    bm.from_mesh(shorts.data)
    bm.verts.ensure_lookup_table()
    bottom = min((f for f in bm.faces if len(f.verts) == 96), key=lambda f: f.calc_center_median().z)
    bm.faces.remove(bottom)
    for i in range(-24, 24):
        quad = [bm.verts[j % 96] for j in (i, i+1, 47-i, 48-i)]
        bm.faces.new(list(dict.fromkeys(quad)))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(shorts.data)
    bm.free()
    sweep('Ink_BackCrease', pelvis, ink, [
        (1,34,-23,1,1), (1,42,-14,1,1), (4,44,-12,1,1), (14,43,-9,.5,.5)])
    sweep('Ink_Crease', pelvis, ink, [(-10,-42, -8,0.5,0.6), (-5,-43,-10,1.0,1),
                                    (0,-41,-12,1.1,1), (0,-37,-18,1.1,1), (0,-32,-23,1,1)])

def build_clothes(pelvis, torso, skin, ink):
    red = make_mat('Shin_RedShirt', '#D83136')
    yellow = make_mat('Shin_Shorts', '#FFF47A')

    def hem(x, y, z, angle):
        wave = math.sin(5*angle+0.3)*1.25 + math.sin(11*angle+0.4)*0.65
        return x, y, z + wave * 1.55 * max(0, 1-z/28)

    loft('Shirt', torso, red, [
        (-2, 60, 43, 0, -3), (-1, 64, 48, 0, -3), (3, 64, 48, 0, -3),
        (25, 60, 45, 0, -4), (66, 58, 41, 0, -1), (85, 54, 38, 0, 0),
        (93, 44, 32, 0, 0), (94, 25, 25, 0, 0)
    ], exponent=0.72, steps=56, warp=hem)
    edge_band('Hem', torso, ink, (-1, 63.5, 47, 0, -3), 0.72, hem)
    loft('Neck', torso, skin, [(70,26,24,0,0), (105,26,24,0,0)])

    build_shorts(pelvis, yellow, ink)
    for side, s in SIDES:
        arm = joint('Arm_' + side, torso, (s*49, 0, 80))
        # Straight local -Z bones let the runtime aim each segment independently.
        arm.rotation_euler.y = -s*.34
        loft('Sleeve_' + side, arm, red, [
            (-42, 10, 13, 0, 0), (-39, 17, 19, 0, 0),
            (-30, 18, 21, 0, 0), (-5, 18, 22, 0, 0),
            (9, 14, 16, 0, 0), (12, 7, 12, 0, 0)
        ], exponent=0.85)
        elbow = joint('Elbow_' + side, arm, (0, 0, -37))
        elbow.rotation_euler.y = s*.23
        loft('SleeveLower_' + side, elbow, red, [
            (-34, 12, 13, 0, 0), (-34, 14, 15, 0, 0),
            (-31, 14, 16, 0, 0), (-4, 17, 19, 0, 0),
            (6, 16, 17, 0, 0), (13, 9, 10, 0, 0), (15, 4, 4, 0, 0)
        ], exponent=0.9)
        edge_band('Cuff_' + side, elbow, ink, (-33.5, 13.5, 14, 0, 0), 1,
                  lambda x,y,z,a: (x,y,z))
        hand = joint('Hand_' + side, elbow, (0, 0, -32))
        loft('Palm_' + side, hand, skin, [
            (-23, 3, 3, 0, 0), (-21, 9, 7, 0, 0), (-15, 11, 10, 0, 0),
            (-9, 10, 9, 0, 0), (-4, 7, 7, 0, 0), (4, 8, 8, 0, 0)
        ])
        sweep('Thumb_' + side, hand, skin, [
            (-s*3,-4,-7,4,4), (-s*8,-7,-10,5,5),
            (-s*9,-7,-14,4,4), (-s*9,-7,-16,2,2)
        ])
        if side == 'R':
            finger = joint('Pointing', hand, (-s*4, -3, -17))
            sweep('Index', finger, skin, [
                (0,0,0,4,4), (0,-2,-7,4.4,4), (0,-4,-16,3.4,3.6),
                (0,-5,-20,3,3), (0,-5,-22,1.2,1.5)
            ])
            finger.scale = (0.001,)*3


def build_legs(pelvis, skin, ink):
    sock = make_mat('Shin_Sock', '#FFFDF6')
    shoe = make_mat('Shin_Shoe', '#FFD569')
    for side, s in SIDES:
        leg = joint('Leg_' + side, pelvis, (s*34, 0, -17))
        loft('Calf_' + side, leg, skin, [
            (-39, 9, 9, 0, 0), (-30, 10, 10, 0, 0),
            (-10, 13, 14, 0, 0), (4, 14, 14, 0, 0)
        ])
        knee = joint('Knee_' + side, leg, (0, 0, -30))
        loft('Sock_' + side, knee, sock, [
            (-26, 7.6, 8.2, 0, 0), (-20, 8, 9, 0, 0),
            (-6, 10.4, 10.8, 0, 0), (-3, 10.4, 11, 0, 0), (-3, 9, 9, 0, 0)
        ])
        edge_band('Sock_' + side, knee, ink, (-3.4,10.3,11,0,0), 1,
                  lambda x,y,z,a: (x,y,z))
        # A continuous low slipper profile. The toe turns out and lifts slightly.
        foot = joint('ShoeGrp_' + side, knee, (0, 0, -33))
        foot.rotation_euler.z = s*0.67
        loft('Shoe_' + side, foot, shoe, [
            (0, 11, 19, 0, -9), (0.5, 13, 24, 0, -11), (3, 13, 25, 0, -12),
            (6, 12, 24, 0, -12), (9, 11.5, 15, 0, -4),
            (11, 10, 11, 0, 0), (15, 6, 5, 0, -6), (18, 3, 3, 0, -7),
        ], exponent=0.86)


def build_snack(torso, ink):
    # The artwork in the reference wraps over three faces of the hexagon.
    box = joint('Chocobi', torso)
    label = make_textured_mat('Shin_Chocobi', 'chocobi.png')
    lime = make_mat('Shin_Lime', '#ACDF51')
    paper = make_mat('Shin_Paper', '#FFF3C3')
    cocoa = make_mat('Shin_Cocoa', '#673022')
    corners = [(33*math.cos(i*math.pi/3), 33*math.sin(i*math.pi/3)) for i in range(6)]
    def ring(radius, z):
        return [(x*radius, y*radius, z) for x,y in corners]
    verts, faces = join_rings([ring(1,-42), ring(1,42)])
    carton = mesh('Wrapper', box, label, verts, faces[1:-1], closed=False)
    uv = carton.data.uv_layers.new(name='Print')
    for poly in carton.data.polygons:
        poly.use_smooth = False
        for index in poly.loop_indices:
            x,y,z = verts[carton.data.loops[index].vertex_index]
            u = .5+x/67
            uv.data[index].uv = (1-u if poly.index < 3 else u, .5+z/86)
    verts, faces = join_rings([ring(.94,-41), ring(.94,42), ring(1,42)])
    mesh('Ink_Lining', box, paper, verts, [f[::-1] for f in faces[:-2]]+faces[-2:-1], closed=False)
    mesh('Ink_Contents', box, cocoa, ring(.945,35), [tuple(range(6))], closed=False)
    for name,z in [('Rim',42), ('Base',-42)]:
        verts, faces = join_rings([ring(1.02,z-1),ring(1.02,z+1)])
        mesh('Ink_'+name, box, ink, verts, faces[1:-1], closed=False)
    flap = joint('Lid', box, (0,28.58,42))
    flap.rotation_euler.x = -2.05
    mesh('Ink_Flap', flap, lime, *join_rings([[(x,y-28.58,z) for x,y in corners] for z in [0,1.4]]))
    mesh('Ink_Tab', flap, make_mat('Shin_Tab','#E34785'),
         [(-3,-42,1.6),(3,-42,1.6),(3,-16,1.6),(-3,-16,1.6)], [(0,1,2,3)], closed=False)
    biscuit = joint('Biscuit', torso)
    rows = []
    for depth,scale in [(-4,.76),(-3,1),(3,1),(4,.76)]:
        row = []
        for i in range(10):
            for bevel in (-.044,.044):
                a = math.tau*i/10+bevel
                radius = (17 if i%2==0 else 8.6)*scale
                row.append((radius*math.sin(a),depth,radius*math.cos(a)))
        rows.append(row)
    mesh('ChocolateStar', biscuit, make_mat('Shin_Biscuit','#A95029'), *join_rings(rows), smooth=1)
    for i in range(5):
        a = math.tau*i/5
        x, z = 8*math.sin(a), 8*math.cos(a)
        sweep('Ink_Crumb_'+str(i), biscuit, cocoa, [
            (x,-4,z-1.5,.4,.4), (x,-4,z,1.45,1.45), (x,-4,z+1.5,.4,.4)
        ])
    box.scale = biscuit.scale = (0.001,)*3


def build_shinchan():
    clear_scene()
    clear_mat_cache()
    skin = make_mat('Shin_Skin', SKIN)
    ink = make_mat('Shin_Ink', INK)
    root = joint('Shinchan_Root', None)
    pelvis = joint('Pelvis', root, (0, 0, 80))
    torso = joint('Torso', pelvis, (0, 0, 10))
    build_clothes(pelvis, torso, skin, ink)
    build_legs(pelvis, skin, ink)
    build_head(torso, skin, ink)
    build_snack(torso, ink)
    export_character('shinchan')


if __name__ == '__main__':
    build_shinchan()
