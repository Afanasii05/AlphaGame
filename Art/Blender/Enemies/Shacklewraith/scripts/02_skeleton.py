
def hand_frame(s):
    W = V((s*0.58, 0.0, 1.22)); H = V((s*0.665, -0.02, 1.13))
    d = (H - W).normalized()
    inward = V((-s, 0, 0))
    n = (inward - d * inward.dot(d)).normalized()
    a = (n.cross(d) * s).normalized()   # thumb side (forward)
    return W, d, n, a

FINGERS = [  # name, across-offset, spread deg, lengths
    ("Index", 0.026, 9, (0.055, 0.040, 0.036)),
    ("Middle", 0.009, 1, (0.060, 0.044, 0.038)),
    ("Ring", -0.008, -7, (0.055, 0.040, 0.034)),
    ("Pinky", -0.024, -15, (0.044, 0.032, 0.028)),
]

def rotv(v, axis, deg):
    return (Matrix.Rotation(math.radians(deg), 3, V(axis).normalized()) @ V(v))

def finger_path(s, f, curl=(18, 24, 22)):
    W, d, n, a = hand_frame(s)
    name, off, spread, L = f
    K = W + d * 0.100 + a * off
    dr = rotv(d, n, spread * s * 0 + spread) if False else d
    # spread: rotate d around n toward a
    ax = n
    dr = rotv(d, ax, spread if (d.cross(a)).dot(n) < 0 else -spread)
    pts = [K]; cur = K.copy(); dd = dr.copy()
    for i, l in enumerate(L):
        k = dd.cross(n)
        dd = rotv(dd, k, curl[i]).normalized()
        cur = cur + dd * l
        pts.append(cur.copy())
    return pts

def thumb_path(s, curl=(15, 20, 18)):
    W, d, n, a = hand_frame(s)
    B0 = W + d * 0.030 + a * 0.020 + n * 0.008
    dd = (a * 0.75 + d * 0.55 + n * 0.35).normalized()
    pts = [B0]; cur = B0.copy()
    for i, l in enumerate((0.040, 0.032, 0.028)):
        k = dd.cross(n)
        dd = rotv(dd, k, curl[i]).normalized()
        cur = cur + dd * l
        pts.append(cur.copy())
    return pts

def grip_frame():
    s = -1
    W, d, n, a = hand_frame(s)
    Cg = W + d * 0.072 + n * 0.034
    e = (d - a * a.dot(d)).normalized()     # edge direction
    return Cg, a, e, n

def forearm_point(s, t):
    E = V((s*0.40, 0.03, 1.42)); Wr = V((s*0.58, 0.0, 1.22))
    return E.lerp(Wr, t)

def joints():
    j = {}
    def add(nm, h, t, p, up=(0, -1, 0)): j[nm] = (V(h), V(t), p, V(up))
    add("Root", (0, 0, 0), (0, 0, 0.25), None)
    add("Pelvis", (0, 0.03, 1.02), (0, 0.03, 1.14), "Root")
    add("Spine01", (0, 0.03, 1.14), (0, 0.04, 1.30), "Pelvis")
    add("Spine02", (0, 0.04, 1.30), (0, 0.04, 1.46), "Spine01")
    add("Chest", (0, 0.04, 1.46), (0, 0.02, 1.64), "Spine02")
    add("Neck", (0, 0.02, 1.64), (0, -0.03, 1.78), "Chest")
    add("Head", (0, -0.03, 1.78), (0, -0.03, 2.00), "Neck")
    add("Jaw", (0, -0.035, 1.845), (0, -0.14, 1.795), "Head", (0, 0, -1))
    add("Tail01", (0, 0.03, 1.02), (0, 0.07, 0.80), "Pelvis")
    add("Tail02", (0, 0.07, 0.80), (0, 0.13, 0.58), "Tail01")
    add("Tail03", (0, 0.13, 0.58), (0, 0.22, 0.38), "Tail02")
    add("Tail04", (0, 0.22, 0.38), (0, 0.34, 0.20), "Tail03")
    for s, S in ((1, "L"), (-1, "R")):
        add(f"Clavicle.{S}", (s*0.03, 0.0, 1.62), (s*0.19, 0.02, 1.645), "Chest", (0, 0, 1))
        add(f"UpperArm.{S}", (s*0.19, 0.02, 1.645), (s*0.40, 0.03, 1.42), f"Clavicle.{S}")
        add(f"Forearm.{S}", (s*0.40, 0.03, 1.42), (s*0.58, 0.0, 1.22), f"UpperArm.{S}")
        W, d, n, a = hand_frame(s)
        add(f"Hand.{S}", W, W + d * 0.10, f"Forearm.{S}", tuple(n))
        # chain under shackle
        sh = forearm_point(s, 0.80)
        top = sh + V((0, 0, -0.05))
        add(f"Chain.{S}.01", top, top + V((0, 0, -0.085)), f"Forearm.{S}", (0, -1, 0))
        add(f"Chain.{S}.02", top + V((0, 0, -0.085)), top + V((0, 0, -0.17)), f"Chain.{S}.01", (0, -1, 0))
    s = 1
    W, d, n, a = hand_frame(s)
    for f in FINGERS:
        p = finger_path(s, f)
        add(f"{f[0]}.L.01", p[0], p[1], "Hand.L", tuple(n))
        add(f"{f[0]}.L.02", p[1], p[3], f"{f[0]}.L.01", tuple(n))
    tp = thumb_path(s)
    add("Thumb.L.01", tp[0], tp[1], "Hand.L", tuple(n))
    add("Thumb.L.02", tp[1], tp[3], "Thumb.L.01", tuple(n))
    add("Throw.L", W + d * 0.07 + n * 0.05, W + d * 0.07 + n * 0.11, "Hand.L", tuple(d))
    Cg, ga, ge, gn = grip_frame()
    add("Weapon.R", Cg, Cg + ga * 0.30, "Hand.R", tuple(ge))
    return j

def build_armature():
    J = joints()
    old = bpy.data.objects.get("Shacklewraith_Rig")
    if old:
        ad = old.data; bpy.data.objects.remove(old, do_unlink=True)
        if ad.users == 0: bpy.data.armatures.remove(ad)
    ad = bpy.data.armatures.new("Shacklewraith_Rig")
    arm = bpy.data.objects.new("Shacklewraith_Rig", ad)
    col().objects.link(arm)
    for o in bpy.context.selected_objects: o.select_set(False)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for nm, (h, t, p, up) in J.items():
        eb = ad.edit_bones.new(nm); eb.head = h; eb.tail = t
        eb.align_roll(up)
    for nm, (h, t, p, up) in J.items():
        if p: ad.edit_bones[nm].parent = ad.edit_bones[p]
        eb = ad.edit_bones[nm]
        if p and (eb.head - ad.edit_bones[p].tail).length < 1e-4: eb.use_connect = True
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    ad.display_type = 'STICK'
    arm.show_in_front = True
    return arm
