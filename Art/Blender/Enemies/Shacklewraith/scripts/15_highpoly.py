
def low_parts():
    return [o for o in col().objects if o.type == 'MESH' and o.name.startswith("SW_") and not o.name.startswith("SW_HIGH") and "wspec" in o]

def weight_low():
    arm = bpy.data.objects["Shacklewraith_Rig"]
    cache_bones(arm)
    for o in low_parts(): apply_weights(o)

def wrinkle_displace(me, amp=0.0035, seed=0.0):
    me.calc_loop_triangles() if False else None
    bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    for v in bm.verts:
        p = v.co
        n1 = mnoise.noise(V((p.x * 26 + seed, p.y * 26, p.z * 5.5)))
        r = 1.0 - abs(n1)
        n2 = mnoise.noise(V((p.x * 85, p.y * 85 + seed, p.z * 40)))
        n3 = mnoise.noise(V((p.x * 9, p.y * 9, p.z * 2.5 + seed)))
        d = amp * (r * r - 0.45) * (0.6 + 0.4 * n3) + amp * 0.22 * n2
        v.co = p + v.normal * d
    bm.to_mesh(me); bm.free()

def make_highs():
    for o in list(col().objects):
        if o.name.startswith("SW_HIGH_") and o.name not in ("SW_HIGH_Skull", "SW_HIGH_Jaw"):
            me = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if me.users == 0: bpy.data.meshes.remove(me)
    made = []
    for o in low_parts():
        if o.name in ("SW_Head_Skull", "SW_Head_Jaw"): continue
        mat = o["mat"]
        me = o.data.copy(); me.name = "HIGH_" + o.name
        h = bpy.data.objects.new("SW_HIGH_" + o.name[3:], me); col().objects.link(h)
        h["mat"] = mat
        if mat == "cloth":
            s = h.modifiers.new("sub", 'SUBSURF'); s.levels = 2; s.render_levels = 2; s.boundary_smooth = 'PRESERVE_CORNERS'
            apply_mods(h)
            wrinkle_displace(h.data, 0.0032 if "Hem" not in o.name else 0.0015, seed=len(made) * 3.1)
        elif mat in ("bone", "tooth"):
            s = h.modifiers.new("sub", 'SUBSURF'); s.levels = 2; s.boundary_smooth = 'PRESERVE_CORNERS'
            apply_mods(h)
        for p in h.data.polygons: p.use_smooth = True
        h.hide_render = True
        made.append(h.name)
    # skull/jaw: subtle bone surface irregularity on the SDF meshes
    for n in ("SW_HIGH_Skull", "SW_HIGH_Jaw"):
        h = bpy.data.objects[n]
        bm = bmesh.new(); bm.from_mesh(h.data); bm.normal_update()
        for v in bm.verts:
            p = v.co
            d = 0.00045 * mnoise.noise(V((p.x * 160, p.y * 160, p.z * 160))) + 0.0008 * mnoise.noise(V((p.x * 45, p.y * 45, p.z * 45)))
            v.co = p + v.normal * d
        bm.to_mesh(h.data); bm.free()
        h.hide_render = True
        made.append(n)
    return made
