
TAU = 2 * math.pi
FINGER_NAMES = ["Index", "Middle", "Ring", "Pinky"]

def merge(*poses):
    out = {}
    for p in poses:
        for k, v in p.items():
            out.setdefault(k, []).extend(v)
    return out

def X(d): return ('W', (1, 0, 0), d)
def Y(d): return ('W', (0, 1, 0), d)
def Z(d): return ('W', (0, 0, 1), d)
def LX(d): return ('L', (1, 0, 0), d)
def T(x, y, z): return ('T', (x, y, z))

def fingers(curl, spread=0.0, thumb=None):
    p = {}
    for i, f in enumerate(FINGER_NAMES):
        p[f"{f}.L.01"] = [LX(curl * 0.8)]
        p[f"{f}.L.02"] = [LX(curl)]
    tc = curl if thumb is None else thumb
    p["Thumb.L.01"] = [LX(tc * 0.5)]; p["Thumb.L.02"] = [LX(tc * 0.7)]
    return p

def stance(t=0.0, amp=1.0):
    s = math.sin(TAU * t)
    p = {
        "Root": [T(0, 0, 0.04 * s * amp)],
        "Pelvis": [Y(2.0 * math.sin(TAU * t + 0.3) * amp)],
        "Spine01": [X(7 + 1.5 * s * amp)],
        "Spine02": [X(6)],
        "Chest": [X(5 + 2.0 * math.sin(TAU * t + 0.6) * amp)],
        "Neck": [X(4)],
        "Head": [X(-16 + 3 * math.sin(TAU * t + 1.2) * amp), Z(5 * math.sin(TAU * t + 0.2) * amp)],
        "Jaw": [LX(5 + 4 * (0.5 + 0.5 * math.sin(2 * TAU * t)) * amp)],
        "UpperArm.R": [X(-30 + 2 * s * amp), Y(-10)],
        "Forearm.R": [X(-48 + 3 * math.sin(TAU * t + 0.8) * amp)],
        "Hand.R": [X(100), Z(-18)],
        "UpperArm.L": [X(-22 + 3 * math.sin(TAU * t + 0.4) * amp), Y(10)],
        "Forearm.L": [X(-52 + 4 * math.sin(TAU * t + 1.0) * amp)],
        "Hand.L": [X(25), Z(10)],
    }
    for k in range(1, 5):
        ph = TAU * t - k * 0.7
        p[f"Tail0{k}"] = [X(5 + 1.5 * k * math.sin(ph) * amp), Y(k * 2.5 * math.sin(ph + 0.5) * amp)]
    p = merge(p, fingers(30 + 8 * math.sin(TAU * t + 0.5) * amp))
    return p

def chains(t=0.0, amp=1.0, extra=(0, 0)):
    p = {}
    for S, ph in (("L", 0.0), ("R", 1.3)):
        sx = 0.12 * math.sin(TAU * t - 1.0 + ph) * amp + extra[0]
        sy = 0.10 * math.cos(TAU * t - 1.0 + ph) * amp + extra[1]
        p[f"Chain.{S}.01"] = [('AIM', (sx, sy, -1))]
        p[f"Chain.{S}.02"] = [('AIM', (sx * 1.6, sy * 1.6, -1))]
    return p

_apply_pose_base = apply_pose
def apply_pose(arm, pose):
    base_ops = {k: [o for o in v if o[0] in ('W', 'L', 'T', 'S')] for k, v in pose.items()}
    _apply_pose_base(arm, base_ops)
    for name in bone_order(arm):
        for op in pose.get(name, []):
            pb = arm.pose.bones[name]
            if op[0] == 'AIM':
                h = pb.head.copy(); d = (pb.tail - pb.head).normalized()
                q = d.rotation_difference(V(op[1]).normalized())
                pb.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ pb.matrix
                bpy.context.view_layer.update()
            elif op[0] == 'MAT':
                pb.matrix = op[1]; bpy.context.view_layer.update()

