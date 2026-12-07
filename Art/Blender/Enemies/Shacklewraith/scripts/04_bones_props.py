
SH = {1: V((0.19, 0.02, 1.645)), -1: V((-0.19, 0.02, 1.645))}
EL = {1: V((0.40, 0.03, 1.42)), -1: V((-0.40, 0.03, 1.42))}
WR = {1: V((0.58, 0.0, 1.22)), -1: V((-0.58, 0.0, 1.22))}
SPINE_PTS = [V((0, 0.03, 1.00)), V((0, 0.03, 1.14)), V((0, 0.04, 1.30)), V((0, 0.04, 1.46)), V((0, 0.02, 1.64)), V((0, -0.03, 1.80))]
FIST_CURL = (88, 92, 72)
OPEN_CURL = (22, 30, 26)

def grip_frame():
    W, d, n, a = hand_frame(-1)
    Cg = W + d * 0.078 + n * 0.028
    e = (d - a * a.dot(d)).normalized()
    return Cg, a, e, n

def bone_tube(bm, a, b, r0, r1, sides=6, knob0=1.3, knob1=1.3, flat=1.0, up=None, gap=0.0015):
    a = V(a); b = V(b); t = (b - a).normalized(); L = (b - a).length
    a2 = a + t * gap; b2 = b - t * gap
    pts = [a2, a2.lerp(b2, 0.18), a2.lerp(b2, 0.5), a2.lerp(b2, 0.82), b2]
    rr = [r0 * knob0 * 0.75, r0 * 0.95, (r0 + r1) * 0.42, r1 * 0.95, r1 * knob1 * 0.75]
    sweep(bm, pts, rr, sides=sides, sy=flat, up=up)

def phalanx(bm, a, b, r0, r1, tip=False):
    a = V(a); b = V(b); t = (b - a).normalized()
    a2 = a + t * 0.0012; b2 = b - t * (0.0 if tip else 0.0012)
    if tip:
        sweep(bm, [a2, a2.lerp(b2, 0.3), a2.lerp(b2, 0.75), b2], [r0 * 1.15, r0 * 0.85, r1 * 1.1, 0.0], sides=5)
    else:
        sweep(bm, [a2, a2.lerp(b2, 0.25), a2.lerp(b2, 0.75), b2], [r0 * 1.2, r0 * 0.8, r1 * 0.85, r1 * 1.15], sides=5)

def finger_path_c(s, f, curl):
    return finger_path(s, f, curl)

