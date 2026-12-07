
SKC = V((0, -0.05, 1.90))
SKR = (0.098, 0.122, 0.112)

def skull_shape(u):
    """u: unit sphere vector -> local position with facial features"""
    x, y, z = u.x * SKR[0], u.y * SKR[1], u.z * SKR[2]
    # taper lower face (maxilla narrower) and flatten face front
    if z < 0.0:
        k = ss(0.0, -0.10, z)
        x *= 1.0 - 0.32 * k
        if y < 0: y *= 1.0 - 0.10 * k
        else: y *= 1.0 - 0.25 * k
    # flatten forehead a bit, heavier back of skull
    if y > 0: y *= 1.04
    if y < -0.06 and z > -0.02:
        y = -0.06 + (y + 0.06) * 0.80
    # features on the front
    if y < -0.02:
        fr = ss(-0.02, -0.08, y)
        for ex in (-0.040, 0.040):
            g = math.exp(-(((x - ex) / 0.028) ** 2 + ((z - 0.010) / 0.024) ** 2))
            y += 0.040 * g * fr
            x += (ex - x) * 0.15 * g
        # brow ridge
        gb = math.exp(-(((z - 0.040) / 0.012) ** 2)) * math.exp(-((x / 0.075) ** 2))
        y -= 0.008 * gb * fr
        # nasal cavity (inverted pear)
        gn = math.exp(-((x / (0.011 + 0.006 * ss(-0.015, -0.045, z))) ** 2 + ((z + 0.030) / 0.020) ** 2))
        y += 0.030 * gn * fr
        # cheekbones
        for cx in (-0.066, 0.066):
            gc = math.exp(-(((x - cx) / 0.022) ** 2 + ((z + 0.020) / 0.018) ** 2))
            x += (0.010 if cx > 0 else -0.010) * gc
            y -= 0.006 * gc
    # temples
    gt = math.exp(-((y / 0.035) ** 2 + ((z - 0.00) / 0.030) ** 2))
    x *= 1.0 - 0.08 * gt
    return V((x, y, z))

def build_head():
    clear_parts("SW_Head")
    # --- cranium ---
    bm = bmesh.new()
    r = bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=22, radius=1.0)
    for v in bm.verts:
        u = v.co.normalized()
        v.co = SKC + skull_shape(u)
    # remove bottom-back faces where neck enters (keep closed - fine)
    mk("SW_Head_Skull", bm, "bone", ["rigid", "Head"])
    # --- upper teeth ---
    bm = bmesh.new()
    n = 8
    for i in range(n):
        a = math.radians(-52 + 104 * i / (n - 1))
        p = SKC + V((0.040 * math.sin(a), -0.046 - 0.050 * math.cos(a), -0.084))
        rm = Matrix.Rotation(a, 3, 'Z')
        w = 0.0085 if abs(i - 3.5) < 1 else 0.0095
        box(bm, p, (w, 0.008, 0.020 + random.Random(i).uniform(-0.002, 0.002)), rm)
    mk("SW_Head_TeethUp", bm, "tooth", ["rigid", "Head"], sharp_deg=50)
    # --- mandible ---
    bm = bmesh.new()
    L = [V((0.067, 0.010, -0.040)), V((0.066, 0.002, -0.078)), V((0.062, -0.012, -0.110)),
         V((0.050, -0.052, -0.118)), V((0.030, -0.084, -0.122)), V((0.0, -0.098, -0.126))]
    path = [SKC + p for p in L] + [SKC + V((-p.x, p.y, p.z)) for p in reversed(L[:-1])]
    hh = [0.010, 0.011, 0.013, 0.013, 0.014, 0.016] + [0.014, 0.013, 0.013, 0.011, 0.010]
    sweep(bm, path, hh, sides=6, sx=0.55, sy=1.35, up=(0, 0, 1), rot=0.0)
    # lower teeth
    for i in range(8):
        a = math.radians(-50 + 100 * i / 7)
        p = SKC + V((0.037 * math.sin(a), -0.048 - 0.046 * math.cos(a), -0.100))
        box(bm, p, (0.0085, 0.0075, 0.016), Matrix.Rotation(a, 3, 'Z'))
    mk("SW_Head_Jaw", bm, "bone", ["rigid", "Jaw"], sharp_deg=60)
    # --- glowing eyes ---
    bm = bmesh.new()
    for ex in (-0.040, 0.040):
        ico(bm, SKC + V((ex, -0.078, 0.010)), 0.0135, sub=2, scale=(1, 0.7, 0.9))
    mk("SW_Head_Eyes", bm, "eye", ["rigid", "Head"])
    # --- iron skullcap with ridge & rivets ---
    bm = bmesh.new()
    capS = (SKR[0] * 1.10, SKR[1] * 1.07, SKR[2] * 1.06)
    def thr(uy): return 0.30 - 0.22 * uy
    r = bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1.0)
    kill = [f for f in bm.faces if (f.calc_center_median().normalized().z < thr(f.calc_center_median().normalized().y))]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    for v in bm.verts:
        u = v.co.normalized()
        v.co = SKC + V((u.x * capS[0], u.y * capS[1], u.z * capS[2]))
    mk("SW_Head_Cap", bm, "iron", ["rigid", "Head"])
    o = bpy.data.objects["SW_Head_Cap"]; solidify(o, 0.006, offset=1.0)
    bm = bmesh.new()
    band = []
    for i in range(36):
        ph = 2 * math.pi * i / 36
        zt = 0.3
        for _ in range(8):
            q = math.sqrt(max(0.0, 1 - zt * zt)); uy = math.sin(ph) * q; zt = thr(uy)
        q = math.sqrt(max(0.0, 1 - zt * zt))
        u = V((math.cos(ph) * q, math.sin(ph) * q, zt))
        band.append(SKC + V((u.x * capS[0] * 1.06, u.y * capS[1] * 1.06, u.z * capS[2] * 1.06)))
    sweep(bm, band, 0.0075, sides=4, sx=1.6, sy=0.8, closed=True, rot=math.radians(45))
    # ridge front->back
    ridge = []
    for i in range(13):
        t = math.radians(-60 + 160 * i / 12)
        u = V((0, -math.cos(t) * 0.0 + math.sin(t), math.cos(t)))
        u = V((0, math.sin(t), math.cos(t)))
        ridge.append(SKC + V((0, u.y * capS[1] * 1.06, u.z * capS[2] * 1.07)))
    sweep(bm, ridge, 0.007, sides=4, sx=1.2, sy=0.7, rot=math.radians(45))
    # rivets along band
    for i in range(0, 36, 3):
        p = band[i]
        nrm = (p - SKC).normalized()
        ico(bm, p + nrm * 0.006, 0.0055, sub=1, scale=(1, 1, 0.7), rotm=basis_from(nrm, (0, 0, 1)) @ Matrix.Rotation(math.radians(90), 3, 'Y'))
    mk("SW_Head_CapTrim", bm, "iron", ["rigid", "Head"], sharp_deg=45)
