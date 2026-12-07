
def sd_ell(p, c, r):
    q = V(((p[0] - c[0]) / r[0], (p[1] - c[1]) / r[1], (p[2] - c[2]) / r[2]))
    return (q.length - 1.0) * min(r)

def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25

def ssub(a, b, k):   # a minus b (smooth)
    return -smin(-a, b, k)

def skull_sdf(p):
    d = sd_ell(p, (0, 0.014, 0.024), (0.093, 0.112, 0.097))                 # cranium
    d = smin(d, sd_ell(p, (0, -0.046, -0.040), (0.063, 0.062, 0.058)), 0.03)  # face mass
    for s in (-1, 1):
        d = smin(d, sd_ell(p, (s * 0.056, -0.062, -0.022), (0.019, 0.034, 0.015)), 0.016)  # zygoma
        d = smin(d, sd_ell(p, (s * 0.074, -0.010, -0.030), (0.010, 0.050, 0.010)), 0.02)   # arch
    d = smin(d, sd_ell(p, (0, -0.074, -0.073), (0.041, 0.031, 0.021)), 0.02)  # maxilla
    d = smin(d, sd_ell(p, (0, -0.090, 0.036), (0.070, 0.020, 0.013)), 0.02)   # brow ridge
    for s in (-1, 1):
        d = ssub(d, sd_ell(p, (s * 0.037, -0.112, 0.006), (0.025, 0.066, 0.023)), 0.010)  # orbit
        d = ssub(d, sd_ell(p, (s * 0.110, -0.030, -0.012), (0.030, 0.050, 0.040)), 0.02)  # temple
    d = ssub(d, sd_ell(p, (0, -0.118, -0.038), (0.0115, 0.052, 0.019)), 0.006)  # nasal
    d = ssub(d, sd_ell(p, (0, -0.124, -0.052), (0.016, 0.04, 0.008)), 0.006)
    return d

def build_skull():
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=28, radius=1.0)
    o0 = V((0, -0.005, -0.005))
    for v in bm.verts:
        dvec = v.co.normalized()
        t, step, prev = 0.0, 0.0015, skull_sdf(o0)
        hit = 0.12
        while t < 0.25:
            t2 = t + step
            dd = skull_sdf(o0 + dvec * t2)
            if dd > 0:
                lo, hi = t, t2
                for _ in range(10):
                    mid = (lo + hi) * 0.5
                    if skull_sdf(o0 + dvec * mid) > 0: hi = mid
                    else: lo = mid
                hit = (lo + hi) * 0.5; break
            t = t2
        v.co = SKC + o0 + dvec * hit
    # light relax to remove stair-steps on orbit walls
    for it in range(1):
        newc = {}
        for v in bm.verts:
            nb = [e.other_vert(v).co for e in v.link_edges]
            avg = sum(nb, V()) / len(nb)
            newc[v] = v.co.lerp(avg, 0.25)
        for v, c in newc.items(): v.co = c
    mk("SW_Head_Skull", bm, "bone", ["rigid", "Head"])

def build_teeth_jaw():
    rnd = random.Random(7)
    bm = bmesh.new()
    n = 10
    for i in range(n):
        if i == 2: continue
        a = math.radians(-60 + 120 * i / (n - 1))
        p = SKC + V((0.036 * math.sin(a), -0.052 - 0.040 * math.cos(a), -0.087 + rnd.uniform(-0.002, 0.001)))
        w = 0.0070 if 3 <= i <= 6 else 0.0076
        vs = box(bm, p, (w, 0.0068, 0.0150 + rnd.uniform(-0.0015, 0.0015)),
                 Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(rnd.uniform(-0.12, 0.12), 3, 'Y'))
        for v in vs:
            if v.co.z < p.z: v.co = p + (v.co - p) * V((0.8, 0.8, 1.0))
    mk("SW_Head_TeethUp", bm, "tooth", ["rigid", "Head"], sharp_deg=50)
    bm = bmesh.new()
    L = [V((0.069, 0.010, -0.045)), V((0.067, 0.004, -0.080)), V((0.062, -0.006, -0.106)),
         V((0.050, -0.046, -0.114)), V((0.029, -0.078, -0.118)), V((0.0, -0.092, -0.122))]
    path = [SKC + p for p in L] + [SKC + V((-p.x, p.y, p.z)) for p in reversed(L[:-1])]
    hh = [0.009, 0.011, 0.012, 0.012, 0.013, 0.015, 0.013, 0.012, 0.012, 0.011, 0.009]
    sweep(bm, path, hh, sides=6, sx=1.2, sy=0.42, up=(0, 0, 1))
    for i in range(10):
        if i == 7: continue
        a = math.radians(-54 + 108 * i / 9)
        p = SKC + V((0.032 * math.sin(a), -0.052 - 0.036 * math.cos(a), -0.106))
        box(bm, p, (0.0066, 0.0064, 0.0125), Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(rnd.uniform(-0.15, 0.15), 3, 'Y'))
    mk("SW_Head_Jaw", bm, "bone", ["rigid", "Jaw"], sharp_deg=60)
    bm = bmesh.new()
    for ex in (-0.037, 0.037):
        ico(bm, SKC + V((ex, -0.060, 0.004)), 0.0105, sub=2, scale=(1, 0.8, 0.9))
    mk("SW_Head_Eyes", bm, "eye", ["rigid", "Head"])


def skull_sdf(p):
    d = sd_ell(p, (0, 0.014, 0.024), (0.093, 0.112, 0.097))
    d = smin(d, sd_ell(p, (0, -0.046, -0.040), (0.062, 0.062, 0.058)), 0.03)
    for s in (-1, 1):
        d = smin(d, sd_ell(p, (s * 0.056, -0.064, -0.022), (0.019, 0.034, 0.015)), 0.012)
        d = smin(d, sd_ell(p, (s * 0.074, -0.010, -0.030), (0.010, 0.050, 0.010)), 0.016)
    d = smin(d, sd_ell(p, (0, -0.075, -0.073), (0.040, 0.031, 0.021)), 0.02)
    d = smin(d, sd_ell(p, (0, -0.092, 0.038), (0.072, 0.022, 0.014)), 0.016)
    for s in (-1, 1):
        d = ssub(d, sd_ell(p, (s * 0.037, -0.118, 0.004), (0.026, 0.074, 0.025)), 0.004)
        d = ssub(d, sd_ell(p, (s * 0.110, -0.030, -0.012), (0.030, 0.050, 0.040)), 0.02)
    d = ssub(d, sd_ell(p, (0, -0.122, -0.036), (0.0125, 0.060, 0.020)), 0.003)
    return d
