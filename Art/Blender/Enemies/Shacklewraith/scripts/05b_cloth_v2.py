
HOOD_ROWS = [
    (2.118, 0.000, 0.000, 0.000, 0.000),
    (2.088, -0.022, 0.060, 0.062, 0.052),
    (2.042, -0.040, 0.120, 0.112, 0.120),
    (1.985, -0.050, 0.148, 0.126, 0.145),
    (1.925, -0.047, 0.158, 0.130, 0.150),
    (1.865, -0.040, 0.156, 0.128, 0.150),
    (1.810, -0.035, 0.150, 0.124, 0.145),
    (1.762, -0.025, 0.136, 0.122, 0.140),
    (1.718, -0.010, 0.126, 0.135, 0.138),
    (1.695, 0.000, 0.142, 0.190, 0.155),
    (1.676, 0.005, 0.158, 0.255, 0.172),
    (1.640, 0.010, 0.172, 0.305, 0.192),
    (1.585, 0.015, 0.182, 0.330, 0.207),
    (1.515, 0.020, 0.188, 0.338, 0.220),
    (1.440, 0.025, 0.191, 0.334, 0.230),
    (1.360, 0.030, 0.192, 0.320, 0.236),
    (1.280, 0.035, 0.192, 0.300, 0.240),
]
FACE_W = {2: 24, 3: 50, 4: 57, 5: 56, 6: 50, 7: 44}

