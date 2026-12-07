
import numpy as np, time

def n_ell(X, Y, Z, c, r):
    qx = (X - c[0]) / r[0]; qy = (Y - c[1]) / r[1]; qz = (Z - c[2]) / r[2]
    k0 = np.sqrt(qx * qx + qy * qy + qz * qz)
    k1 = np.sqrt((qx / r[0]) ** 2 + (qy / r[1]) ** 2 + (qz / r[2]) ** 2)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)

def n_rell(X, Y, Z, c, r, ang_y):
    lx = X - c[0]; lz = Z - c[2]
    ca, sa = math.cos(ang_y), math.sin(ang_y)
    rx = lx * ca + lz * sa; rz = -lx * sa + lz * ca
    return n_ell(rx, Y - c[1], rz, (0, 0, 0), r)

def n_cap(X, Y, Z, a, b, r):
    a = np.array(a, dtype=np.float64); b = np.array(b, dtype=np.float64); ba = b - a; bb = ba.dot(ba)
    px = X - a[0]; py = Y - a[1]; pz = Z - a[2]
    h = np.clip((px * ba[0] + py * ba[1] + pz * ba[2]) / bb, 0.0, 1.0)
    dx = px - ba[0] * h; dy = py - ba[1] * h; dz = pz - ba[2] * h
    return np.sqrt(dx * dx + dy * dy + dz * dz) - r

def n_smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)

def n_ssub(a, b, k):
    h = np.clip(0.5 - 0.5 * (a + b) / k, 0.0, 1.0)
    return a * (1 - h) + (-b) * h + k * h * (1 - h)

CRACKS = []

def skull_np(X, Y, Z):
    d = n_ell(X, Y, Z, (0, 0.016, 0.026), (0.091, 0.113, 0.097))
    for s in (-1, 1):
        d = n_smin(d, n_ell(X, Y, Z, (s * 0.046, 0.035, 0.056), (0.045, 0.066, 0.055)), 0.02)
    d = n_smin(d, n_ell(X, Y, Z, (0, 0.097, 0.002), (0.056, 0.036, 0.048)), 0.02)
    d = n_smin(d, n_ell(X, Y, Z, (0, -0.046, -0.042), (0.057, 0.058, 0.054)), 0.028)
    for s in (-1, 1):
        d = n_smin(d, n_ell(X, Y, Z, (s * 0.057, -0.066, -0.022), (0.019, 0.030, 0.015)), 0.010)
        d = n_smin(d, n_cap(X, Y, Z, (s * 0.062, -0.054, -0.028), (s * 0.077, 0.004, -0.032), 0.0065), 0.012)
        d = n_smin(d, n_ell(X, Y, Z, (s * 0.068, 0.030, -0.062), (0.011, 0.013, 0.020)), 0.012)
        d = n_smin(d, n_cap(X, Y, Z, (s * 0.071, -0.086, 0.044), (s * 0.012, -0.104, 0.024), 0.0115), 0.013)
    d = n_smin(d, n_ell(X, Y, Z, (0, -0.075, -0.074), (0.038, 0.030, 0.020)), 0.018)
    d = n_smin(d, n_ell(X, Y, Z, (0, -0.073, -0.087), (0.036, 0.028, 0.009)), 0.010)
    d = n_smin(d, n_ell(X, Y, Z, (0, -0.106, 0.020), (0.015, 0.010, 0.012)), 0.010)
    for s in (-1, 1):
        d = n_ssub(d, n_rell(X, Y, Z, (s * 0.036, -0.119, 0.002), (0.0275, 0.074, 0.0225), s * math.radians(17)), 0.0035)
        d = n_ssub(d, n_ell(X, Y, Z, (s * 0.034, -0.068, 0.004), (0.020, 0.032, 0.018)), 0.004)
        d = n_ssub(d, n_ell(X, Y, Z, (s * 0.107, -0.022, -0.004), (0.030, 0.056, 0.044)), 0.02)
        d = n_ssub(d, n_ell(X, Y, Z, (s * 0.050, -0.083, -0.058), (0.016, 0.020, 0.016)), 0.008)
    d = n_ssub(d, n_ell(X, Y, Z, (0, -0.125, -0.035), (0.0125, 0.062, 0.020)), 0.003)
    d = n_ssub(d, n_ell(X, Y, Z, (0, -0.125, -0.050), (0.0170, 0.062, 0.0095)), 0.003)
    for chain, rad in CRACKS:
        for a, b in zip(chain, chain[1:]):
            d = n_ssub(d, n_cap(X, Y, Z, a, b, rad), 0.0012)
    return d

