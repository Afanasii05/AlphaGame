
def tooth(bm, root, tip, radial, w, thick=0.72, tipr=0.0, curve=V((0, 0, 0)), sides=6):
    root = V(root); tip = V(tip)
    mid = root.lerp(tip, 0.5) + curve
    pts = [root, root.lerp(mid, 0.6), mid, mid.lerp(tip, 0.6), tip]
    rr = [w * 0.85, w, w * 0.92, max(tipr, w * 0.55) if tipr > 0 else w * 0.5, tipr]
    sweep(bm, pts, rr, sides=sides, sx=thick, sy=1.0, up=tuple(radial))

def build_teeth_v2():
    for n in ("SW_Head_TeethUp", "SW_Head_TeethLow", "SW_Head_Eyes"):
        o = bpy.data.objects.get(n)
        if o: bpy.data.objects.remove(o, do_unlink=True)
    rnd = random.Random(13)
    C = SKC
    bm = bmesh.new()
    n = 14
    for i in range(n):
        a = math.radians(-66 + 132 * i / (n - 1))
        if i in (4,): continue                       # missing tooth
        radial = V((math.sin(a), -math.cos(a), 0))
        base = C + V((0.038 * math.sin(a), -0.050 - 0.040 * math.cos(a), -0.084))
        side = abs(i - (n - 1) / 2)
        if side >= 4.5:   # molars
            w, L, tipr = 0.0058, 0.013, 0.0044
        elif 3.5 <= side < 4.5:  # fangs
            w, L, tipr = 0.0058, 0.041, 0.0
        else:             # incisors
            w, L, tipr = 0.0046, 0.019 + rnd.uniform(-0.003, 0.002), 0.0028
        if i == 8: L *= 0.6                          # broken incisor
        tip = base + V((0, 0, -L)) + radial * (0.004 if tipr == 0 else 0.0)
        tooth(bm, base + V((0, 0, 0.006)), tip, radial, w, tipr=tipr, curve=radial * (0.002 if tipr == 0 else 0.0))
    mk("SW_Head_TeethUp", bm, "tooth", ["rigid", "Head"])
    bm = bmesh.new()
    n = 12
    for i in range(n):
        a = math.radians(-60 + 120 * i / (n - 1))
        if i in (7,): continue
        radial = V((math.sin(a), -math.cos(a), 0))
        base = C + V((0.033 * math.sin(a), -0.050 - 0.034 * math.cos(a), -0.103))
        side = abs(i - (n - 1) / 2)
        if side >= 4: w, L, tipr = 0.0050, 0.009, 0.0038
        elif 3 <= side < 4: w, L, tipr = 0.0050, 0.024, 0.0
        else: w, L, tipr = 0.0040, 0.014 + rnd.uniform(-0.002, 0.002), 0.0024
        tip = base + V((0, 0, L))
        tooth(bm, base - V((0, 0, 0.006)), tip, radial, w, tipr=tipr)
    mk("SW_Head_TeethLow", bm, "tooth", ["rigid", "Jaw"])
    bm = bmesh.new()
    for ex in (-0.037, 0.037):
        ico(bm, C + V((ex, -0.058, 0.003)), 0.0118, sub=2, scale=(1.0, 0.75, 0.82))
    mk("SW_Head_Eyes", bm, "eye", ["rigid", "Head"])