def new_action(arm, name, start, end):
    a = bpy.data.actions.get(name)
    if a: bpy.data.actions.remove(a)
    a = bpy.data.actions.new(name)
    a.use_fake_user = True
    if arm.animation_data is None: arm.animation_data_create()
    arm.animation_data.action = a
    a.use_frame_range = True; a.frame_start = start; a.frame_end = end
    return a

def keys(arm, name, frames):
    """frames: list of (frame, pose_dict)"""
    a = new_action(arm, name, frames[0][0], frames[-1][0])
    for f, pose in frames:
        apply_pose(arm, pose)
        key_all(arm, f)
    return a

def make_idle(arm):
    fr = []
    for i in range(13):
        t = i / 12.0
        fr.append((i * 6, merge(stance(t), chains(t))))
    return keys(arm, "Shacklewraith_Idle", fr)

def make_attack(arm):
    st = merge(stance(0), chains(0))
    wind = {
        "Pelvis": [T(0, 0.06, 0.03)],
        "Spine01": [X(2), Z(-12)], "Spine02": [X(2), Z(-10)], "Chest": [X(-2), Z(-14)],
        "Head": [X(-10), Z(22)],
        "UpperArm.R": [X(-110), Y(35)], "Forearm.R": [X(-70)], "Hand.R": [X(-10)],
        "UpperArm.L": [X(-40), Y(15)], "Forearm.L": [X(-30)],
        "Jaw": [LX(14)],
    }
    strike = {
        "Pelvis": [T(0, -0.18, -0.04)],
        "Spine01": [X(14), Z(14)], "Spine02": [X(10), Z(12)], "Chest": [X(10), Z(16)],
        "Head": [X(-28), Z(-26)],
        "UpperArm.R": [X(-60), Y(-35), Z(25)], "Forearm.R": [X(-10)], "Hand.R": [X(55)],
        "UpperArm.L": [X(10), Y(-10)], "Forearm.L": [X(-20)],
        "Jaw": [LX(22)],
    }
    follow = {
        "Pelvis": [T(0, -0.20, -0.05)],
        "Spine01": [X(16), Z(18)], "Spine02": [X(12), Z(14)], "Chest": [X(10), Z(18)],
        "Head": [X(-28), Z(-30)],
        "UpperArm.R": [X(-35), Y(-45), Z(30)], "Forearm.R": [X(-15)], "Hand.R": [X(80)],
        "UpperArm.L": [X(15), Y(-12)], "Forearm.L": [X(-15)],
        "Jaw": [LX(10)],
    }
    def full(ext): return merge(stance(0, 0.0), ext, chains(0, 0.3, (0.0, 0.0)))
    fr = [(0, st),
          (8, full(wind)),
          (13, merge(stance(0, 0.0), wind, {"Chest": [Z(-3)], "UpperArm.R": [X(-6)]}, chains(0, 0.2, (0.15, 0.2)))),
          (17, merge(stance(0, 0.0), strike, chains(0, 0.2, (-0.25, -0.35)))),
          (20, merge(stance(0, 0.0), follow, chains(0, 0.2, (-0.35, -0.2)))),
          (27, merge(stance(0, 0.0), follow, {"Pelvis": [T(0, 0.08, 0.02)]}, {"Hand.R": [X(-15)]}, chains(0, 0.4, (0.1, 0.1)))),
          (40, st)]
    return keys(arm, "Shacklewraith_Attack", fr)

