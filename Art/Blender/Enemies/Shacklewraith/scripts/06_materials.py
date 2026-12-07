
import os
MATS = r"C:\Users\Fanel\OneDrive - unibuc.ro\Desktop\Mats"

def img(set_name, kind):
    p = os.path.join(MATS, f"{set_name}_2K-PNG", f"{set_name}_2K-PNG_{kind}.png")
    im = bpy.data.images.load(p, check_existing=True)
    if kind != "Color": im.colorspace_settings.name = 'Non-Color'
    return im

class NB:
    def __init__(self, mat):
        self.m = mat; self.nt = mat.node_tree; self.N = self.nt.nodes; self.L = self.nt.links
        for n in list(self.N): self.N.remove(n)
        self.out = self.N.new('ShaderNodeOutputMaterial'); self.out.location = (900, 0)
        self.bsdf = self.N.new('ShaderNodeBsdfPrincipled'); self.bsdf.location = (600, 0)
        self.L.new(self.bsdf.outputs[0], self.out.inputs[0])
        self.tc = self.N.new('ShaderNodeTexCoord'); self.tc.location = (-1400, 0)
        self.x = -1100; self.y = 400
    def node(self, t, **kw):
        n = self.N.new(t); n.location = (self.x, self.y); self.y -= 220
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def link(self, a, b): self.L.new(a, b)
    def vec(self, scale, offset=(0, 0, 0), stretch=(1, 1, 1)):
        m = self.node('ShaderNodeMapping')
        m.inputs['Scale'].default_value = (scale * stretch[0], scale * stretch[1], scale * stretch[2])
        m.inputs['Location'].default_value = offset
        self.link(self.tc.outputs['Object'], m.inputs['Vector'])
        return m.outputs[0]
    def tex(self, set_name, kind, vec, blend=0.3):
        n = self.node('ShaderNodeTexImage', projection='BOX', projection_blend=blend)
        n.image = img(set_name, kind)
        self.link(vec, n.inputs['Vector'])
        return n.outputs['Color']
    def mix(self, a, b, fac, blend='MIX'):
        n = self.node('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        for sock, val in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(val, (int, float)): sock.default_value = val
            elif isinstance(val, tuple): sock.default_value = val
            else: self.link(val, sock)
        return n.outputs[2]
    def mathop(self, op, a, b=0.0, clamp=False):
        n = self.node('ShaderNodeMath', operation=op, use_clamp=clamp)
        for sock, val in ((n.inputs[0], a), (n.inputs[1], b)):
            if isinstance(val, (int, float)): sock.default_value = val
            else: self.link(val, sock)
        return n.outputs[0]
    def bw(self, c):
        n = self.node('ShaderNodeRGBToBW'); self.link(c, n.inputs[0]); return n.outputs[0]
    def noise(self, scale, detail=4, rough=0.6, vec=None):
        n = self.node('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
        if vec is not None: self.link(vec, n.inputs['Vector'])
        else: self.link(self.tc.outputs['Object'], n.inputs['Vector'])
        return n.outputs['Fac']
    def ramp(self, fac, a, b):
        n = self.node('ShaderNodeMapRange'); n.inputs['From Min'].default_value = a; n.inputs['From Max'].default_value = b
        n.interpolation_type = 'SMOOTHSTEP'
        self.link(fac, n.inputs['Value']); return n.outputs[0]
    def zpos(self):
        n = self.node('ShaderNodeSeparateXYZ'); self.link(self.tc.outputs['Object'], n.inputs[0]); return n.outputs[2]
    def bump(self, height, strength, dist=0.01, normal=None):
        n = self.node('ShaderNodeBump'); n.inputs['Strength'].default_value = strength
        n.inputs['Distance'].default_value = dist
        self.link(height, n.inputs['Height'])
        if normal is not None: self.link(normal, n.inputs['Normal'])
        return n.outputs[0]
    def set(self, name, val):
        s = self.bsdf.inputs[name]
        if isinstance(val, (int, float, tuple)): s.default_value = val
        else: self.link(val, s)

def get_mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    return m

def build_materials():
    mats = {}
    # ---------- BONE (Clay006 + Rock061 grime) ----------
    m = get_mat("SWM_bone"); b = NB(m)
    v = b.vec(5.0)
    col = b.tex("Clay006", "Color", v)
    col = b.mix(col, (0.93, 0.86, 0.70, 1), 0.55, 'MULTIPLY')
    col = b.mix(col, (1.0, 0.95, 0.82, 1), 0.25, 'SCREEN')
    v2 = b.vec(3.0, (0.3, 0.1, 0.7))
    dirt = b.tex("Rock061", "Color", v2)
    nmask = b.ramp(b.noise(9.0, 6, 0.65), 0.45, 0.72)
    col = b.mix(col, b.mix(dirt, (0.35, 0.28, 0.2, 1), 0.5, 'MULTIPLY'), nmask)
    b.set("Base Color", col)
    rough = b.tex("Clay006", "Roughness", v)
    b.set("Roughness", b.mathop('MULTIPLY_ADD', b.bw(rough), 0.4, 0.45) if False else b.mathop('ADD', b.mathop('MULTIPLY', b.bw(rough), 0.35), 0.5, clamp=True))
    h = b.bw(b.tex("Clay006", "Displacement", v))
    h2 = b.bw(b.tex("Rock061", "Displacement", v2))
    nrm = b.bump(h, 0.35, 0.004)
    b.set("Normal", b.bump(h2, 0.25, 0.003, nrm))
    mats["bone"] = m
    # ---------- TOOTH ----------
    m = get_mat("SWM_tooth"); b = NB(m)
    v = b.vec(8.0)
    col = b.tex("Clay006", "Color", v)
    col = b.mix(col, (0.95, 0.88, 0.66, 1), 0.6, 'MULTIPLY')
    col = b.mix(col, (1.0, 0.94, 0.75, 1), 0.35, 'SCREEN')
    b.set("Base Color", col); b.set("Roughness", 0.45)
    b.set("Normal", b.bump(b.bw(b.tex("Clay006", "Displacement", v)), 0.2, 0.003))
    mats["tooth"] = m
    # ---------- CLOTH (Moss002 + Ground068 + Wood075 fibres) ----------
    m = get_mat("SWM_cloth"); b = NB(m)
    v = b.vec(2.2)
    moss = b.tex("Moss002", "Color", v)
    base = b.mix((0.085, 0.115, 0.105, 1), b.mix(moss, (0.30, 0.36, 0.34, 1), 0.5, 'MULTIPLY'), 0.45)
    vg = b.vec(1.6, (0.2, 0.5, 0.1))
    ground = b.tex("Ground068", "Color", vg)
    z = b.zpos()
    hem = b.ramp(z, 1.05, 0.35)
    grime = b.mix(base, b.mix(ground, (0.22, 0.24, 0.2, 1), 0.6, 'MULTIPLY'), b.mathop('MULTIPLY', hem, 0.55))
    streak = b.ramp(b.noise(3.0, 3, 0.5, b.vec(1.0, (0, 0, 0), (6.0, 6.0, 0.6))), 0.35, 0.75)
    grime = b.mix(grime, (0.05, 0.065, 0.06, 1), b.mathop('MULTIPLY', streak, 0.35))
    b.set("Base Color", grime)
    b.set("Roughness", 0.92)
    vf = b.vec(6.0, (0, 0, 0), (1.0, 1.0, 0.25))
    fib = b.bw(b.tex("Wood075", "Displacement", vf))
    hm = b.bw(b.tex("Moss002", "Displacement", v))
    nrm = b.bump(fib, 0.30, 0.004)
    b.set("Normal", b.bump(hm, 0.22, 0.006, nrm))
    glow = b.ramp(z, 0.62, 0.12)
    glow = b.mathop('MULTIPLY', glow, b.ramp(b.noise(4.0, 4, 0.6), 0.25, 0.75))
    b.set("Emission Color", b.mix((0, 0, 0, 1), (0.25, 1.0, 0.5, 1), glow))
    b.set("Emission Strength", 1.0)
    mats["cloth"] = m
    # ---------- LEATHER (Clay006 tinted + Rock061 grain) ----------
    m = get_mat("SWM_leather"); b = NB(m)
    v = b.vec(6.0, (0.4, 0.2, 0.1))
    col = b.tex("Clay006", "Color", v)
    col = b.mix(col, (0.42, 0.22, 0.11, 1), 0.85, 'MULTIPLY')
    wear = b.ramp(b.noise(14.0, 5, 0.7), 0.55, 0.8)
    col = b.mix(col, (0.12, 0.07, 0.04, 1), b.mathop('MULTIPLY', wear, 0.6))
    b.set("Base Color", col); b.set("Roughness", 0.62)
    b.set("Normal", b.bump(b.bw(b.tex("Rock061", "Displacement", b.vec(10.0))), 0.25, 0.003))
    mats["leather"] = m
    # ---------- IRON (Metal046B + Ground068 rust) ----------
    m = get_mat("SWM_iron"); b = NB(m)
    v = b.vec(5.0)
    col = b.tex("Metal046B", "Color", v)
    met = b.bw(b.tex("Metal046B", "Metalness", v))
    rgh = b.bw(b.tex("Metal046B", "Roughness", v))
    rust = b.mix(b.tex("Ground068", "Color", b.vec(4.0, (0.7, 0.2, 0.3))), (0.55, 0.25, 0.10, 1), 0.7, 'MULTIPLY')
    rm = b.ramp(b.noise(7.0, 6, 0.7), 0.50, 0.68)
    b.set("Base Color", b.mix(col, rust, rm))
    b.set("Metallic", b.mathop('MULTIPLY', met, b.mathop('SUBTRACT', 1.0, rm)))
    b.set("Roughness", b.mathop('MAXIMUM', rgh, b.mathop('MULTIPLY', rm, 0.9)))
    b.set("Normal", b.bump(b.bw(b.tex("Metal046B", "Displacement", v)), 0.3, 0.003))
    mats["iron"] = m
    # ---------- BLADE (Metal062C + rust) ----------
    m = get_mat("SWM_blade"); b = NB(m)
    v = b.vec(3.0)
    col = b.tex("Metal062C", "Color", v)
    met = b.bw(b.tex("Metal062C", "Metalness", v))
    rgh = b.bw(b.tex("Metal062C", "Roughness", v))
    rust = b.mix(b.tex("Ground068", "Color", b.vec(3.5, (0.1, 0.6, 0.2))), (0.6, 0.28, 0.12, 1), 0.7, 'MULTIPLY')
    rm = b.ramp(b.noise(5.0, 6, 0.72), 0.55, 0.70)
    b.set("Base Color", b.mix(col, rust, rm))
    b.set("Metallic", b.mathop('MULTIPLY', met, b.mathop('SUBTRACT', 1.0, rm)))
    b.set("Roughness", b.mathop('MAXIMUM', b.mathop('MULTIPLY', rgh, 0.8), b.mathop('MULTIPLY', rm, 0.9)))
    b.set("Normal", b.bump(b.bw(b.tex("Metal062C", "Displacement", v)), 0.25, 0.002))
    mats["blade"] = m
    # ---------- WOOD (Wood075) ----------
    m = get_mat("SWM_wood"); b = NB(m)
    v = b.vec(8.0, (0, 0, 0), (1, 1, 0.3))
    b.set("Base Color", b.mix(b.tex("Wood075", "Color", v), (0.6, 0.45, 0.32, 1), 0.4, 'MULTIPLY'))
    b.set("Roughness", 0.7)
    b.set("Normal", b.bump(b.bw(b.tex("Wood075", "Displacement", v)), 0.3, 0.002))
    mats["wood"] = m
    # ---------- FLETCH ----------
    m = get_mat("SWM_fletch"); b = NB(m)
    v = b.vec(20.0)
    b.set("Base Color", b.mix(b.tex("Moss002", "Color", v), (0.55, 0.06, 0.04, 1), 0.9, 'MULTIPLY'))
    b.set("Roughness", 0.8)
    mats["fletch"] = m
    # ---------- GLOW (eyes, soul) ----------
    for nm, colr, stren in (("eye", (0.35, 1.0, 0.55, 1), 6.0), ("soul", (0.25, 1.0, 0.45, 1), 4.0)):
        m = get_mat("SWM_" + nm); b = NB(m)
        b.set("Base Color", colr); b.set("Emission Color", colr); b.set("Emission Strength", stren); b.set("Roughness", 0.3)
        mats[nm] = m
    mats["spirit"] = mats["soul"]
    return mats

def assign_materials():
    mats = build_materials()
    for o in col().objects:
        if o.type != 'MESH': continue
        o.data.materials.clear()
        o.data.materials.append(mats[o["mat"]])
    return mats


def build_cloth_mat():
    m = get_mat("SWM_cloth"); b = NB(m)
    v = b.vec(2.2)
    moss = b.bw(b.tex("Moss002", "Color", v))
    var = b.ramp(moss, 0.05, 0.35)
    base = b.mix((0.045, 0.052, 0.054, 1), (0.115, 0.135, 0.13, 1), var)
    vg = b.vec(1.6, (0.2, 0.5, 0.1))
    ground = b.tex("Ground068", "Color", vg)
    z = b.zpos()
    hem = b.ramp(z, 1.05, 0.40)
    grime = b.mix(base, b.mix(ground, (0.16, 0.17, 0.15, 1), 0.7, 'MULTIPLY'), b.mathop('MULTIPLY', hem, 0.5))
    streak = b.ramp(b.noise(3.0, 3, 0.5, b.vec(1.0, (0, 0, 0), (6.0, 6.0, 0.6))), 0.35, 0.75)
    grime = b.mix(grime, (0.025, 0.03, 0.03, 1), b.mathop('MULTIPLY', streak, 0.4))
    tint = b.ramp(z, 0.9, 0.3)
    grime = b.mix(grime, b.mix(grime, (0.10, 0.22, 0.16, 1), 0.5, 'SCREEN'), b.mathop('MULTIPLY', tint, 0.6))
    b.set("Base Color", grime)
    b.set("Roughness", 0.93)
    vf = b.vec(6.0, (0, 0, 0), (1.0, 1.0, 0.25))
    fib = b.bw(b.tex("Wood075", "Displacement", vf))
    hm = b.bw(b.tex("Moss002", "Displacement", v))
    nrm = b.bump(fib, 0.30, 0.004)
    b.set("Normal", b.bump(hm, 0.22, 0.006, nrm))
    glow = b.ramp(z, 0.62, 0.12)
    glow = b.mathop('MULTIPLY', glow, b.ramp(b.noise(4.0, 4, 0.6), 0.25, 0.75))
    b.set("Emission Color", b.mix((0, 0, 0, 1), (0.25, 1.0, 0.5, 1), glow))
    b.set("Emission Strength", 1.0)
    return m