def jag_boundary(bm, amp, seed, pred=None, down=0.0):
    rnd = random.Random(seed)
    bm.normal_update()
    for v in [v for v in bm.verts if v.is_boundary]:
        if pred and not pred(v.co): continue
        n = v.normal
        t = V((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
        t -= n * t.dot(n)
        v.co += t * amp + V((0, 0, -abs(rnd.gauss(0, down))))

def build_hood():
    clear_parts("SW_Cloth_Hood")
    rnd = random.Random(21)
    NU = 36
    base = HOOD_ROWS
    rows = []
    for j in range(len(base) - 1):
        rows.append(base[j])
        if 1 <= j <= 12:
            rows.append(tuple(lerp(a, b, 0.5) for a, b in zip(base[j], base[j + 1])))
    rows.append(base[-1])
    rowf = []
    for j in range(len(base) - 1):
        rowf.append(float(j))
        if 1 <= j <= 12: rowf.append(j + 0.5)
    rowf.append(float(len(base) - 1))
    NV = len(rows)
    jit = [rnd.uniform(0.0, 1.6) for _ in range(NU)]
    def P(i, j):
        phi = 2 * math.pi * i / NU - math.pi
        z, cy, rf, rs, rb = rows[j]
        jf = rowf[j]
        f = 1.0
        if jf >= 10: f = fold(phi, z, 0.025 + 0.014 * (jf - 10), k=6, seed=1.3)
        p = ell_pt(phi, z, cy, rf * f, rs * f, rb * f)
        if 2 <= jf <= 4 and abs(phi) < math.radians(62):
            p.y -= 0.022 * (1 - abs(phi) / math.radians(62)); p.z -= 0.008
        return p
    def keep(i, j):
        jf = rowf[j]; jn = rowf[j + 1]
        phi = 2 * math.pi * (i + 0.5) / NU - math.pi
        a = abs(math.degrees(phi))
        jfi = int(jf)
        if jfi in FACE_W and a < FACE_W[jfi] + (0 if jf == jfi else (FACE_W.get(jfi + 1, 38) - FACE_W[jfi]) * 0.5): return False
        if jf >= 8 and a < 36 + (jf - 8) * 1.5: return False
        if a < 75: vend = 13.6
        elif a < 108: vend = 12.4
        else: vend = lerp(12.4, 15.6, ss(108, 165, a))
        vend -= jit[i] * (0.8 if jf > 11 else 0.3)
        if i % 3 == 0: vend -= 0.5
        return jn <= vend
    bm = bmesh.new()
    grid(bm, P, NU, NV, closed_u=True, keep=keep)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    orient(bm, lambda c: V((0, -0.02, min(max(c.z, 1.2), 1.95))))
    jag_boundary(bm, 0.008, 3, pred=lambda c: c.z < 1.66, down=0.012)
    o = mk("SW_Cloth_Hood", bm, "cloth", ["func", "hood"])
    solidify(o, 0.009, offset=-1.0)

TORSO_ROWS = [
    (1.665, -0.005, 0.118, 0.150, 0.110),
    (1.605, -0.010, 0.140, 0.190, 0.126),
    (1.520, -0.012, 0.150, 0.198, 0.136),
    (1.420, -0.012, 0.150, 0.192, 0.136),
    (1.320, -0.010, 0.146, 0.178, 0.131),
    (1.220, -0.005, 0.139, 0.166, 0.128),
    (1.120, 0.000, 0.133, 0.158, 0.126),
    (1.030, 0.005, 0.131, 0.156, 0.126),
]

def build_torso():
    clear_parts("SW_Cloth_Torso")
    rnd = random.Random(33)
    NU = 36
    rows = interp_rows(TORSO_ROWS, 2)
    NV = len(rows)
    def P(i, j):
        phi = 2 * math.pi * i / NU - math.pi
        z, cy, rf, rs, rb = rows[j]
        f = fold(phi, z, 0.012, k=5, seed=0.4)
        return ell_pt(phi, z, cy, rf * f, rs * f, rb * f)
    def wopen(z):
        # torn hole: wider at upper chest, ragged
        if z > 1.63 or z < 1.20: return 0.0
        return 44 * math.sin(math.pi * (z - 1.20) / 0.43) ** 0.7
    jag = {(i, j): rnd.uniform(-6, 6) for i in range(NU) for j in range(NV)}
    def keep(i, j):
        phi = 2 * math.pi * (i + 0.5) / NU - math.pi
        a = abs(math.degrees(phi))
        z = (rows[j][0] + rows[j + 1][0]) * 0.5
        w = wopen(z)
        if w > 0 and a < w + jag[(i, j)]: return False
        return True
    bm = bmesh.new()
    grid(bm, P, NU, NV, closed_u=True, keep=keep)
    orient(bm, lambda c: V((0, -0.01, c.z)))
    jag_boundary(bm, 0.012, 7, pred=lambda c: c.y < 0 and 1.15 < c.z < 1.65)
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
        f = fold(phi, z, 0.035 + 0.02 * j / NV, k=5, seed=2.1)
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
    orient(bm, inside)
    jag_boundary(bm, 0.01, 9, pred=lambda c: c.z < 0.75, down=0.02)
    o = mk("SW_Cloth_Tail", bm, "cloth", ["func", "tail"])
    sub = o.modifiers.new("sub", 'SUBSURF'); sub.levels = 1
    apply_mods(o)
    solidify(o, 0.008, offset=-1.0)

def build_arrows():
    clear_parts("SW_Arrow")
    specs = [(math.radians(150), 12.6, V((0.30, 0.62, 0.72)), 0.42, True),
             (math.radians(-170), 13.4, V((-0.20, 0.80, 0.55)), 0.30, False)]
    bm_w = bmesh.new(); bm_f = bmesh.new()
    for phi, rowf, d, L, fl in specs:
        d = d.normalized()
        p0 = hood_surface(phi, rowf)
        a = p0 - d * 0.06; b = p0 + d * L
        sweep(bm_w, [a, b], 0.0055, sides=5)
        if not fl:
            o1 = d.orthogonal().normalized(); o2 = d.cross(o1)
            for k in range(3):
                off = (o1 * math.cos(k * 2.1) + o2 * math.sin(k * 2.1)) * 0.003
                sweep(bm_w, [b - d * 0.01 + off, b + d * (0.018 + 0.012 * k) + off * 1.6], [0.0028, 0.0], sides=3)
        if fl:
            ref = d.orthogonal().normalized()
            for k in range(3):
                vane = (Matrix.Rotation(2 * math.pi * k / 3, 3, d) @ ref).normalized()
                q0 = b - d * 0.11; q1 = b - d * 0.015
                vs = [bm_f.verts.new(q0), bm_f.verts.new(q1), bm_f.verts.new(q1 + vane * 0.026 - d * 0.012), bm_f.verts.new(q0 + vane * 0.020 + d * 0.02)]
                bm_f.faces.new(vs)
            sweep(bm_w, [b - d * 0.004, b + d * 0.008], [0.0065, 0.0055], sides=5)
    mk("SW_Arrow_Shafts", bm_w, "wood", ["rigid", "Chest"])
    o = mk("SW_Arrow_Fletch", bm_f, "fletch", ["rigid", "Chest"])
    solidify(o, 0.002, offset=0.0)

def decimate(name, ratio):
    o = bpy.data.objects[name]
    m = o.modifiers.new("dec", 'DECIMATE'); m.ratio = ratio; m.use_collapse_triangulate = False
    apply_mods(o)