def make_throw(arm):
    st = merge(stance(0), chains(0))
    wind = {
        "Pelvis": [T(0, 0.08, 0.04)],
        "Spine01": [X(-2), Z(12)], "Spine02": [X(-3), Z(10)], "Chest": [X(-6), Z(16)],
        "Head": [X(-8), Z(-22)],
        "UpperArm.L": [Y(-65), X(10)], "Forearm.L": [X(-85)], "Hand.L": [X(-20)],
        "UpperArm.R": [X(-10)],
        "Jaw": [LX(10)],
    }
    rel = {
        "Pelvis": [T(0, -0.14, -0.02)],
        "Spine01": [X(12), Z(-12)], "Spine02": [X(8), Z(-10)], "Chest": [X(8), Z(-16)],
        "Head": [X(-24), Z(18)],
        "UpperArm.L": [X(-80), Y(5)], "Forearm.L": [X(30)], "Hand.L": [X(-40)],
        "UpperArm.R": [AIM(-0.5, 0.25, -0.83)], "Forearm.R": [AIM(-0.3, 0.0, -0.95)], "Hand.R": [('AIMC', 'Weapon.R', (-0.35, 0.35, -0.87))],
        "Jaw": [LX(26)],
    }
    follow = {
        "Pelvis": [T(0, -0.16, -0.03)],
        "Spine01": [X(14), Z(-16)], "Spine02": [X(10), Z(-12)], "Chest": [X(8), Z(-18)],
        "Head": [X(-24), Z(22)],
        "UpperArm.L": [X(-55), Y(28)], "Forearm.L": [X(25)], "Hand.L": [X(-20)],
        "UpperArm.R": [AIM(-0.5, 0.25, -0.83)], "Forearm.R": [AIM(-0.3, 0.0, -0.95)], "Hand.R": [('AIMC', 'Weapon.R', (-0.35, 0.3, -0.88))],
        "Jaw": [LX(12)],
    }
    base0 = stance(0, 0.0)
    nofing = {k: v for k, v in base0.items() if not any(k.startswith(f) for f in FINGER_NAMES + ["Thumb"])}
    fr = [(0, st),
          (10, merge(nofing, wind, fingers(75, thumb=60), chains(0, 0.2, (0.2, 0.25)))),
          (14, merge(nofing, wind, {"UpperArm.L": [Y(-6)], "Chest": [Z(4)]}, fingers(85, thumb=70), chains(0, 0.2, (0.3, 0.3)))),
          (18, merge(nofing, rel, fingers(-12, thumb=-5), chains(0, 0.2, (-0.2, -0.45)))),
          (23, merge(nofing, follow, fingers(5), chains(0, 0.3, (-0.3, -0.2)))),
          (30, merge(nofing, follow, {"Pelvis": [T(0, 0.08, 0.02)]}, fingers(20), chains(0, 0.4, (0.1, 0.1)))),
          (42, st)]
    return keys(arm, "Shacklewraith_Throw", fr)

def sword_ground_matrix():
    Xa = V((0, 0, 1)); Ya = V((-0.55, -0.83, 0)).normalized(); Za = Xa.cross(Ya)
    M = Matrix((Xa, Ya, Za)).transposed().to_4x4()
    M.translation = V((-0.42, -0.30, 0.026))
    return M