def mand_np(X, Y, Z):
    L = [(0.066, 0.004, -0.098), (0.061, -0.008, -0.106), (0.049, -0.046, -0.112), (0.028, -0.077, -0.117), (0.0, -0.089, -0.120)]
    pts = L + [(-p[0], p[1], p[2]) for p in reversed(L[:-1])]
    d = None
    for dz, r in ((0.008, 0.0065), (0.0, 0.0072), (-0.008, 0.0068)):
        for a, b in zip(pts, pts[1:]):
            a2 = (a[0], a[1], a[2] + dz); b2 = (b[0], b[1], b[2] + dz)
            c = n_cap(X, Y, Z, a2, b2, r)
            d = c if d is None else n_smin(d, c, 0.008)
    for s in (-1, 1):
        d = n_smin(d, n_cap(X, Y, Z, (s * 0.066, 0.004, -0.102), (s * 0.068, 0.010, -0.050), 0.0075), 0.008)
        d = n_smin(d, n_ell(X, Y, Z, (s * 0.068, 0.012, -0.045), (0.010, 0.008, 0.006)), 0.006)
        d = n_smin(d, n_cap(X, Y, Z, (s * 0.063, -0.004, -0.090), (s * 0.059, -0.020, -0.062), 0.0048), 0.008)
    d = n_smin(d, n_ell(X, Y, Z, (0, -0.093, -0.126), (0.020, 0.011, 0.011)), 0.01)
    return d

def surface_nets(F, origin, h):
    nx, ny, nz = F.shape
    s = F < 0
    cs = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0), (0, 0, 1), (1, 0, 1), (0, 1, 1), (1, 1, 1)]
    anyin = np.zeros((nx - 1, ny - 1, nz - 1), bool); allin = np.ones_like(anyin)
    for (i, j, k) in cs:
        c = s[i:nx - 1 + i, j:ny - 1 + j, k:nz - 1 + k]; anyin |= c; allin &= c
    active = anyin & ~allin
    ai, aj, ak = np.nonzero(active)
    nv = len(ai)
    idx = -np.ones(active.shape, np.int64); idx[ai, aj, ak] = np.arange(nv)
    vals = [F[ai + i, aj + j, ak + k] for (i, j, k) in cs]
    edges = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]
    acc = np.zeros((nv, 3)); cnt = np.zeros(nv)
    for a, b in edges:
        fa, fb = vals[a], vals[b]
        m = (fa < 0) != (fb < 0)
        t = np.where(m, fa / np.where(m, fa - fb, 1.0), 0.0)
        ca = np.array(cs[a], float); cb = np.array(cs[b], float)
        pos = ca[None, :] + t[:, None] * (cb - ca)[None, :]
        acc[m] += pos[m]; cnt[m] += 1
    verts = origin[None, :] + (np.stack([ai, aj, ak], 1) + acc / cnt[:, None]) * h
    faces = []
    # x edges
    e = s[:-1, 1:-1, 1:-1] != s[1:, 1:-1, 1:-1]
    i, j, k = np.nonzero(e); j += 1; k += 1
    inside = s[i, j, k]
    q = np.stack([idx[i, j - 1, k - 1], idx[i, j, k - 1], idx[i, j, k], idx[i, j - 1, k]], 1)
    q[inside] = q[inside][:, ::-1]; faces.append(q)
    e = s[1:-1, :-1, 1:-1] != s[1:-1, 1:, 1:-1]
    i, j, k = np.nonzero(e); i += 1; k += 1
    inside = s[i, j, k]
    q = np.stack([idx[i - 1, j, k - 1], idx[i - 1, j, k], idx[i, j, k], idx[i, j, k - 1]], 1)
    q[inside] = q[inside][:, ::-1]; faces.append(q)
    e = s[1:-1, 1:-1, :-1] != s[1:-1, 1:-1, 1:]
    i, j, k = np.nonzero(e); i += 1; j += 1
    inside = s[i, j, k]
    q = np.stack([idx[i - 1, j - 1, k], idx[i, j - 1, k], idx[i, j, k], idx[i - 1, j, k]], 1)
    q[inside] = q[inside][:, ::-1]; faces.append(q)
    faces = np.concatenate(faces, 0)
    return verts, faces

