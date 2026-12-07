
def spike_hem(bm, pred, lo, hi, seed, outward=0.0, center_fn=None):
    rnd = random.Random(seed)
    edges = []
    for e in bm.edges:
        if not e.is_boundary: continue
        a, b = e.verts[0].co, e.verts[1].co
        d = b - a
        if abs(d.z) > 0.55 * d.length: continue
        if not pred((a + b) * 0.5): continue
        edges.append(e)
    if not edges: return
    res = bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1)
    newv = [g for g in res["geom_inner"] if isinstance(g, bmesh.types.BMVert)]
    for v in newv:
        v.co.z -= rnd.uniform(lo, hi)
        if outward and center_fn:
            o = v.co - center_fn(v.co); o.z = 0
            if o.length > 1e-6: v.co += o.normalized() * outward * rnd.random()
    # raise corner verts slightly so strips get pointed
    for v in bm.verts:
        if v.is_boundary and len(v.link_faces) == 1 and pred(v.co):
            v.co.z += rnd.uniform(0.0, lo * 0.5)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])

def phi_of(p, cy=0.0):
    return math.atan2(p.x, -(p.y - cy))

def snap_opening(bm, wfun, surf, zlo, zhi, noise=0.0, seed=0, colw=10.0, cyfun=None):
    rnd = random.Random(seed)
    for v in bm.verts:
        if not v.is_boundary: continue
        z = v.co.z
        if not (zlo < z < zhi): continue
        cy = cyfun(z) if cyfun else 0.0
        ph = math.degrees(phi_of(v.co, cy))
        w = wfun(z)
        if w < colw * 0.6: continue
        if abs(ph) > w + colw * 1.6: continue
        if abs(ph) < w - colw * 1.2: continue
        tgt = math.copysign(w + rnd.uniform(-noise, noise), ph if ph != 0 else 1)
        v.co = surf(math.radians(tgt), z)

def hood_face_w(z):
    # continuous face-opening half-angle (deg) along z
    pts = [(2.02, 0), (1.995, 30), (1.955, 52), (1.90, 57.5), (1.84, 54), (1.79, 47), (1.74, 41), (1.70, 37), (1.40, 38)]
    if z >= pts[0][0]: return 0
    for (z0, w0), (z1, w1) in zip(pts, pts[1:]):
        if z0 >= z >= z1:
            t = (z0 - z) / (z0 - z1); return lerp(w0, w1, ss(0, 1, t))
    return 38

def hood_surf_z(phi, z):
    rows = HOOD_ROWS
    for k in range(len(rows) - 1):
        if rows[k][0] >= z >= rows[k + 1][0]:
            t = (rows[k][0] - z) / (rows[k][0] - rows[k + 1][0])
            r = tuple(lerp(a, b, t) for a, b in zip(rows[k], rows[k + 1])); break
    else:
        r = rows[-1]
    zz, cy, rf, rs, rb = r
    p = ell_pt(phi, z, cy, rf, rs, rb)
    if z > 1.93 and abs(phi) < math.radians(62):
        k = ss(1.93, 1.99, z)
        p.y -= 0.022 * (1 - abs(phi) / math.radians(62)) * k
    return p

def hood_cy(z):
    rows = HOOD_ROWS
    for k in range(len(rows) - 1):
        if rows[k][0] >= z >= rows[k + 1][0]:
            t = (rows[k][0] - z) / (rows[k][0] - rows[k + 1][0])
            return lerp(rows[k][1], rows[k + 1][1], t)
    return rows[-1][1]