def make_death(arm):
    st = merge(stance(0), chains(0))
    hit = {
        "Pelvis": [T(0, 0.12, 0.06)],
        "Spine01": [X(-14)], "Spine02": [X(-10)], "Chest": [X(-16)], "Head": [X(-30), Z(8)],
        "UpperArm.R": [Y(40), X(10)], "Forearm.R": [X(20)], "UpperArm.L": [Y(-45), X(10)], "Forearm.L": [X(25)],
        "Jaw": [LX(32)],
    }
    shud = merge(hit, {"Chest": [Z(9)], "Head": [Z(-14)], "Spine01": [Z(-5)]})
    sag = {
        "Pelvis": [T(0, 0.04, -0.28), X(10)],
        "Spine01": [X(18)], "Spine02": [X(14)], "Chest": [X(16)], "Neck": [X(10)], "Head": [X(20), Z(10)],
        "UpperArm.R": [X(15), Y(-5)], "Forearm.R": [X(10)], "UpperArm.L": [X(12)], "Forearm.L": [X(10)],
        "Jaw": [LX(24)],
        "Tail01": [X(-10)], "Tail02": [X(-15)], "Tail03": [X(-15)], "Tail04": [X(-10)],
    }
    down = {
        "Pelvis": [T(0, -0.06, -0.62), X(35)],
        "Spine01": [X(18)], "Spine02": [X(14)], "Chest": [X(14)], "Neck": [X(12)], "Head": [X(28), Z(18)],
        "UpperArm.R": [X(30), Y(-15)], "Forearm.R": [X(5)], "UpperArm.L": [X(25), Y(15)], "Forearm.L": [X(5)],
        "Jaw": [LX(30)],
        "Tail01": [X(-35)], "Tail02": [X(-40)], "Tail03": [X(-35)], "Tail04": [X(-25)],
    }
    final = {
        "Pelvis": [T(0, -0.14, -0.80), X(62)],
        "Spine01": [X(10)], "Spine02": [X(10)], "Chest": [X(8)], "Neck": [X(8)], "Head": [X(30), Z(28)],
        "UpperArm.R": [X(55), Y(-25)], "Forearm.R": [X(-10)], "UpperArm.L": [X(50), Y(25)], "Forearm.L": [X(-10)],
        "Jaw": [LX(34)],
        "Tail01": [X(-55)], "Tail02": [X(-50)], "Tail03": [X(-40)], "Tail04": [X(-30)],
    }
    nofing = lambda p: p
    base0 = stance(0, 0.0)
    SG = sword_ground_matrix()
    fr = [(0, st),
          (5, merge(base0, hit, fingers(-10), chains(0, 0.2, (0.3, 0.4)))),
          (11, merge(base0, shud, fingers(50), chains(0, 0.2, (-0.3, 0.1)))),
          (18, merge(base0, sag, fingers(20), chains(0, 0.2, (0.1, -0.2)))),
          (21, merge(base0, sag, {"Pelvis": [T(0, 0, -0.08)]}, fingers(15), chains(0, 0.1, (0.0, -0.1)), {"Weapon.R": [('MAT', None)]})),
          (32, merge(base0, down, fingers(10), chains(0, 0.0), {"Weapon.R": [('MAT', SG)]})),
          (36, merge(base0, down, {"Pelvis": [T(0, 0, -0.06)]}, fingers(5), chains(0, 0.0), {"Weapon.R": [('MAT', SG)]})),
          (48, merge(base0, final, fingers(0), chains(0, 0.0), {"Weapon.R": [('MAT', SG)]})),
          (60, merge(base0, final, fingers(0), chains(0, 0.0), {"Weapon.R": [('MAT', SG)]}))]
    a = new_action(arm, "Shacklewraith_Death", 0, 60)
    for f, pose in fr:
        wm = pose.get("Weapon.R", [])
        if wm and wm[-1][1] is None:
            pose = dict(pose); pose["Weapon.R"] = []
            apply_pose(arm, pose)
            # sword starts to slip: offset slightly out of the hand
            pb = arm.pose.bones["Weapon.R"]
            M = pb.matrix.copy(); M.translation += V((0, -0.03, -0.06)); pb.matrix = M
            bpy.context.view_layer.update()
        else:
            apply_pose(arm, pose)
        key_all(arm, f)
    return a

def make_all():
    arm = bpy.data.objects["Shacklewraith_Rig"]
    acts = [make_idle(arm), make_attack(arm), make_throw(arm), make_death(arm)]
    arm.animation_data.action = acts[0]
    return acts


def AIM(x, y, z): return ('AIM', (x, y, z))

