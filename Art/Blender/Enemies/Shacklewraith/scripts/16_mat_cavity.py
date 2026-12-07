
def add_cavity(mat, dark, lo, hi, edge_gain=1.25, e_lo=0.55, e_hi=0.66):
    nt = mat.node_tree; N = nt.nodes; L = nt.links
    bsdf = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]
    sock = bsdf.inputs["Base Color"]
    src = sock.links[0].from_socket if sock.is_linked else None
    geo = N.new('ShaderNodeNewGeometry'); geo.location = (-300, 900)
    mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs['From Min'].default_value = lo; mr.inputs['From Max'].default_value = hi
    L.new(geo.outputs['Pointiness'], mr.inputs['Value'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    if src: L.new(src, mx.inputs[6])
    else: mx.inputs[6].default_value = sock.default_value
    tint = N.new('ShaderNodeMix'); tint.data_type = 'RGBA'
    tint.inputs[6].default_value = dark; tint.inputs[7].default_value = (1, 1, 1, 1)
    L.new(mr.outputs[0], tint.inputs[0]); L.new(tint.outputs[2], mx.inputs[7])
    mr2 = N.new('ShaderNodeMapRange'); mr2.interpolation_type = 'SMOOTHSTEP'; mr2.inputs['From Min'].default_value = e_lo; mr2.inputs['From Max'].default_value = e_hi
    L.new(geo.outputs['Pointiness'], mr2.inputs['Value'])
    br = N.new('ShaderNodeMix'); br.data_type = 'RGBA'; br.blend_type = 'MULTIPLY'
    L.new(mr2.outputs[0], br.inputs[0]); L.new(mx.outputs[2], br.inputs[6]); br.inputs[7].default_value = (edge_gain, edge_gain, edge_gain, 1)
    L.new(br.outputs[2], sock)

def upgrade_materials():
    mb = bpy.data.materials["SWM_bone"]
    for n in mb.node_tree.nodes:
        if n.type == 'MAPPING' and abs(n.inputs['Scale'].default_value[0] - 3.0) < 1e-4:
            n.inputs['Scale'].default_value = (11.0, 11.0, 11.0)
    add_cavity(mb, (0.20, 0.15, 0.10, 1), 0.40, 0.53, 1.18, 0.55, 0.68)
    add_cavity(bpy.data.materials["SWM_tooth"], (0.35, 0.27, 0.15, 1), 0.42, 0.53, 1.1)
    add_cavity(bpy.data.materials["SWM_cloth"], (0.42, 0.44, 0.44, 1), 0.44, 0.52, 1.45, 0.51, 0.58)
    add_cavity(bpy.data.materials["SWM_leather"], (0.45, 0.35, 0.3, 1), 0.44, 0.52, 1.25, 0.53, 0.62)
    add_cavity(bpy.data.materials["SWM_iron"], (0.5, 0.45, 0.42, 1), 0.44, 0.52, 1.35, 0.53, 0.62)
