
def ell_pt(phi, z, cy, rf, rs, rb, cx=0.0):
    c = math.cos(phi)
    ry = rf if c > 0 else rb
    return V((cx + math.sin(phi) * rs, cy - c * ry, z))

def interp_rows(rows, sub):
    """rows: list of tuples; returns rows refined by 'sub' (linear)"""
    out = []
    for i in range(len(rows) - 1):
        for k in range(sub):
            t = k / sub
            out.append(tuple(lerp(a, b, t) for a, b in zip(rows[i], rows[i + 1])))
    out.append(rows[-1])
    return out

def orient(bm, inside_fn):
    bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.dot(c - inside_fn(c)) < 0: f.normal_flip()
    bm.normal_update()

def fold(phi, z, amp, k=7, seed=0.0):
    return 1.0 + amp * (0.6 * math.sin(phi * k + seed + z * 4.0) + 0.4 * math.sin(phi * (k * 2 + 1) - seed * 1.7 + z * 9.0))

HOOD_ROWS = [  # z, cy, rfront, rside, rback
    (2.078, -0.040, 0.000, 0.000, 0.000),
    (2.062, -0.045, 0.070, 0.078, 0.080),
    (2.028, -0.050, 0.125, 0.120, 0.130),
    (1.976, -0.050, 0.150, 0.136, 0.150),
    (1.920, -0.045, 0.158, 0.140, 0.155),
    (1.865, -0.040, 0.155, 0.136, 0.152),
    (1.810, -0.035, 0.148, 0.128, 0.145),
    (1.762, -0.025, 0.135, 0.124, 0.140),
    (1.718, -0.010, 0.125, 0.132, 0.135),
    (1.693, 0.000, 0.140, 0.180, 0.152),
    (1.672, 0.005, 0.155, 0.240, 0.168),
    (1.632, 0.010, 0.170, 0.284, 0.188),
    (1.572, 0.015, 0.180, 0.300, 0.203),
    (1.500, 0.020, 0.185, 0.300, 0.216),
    (1.420, 0.025, 0.188, 0.290, 0.226),
    (1.330, 0.030, 0.190, 0.272, 0.232),
    (1.240, 0.035, 0.190, 0.255, 0.236),
    (1.150, 0.040, 0.190, 0.245, 0.240),
]
FACE_W = {2: 26, 3: 50, 4: 57, 5: 56, 6: 50, 7: 44}