def sdf_mesh(name, fn, lo, hi, h, offset, mat, wspec, project=True):
    t0 = time.time()
    xs = np.arange(lo[0], hi[0] + h, h); ys = np.arange(lo[1], hi[1] + h, h); zs = np.arange(lo[2], hi[2] + h, h)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    F = fn(X, Y, Z).astype(np.float64)
    del X, Y, Z
    t1 = time.time()
    verts, faces = surface_nets(F, np.array([xs[0], ys[0], zs[0]]), h)
    del F
    if project:
        for _ in range(2):
            P = verts
            d0 = fn(P[:, 0], P[:, 1], P[:, 2]); e = h * 0.25
            gx = (fn(P[:, 0] + e, P[:, 1], P[:, 2]) - fn(P[:, 0] - e, P[:, 1], P[:, 2])) / (2 * e)
            gy = (fn(P[:, 0], P[:, 1] + e, P[:, 2]) - fn(P[:, 0], P[:, 1] - e, P[:, 2])) / (2 * e)
            gz = (fn(P[:, 0], P[:, 1], P[:, 2] + e) - fn(P[:, 0], P[:, 1], P[:, 2] - e)) / (2 * e)
            g = np.stack([gx, gy, gz], 1); gl = np.maximum((g * g).sum(1), 1e-9)
            step = np.clip(d0 / gl, -h, h)
            verts = P - g * step[:, None]
    verts = verts + np.array(offset)[None, :]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], faces.tolist())
    me.validate(); me.update()
    old = bpy.data.objects.get(name)
    if old:
        om = old.data; bpy.data.objects.remove(old, do_unlink=True)
        if om.users == 0: bpy.data.meshes.remove(om)
    o = bpy.data.objects.new(name, me); col().objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me)
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free()
    orient_by_sdf(o, fn, offset)
    o["mat"] = mat; o["wspec"] = json.dumps(wspec)
    return o, round(t1 - t0, 1), round(time.time() - t1, 1), len(verts)

def skull_surface_point(dirv):
    d = V(dirv).normalized(); t = 0.0
    while t < 0.2:
        p = d * t
        if skull_np(np.array([p.x]), np.array([p.y]), np.array([p.z]))[0] > 0: return p
        t += 0.001
    return d * 0.1

def make_cracks():
    CRACKS.clear()
    main = [(0.30, -0.80, 0.52), (0.40, -0.66, 0.64), (0.33, -0.52, 0.79), (0.46, -0.36, 0.81), (0.40, -0.18, 0.90), (0.52, -0.02, 0.86), (0.47, 0.16, 0.87)]
    pts = [skull_surface_point(dv) for dv in main]
    ch1 = [tuple(p * 1.0) for p in pts]; ch2 = [tuple(p - p.normalized() * 0.004) for p in pts]
    CRACKS.append((ch1, 0.0025)); CRACKS.append((ch2, 0.0017))
    br = [(0.40, -0.18, 0.90), (0.26, -0.22, 0.94), (0.22, -0.10, 0.97)]
    bp = [tuple(skull_surface_point(dv)) for dv in br]
    CRACKS.append((bp, 0.0014))
    sm = [(-0.55, 0.20, 0.80), (-0.62, 0.36, 0.68), (-0.56, 0.52, 0.64)]
    CRACKS.append(([tuple(skull_surface_point(dv)) for dv in sm], 0.0013))


