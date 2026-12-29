"""Shiro in the four-paw standing pose. The head and torso turn independently."""
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from character_shapes import Face, SIDES, UNIT, export_character, joint, loft, sweep
from utils import add_sphere, clear_mat_cache, clear_scene, make_mat


def cotton(x, y, z):
    # Vary the outline continuously in object space, including both poles.
    a = math.atan2(z-43, x)
    edge = min(1.0, math.hypot(x/62, (z-43)/44)) ** 3
    wave = (1.0 * math.sin(17*a + y/36) + 0.58 * math.cos(24*a - y/32)
            + 0.36 * math.sin(9*a + y/11)) * edge
    return x + wave*math.cos(a), y, z + wave*math.sin(a)


def build_head(body, fur, ink):
    head = joint('Shiro_Head', body, (-30, -8, 66))
    skull = loft('Head_Sculpt', head, fur, [
        (0, 6, 6, 0, -5), (2, 28, 20, 0, -5), (7, 47, 31, 0, -4),
        (17, 59, 37, 0, -3), (32, 63, 42, 0, -2), (45, 61, 45, 0, 0),
        (63, 53, 39, 0, 1), (77, 38, 29, 0, 1), (86, 20, 15, 0, 1),
        (88, 6, 5, 0, 0)
    ], steps=36, smooth=2)
    # Apply the ripples after subdivision to avoid smoothing them out at the crown.
    bpy.context.view_layer.objects.active = skull
    bpy.ops.object.modifier_apply(modifier=skull.modifiers[0].name)
    for vertex in skull.data.vertices:
        x, y, z = vertex.co / UNIT
        vertex.co = [v*UNIT for v in cotton(x, y, z)]
    skull.data.update()
    face = Face(skull)

    for side, sign in SIDES:
        # The narrow root sits high on the crown, then floats away from the cheek.
        ear = joint('Shiro_Ear_' + side, head, (sign*40, 0, 70))
        sweep('Ear_Tuft_' + side, ear, fur, [
            (sign*-4, 0, -1, 2, 2), (sign*3, 0, 3, 4, 4),
            (sign*10, 0, 4, 6, 6), (sign*16, -1, 4, 4.7, 6),
            (sign*22, -2, 2, 7.4, 8), (sign*27, -2, 0, 6, 8),
            (sign*33, -3, -3, 8.3, 9), (sign*40, -4, -8, 7.5, 8),
            (sign*43, -4, -12, 5.8, 6), (sign*43, -4, -15, 2.5, 3),
        ], smooth=2)
        face.oval('Eye_' + side, ink, sign*35, 44, 3.65, 3.75)
        arch = []
        for i in range(21):
            t = i/20
            arch.append((sign*(20+26*t), 59-9*t+12*math.sin(math.pi*t)**0.78,
                         0.56+0.42*math.sin(math.pi*t)**0.4))
        face.line('Eyebrow_' + side, ink, arch, 0.55)

    nose = [
        (-13,21,0.55), (-12,21,2.4), (-9,21.4,2.9), (-4,21.6,2.9),
        (-1,20.5,3.2), (1,20.5,3.2), (4,21.6,2.9), (9,21.4,2.9),
        (12,21,2.4), (13,21,0.55)
    ]
    face.line('Nose', ink, nose, 1.1)


def cotton_candy(root, fur):
    """The curled-up silhouette has no exposed ears, paws, collar or face."""
    ball = joint('Shiro_CottonCandy', root, (0, 0, 67))
    puff = add_sphere('Cotton_Puff', 67*UNIT, mat=fur, parent=ball, segments=88, rings=60)
    for v in puff.data.vertices:
        x, y, z = v.co.normalized()
        # Smooth three-dimensional ripples continue around the back of the ball.
        ripple = (0.012*math.sin(15*x + 9*y + 7*z) + 0.011*math.cos(12*z-11*x)
                  + 0.010*math.sin(19*z+8*y) + 0.010*math.cos(23*x-6*y-5*z))
        v.co *= 1+ripple
    puff.data.update()
    folds = Face(puff)
    grey = make_mat('Shiro_CurlInk', '#89828A')
    folds.line('Ink_Curl', grey, [
        (-16,20,0.6), (-13,27,1.1), (-8,31,1.15), (-2,31,1.15), (4,27,1.15),
        (6,21,1.15), (12,18,1.15), (16,12,1.15), (16,6,1.15), (14,0,1.15),
        (13,-7,1.15), (10,-11,1.1), (4,-12,0.5)
    ], 0.7)
    for i,(x,z,dx,dz) in enumerate([(-49,-8,5,8), (-42,-18,6,10), (-32,-24,1,4),
                                   (0,-24,7,-1), (42,-17,1,3), (34,-28,1,2)]):
        folds.line('Ink_Tuft_%d' % i, grey, [(x,z,0.55), (x+dx/3-1,z+dz/2,1.35),
                                              (x+dx,z+dz,0.5)], 0.7)
    return ball