def make_throw(arm):
    st = merge(stance(0), chains(0))
    base0 = stance(0, 0.0)
    nofing = {k: v for k, v in base0.items() if not any(k.startswith(f) for f in FINGER_NAMES + ["Thumb"]) and not k.endswith(".L")}
    wind = {
        "Pelvis": [T(0, 0.08, 0.04)],
        "Spine01": [X(-2), Z(10)], "Spine02": [X(-3), Z(8)], "Chest": [X(-6), Z(14)],
        "Head": [X(-8), Z(-20)],
        "UpperArm.L": [AIM(0.80, 0.45, 0.42)], "Forearm.L": [AIM(0.15, 0.35, 1.0)], "Hand.L": [AIM(-0.1, 0.5, 1.0)],
        "UpperArm.R": [AIM(-0.55, 0.15, -0.82)], "Forearm.R": [AIM(-0.35, -0.25, -0.9)], "Hand.R": [('AIMC', 'Weapon.R', (-0.3, 0.2, -0.93))],
        "Jaw": [LX(10)],
    }
    wind2 = merge(wind, {"UpperArm.L": [AIM(0.78, 0.55, 0.35)], "Forearm.L": [AIM(0.1, 0.55, 0.95)], "Hand.L": [AIM(-0.1, 0.75, 0.75)]})
    for k in ("UpperArm.L", "Forearm.L", "Hand.L"): wind2[k] = wind2[k][-1:]
    rel = {
        "Pelvis": [T(0, -0.14, -0.02)],
        "Spine01": [X(12), Z(-12)], "Spine02": [X(8), Z(-10)], "Chest": [X(8), Z(-16)],
        "Head": [X(-24), Z(16)],
        "UpperArm.L": [AIM(0.25, -1.0, 0.25)], "Forearm.L": [AIM(0.05, -1.0, 0.18)], "Hand.L": [AIM(0.0, -1.0, 0.05)],
        "UpperArm.R": [AIM(-0.5, 0.25, -0.83)], "Forearm.R": [AIM(-0.3, 0.0, -0.95)], "Hand.R": [('AIMC', 'Weapon.R', (-0.35, 0.35, -0.87))],
        "Jaw": [LX(26)],
    }
    follow = {
        "Pelvis": [T(0, -0.16, -0.03)],
        "Spine01": [X(14), Z(-16)], "Spine02": [X(10), Z(-12)], "Chest": [X(8), Z(-18)],
        "Head": [X(-24), Z(20)],
        "UpperArm.L": [AIM(-0.15, -0.9, -0.45)], "Forearm.L": [AIM(-0.55, -0.7, -0.45)], "Hand.L": [AIM(-0.6, -0.5, -0.6)],
        "UpperArm.R": [AIM(-0.5, 0.25, -0.83)], "Forearm.R": [AIM(-0.3, 0.0, -0.95)], "Hand.R": [('AIMC', 'Weapon.R', (-0.35, 0.3, -0.88))],
        "Jaw": [LX(12)],
    }
    settle = merge(follow, {"Pelvis": [T(0, 0.08, 0.02)]})
    settle["UpperArm.L"] = [AIM(0.1, -0.8, -0.6)]; settle["Forearm.L"] = [AIM(-0.2, -0.9, -0.3)]; settle["Hand.L"] = [AIM(-0.2, -0.9, -0.4)]
    fr = [(0, st),
          (10, merge(nofing, wind, fingers(70, thumb=55), chains(0, 0.2, (0.2, 0.25)))),
          (14, merge(nofing, wind2, fingers(85, thumb=70), chains(0, 0.2, (0.3, 0.3)))),
          (18, merge(nofing, rel, fingers(-12, thumb=-5), chains(0, 0.2, (-0.2, -0.45)))),
          (23, merge(nofing, follow, fingers(5), chains(0, 0.3, (-0.3, -0.2)))),
          (30, merge(nofing, settle, fingers(20), chains(0, 0.4, (0.1, 0.1)))),
          (42, st)]
    return keys(arm, "Shacklewraith_Throw", fr)


_apply_pose_v2 = apply_pose
def apply_pose(arm, pose):
    base = {k: [o for o in v if o[0] != 'AIMC'] for k, v in pose.items()}
    _apply_pose_v2(arm, base)
    # AIMC ops: rotate bone so a child's direction aligns to target; then re-run later ops of descendants is not needed (child is rigid)
    for name in bone_order(arm):
        for op in pose.get(name, []):
            if op[0] != 'AIMC': continue
            pb = arm.pose.bones[name]; ch = arm.pose.bones[op[1]]
            h = pb.head.copy(); d = (ch.tail - ch.head).normalized()
            q = d.rotation_difference(V(op[2]).normalized())
            pb.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ pb.matrix
            bpy.context.view_layer.update()
            # chains hanging from the forearm are siblings, unaffected