def build_hands():
    clear_parts("SW_Hand")
    for s, S in ((1, "L"), (-1, "R")):
        W, d, n, a = hand_frame(s)
        curl = OPEN_CURL if s == 1 else FIST_CURL
        bm = bmesh.new()
        # carpals: cluster of small rounded blocks
        rnd = random.Random(3 + s)
        for i in range(6):
            off = a * (-0.018 + 0.036 * (i % 3) / 2) + d * (0.012 + 0.016 * (i // 3))
            ico(bm, W + off + n * 0.002, 0.0105, sub=1, scale=(1.0, 0.8, 0.7), rotm=basis_from(d, a), jitter=0.12, seed=i + 10 * s)
        # metacarpals
        for f in FINGERS:
            K = W + d * 0.100 + a * f[1]
            B = W + d * 0.036 + a * f[1] * 0.75
            bone_tube(bm, B, K, 0.0072, 0.0068, sides=5, knob1=1.45)
        # thumb metacarpal
        tc = thumb_path(s, (60, 70, 50) if s == -1 else (15, 20, 18))
        bone_tube(bm, W + d * 0.012 + a * 0.016, tc[0], 0.007, 0.0072, sides=5)
        if s == -1:
            for f in FINGERS:
                p = finger_path(s, f, curl)
                phalanx(bm, p[0], p[1], 0.0070, 0.0062)
                phalanx(bm, p[1], p[2], 0.0060, 0.0054)
                phalanx(bm, p[2], p[3], 0.0050, 0.0030, tip=True)
            phalanx(bm, tc[0], tc[1], 0.0072, 0.0064)
            phalanx(bm, tc[1], tc[2], 0.0060, 0.0052)
            phalanx(bm, tc[2], tc[3], 0.0050, 0.003, tip=True)
            mk("SW_Hand_R", bm, "bone", ["rigid", "Hand.R"])
        else:
            mk("SW_Hand_L", bm, "bone", ["rigid", "Hand.L"])
            for f in FINGERS:
                p = finger_path(s, f, curl)
                bm = bmesh.new(); phalanx(bm, p[0], p[1], 0.0070, 0.0062)
                mk(f"SW_Hand_L_{f[0]}1", bm, "bone", ["rigid", f"{f[0]}.L.01"])
                bm = bmesh.new()
                phalanx(bm, p[1], p[2], 0.0060, 0.0054); phalanx(bm, p[2], p[3], 0.0050, 0.0026, tip=True)
                mk(f"SW_Hand_L_{f[0]}2", bm, "bone", ["rigid", f"{f[0]}.L.02"])
            bm = bmesh.new(); phalanx(bm, tc[0], tc[1], 0.0072, 0.0064)
            mk("SW_Hand_L_Thumb1", bm, "bone", ["rigid", "Thumb.L.01"])
            bm = bmesh.new(); phalanx(bm, tc[1], tc[2], 0.0060, 0.0052); phalanx(bm, tc[2], tc[3], 0.005, 0.0026, tip=True)
            mk("SW_Hand_L_Thumb2", bm, "bone", ["rigid", "Thumb.L.02"])

def build_arm_bones():
    clear_parts("SW_Arm")
    for s, S in ((1, "L"), (-1, "R")):
        Sh, E, Wr = SH[s], EL[s], WR[s]
        bm = bmesh.new()
        t = (E - Sh).normalized()
        ico(bm, Sh + t * 0.012, 0.024, sub=2, scale=(1, 1, 1))
        sweep(bm, [Sh + t * 0.02, Sh.lerp(E, 0.25), Sh.lerp(E, 0.6), E - t * 0.03, E - t * 0.008],
              [0.017, 0.0135, 0.012, 0.016, 0.022], sides=7, sy=0.8)
        mk(f"SW_Arm_Humerus_{S}", bm, "bone", ["rigid", f"UpperArm.{S}"])
        bm = bmesh.new()
        W, d, n, a = hand_frame(s)
        fa = (Wr - E).normalized()
        side = (a - fa * a.dot(fa)).normalized()
        # radius (thumb side) and ulna (pinky side)
        sweep(bm, [E + side * 0.008 + fa * 0.01, E.lerp(Wr, 0.3) + side * 0.010, E.lerp(Wr, 0.7) + side * 0.012, Wr + side * 0.012 - fa * 0.004],
              [0.010, 0.0075, 0.008, 0.013], sides=6)
        sweep(bm, [E - side * 0.008 - fa * 0.012 + n * -0.006, E.lerp(Wr, 0.3) - side * 0.010, E.lerp(Wr, 0.7) - side * 0.010, Wr - side * 0.011 - fa * 0.006],
              [0.013, 0.0085, 0.0072, 0.0095], sides=6)
        mk(f"SW_Arm_Forearm_{S}", bm, "bone", ["rigid", f"Forearm.{S}"])

def spine_curve(t):
    """t in 0..1 along SPINE_PTS (catmull-rom-ish linear)"""
    n = len(SPINE_PTS) - 1
    x = t * n; i = min(int(x), n - 1); f = x - i
    return SPINE_PTS[i].lerp(SPINE_PTS[i + 1], f)

def spine_bone_for(z):
    if z < 1.14: return "Pelvis"
    if z < 1.30: return "Spine01"
    if z < 1.46: return "Spine02"
    if z < 1.64: return "Chest"
    return "Neck"

def build_spine_ribs():
    clear_parts("SW_Spine"); clear_parts("SW_Rib"); clear_parts("SW_Soul")
    groups = {}
    N = 22
    for i in range(N):
        t = (i + 0.5) / N
        p = spine_curve(t)
        p2 = spine_curve(min(1, t + 0.02)); up = (p2 - spine_curve(max(0, t - 0.02))).normalized()
        bone = spine_bone_for(p.z)
        bm = groups.setdefault(bone, bmesh.new())
        cerv = p.z > 1.64
        r = 0.011 if cerv else (0.019 - 0.005 * t)
        h = 0.013 if cerv else 0.016
        sweep(bm, [p - up * h, p - up * h * 0.6, p + up * h * 0.6, p + up * h], [r * 0.9, r, r, r * 0.9], sides=6, up=(0, -1, 0))
        back = V((0, 1, 0)) - up * up.y; back.normalize()
        sp = p + back * 0.012
        sweep(bm, [sp, sp + back * 0.02 - up * 0.012, sp + back * (0.032 if not cerv else 0.022) - up * 0.022], [0.006, 0.0045, 0.0], sides=4, up=(1, 0, 0))
        for s in (-1, 1):
            q = p + back * 0.008
            sweep(bm, [q, q + V((s * (0.022 if not cerv else 0.016), 0.006, 0.002))], [0.0045, 0.0035], sides=4, up=(0, 0, 1))
    for bone, bm in groups.items():
        mk(f"SW_Spine_{bone}", bm, "bone", ["rigid", bone])
    # ribs
    Wd = [0.100, 0.124, 0.140, 0.146, 0.143, 0.134]
    Dd = [0.072, 0.084, 0.092, 0.095, 0.093, 0.088]
    bm_c = bmesh.new(); bm_s = bmesh.new()
    for i in range(6):
        zb = 1.592 - i * 0.047
        drop = 0.035 + i * 0.008
        cy = -0.018
        th_end = 162 if i < 4 else (140 if i == 4 else 120)
        bm = bm_c if i < 3 else bm_s
        for s in (-1, 1):
            pts = [V((s * 0.016, 0.050, zb + 0.004))]
            for k in range(9):
                th = math.radians(18 + (th_end - 18) * k / 8)
                pts.append(V((s * Wd[i] * math.sin(th), cy + Dd[i] * math.cos(th), zb - drop * ((th - math.radians(18)) / math.radians(th_end - 18)) ** 1.4)))
            if i < 4:
                end = pts[-1]
                pts.append(V((s * 0.022, -0.112, end.z + 0.006)))
            rr = [0.0075] + [0.0068] * (len(pts) - 2) + [0.0055]
            sweep(bm, pts, rr, sides=6, sx=[1.0] * len(pts), sy=[0.42] * len(pts), up=(0, 0, 1))
    # sternum
    sweep(bm_c, [V((0, -0.110, 1.600)), V((0, -0.116, 1.54)), V((0, -0.118, 1.46)), V((0, -0.114, 1.40))],
          [0.020, 0.016, 0.014, 0.006], sides=6, sx=1.0, sy=0.35, up=(0, -1, 0))
    # clavicles
    for s in (-1, 1):
        sweep(bm_c, [V((s * 0.02, -0.108, 1.604)), V((s * 0.07, -0.100, 1.622)), V((s * 0.12, -0.060, 1.640)), SH[s] + V((-s * 0.015, -0.02, 0.012))],
              [0.0085, 0.008, 0.0075, 0.010], sides=6)
    mk("SW_Rib_Upper", bm_c, "bone", ["rigid", "Chest"])
    mk("SW_Rib_Lower", bm_s, "bone", ["rigid", "Spine02"])
    # soul core in the ribcage
    bm = bmesh.new()
    ico(bm, V((0, -0.025, 1.44)), 0.040, sub=1, scale=(0.9, 0.8, 1.15), jitter=0.22, seed=5)
    mk("SW_Soul_Core", bm, "soul", ["rigid", "Spine02"], smooth=False)

def build_sword():
    clear_parts("SW_Sword")
    Cg, ga, ge, gn = grip_frame()
    M = Matrix((ga, ge, ga.cross(ge))).transposed()
    def P(x, y, z): return Cg + M @ V((x, y, z))
    bm = bmesh.new()
    L = 0.80; x0 = 0.072
    rnd = random.Random(11)
    st = 16
    rows = []
    for i in range(st + 1):
        u = i / st; x = x0 + L * u
        yc = -0.045 * u * u
        w = 0.044 + 0.030 * math.sin(math.pi * min(u, 0.85) / 0.85 * 0.5) ** 1.5
        ys = yc - w * 0.42; ye = yc + w * 0.58
        if u > 0.80:
            k = (u - 0.80) / 0.20
            ys = lerp(ys, ye - 0.006, k ** 1.3)
        ts = 0.0055 * (1 - 0.5 * u); tm = 0.0035 * (1 - 0.4 * u)
        if 0.08 < u < 0.98 and rnd.random() < 0.35:
            ye -= rnd.uniform(0.002, 0.007)
        ym = lerp(ys, ye, 0.45)
        rows.append([P(x, ys, ts), P(x, ym, tm), P(x, ye, 0.0), P(x, ym, -tm), P(x, ys, -ts)])
    vs = [[bm.verts.new(p) for p in r] for r in rows]
    for i in range(st):
        for k in range(5):
            k2 = (k + 1) % 5
            bm.faces.new((vs[i][k], vs[i][k2], vs[i + 1][k2], vs[i + 1][k]))
    bm.faces.new(list(reversed(vs[0])))
    bmesh.ops.pointmerge(bm, verts=vs[-1], merge_co=rows[-1][2])
    mk("SW_Sword_Blade", bm, "blade", ["rigid", "Weapon.R"], sharp_deg=35)
    # guard + grip + pommel
    bm = bmesh.new()
    sweep(bm, [P(0.062, -0.085, 0), P(0.064, -0.04, 0), P(0.064, 0.0, 0), P(0.064, 0.04, 0), P(0.058, 0.082, 0)],
          [0.008, 0.010, 0.012, 0.010, 0.008], sides=4, sx=1.0, sy=1.0, up=tuple(ga), rot=math.radians(45))
    ico(bm, P(0.054, -0.088, 0), 0.010, sub=1)
    ico(bm, P(0.050, 0.086, 0), 0.010, sub=1)
    box(bm, P(0.070, -0.012, 0), (0.016, 0.034, 0.016), M)
    sweep(bm, [P(-0.090, 0, 0), P(-0.078, 0, 0), P(-0.070, 0, 0)], [0.020, 0.024, 0.014], sides=8, up=tuple(ge))
    ico(bm, P(-0.096, 0, 0), 0.016, sub=1, scale=(0.8, 1, 1), rotm=M)
    mk("SW_Sword_Hilt", bm, "iron", ["rigid", "Weapon.R"], sharp_deg=50)
    bm = bmesh.new()
    pts = [P(-0.072 + 0.130 * k / 10, 0, 0) for k in range(11)]
    rr = [0.0165 if k % 2 == 0 else 0.0150 for k in range(11)]
    sweep(bm, pts, rr, sides=8, up=tuple(ge))
    mk("SW_Sword_Grip", bm, "leather", ["rigid", "Weapon.R"])

def chain_link(bm, c, axis, ring_axis, r_big=0.016, r_small=0.010, th=0.0032):
    axis = V(axis).normalized(); ring_axis = V(ring_axis).normalized()
    side = axis.cross(ring_axis).normalized()
    pts = []
    for k in range(10):
        a = 2 * math.pi * k / 10
        pts.append(V(c) + axis * (math.cos(a) * r_big) + side * (math.sin(a) * r_small))
    sweep(bm, pts, th, sides=4, closed=True, rot=math.radians(45))

def build_shackles():
    clear_parts("SW_Shackle")
    for s, S in ((1, "L"), (-1, "R")):
        E, Wr = EL[s], WR[s]
        fa = (Wr - E).normalized()
        c = E.lerp(Wr, 0.80)
        bm = bmesh.new()
        ref = V((0, 0, 1)) - fa * fa.z; ref.normalize()
        side = fa.cross(ref).normalized()
        ring = []
        for k in range(14):
            a = 2 * math.pi * k / 14
            ring.append(c + ref * (math.cos(a) * 0.034) + side * (math.sin(a) * 0.030))
        sweep(bm, ring, 0.010, sides=4, sx=0.55, sy=1.6, closed=True, up=tuple(fa), rot=math.radians(45))
        for k in range(0, 14, 3):
            p = ring[k]; nrm = (p - c).normalized()
            ico(bm, p + nrm * 0.006, 0.0042, sub=1)
        # hinge lug at bottom
        lo = c - ref * 0.040
        box(bm, lo, (0.012, 0.016, 0.012), basis_from(fa, ref))
        mk(f"SW_Shackle_{S}", bm, "iron", ["rigid", f"Forearm.{S}"], sharp_deg=40)
        # chain: links hanging straight down from lug
        top = c + V((0, 0, -0.05))
        for b in (1, 2):
            bm = bmesh.new()
            for k in range(3):
                z0 = (b - 1) * 0.085 + k * 0.028 + 0.012
                chain_link(bm, top + V((0, 0, -z0)), (0, 0, 1), (1, 0, 0) if (k + b) % 2 else (0, 1, 0))
            mk(f"SW_Shackle_Chain_{S}{b}", bm, "iron", ["rigid", f"Chain.{S}.0{b}"], sharp_deg=40)
