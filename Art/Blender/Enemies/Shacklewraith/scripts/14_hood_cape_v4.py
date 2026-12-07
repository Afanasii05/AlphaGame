
from mathutils import noise as mnoise
HOOD_ROWS = [
    (2.150, 0.085, 0.000, 0.000, 0.000),
    (2.128, 0.050, 0.040, 0.044, 0.040),
    (2.098, 0.010, 0.088, 0.086, 0.098),
    (2.055, -0.025, 0.132, 0.114, 0.138),
    (2.000, -0.045, 0.158, 0.128, 0.155),
    (1.940, -0.050, 0.166, 0.134, 0.158),
    (1.880, -0.046, 0.164, 0.134, 0.156),
    (1.825, -0.040, 0.156, 0.130, 0.150),
    (1.775, -0.030, 0.145, 0.128, 0.146),
    (1.730, -0.016, 0.134, 0.138, 0.146),
    (1.700, -0.002, 0.148, 0.192, 0.165),
    (1.678, 0.006, 0.162, 0.258, 0.185),
    (1.640, 0.012, 0.175, 0.308, 0.215),
    (1.585, 0.018, 0.184, 0.332, 0.240),
    (1.515, 0.024, 0.190, 0.338, 0.252),
    (1.440, 0.030, 0.193, 0.334, 0.256),
    (1.360, 0.035, 0.194, 0.320, 0.254),
    (1.280, 0.040, 0.194, 0.300, 0.250),
]

def hood_row_at(z):
    rows = HOOD_ROWS
    if z >= rows[0][0]: return rows[0]
    for k in range(len(rows) - 1):
        if rows[k][0] >= z >= rows[k + 1][0]:
            t = (rows[k][0] - z) / (rows[k][0] - rows[k + 1][0])
            return tuple(lerp(a, b, t) for a, b in zip(rows[k], rows[k + 1]))
    return rows[-1]

def hood_face_w(z):
    pts = [(2.040, 0), (2.022, 28), (1.995, 46), (1.945, 54), (1.885, 54.5), (1.825, 50), (1.775, 44), (1.735, 39), (1.700, 37), (1.300, 38)]
    if z >= pts[0][0]: return 0
    for (z0, w0), (z1, w1) in zip(pts, pts[1:]):
        if z0 >= z >= z1:
            t = (z0 - z) / (z0 - z1); return lerp(w0, w1, ss(0, 1, t))
    return 38

def hood_cy(z): return hood_row_at(z)[1]

def hood_S(phi, z, folds=True):
    zz, cy, rf, rs, rb = hood_row_at(z)
    f = 1.0
    a = abs(math.degrees(phi))
    if folds:
        n1 = mnoise.noise(V((math.cos(phi) * 1.6, math.sin(phi) * 1.6, z * 2.2)))
        if z > 1.72:   # hood: radial creases on the sides/back, fading near the opening
            m = ss(60, 110, a) * ss(2.12, 1.98, z)
            f += m * (0.035 * math.sin(phi * 9 + 2.0 * n1) + 0.012 * n1)
        else:          # cowl bunching + mantle folds growing downward
            cowl = ss(1.66, 1.70, z) * ss(1.74, 1.71, z)
            f += cowl * 0.06 * (0.5 + 0.5 * math.sin(phi * 11 + 1.3))
            A = 0.02 + 0.07 * ss(1.68, 1.30, z)
            f += A * (0.65 * math.sin(phi * 7 + 2.3 * n1 + 0.4) + 0.35 * math.sin(phi * 13 - 1.7 * n1))
    p = ell_pt(phi, z, cy, rf * f, rs * f, rb * f)
    if z > 1.90 and a < 64:
        k = ss(1.90, 1.99, z) * (1 - a / 64)
        p.y -= 0.032 * k; p.z -= 0.010 * k
    return p

def hood_surface(phi, row_f):
    j = int(row_f); t = row_f - j
    z = lerp(HOOD_ROWS[j][0], HOOD_ROWS[min(j + 1, len(HOOD_ROWS) - 1)][0], t)
    return hood_S(phi, z, folds=True)