def skull_np(X, Y, Z):
    d = n_ell(X, Y, Z, (0, 0.016, 0.026), (0.091, 0.113, 0.097))
    for s in (-1, 1):
        d = n_smin(d, n_ell(X, Y, Z, (s * 0.046, 0.035, 0.056), (0.045, 0.066, 0.055)), 0.02)
    d = n_smin(d, n_ell(X, Y, Z, (0, 0.097, 0.002), (0.056, 0.036, 0.048)), 0.02)
    d = n_smin(d, n_ell(X, Y, Z, (0, -0.046, -0.042), (0.057, 0.058, 0.054)), 0.028)
    for s in (-1, 1):
        d = n_smin(d, n_ell(X, Y, Z, (s * 0.056, -0.068, -0.022), (0.019, 0.026, 0.015)), 0.012)
        d = n_smin(d, n_cap(X, Y, Z, (s * 0.064, -0.052, -0.028), (s * 0.074, 0.002, -0.031), 0.0058), 0.012)
        d = n_smin(d, n_ell(X, Y, Z, (s * 0.060, 0.026, -0.046), (0.010, 0.012, 0.012)), 0.016)
        d = n_smin(d, n_cap(X, Y, Z, (s * 0.062, -0.070, 0.040), (s * 0.014, -0.096, 0.025), 0.0095), 0.016)
    d = n_smin(d, n_ell(X, Y, Z, (0, -0.075, -0.074), (0.038, 0.030, 0.020)), 0.018)
    d = n_smin(d, n_ell(X, Y, Z, (0, -0.073, -0.087), (0.036, 0.028, 0.009)), 0.010)
    d = n_smin(d, n_ell(X, Y, Z, (0, -0.100, 0.020), (0.014, 0.010, 0.012)), 0.010)
    for s in (-1, 1):
        d = n_ssub(d, n_rell(X, Y, Z, (s * 0.036, -0.119, 0.001), (0.0275, 0.074, 0.0225), s * math.radians(17)), 0.0035)
        d = n_ssub(d, n_ell(X, Y, Z, (s * 0.034, -0.068, 0.003), (0.020, 0.032, 0.018)), 0.004)
        d = n_ssub(d, n_ell(X, Y, Z, (s * 0.108, -0.022, -0.004), (0.030, 0.054, 0.042)), 0.02)
        d = n_ssub(d, n_ell(X, Y, Z, (s * 0.050, -0.084, -0.058), (0.015, 0.020, 0.015)), 0.008)
    d = n_ssub(d, n_ell(X, Y, Z, (0, -0.125, -0.035), (0.0125, 0.062, 0.020)), 0.003)
    d = n_ssub(d, n_ell(X, Y, Z, (0, -0.125, -0.050), (0.0170, 0.062, 0.0095)), 0.003)
    for chain, rad in CRACKS:
        for a, b in zip(chain, chain[1:]):
            d = n_ssub(d, n_cap(X, Y, Z, a, b, rad), 0.0012)
    return d

def orient_by_sdf(o, fn, offset):
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    bm.faces.ensure_lookup_table(); bm.normal_update()
    C = np.array([tuple(f.calc_center_median() - V(offset)) for f in bm.faces])
    e = 0.0004
    gx = fn(C[:, 0] + e, C[:, 1], C[:, 2]) - fn(C[:, 0] - e, C[:, 1], C[:, 2])
    gy = fn(C[:, 0], C[:, 1] + e, C[:, 2]) - fn(C[:, 0], C[:, 1] - e, C[:, 2])
    gz = fn(C[:, 0], C[:, 1], C[:, 2] + e) - fn(C[:, 0], C[:, 1], C[:, 2] - e)
    flips = 0
    for i, f in enumerate(bm.faces):
        if f.normal.x * gx[i] + f.normal.y * gy[i] + f.normal.z * gz[i] < 0:
            f.normal_flip(); flips += 1
    bm.to_mesh(me); bm.free()
    return flips


def make_low_from_high(high_name, low_name, target, mat, wspec):
    hi = bpy.data.objects[high_name]
    old = bpy.data.objects.get(low_name)
    if old:
        om = old.data; bpy.data.objects.remove(old, do_unlink=True)
        if om.users == 0: bpy.data.meshes.remove(om)
    me = hi.data.copy(); me.name = low_name
    lo = bpy.data.objects.new(low_name, me); col().objects.link(lo)
    for x in bpy.context.selected_objects: x.select_set(False)
    lo.select_set(True); bpy.context.view_layer.objects.active = lo
    dm = lo.modifiers.new("dec", 'DECIMATE'); dm.ratio = min(1.0, 30000.0 / max(len(me.polygons), 1))
    apply_mods(lo)
    ok = True
    try:
        r = bpy.ops.object.quadriflow_remesh(target_faces=target, use_mesh_symmetry=False, use_preserve_sharp=False, use_preserve_boundary=False, smooth_normals=False, seed=3)
        ok = 'FINISHED' in r
    except Exception as e:
        ok = False
    if not ok or len(lo.data.polygons) < target * 0.5:
        dm = lo.modifiers.new("dec", 'DECIMATE'); dm.ratio = target * 2.0 / max(len(lo.data.polygons), 1)
        apply_mods(lo)
    # snap to high surface
    sw_ = lo.modifiers.new("sw", 'SHRINKWRAP'); sw_.target = hi; sw_.wrap_method = 'NEAREST_SURFACEPOINT'
    apply_mods(lo)
    for p in lo.data.polygons: p.use_smooth = True
    lo["mat"] = mat; lo["wspec"] = json.dumps(wspec)
    return lo, ok


