
_joints_orig = joints
def joints():
    j = _joints_orig()
    j["Jaw"] = (V((0, -0.040, 1.856)), V((0, -0.128, 1.786)), "Head", V((0, 0, -1)))
    return j

BONESEG = {}
def cache_bones(arm):
    BONESEG.clear()
    for b in arm.data.bones:
        BONESEG[b.name] = (arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local)

def auto_w(p, names, power=4):
    ws = {}
    for n in names:
        a, b = BONESEG[n]
        d = max(seg_dist(p, a, b), 0.005)
        ws[n] = 1.0 / d ** power
    return ws

def norm_top(ws, k=4):
    items = sorted(ws.items(), key=lambda x: -x[1])[:k]
    s = sum(w for _, w in items)
    return {n: w / s for n, w in items if w / s > 0.01}

def mixw(a, b, t):
    out = {}
    for n, w in a.items(): out[n] = out.get(n, 0) + w * (1 - t)
    for n, w in b.items(): out[n] = out.get(n, 0) + w * t
    return out

def w_hood(p):
    if p.z > 1.80: return {"Head": 1.0}
    low = norm_top(auto_w(p, ["Neck", "Chest", "Spine02", "Clavicle.L", "Clavicle.R", "UpperArm.L", "UpperArm.R"], 4))
    if p.z > 1.70:
        return mixw(low, {"Head": 1.0}, ss(1.70, 1.80, p.z))
    return low

def w_torso(p):
    return norm_top(auto_w(p, ["Pelvis", "Spine01", "Spine02", "Chest", "Clavicle.L", "Clavicle.R", "Tail01"], 4))

def w_tail(p):
    return norm_top(auto_w(p, ["Pelvis", "Spine01", "Tail01", "Tail02", "Tail03", "Tail04"], 3))

WFUNCS = {"hood": w_hood, "torso": w_torso, "tail": w_tail}

def apply_weights(o):
    spec = json.loads(o["wspec"])
    me = o.data
    o.vertex_groups.clear()
    groups = {}
    def g(n):
        if n not in groups: groups[n] = o.vertex_groups.new(name=n)
        return groups[n]
    mw = o.matrix_world
    if spec[0] == "rigid":
        g(spec[1]).add(list(range(len(me.vertices))), 1.0, 'REPLACE')
        return
    for v in me.vertices:
        p = mw @ v.co
        if spec[0] == "auto":
            ws = norm_top(auto_w(p, spec[1], spec[2]))
        else:
            ws = WFUNCS[spec[1]](p)
            ws = norm_top(ws)
        for n, w in ws.items():
            g(n).add([v.index], w, 'REPLACE')

def weight_all():
    arm = bpy.data.objects["Shacklewraith_Rig"]
    cache_bones(arm)
    for o in col().objects:
        if o.type == 'MESH' and "wspec" in o:
            apply_weights(o)
