
import bpy, bmesh, math, random, json
from mathutils import Vector as V, Matrix, Quaternion, noise

COLNAME = "Shacklewraith"
WORK = r"C:\Users\Fanel\GameUnity\AlphaGame\BlenderSources\Shacklewraith"

def col():
    c = bpy.data.collections.get(COLNAME)
    if c is None:
        c = bpy.data.collections.new(COLNAME)
        bpy.context.scene.collection.children.link(c)
    return c

def clear_parts(prefix=None):
    c = col()
    for o in list(c.objects):
        if o.type == 'MESH' and (prefix is None or o.name.startswith(prefix)):
            me = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if me.users == 0: bpy.data.meshes.remove(me)

def ss(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)

def lerp(a, b, t): return a + (b - a) * t

def mk(name, bm, mat, wspec, smooth=True, sharp_deg=None, recalc=False):
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces: f.smooth = smooth
    if sharp_deg is not None:
        th = math.radians(sharp_deg)
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > th: e.smooth = False
    old = bpy.data.objects.get(name)
    if old:
        me_old = old.data; bpy.data.objects.remove(old, do_unlink=True)
        if me_old.users == 0: bpy.data.meshes.remove(me_old)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    col().objects.link(o)
    o["mat"] = mat
    o["wspec"] = json.dumps(wspec)
    return o

def solidify(o, th, offset=-1.0, rim=True):
    m = o.modifiers.new("solid", 'SOLIDIFY'); m.thickness = th; m.offset = offset; m.use_rim = rim
    m.use_even_offset = True
    apply_mods(o)

def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    old = o.data
    o.modifiers.clear()
    o.data = me
    me.name = o.name
    if old.users == 0: bpy.data.meshes.remove(old)

def frames(pts, up=None):
    n = len(pts); T = []
    for i in range(n):
        if i == 0: t = pts[1] - pts[0]
        elif i == n - 1: t = pts[-1] - pts[-2]
        else: t = pts[i + 1] - pts[i - 1]
        T.append(t.normalized())
    if up is None:
        up = V((0, 0, 1)) if abs(T[0].z) < 0.9 else V((0, -1, 0))
    up = V(up)
    N0 = up - T[0] * up.dot(T[0])
    if N0.length < 1e-6: N0 = T[0].orthogonal()
    Ns = [N0.normalized()]
    for i in range(1, n):
        b = T[i - 1].cross(T[i])
        if b.length < 1e-9:
            Ns.append(Ns[-1].copy()); continue
        b.normalize()
        ang = math.acos(max(-1.0, min(1.0, T[i - 1].dot(T[i]))))
        Ns.append((Matrix.Rotation(ang, 3, b) @ Ns[-1]).normalized())
    Bs = [T[i].cross(Ns[i]).normalized() for i in range(n)]
    return T, Ns, Bs

def sweep(bm, pts, radii, sides=6, caps=(True, True), sx=None, sy=None, up=None, rot=0.0, closed=False, uv=None):
    pts = [V(p) for p in pts]
    if closed:
        T, N, B = frames(pts + [pts[0], pts[1]], up); T, N, B = T[:len(pts)], N[:len(pts)], B[:len(pts)]
    else:
        T, N, B = frames(pts, up)
    rings = []
    for i, p in enumerate(pts):
        r = radii[i] if isinstance(radii, (list, tuple)) else radii
        ax = sx[i] if isinstance(sx, (list, tuple)) else (sx or 1.0)
        ay = sy[i] if isinstance(sy, (list, tuple)) else (sy or 1.0)
        ring = []
        for k in range(sides):
            a = rot + 2 * math.pi * k / sides
            ring.append(bm.verts.new(p + N[i] * (math.cos(a) * r * ax) + B[i] * (math.sin(a) * r * ay)))
        rings.append(ring)
    nseg = len(rings) if closed else len(rings) - 1
    faces = []
    for i in range(nseg):
        r0 = rings[i]; r1 = rings[(i + 1) % len(rings)]
        for k in range(sides):
            f = bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]))
            faces.append((f, i, k))
    if not closed:
        if caps[0]:
            if isinstance(radii, (list, tuple)) and radii[0] < 1e-5: bmesh.ops.remove_doubles(bm, verts=rings[0], dist=1e-6)
            else: bm.faces.new(list(reversed(rings[0])))
        if caps[1]:
            if isinstance(radii, (list, tuple)) and radii[-1] < 1e-5: bmesh.ops.remove_doubles(bm, verts=rings[-1], dist=1e-6)
            else: bm.faces.new(rings[-1])
    if uv is not None:
        lay = bm.loops.layers.uv.get(uv) or bm.loops.layers.uv.new(uv)
        nr = len(rings)
        for f, i, k in faces:
            if not f.is_valid: continue
            for l in f.loops:
                v = l.vert
                # find ring index / side index of this vert
                pass
    return rings

def grid(bm, F, nu, nv, closed_u=False, keep=None, outward=True):
    vs = [[bm.verts.new(F(i, j)) for j in range(nv)] for i in range(nu)]
    iu = nu if closed_u else nu - 1
    for i in range(iu):
        i2 = (i + 1) % nu
        for j in range(nv - 1):
            if keep is not None and not keep(i, j): continue
            if outward: bm.faces.new((vs[i][j], vs[i][j + 1], vs[i2][j + 1], vs[i2][j]))
            else: bm.faces.new((vs[i][j], vs[i2][j], vs[i2][j + 1], vs[i][j + 1]))
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    return vs

def box(bm, center, size, rotm=None):
    c = V(center); sx, sy, sz = size
    m = rotm or Matrix.Identity(3)
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r["verts"]:
        v.co = c + m @ V((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    return r["verts"]

def ico(bm, center, radius, sub=1, scale=(1, 1, 1), rotm=None, jitter=0.0, seed=0):
    r = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    m = rotm or Matrix.Identity(3); c = V(center)
    rnd = random.Random(seed)
    for v in r["verts"]:
        j = 1.0 + (rnd.uniform(-jitter, jitter) if jitter else 0)
        v.co = c + m @ V((v.co.x * radius * scale[0] * j, v.co.y * radius * scale[1] * j, v.co.z * radius * scale[2] * j))
    return r["verts"]

def basis_from(axis, ref):
    """3x3 matrix whose columns are X=axis, Y=ref-orthogonalized, Z=cross"""
    x = V(axis).normalized(); y = V(ref) - x * V(ref).dot(x); y.normalize(); z = x.cross(y)
    return Matrix((x, y, z)).transposed()

def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
    return (p - (a + ab * t)).length