def make_low_from_high(high_name, low_name, target, mat, wspec, voxel=0.002):
    hi = bpy.data.objects[high_name]
    old = bpy.data.objects.get(low_name)
    if old:
        om = old.data; bpy.data.objects.remove(old, do_unlink=True)
        if om.users == 0: bpy.data.meshes.remove(om)
    me = hi.data.copy(); me.name = low_name
    lo = bpy.data.objects.new(low_name, me); col().objects.link(lo)
    for x in bpy.context.selected_objects: x.select_set(False)
    lo.select_set(True); bpy.context.view_layer.objects.active = lo
    rm = lo.modifiers.new("rm", 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = voxel; rm.adaptivity = 0.0
    apply_mods(lo)
    ok = False
    try:
        r = bpy.ops.object.quadriflow_remesh(target_faces=target, use_mesh_symmetry=False, use_preserve_sharp=False, use_preserve_boundary=False, smooth_normals=False, seed=3)
        ok = 'FINISHED' in r and len(lo.data.polygons) > target * 0.5
    except Exception as e:
        ok = False
    if not ok:
        dm = lo.modifiers.new("dec", 'DECIMATE'); dm.ratio = target * 2.0 / max(len(lo.data.polygons), 1)
        apply_mods(lo)
    s = lo.modifiers.new("sw", 'SHRINKWRAP'); s.target = hi; s.wrap_method = 'NEAREST_SURFACEPOINT'
    apply_mods(lo)
    for p in lo.data.polygons: p.use_smooth = True
    lo["mat"] = mat; lo["wspec"] = json.dumps(wspec)
    return lo, ok


def make_low_from_high(high_name, low_name, target_tris, mat, wspec, voxel=0.0018):
    hi = bpy.data.objects[high_name]
    old = bpy.data.objects.get(low_name)
    if old:
        om = old.data; bpy.data.objects.remove(old, do_unlink=True)
        if om.users == 0: bpy.data.meshes.remove(om)
    me = hi.data.copy(); me.name = low_name
    lo = bpy.data.objects.new(low_name, me); col().objects.link(lo)
    rm = lo.modifiers.new("rm", 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = voxel; rm.adaptivity = 0.0
    apply_mods(lo)
    tris = sum(len(p.vertices) - 2 for p in lo.data.polygons)
    dm = lo.modifiers.new("dec", 'DECIMATE'); dm.ratio = target_tris / max(tris, 1); dm.use_collapse_triangulate = True
    apply_mods(lo)
    s = lo.modifiers.new("sw", 'SHRINKWRAP'); s.target = hi; s.wrap_method = 'NEAREST_SURFACEPOINT'
    apply_mods(lo)
    for p in lo.data.polygons: p.use_smooth = True
    lo["mat"] = mat; lo["wspec"] = json.dumps(wspec)
    return lo


def mand_np(X, Y, Z):
    L = [(0.066, 0.004, -0.098), (0.061, -0.010, -0.107), (0.050, -0.046, -0.113), (0.029, -0.077, -0.118), (0.0, -0.089, -0.121)]
    pts = L + [(-p[0], p[1], p[2]) for p in reversed(L[:-1])]
    d = None
    for dz, r in ((0.0065, 0.0074), (-0.0065, 0.0078)):
        for a, b in zip(pts, pts[1:]):
            c = n_cap(X, Y, Z, (a[0], a[1], a[2] + dz), (b[0], b[1], b[2] + dz), r)
            d = c if d is None else n_smin(d, c, 0.012)
    for s in (-1, 1):
        d = n_smin(d, n_cap(X, Y, Z, (s * 0.066, 0.004, -0.104), (s * 0.068, 0.010, -0.050), 0.0075), 0.010)
        d = n_smin(d, n_ell(X, Y, Z, (s * 0.068, 0.012, -0.045), (0.010, 0.008, 0.006)), 0.006)
        d = n_smin(d, n_cap(X, Y, Z, (s * 0.063, -0.004, -0.092), (s * 0.059, -0.020, -0.062), 0.0048), 0.010)
    d = n_smin(d, n_ell(X, Y, Z, (0, -0.093, -0.127), (0.021, 0.011, 0.011)), 0.012)
    return d
