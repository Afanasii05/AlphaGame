
BAKE_RES = 2048
def bake_img(name, noncolor, res=BAKE_RES, alpha=False):
    im = bpy.data.images.get(name)
    if im is None or im.size[0] != res:
        if im: bpy.data.images.remove(im)
        im = bpy.data.images.new(name, res, res, alpha=alpha, float_buffer=False)
    im.colorspace_settings.name = 'Non-Color' if noncolor else 'sRGB'
    return im

def set_target(body, im):
    for m in body.data.materials:
        nt = m.node_tree
        n = nt.nodes.get("BAKE_TARGET")
        if n is None:
            n = nt.nodes.new('ShaderNodeTexImage'); n.name = "BAKE_TARGET"; n.location = (900, 400)
        n.image = im
        for x in nt.nodes: x.select = False
        n.select = True; nt.nodes.active = n

def rewire_emit(body, input_name):
    saved = []
    for m in body.data.materials:
        nt = m.node_tree
        bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
        em = nt.nodes.new('ShaderNodeEmission'); em.name = "BAKE_EMIT"; em.inputs[1].default_value = 1.0
        sock = bsdf.inputs[input_name]
        if sock.is_linked:
            nt.links.new(sock.links[0].from_socket, em.inputs[0])
        else:
            dv = sock.default_value
            em.inputs[0].default_value = tuple(dv) if hasattr(dv, "__len__") else (dv, dv, dv, 1.0)
        prev = out.inputs[0].links[0].from_socket
        nt.links.new(em.outputs[0], out.inputs[0])
        saved.append((m, prev))
    return saved

def restore(saved):
    for m, prev in saved:
        nt = m.node_tree
        out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
        nt.links.new(prev, out.inputs[0])
        em = nt.nodes.get("BAKE_EMIT")
        if em: nt.nodes.remove(em)

def do_bake(body, btype, samples=1, **kw):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.render.bake.margin = 16
    sc.render.bake.margin_type = 'EXTEND'
    sc.render.bake.use_clear = True
    for o in bpy.context.selected_objects: o.select_set(False)
    body.select_set(True); bpy.context.view_layer.objects.active = body
    bpy.ops.object.bake(type=btype, **kw)

def save_img(im, path):
    im.filepath_raw = path; im.file_format = 'PNG'; im.save()


def do_bake_s2a(low, high, btype, samples=1, extrusion=0.006, maxdist=0.016, **kw):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = False
    b = sc.render.bake
    b.use_selected_to_active = True; b.use_cage = False; b.cage_extrusion = extrusion; b.max_ray_distance = maxdist
    b.margin = 24; b.margin_type = 'EXTEND'; b.use_clear = True
    for o in bpy.context.selected_objects: o.select_set(False)
    high.hide_render = False; high.hide_set(False)
    high.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low
    bpy.ops.object.bake(type=btype, **kw)


PLAIN = ("SWM_iron", "SWM_leather", "SWM_blade", "SWM_wood", "SWM_fletch", "SWM_eye", "SWM_soul")

def rewire_const(obj, white_names):
    saved = []
    for m in obj.data.materials:
        nt = m.node_tree
        out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
        em = nt.nodes.new('ShaderNodeEmission'); em.name = "BAKE_EMIT"; em.inputs[1].default_value = 1.0
        em.inputs[0].default_value = (1, 1, 1, 1) if m.name in white_names else (0, 0, 0, 1)
        prev = out.inputs[0].links[0].from_socket
        nt.links.new(em.outputs[0], out.inputs[0])
        saved.append((m, prev))
    return saved

def do_bake_regular(low, btype, samples=1, margin=24, **kw):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = False
    b = sc.render.bake
    b.use_selected_to_active = False; b.margin = margin; b.margin_type = 'EXTEND'; b.use_clear = True
    for o in bpy.context.selected_objects: o.select_set(False)
    low.select_set(True); bpy.context.view_layer.objects.active = low
    bpy.ops.object.bake(type=btype, **kw)