def build_hood():
    clear_parts("SW_Cloth_Hood")
    rnd = random.Random(21)
    NU = 36
    base = HOOD_ROWS
    rows, rowf = [], []
    for j in range(len(base) - 1):
        rows.append(base[j]); rowf.append(float(j))
        if 1 <= j <= 12:
            rows.append(tuple(lerp(a, b, 0.5) for a, b in zip(base[j], base[j + 1]))); rowf.append(j + 0.5)
    rows.append(base[-1]); rowf.append(float(len(base) - 1))
    NV = len(rows)
    jit = [rnd.uniform(0.0, 1.6) for _ in range(NU)]
    def P(i, j):
        phi = 2 * math.pi * i / NU - math.pi
        z, cy, rf, rs, rb = rows[j]
        jf = rowf[j]
        f = 1.0
        if jf >= 10: f = fold(phi, z, 0.025 + 0.014 * (jf - 10), k=6, seed=1.3)
        p = ell_pt(phi, z, cy, rf * f, rs * f, rb * f)
        if z > 1.93 and abs(phi) < math.radians(62):
            p.y -= 0.022 * (1 - abs(phi) / math.radians(62)) * ss(1.93, 1.99, z)
        return p
    def keep(i, j):
        z = (rows[j][0] + rows[j + 1][0]) * 0.5
        jn = rowf[j + 1]
        phi = 2 * math.pi * (i + 0.5) / NU - math.pi
        a = abs(math.degrees(phi))
        if a < hood_face_w(z): return False
        if a < 75: vend = 13.6
        elif a < 108: vend = 12.4
        else: vend = lerp(12.4, 15.6, ss(108, 165, a))
        vend -= jit[i] * (0.8 if rowf[j] > 11 else 0.3)
        return jn <= vend
    bm = bmesh.new()
    grid(bm, P, NU, NV, closed_u=True, keep=keep)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    snap_opening(bm, hood_face_w, hood_surf_z, 1.68, 2.03, noise=0.0, colw=10.0, cyfun=hood_cy)
    orient(bm, lambda c: V((0, -0.02, min(max(c.z, 1.2), 1.95))))
    spike_hem(bm, lambda c: c.z < 1.64, 0.03, 0.09, 5, outward=0.01, center_fn=lambda c: V((0, 0.02, c.z)))
    orient(bm, lambda c: V((0, -0.02, min(max(c.z, 1.2), 1.95))))
    o = mk("SW_Cloth_Hood", bm, "cloth", ["func", "hood"])
    solidify(o, 0.009, offset=-1.0)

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
        f = fold(phi, z, 0.012, k=5, seed=0.4)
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
    spike_hem(bm, lambda c: c.z < 0.75, 0.04, 0.10, 9)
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
        cl = [Sh.lerp(E, t) for t in (0.0, 0.25, 0.5, 0.75)] + [E] + [E.lerp(Wr, t) for t in (0.12, 0.22)]
        rad = [0.050, 0.050, 0.052, 0.056, 0.063, 0.072, 0.080]
        NU = 14; NV = len(cl)
        T, N, B = frames(cl, up=(0, -1, 0))
        def P(i, j):
            a = 2 * math.pi * i / NU
            r = rad[j] * (1 + 0.07 * math.sin(a * 3 + j))
            return cl[j] + N[j] * math.cos(a) * r + B[j] * math.sin(a) * r
        bm = bmesh.new()
        grid(bm, P, NU, NV, closed_u=True)
        tip_dir = (Wr - E).normalized()
        edges = [e for e in bm.edges if e.is_boundary and (e.verts[0].co - E).dot(tip_dir) > 0.02]
        res = bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1)
        for g in res["geom_inner"]:
            if isinstance(g, bmesh.types.BMVert):
                g.co += tip_dir * rnd.uniform(0.02, 0.07) + V((0, 0, -rnd.uniform(0.0, 0.03)))
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        def inside(c, cl=cl):
            best = min(range(len(cl) - 1), key=lambda k: seg_dist(c, cl[k], cl[k + 1]))
            a, b = cl[best], cl[best + 1]; ab = b - a
            t = max(0, min(1, (c - a).dot(ab) / ab.length_squared))
            return a + ab * t
        orient(bm, inside)
        o = mk(f"SW_Cloth_Sleeve_{S}", bm, "cloth", ["auto", [f"Clavicle.{S}", f"UpperArm.{S}", f"Forearm.{S}"], 4])
        solidify(o, 0.006, offset=-1.0)