def animate_curl(body, ball):
    """One 3.6-second action shared by the web player and the editable file."""
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.frame_start, scene.frame_end = 0, 108

    def pose(obj, frame, scale, height, turn=0, roll=0):
        obj.scale = scale
        obj.location.z = height*UNIT
        obj.rotation_euler = (0, roll, turn)
        for prop in ('scale', 'location', 'rotation_euler'):
            obj.keyframe_insert(data_path=prop, frame=frame)

    # Crouch, spring, tuck around the chest, then unfold into the original stance.
    for f, size, z, turn in [
        (0,1,0,0), (8,1,0,0), (12,0.87,0,0), (16,0.9,26,0.32),
        (20,0.72,55,1.4), (24,0.28,78,2.8), (26,0.001,81,3.14),
        (85,0.001,77,3.14), (89,0.43,73,2.4), (94,0.88,31,0.35),
        (99,0.94,0,0), (105,1,0,0), (108,1,0,0)
    ]:
        pose(body, f, (size,)*3, z, turn)
    for f, size, h, roll in [
        (0,0.001,65,1.1), (15,0.001,78,1.1), (19,0.53,98,0.88),
        (23,1.01,101,0.36), (29,1,67,0), (32,1,62,-0.06),
        (37,1,76,0.03), (42,1,67,0.06), (54,1,67,-0.08),
        (69,1,67,0.08), (78,1,67,-0.03), (82,1,62,0),
        (87,1,96,0.33), (91,0.73,102,0.82), (95,0.001,73,1.1),
        (108,0.001,65,1.1)
    ]:
        compression = h/67 if h == 62 else 1
        width = size / math.sqrt(compression)
        pose(ball, f, (width, width, size*compression), h, -0.18, roll)
    for name in ('Leg_FL', 'Leg_FR', 'Leg_BL', 'Leg_BR'):
        leg = bpy.data.objects[name]
        for f, amount in [(0,0), (12,0), (22,1), (88,1), (98,0), (108,0)]:
            leg.rotation_euler.y = amount * (-1.25 if name.startswith('Leg_F') else 1.25)
            leg.keyframe_insert(data_path='rotation_euler', frame=f)
    scene.frame_set(0)


def build_shiro():
    clear_scene()
    clear_mat_cache()
    fur = make_mat('Shiro_Fur', '#FFFEFA')
    ink = make_mat('Shiro_Ink', '#100D15')
    collar = make_mat('Shiro_Collar', '#486CA0')
    root = joint('Shiro_Root', None)
    body = joint('Shiro_Body', root)
    # Across the picture plane: shoulders to the left, rump and tail to the right.
    loft('Body_Torso', body, fur, [
        (29, 22, 9, -6, 0), (30, 36, 15, -6, 0),
        (34, 47, 21, -2, 0), (44, 53, 25, 0, 0), (57, 52, 25, 1, 0),
        (68, 47, 22, 1, 0), (74, 31, 15, 0, 0), (75, 18, 9, 1, 0)
    ], exponent=0.82, smooth=2)
    loft('Collar', body, collar, [
        (58, 13, 14, -29, -9), (60, 22, 22, -29, -9),
        (68, 25, 23, -29, -7), (72, 21, 21, -29, -7)
    ])
    for label, x, y, radius in [
        ('FL', -40, 10, 10), ('FR', -13, -14, 10),
        ('BL', 15, 12, 8.5), ('BR', 42, -10, 9)
    ]:
        # Individual pointed feet, with the distant pair slightly inset.
        leg = joint('Leg_' + label, body, (x, y, 44))
        lift = 1 if x > 0 else -1
        loft('Paw_' + label, leg, fur, [
            (-44, 2, 2.2, lift, 0), (-43, 4, 4, lift, 0),
            (-37, 6, 6.2, lift, 0), (-17, radius, radius, 0, 0),
            (-4, radius+1, radius+2, 0, 0), (8, radius, radius, -lift*3, 0)
        ], smooth=2)
    tail = joint('Shiro_Tail', body, (42, 1, 61))
    sweep('Tail_Fluff', tail, fur, [
        (0, 0, 0, 3, 3), (8, 0, 3, 5.6, 6), (15, 0, 8, 8, 8),
        (20, 1, 18, 8, 8), (19, 1, 26, 7.3, 7),
        (16, 0, 33, 5.8, 6), (10, 0, 38, 3.7, 4), (6, 0, 39, 1.5, 1.6)
    ], smooth=2)
    build_head(body, fur, ink)
    animate_curl(body, cotton_candy(root, fur))
    export_character('shiro', export_animation_mode='ACTIVE_ACTIONS',
                     export_nla_strips_merged_animation_name='CottonCandy')


if __name__ == '__main__':
    build_shiro()
