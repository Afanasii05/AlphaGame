
def skull_base(u):
    x, y, z = u.x * SKR[0], u.y * SKR[1], u.z * SKR[2]
    if z < -0.01:
        k = ss(-0.01, -0.10, z)
        x *= 1.0 - 0.38 * k
        if y > 0: y *= 1.0 - 0.45 * k
    if y < -0.07 and z > -0.03:
        y = -0.07 + (y + 0.07) * 0.65          # flatter face plane
    if y > 0: y *= 1.05
    # cheekbones
    for cx in (-0.064, 0.064):
        gc = math.exp(-(((x - cx) / 0.020) ** 2 + ((z + 0.018) / 0.016) ** 2 + ((y + 0.07) / 0.04) ** 2))
        x += (0.012 if cx > 0 else -0.012) * gc
        y -= 0.004 * gc
    # brow ridge
    if y < -0.04:
        gb = math.exp(-(((z - 0.036) / 0.011) ** 2)) * math.exp(-((x / 0.07) ** 2))
        y -= 0.007 * gb
    # temples
    gt = math.exp(-((y / 0.04) ** 2 + ((z - 0.0) / 0.03) ** 2))
    x *= 1.0 - 0.07 * gt
    return V((x, y, z))

def punch(bm, center, rx, rz, depth, steps=((0.6, 0.45), (0.18, 1.0)), shape=None):
    """delete front faces inside ellipse and extrude the rim inward into a cavity"""
    cx, cz = center
    def inside(p):
        q = p - SKC
        if q.y > -0.03: return False
        dx = (q.x - cx) / rx; dz = (q.z - cz) / rz
        if shape == "nose":
            dx = (q.x - cx) / (rx * (0.55 + 0.45 * ss(cz + rz, cz - rz, q.z)))
        return dx * dx + dz * dz < 1.0
    kill = [f for f in bm.faces if inside(f.calc_center_median())]
    if not kill: return
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bnd = [e for e in bm.edges if e.is_boundary and inside((e.verts[0].co + e.verts[1].co) * 0.5 + V((0, 0, 0))) or (e.is_boundary and ((((e.verts[0].co.x-SKC.x-cx)/rx)**2 + ((e.verts[0].co.z-SKC.z-cz)/rz)**2) < 2.2) and e.verts[0].co.y - SKC.y < -0.02)]
    bverts = list({v for e in bnd for v in e.verts})
    c3 = sum((v.co for v in bverts), V()) / len(bverts)
    edges = bnd
    for sc, dp in steps:
        r = bmesh.ops.extrude_edge_only(bm, edges=edges)
        nv = [g for g in r["geom"] if isinstance(g, bmesh.types.BMVert)]
        edges = [g for g in r["geom"] if isinstance(g, bmesh.types.BMEdge) and all(v in nv for v in g.verts)]
        for v in nv:
            v.co = c3 + (v.co - c3) * sc + V((0, depth * dp, 0))
    bmesh.ops.edgeloop_fill(bm, edges=edges) if False else None
    nv2 = list({v for e in edges for v in e.verts})
    bmesh.ops.pointmerge(bm, verts=nv2, merge_co=sum((v.co for v in nv2), V()) / len(nv2))

def build_skull():
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1.0)
    front = [f for f in bm.faces if f.calc_center_median().y < -0.45 and -0.85 < f.calc_center_median().z < 0.6]
    edges = list({e for f in front for e in f.edges})
    bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    for v in bm.verts:
        v.co = SKC + skull_base(v.co.normalized())
    for ex in (-0.039, 0.039):
        punch(bm, (ex, 0.010), 0.025, 0.021, 0.045)
    punch(bm, (0.0, -0.034), 0.0125, 0.019, 0.028, shape="nose")
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    mk("SW_Head_Skull", bm, "bone", ["rigid", "Head"])

def build_teeth_jaw():
    bm = bmesh.new()
    rnd = random.Random(7)
    n = 10
    for i in range(n):
        if i == 2: continue   # missing tooth
        a = math.radians(-58 + 116 * i / (n - 1))
        p = SKC + V((0.037 * math.sin(a), -0.050 - 0.040 * math.cos(a), -0.080 + rnd.uniform(-0.002, 0.001)))
        w = 0.0072 if 3 <= i <= 6 else 0.0078
        vs = box(bm, p, (w, 0.0070, 0.0150 + rnd.uniform(-0.0015, 0.0015)), Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(rnd.uniform(-0.12, 0.12), 3, 'Y'))
        for v in vs:
            if v.co.z < p.z: v.co = p + (v.co - p) * V((0.8, 0.8, 1.0))
    mk("SW_Head_TeethUp", bm, "tooth", ["rigid", "Head"], sharp_deg=50)
    bm = bmesh.new()
    L = [V((0.060, 0.012, -0.045)), V((0.059, 0.004, -0.080)), V((0.054, -0.010, -0.106)),
         V((0.043, -0.048, -0.112)), V((0.026, -0.078, -0.115)), V((0.0, -0.090, -0.118))]
    path = [SKC + p for p in L] + [SKC + V((-p.x, p.y, p.z)) for p in reversed(L[:-1])]
    hh = [0.009, 0.011, 0.012, 0.012, 0.013, 0.015, 0.013, 0.012, 0.012, 0.011, 0.009]
    sweep(bm, path, hh, sides=6, sx=1.15, sy=0.42, up=(0, 0, 1))
    for i in range(10):
        if i == 7: continue
        a = math.radians(-52 + 104 * i / 9)
        p = SKC + V((0.033 * math.sin(a), -0.050 - 0.036 * math.cos(a), -0.094))
        box(bm, p, (0.0068, 0.0065, 0.0125), Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(rnd.uniform(-0.15, 0.15), 3, 'Y'))
    mk("SW_Head_Jaw", bm, "bone", ["rigid", "Jaw"], sharp_deg=60)
    bm = bmesh.new()
    for ex in (-0.039, 0.039):
        ico(bm, SKC + V((ex, -0.060, 0.010)), 0.012, sub=2, scale=(1, 0.6, 0.85))
    mk("SW_Head_Eyes", bm, "eye", ["rigid", "Head"])