def build_hood():
    for n in ("SW_Cloth_Hood", "SW_Cloth_HoodHem"):
        o = bpy.data.objects.get(n)
        if o: bpy.data.objects.remove(o, do_unlink=True)
    rnd = random.Random(21)
    NU = 48
    zs = []
    base = [r[0] for r in HOOD_ROWS]
    for j in range(len(base) - 1):
        sub = 3 if j < 12 else 2
        for k in range(sub): zs.append(lerp(base[j], base[j + 1], k / sub))
    zs.append(base[-1])
    NV = len(zs)
    def rowf_of(z):
        for j in range(len(base) - 1):
            if base[j] >= z >= base[j + 1]: return j + (base[j] - z) / (base[j] - base[j + 1])
        return len(base) - 1
    jit = [rnd.uniform(0.0, 1.0) for _ in range(NU)]
    def P(i, j):
        phi = 2 * math.pi * i / NU - math.pi
        return hood_S(phi, zs[j])
    def keep(i, j):
        z = (zs[j] + zs[j + 1]) * 0.5
        phi = 2 * math.pi * (i + 0.5) / NU - math.pi
        a = abs(math.degrees(phi))
        if a < hood_face_w(z): return False
        if a < 75: zend = 1.555
        elif a < 108: zend = 1.590
        else: zend = lerp(1.590, 1.330, ss(108, 165, a))
        zend += jit[i] * (0.07 if a > 100 else 0.03)
        return zs[j + 1] >= zend
    bm = bmesh.new()
    grid(bm, P, NU, NV, closed_u=True, keep=keep)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    snap_opening(bm, hood_face_w, lambda ph, z: hood_S(ph, z), 1.50, 2.045, noise=0.0, colw=360.0 / NU, cyfun=hood_cy)
    orient(bm, lambda c: V((0, hood_cy(c.z) + 0.01, min(max(c.z, 1.25), 1.95))))
    spike_hem(bm, lambda c: c.z < 1.64, 0.035, 0.10, 5, outward=0.012, center_fn=lambda c: V((0, 0.03, c.z)))
    orient(bm, lambda c: V((0, hood_cy(c.z) + 0.01, min(max(c.z, 1.25), 1.95))))
    o = mk("SW_Cloth_Hood", bm, "cloth", ["func", "hood"])
    solidify(o, 0.012, offset=-1.0)
    # rolled hem along the face/front opening
    bm = bmesh.new()
    pts = []
    zlist = [1.56 + (2.036 - 1.56) * (k / 30) ** 0.8 for k in range(31)]
    for z in zlist:
        pts.append(('L', z))
    left = [hood_S(math.radians(hood_face_w(z)), z) for z in zlist]
    right = [hood_S(-math.radians(hood_face_w(z)), z) for z in reversed(zlist)]
    top = [hood_S(0.0, 2.038)]
    curve = left + top + right
    # push slightly inward (centre of the cloth thickness) and toward the opening
    out = []
    for k, p in enumerate(curve):
        c = V((0, hood_cy(p.z), p.z)); radial = (p - c); radial.z = 0
        nrm = radial.normalized() if radial.length > 1e-6 else V((0, -1, 0))
        out.append(p - nrm * 0.005)
    sweep(bm, out, 0.0105, sides=8, up=(0, -1, 0))
    mk("SW_Cloth_HoodHem", bm, "cloth", ["func", "hood"])

def build_cape():
    o = bpy.data.objects.get("SW_Cloth_Cape")
    if o: bpy.data.objects.remove(o, do_unlink=True)
    rnd = random.Random(77)
    NU = 27
    ph0, ph1 = math.radians(112), math.radians(248)
    zs = [1.60 - (1.60 - 0.58) * k / 16 for k in range(17)]
    NV = len(zs)
    strips = []
    i = 0
    while i < NU:
        w = rnd.choice((2, 3, 3, 4))
        strips.append((i, min(i + w, NU)))
        i += w + (1 if rnd.random() < 0.45 else 0)
    col_strip = {}
    for si, (a, b) in enumerate(strips):
        for c in range(a, b): col_strip[c] = si
    zend = [rnd.uniform(0.60, 0.98) for _ in strips]
    lift = [rnd.uniform(-0.012, 0.022) for _ in strips]
    def base_r(phi, z):
        if z >= 1.05:
            p = torso_surface(phi, z, 0.0)
            c = V((0, -0.01, z))
        else:
            best = None
            for k in range(len(TAIL_ROWS) - 1):
                if TAIL_ROWS[k][0] >= z >= TAIL_ROWS[k + 1][0]:
                    t = (TAIL_ROWS[k][0] - z) / (TAIL_ROWS[k][0] - TAIL_ROWS[k + 1][0])
                    best = tuple(lerp(x, y, t) for x, y in zip(TAIL_ROWS[k], TAIL_ROWS[k + 1])); break
            if best is None: best = TAIL_ROWS[-1]
            _, cy, rf, rs, rb = best
            p = ell_pt(phi, z, cy, rf * 1.08, rs * 1.08, rb * 1.08); c = V((0, cy, z))
        return p, c
    def P(i, j):
        phi = lerp(ph0, ph1, i / (NU - 1))
        z = zs[j]
        p, c = base_r(phi, z)
        d = p - c; d.z = 0; d.normalize()
        si = col_strip.get(min(i, NU - 1), col_strip.get(i - 1, 0))
        off = 0.028 + 0.15 * ss(1.40, 0.60, z) ** 1.3 + lift[si] * ss(1.5, 1.0, z)
        n1 = mnoise.noise(V((phi * 1.3, z * 2.0, 0.7)))
        off += 0.025 * math.sin(phi * 10 + 1.7 * n1) * ss(1.5, 1.1, z)
        q = p + d * off
        q.y += 0.06 * ss(1.2, 0.6, z)
        return q
    def keep(i, j):
        if i not in col_strip: return False
        si = col_strip[i]
        if col_strip.get(i + 1) != si: return False
        return zs[j + 1] >= zend[si]
    bm = bmesh.new()
    grid(bm, P, NU, NV, closed_u=False, keep=keep)
    def inside(c):
        return V((0, -0.01 if c.z > 1.05 else 0.05, c.z))
    orient(bm, inside)
    spike_hem(bm, lambda c: c.z < 1.45, 0.04, 0.11, 8)
    orient(bm, inside)
    o = mk("SW_Cloth_Cape", bm, "cloth", ["func", "cape"])
    sub = o.modifiers.new("sub", 'SUBSURF'); sub.levels = 1
    apply_mods(o)
    solidify(o, 0.007, offset=-1.0)