def build_hood():
    clear_parts("SW_Cloth_Hood")
    rnd = random.Random(21)
    NU = 40
    rows = HOOD_ROWS
    NV = len(rows)
    jit = [rnd.uniform(0.0, 1.6) for _ in range(NU)]
    def P(i, j):
        phi = 2 * math.pi * i / NU - math.pi
        z, cy, rf, rs, rb = rows[j]
        f = 1.0
        if j >= 10: f = fold(phi, z, 0.025 + 0.012 * (j - 10), k=6, seed=1.3)
        # brim overhang at the face opening top
        p = ell_pt(phi, z, cy, rf * f, rs * f, rb * f)
        if 2 <= j <= 4 and abs(phi) < math.radians(60):
            p.y -= 0.018 * (1 - abs(phi) / math.radians(60)); p.z -= 0.006
        return p
    def keep(i, j):
        phi = 2 * math.pi * (i + 0.5) / NU - math.pi
        a = abs(math.degrees(phi))
        if j in FACE_W and a < FACE_W[j]: return False
        if j >= 8 and a < 36 + (j - 8) * 1.5: return False
        if a < 75: vend = 13.2
        elif a < 108: vend = 11.6 + 0.4 * math.cos(math.radians((a - 75) * 5))
        else: vend = lerp(11.8, 16.9, ss(108, 165, a))
        vend -= jit[i] * (0.9 if j > 11 else 0.4)
        if i % 3 == 0: vend -= 0.7
        return j + 1 <= vend
    bm = bmesh.new()
    grid(bm, P, NU, NV, closed_u=True, keep=keep)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    orient(bm, lambda c: V((0, -0.02, min(max(c.z, 1.2), 1.95))))
    o = mk("SW_Cloth_Hood", bm, "cloth", ["func", "hood"])
    sub = o.modifiers.new("sub", 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    apply_mods(o)
    solidify(o, 0.009, offset=-1.0)

TORSO_ROWS = [
    (1.665, -0.005, 0.118, 0.148, 0.110),
    (1.605, -0.010, 0.140, 0.180, 0.126),
    (1.520, -0.012, 0.150, 0.186, 0.136),
    (1.420, -0.012, 0.150, 0.181, 0.136),
    (1.320, -0.010, 0.146, 0.173, 0.131),
    (1.220, -0.005, 0.139, 0.164, 0.128),
    (1.120, 0.000, 0.133, 0.157, 0.126),
    (1.030, 0.005, 0.131, 0.156, 0.126),
]
CHEST_W = {0: 18, 1: 32, 2: 40, 3: 40, 4: 33, 5: 18}

def build_torso():
    clear_parts("SW_Cloth_Torso")
    rnd = random.Random(33)
    NU = 32
    rows = interp_rows(TORSO_ROWS, 2)
    NV = len(rows)
    def P(i, j):
        phi = 2 * math.pi * i / NU - math.pi
        z, cy, rf, rs, rb = rows[j]
        f = fold(phi, z, 0.012, k=5, seed=0.4)
        return ell_pt(phi, z, cy, rf * f, rs * f, rb * f)
    jag = {(i, j): rnd.uniform(-7, 7) for i in range(NU) for j in range(NV)}
    def keep(i, j):
        phi = 2 * math.pi * (i + 0.5) / NU - math.pi
        a = abs(math.degrees(phi))
        jj = j // 2
        if jj in CHEST_W:
            w = CHEST_W[jj] + jag[(i, j)]
            if a < w: return False
        return True
    bm = bmesh.new()
    grid(bm, P, NU, NV, closed_u=True, keep=keep)
    orient(bm, lambda c: V((0, -0.01, c.z)))
    o = mk("SW_Cloth_Torso", bm, "cloth", ["func", "torso"])
    solidify(o, 0.007, offset=-1.0)

TAIL_ROWS = [
    (1.060, 0.005, 0.133, 0.158, 0.128),
    (0.980, 0.015, 0.156, 0.186, 0.150),
    (0.880, 0.030, 0.171, 0.202, 0.166),
    (0.780, 0.050, 0.169, 0.197, 0.166),
    (0.680, 0.075, 0.156, 0.181, 0.156),
    (0.580, 0.105, 0.136, 0.159, 0.141),
    (0.480, 0.140, 0.113, 0.131, 0.119),
    (0.400, 0.175, 0.091, 0.105, 0.097),
    (0.320, 0.215, 0.069, 0.079, 0.075),
    (0.250, 0.255, 0.051, 0.057, 0.055),
    (0.190, 0.295, 0.035, 0.037, 0.037),
    (0.140, 0.330, 0.021, 0.021, 0.021),
]

def build_tail():
    clear_parts("SW_Cloth_Tail")
    rnd = random.Random(44)
    NU = 36
    rows = TAIL_ROWS
    NV = len(rows)
    L = [rnd.uniform(0.0, 1.0) for _ in range(NU)]
    def P(i, j):
        phi = 2 * math.pi * i / NU - math.pi
        z, cy, rf, rs, rb = rows[j]
        f = fold(phi, z, 0.03 + 0.02 * j / NV, k=6, seed=2.1)
        p = ell_pt(phi, z, cy, rf * f, rs * f, rb * f)
        # strips flare and curl outward near the ends
        if j >= 6:
            out = (p - V((0, cy, z))); out.z = 0
            p += out * (0.25 * ((j - 6) / (NV - 6)) * L[i])
            p.y += 0.02 * math.sin(phi * 3 + j) * (j - 6) / NV
        return p
    def keep(i, j):
        vend = 7.0 + 4.0 * L[i]
        if i % 2: vend -= 1.2
        return j + 1 <= vend
    bm = bmesh.new()
    grid(bm, P, NU, NV, closed_u=True, keep=keep)
    def inside(c):
        best = min(rows, key=lambda r: abs(r[0] - c.z))
        return V((0, best[1], c.z))
    orient(bm, inside)
    o = mk("SW_Cloth_Tail", bm, "cloth", ["func", "tail"])
    sub = o.modifiers.new("sub", 'SUBSURF'); sub.levels = 1
    apply_mods(o)
    solidify(o, 0.008, offset=-1.0)

def build_sleeves():
    clear_parts("SW_Cloth_Sleeve")
    rnd = random.Random(55)
    for s, S in ((1, "L"), (-1, "R")):
        Sh, E, Wr = SH[s], EL[s], WR[s]
        cl = [Sh.lerp(E, t) for t in (0.0, 0.25, 0.5, 0.75)] + [E] + [E.lerp(Wr, t) for t in (0.12, 0.24)]
        rad = [0.050, 0.050, 0.052, 0.056, 0.063, 0.072, 0.082]
        NU = 14; NV = len(cl)
        T, N, B = frames(cl, up=(0, -1, 0))
        Lr = [rnd.uniform(0, 1) for _ in range(NU)]
        def P(i, j):
            a = 2 * math.pi * i / NU
            r = rad[j] * (1 + 0.06 * math.sin(a * 3 + j))
            if j == NV - 1: r *= 1 + 0.15 * Lr[i]
            p = cl[j] + N[j] * math.cos(a) * r + B[j] * math.sin(a) * r
            if j == NV - 1: p += T[j] * (0.03 * Lr[i] - 0.015)
            return p
        def keep(i, j):
            if j == NV - 2 and Lr[i] < 0.30: return False
            return True
        bm = bmesh.new()
        grid(bm, P, NU, NV, closed_u=True, keep=keep)
        def inside(c, cl=cl):
            best = min(range(len(cl) - 1), key=lambda k: seg_dist(c, cl[k], cl[k + 1]))
            a, b = cl[best], cl[best + 1]; ab = b - a
            t = max(0, min(1, (c - a).dot(ab) / ab.length_squared))
            return a + ab * t
        orient(bm, inside)
        o = mk(f"SW_Cloth_Sleeve_{S}", bm, "cloth", ["auto", [f"Clavicle.{S}", f"UpperArm.{S}", f"Forearm.{S}"], 4])
        solidify(o, 0.006, offset=-1.0)

def torso_surface(phi, z, off=0.0):
    rows = TORSO_ROWS
    for k in range(len(rows) - 1):
        if rows[k][0] >= z >= rows[k + 1][0]:
            t = (rows[k][0] - z) / (rows[k][0] - rows[k + 1][0])
            r = tuple(lerp(a, b, t) for a, b in zip(rows[k], rows[k + 1])); break
    else:
        r = rows[0] if z > rows[0][0] else rows[-1]
    _, cy, rf, rs, rb = r
    return ell_pt(phi, z, cy, rf + off, rs + off, rb + off)

def build_belt_strap():
    clear_parts("SW_Belt"); clear_parts("SW_Strap")
    bm = bmesh.new()
    ring = [torso_surface(2 * math.pi * k / 36 - math.pi, 1.045, 0.014) for k in range(36)]
    sweep(bm, ring, 1.0, sides=4, sx=0.026, sy=0.006, closed=True, up=(0, 0, 1), rot=math.radians(45))
    mk("SW_Belt_Band", bm, "leather", ["auto", ["Pelvis", "Spine01"], 4], sharp_deg=50)
    bm = bmesh.new()
    bc = torso_surface(math.radians(12), 1.045, 0.024)
    M = basis_from(V((1, 0, 0)), V((0, 0, 1)))
    sq = [bc + V((-0.028, -0.004, 0.028)), bc + V((0.028, -0.004, 0.028)), bc + V((0.028, -0.004, -0.028)), bc + V((-0.028, -0.004, -0.028))]
    sweep(bm, sq, 0.006, sides=4, closed=True, rot=math.radians(45))
    sweep(bm, [bc + V((-0.004, -0.006, 0.0)), bc + V((0.024, -0.008, 0.0))], 0.0035, sides=4)
    mk("SW_Belt_Buckle", bm, "iron", ["auto", ["Pelvis", "Spine01"], 4], sharp_deg=40)
    bm = bmesh.new()
    hang = [torso_surface(math.radians(-14), 1.03, 0.020), torso_surface(math.radians(-16), 0.96, 0.034), torso_surface(math.radians(-15), 0.88, 0.046)]
    sweep(bm, hang, 1.0, sides=4, sx=0.022, sy=0.005, up=(0, -1, 0), rot=math.radians(45))
    mk("SW_Belt_Tail", bm, "leather", ["auto", ["Pelvis", "Tail01"], 4], sharp_deg=50)
    # diagonal strap
    bm = bmesh.new()
    pts = []
    for k in range(40):
        phi = 2 * math.pi * k / 40 - math.pi
        z = 1.33 + 0.27 * math.cos(phi + math.radians(60))
        pts.append(torso_surface(phi, z, 0.012))
    sweep(bm, pts, 1.0, sides=4, sx=0.006, sy=0.020, closed=True, rot=math.radians(45))
    for k in range(0, 40, 4):
        phi = 2 * math.pi * k / 40 - math.pi
        z = 1.33 + 0.27 * math.cos(phi + math.radians(60))
        p = torso_surface(phi, z, 0.019)
        ico(bm, p, 0.006, sub=1, scale=(1, 1, 1))
    mk("SW_Strap", bm, "leather", ["auto", ["Spine01", "Spine02", "Chest"], 4], sharp_deg=50)

def build_pauldron():
    clear_parts("SW_Pauldron")
    c = V((-0.215, 0.012, 1.585)); R = (0.125, 0.135, 0.120)
    ax = V((-0.62, 0.0, 0.78)).normalized()
    bm = bmesh.new()
    for lame, (ang0, ang1, sc, dz) in enumerate(((0, 52, 1.0, 0.0), (44, 66, 1.06, -0.02))):
        NU, NV = 20, 5
        M = basis_from(ax, V((0, 1, 0)))
        def P(i, j, ang0=ang0, ang1=ang1, sc=sc, dz=dz):
            th = math.radians(lerp(ang0, ang1, j / (NV - 1)))
            ph = 2 * math.pi * i / NU
            u = M @ V((math.cos(th), math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph)))
            return c + V((u.x * R[0] * sc, u.y * R[1] * sc, u.z * R[2] * sc + dz))
        def keep(i, j):
            ph = 2 * math.pi * (i + 0.5) / NU
            u = M @ V((0, math.cos(ph), math.sin(ph)))
            return u.x < 0.35
        grid(bm, P, NU, NV, closed_u=True, keep=keep)
    orient(bm, lambda p: c)
    o = mk("SW_Pauldron_Shell", bm, "leather", ["auto", ["Clavicle.R", "UpperArm.R"], 3])
    solidify(o, 0.010, offset=-1.0)
    # studs
    bm = bmesh.new()
    M = basis_from(ax, V((0, 1, 0)))
    for k in range(12):
        ph = 2 * math.pi * k / 12
        for th in (28, 48):
            u = M @ V((math.cos(math.radians(th)), math.sin(math.radians(th)) * math.cos(ph), math.sin(math.radians(th)) * math.sin(ph)))
            if (M @ V((0, math.cos(ph), math.sin(ph)))).x >= 0.3: continue
            p = c + V((u.x * R[0], u.y * R[1], u.z * R[2]))
            ico(bm, p + (p - c).normalized() * 0.009, 0.0065, sub=1)
    mk("SW_Pauldron_Studs", bm, "iron", ["auto", ["Clavicle.R", "UpperArm.R"], 3])

