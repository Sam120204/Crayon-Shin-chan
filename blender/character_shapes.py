"""Shared character modelling tools. Dimensions use 300 drawing units per metre."""
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from utils import add_subsurf, assign_mat, export_glb, make_empty, set_smooth

UNIT = 1 / 300
SIDES = [('L', -1), ('R', 1)]


def metres(p):
    return Vector(p) * UNIT


def joint(name, parent, xyz=(0, 0, 0)):
    return make_empty(name, metres(xyz), parent=parent)


def mesh(name, parent, mat, verts, faces, smooth=0, closed=True):
    data = bpy.data.meshes.new(name + "_Mesh")
    data.from_pydata([metres(v) for v in verts], [], faces)
    if closed:
        bm = bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(data)
        bm.free()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    assign_mat(obj, mat)
    set_smooth(obj)
    if smooth:
        add_subsurf(obj, smooth)
    return obj


def join_rings(rows):
    """Quad strips, including the seam, and two cap polygons."""
    n = len(rows[0])
    faces = [tuple(reversed(range(n)))]
    for r in range(len(rows)-1):
        for i in range(n):
            a, b = r*n+i, r*n+(i+1) % n
            faces.append((a, b, b+n, a+n))
    faces.append(tuple(range((len(rows)-1)*n, len(rows)*n)))
    return [p for row in rows for p in row], faces


def power(x, exponent):
    return math.copysign(abs(x)**exponent, x)


def loft(name, parent, mat, profile, *, exponent=1, steps=24, smooth=1, warp=None):
    """Each section is (height, half width, half depth, x offset, y offset)."""
    rows = []
    for z, w, d, x, y in profile:
        row = []
        for i in range(steps):
            a = math.tau * i / steps
            p = (x+w*power(math.sin(a), exponent), y-d*power(math.cos(a), exponent), z)
            row.append(warp(*p, a) if warp else p)
        rows.append(row)
    return mesh(name, parent, mat, *join_rings(rows), smooth)


def sweep(name, parent, mat, path, ref=(0, 1, 0), steps=12, smooth=1):
    """Sweep an elliptical section along a centre line. ref is the depth direction."""
    points = [Vector(v[:3]) for v in path]
    rows = []
    for i, p in enumerate(points):
        tangent = (points[min(i+1, len(path)-1)] - points[max(i-1, 0)]).normalized()
        u = tangent.cross(Vector(ref)).normalized()
        v = tangent.cross(u).normalized()
        w, d = path[i][3:]
        row = []
        for j in range(steps):
            a = math.tau * j / steps
            row.append(p + u * (w*math.cos(a)) + v * (d*math.sin(a)))
        rows.append(row)
    return mesh(name, parent, mat, *join_rings(rows), smooth)


class Face:
    """Project ink geometry on the finished surface, including bulging cheeks."""

    def __init__(self, head):
        self.parent = head.parent
        bpy.context.view_layer.update()
        evaluated = head.evaluated_get(bpy.context.evaluated_depsgraph_get())
        data = evaluated.data
        self.tree = BVHTree.FromPolygons([v.co / UNIT for v in data.vertices],
                                         [list(p.vertices) for p in data.polygons])

    def point(self, x, z, lift):
        p, normal, _, _ = self.tree.ray_cast((x, -300, z), (0, 1, 0))
        if p is None:
            raise ValueError(f"Face mark outside head at {x}, {z}")
        return p + normal * lift

    def oval(self, name, mat, x, z, w, h, lift=0.7, closed_pose=None):
        # Concentric loops keep thin features attached through steep profile changes.
        coords = [(0, 0)]
        faces = []
        steps = 40
        for r in range(1, 8):
            for i in range(steps):
                a = i * math.tau / steps
                coords.append((math.cos(a)*r/7, math.sin(a)*r/7))
                j = 1 + (r-1)*steps
                b, c = j+i, j+(i+1) % steps
                faces.append((0, b, c) if r == 1 else (b-steps, b, c, c-steps))
        verts = [self.point(x+u*w, z+v*h, lift) for u,v in coords]
        obj = mesh(name, self.parent, mat, verts, faces, closed=False)
        if closed_pose:
            obj.shape_key_add(name="Basis")
            pose = obj.shape_key_add(name="Closed")
            for pt, (u, v) in zip(pose.data, coords):
                px, pz = closed_pose(u, v)
                pt.co = metres(self.point(px, pz, lift))
            pose.value = 1.0
        return obj

    def line(self, name, mat, path, lift=0.85):
        # Rounded end caps and a slightly raised centre, projected along the face.
        points = [self.point(x, z, lift) for x,z,_ in path]
        samples = [(*p, r, r*0.67) for p, (_,_,r) in zip(points, path)]
        return sweep(name, self.parent, mat, samples, steps=10, smooth=1)


def export_character(name, **options):
    out = Path(__file__).resolve().parents[1] / 'public' / 'models'
    out.mkdir(exist_ok=True, parents=True)
    export_glb(str(out / (name + '.glb')), **options)