def w_cape(p):
    return norm_top(auto_w(p, ["Chest", "Spine02", "Spine01", "Pelvis", "Tail01", "Tail02"], 3))
WFUNCS["cape"] = w_cape

def fold(phi, z, amp, k=7, seed=0.0):
    n1 = mnoise.noise(V((math.cos(phi) * 1.5 + seed, math.sin(phi) * 1.5, z * 2.0)))
    return 1.0 + amp * (0.6 * math.sin(phi * k + seed + z * 4.0 + 1.8 * n1) + 0.4 * math.sin(phi * (k * 2 + 1) - seed * 1.7 + z * 9.0 - n1))

def torso_wopen(z):
    if z > 1.63 or z < 1.20: return 0.0
    return 44 * math.sin(math.pi * (z - 1.20) / 0.43) ** 0.7

def build_torso():
    clear_parts("SW_Cloth_Torso")
    rnd = random.Random(33)
    NU = 36
    rows = interp_rows(TORSO_ROWS, 2)
    NV = len(rows)
    def P(i, j):
        phi = 2 * math.pi * i / NU - math.pi
        z, cy, rf, rs, rb = rows[j]
        f = fold(phi, z, 0.028 if math.cos(phi) < 0.3 else 0.016, k=5, seed=0.4)
        return ell_pt(phi, z, cy, rf * f, rs * f, rb * f)
    def keep(i, j):
        phi = 2 * math.pi * (i + 0.5) / NU - math.pi
        a = abs(math.degrees(phi))
        z = (rows[j][0] + rows[j + 1][0]) * 0.5
        w = torso_wopen(z)
        return not (w > 0 and a < w)
    bm = bmesh.new()
    grid(bm, P, NU, NV, closed_u=True, keep=keep)
    def surf(phi, z): return torso_surface(phi, z, 0.0)
    snap_opening(bm, torso_wopen, surf, 1.18, 1.65, noise=7.0, seed=4, colw=10.0, cyfun=lambda z: -0.01)
    orient(bm, lambda c: V((0, -0.01, c.z)))
    o = mk("SW_Cloth_Torso", bm, "cloth", ["func", "torso"])
    solidify(o, 0.007, offset=-1.0)

def build_tail():
    clear_parts("SW_Cloth_Tail")
    rnd = random.Random(44)
    NU = 28
    rows = TAIL_ROWS
    NV = len(rows)
    L = [rnd.uniform(0.0, 1.0) for _ in range(NU)]
    def P(i, j):
        phi = 2 * math.pi * i / NU - math.pi
        z, cy, rf, rs, rb = rows[j]
        f = fold(phi, z, 0.05 + 0.035 * j / NV, k=5, seed=2.1)
        p = ell_pt(phi, z, cy, rf * f, rs * f, rb * f)
        if j >= 6:
            out = (p - V((0, cy, z))); out.z = 0
            p += out * (0.28 * ((j - 6) / (NV - 6)) * L[i])
            p.y += 0.025 * math.sin(phi * 3 + j) * (j - 6) / NV
        return p
    def keep(i, j):
        vend = 7.0 + 4.0 * L[i]
        if i % 2: vend -= 1.3
        return j + 1 <= vend
    bm = bmesh.new()
    grid(bm, P, NU, NV, closed_u=True, keep=keep)
    def inside(c):
        best = min(rows, key=lambda r: abs(r[0] - c.z))
        return V((0, best[1], c.z))
    spike_hem(bm, lambda c: c.z < 0.75, 0.04, 0.10, 9)
    orient(bm, inside)
    o = mk("SW_Cloth_Tail", bm, "cloth", ["func", "tail"])
    sub = o.modifiers.new("sub", 'SUBSURF'); sub.levels = 1
    apply_mods(o)
    solidify(o, 0.008, offset=-1.0)



def assign_materials():
    mats = build_materials()
    for o in col().objects:
        if o.type != 'MESH' or "mat" not in o: continue
        o.data.materials.clear()
        o.data.materials.append(mats[o["mat"]])
    return mats


def solidify(o, th, offset=-1.0, rim=True):
    m = o.modifiers.new("solid", 'SOLIDIFY'); m.thickness = th; m.offset = offset; m.use_rim = rim
    m.use_even_offset = False; m.thickness_clamp = 1.0; m.use_quality_normals = True
    apply_mods(o)