def hood_surface(phi, row_f):
    j = int(row_f); t = row_f - j
    r = tuple(lerp(a, b, t) for a, b in zip(HOOD_ROWS[j], HOOD_ROWS[j + 1]))
    z, cy, rf, rs, rb = r
    return ell_pt(phi, z, cy, rf, rs, rb)

def build_arrows():
    clear_parts("SW_Arrow")
    specs = [(math.radians(152), 12.6, V((0.35, 0.80, 0.50)), 0.42, True),
             (math.radians(-172), 13.8, V((-0.15, 0.85, 0.42)), 0.30, False)]
    bm_w = bmesh.new(); bm_f = bmesh.new()
    for phi, rowf, d, L, fl in specs:
        d = d.normalized()
        p0 = hood_surface(phi, rowf)
        a = p0 - d * 0.06; b = p0 + d * L
        sweep(bm_w, [a, b], 0.0055, sides=5)
        if not fl:
            for k in range(3):
                sp = b + V((random.Random(k).uniform(-0.01, 0.01), 0, 0))
                sweep(bm_w, [b - d * 0.01, sp + d * (0.02 + 0.01 * k) + d.orthogonal().normalized() * 0.004 * (k - 1)], [0.003, 0.0], sides=3)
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

def build_cloth():
    build_hood(); build_torso(); build_tail(); build_sleeves(); build_belt_strap(); build_pauldron(); build_arrows()
