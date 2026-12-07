
def render_preview(path, center=(0, 0, 1.3), dist=3.0, yaw=-30, pitch=8, res=(900, 900), lens=50, objs=None, engine='WORKBENCH'):
    sc = bpy.context.scene
    for o in col().objects:
        if o.type == 'MESH':
            o.color = PREVIEW_COL.get(o.get("mat", ""), (1, 0, 1, 1))
    cam = bpy.data.objects.get("SW_PreviewCam")
    if cam is None:
        cd = bpy.data.cameras.new("SW_PreviewCam")
        cam = bpy.data.objects.new("SW_PreviewCam", cd)
        sc.collection.objects.link(cam)
    cam.data.lens = lens
    q = Quaternion((0, 0, 1), math.radians(yaw)) @ Quaternion((1, 0, 0), math.radians(90 - pitch))
    fwd = q @ V((0, 0, -1))
    cam.location = V(center) - fwd * dist
    cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q
    sc.camera = cam
    sc.render.engine = 'BLENDER_WORKBENCH' if engine == 'WORKBENCH' else engine
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'OBJECT'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.show_shadows = False; sh.show_object_outline = True
    sc.display.render_aa = '8'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = path
    hidden = []
    if objs is not None:
        for o in sc.objects:
            if o.type in ('MESH', 'ARMATURE') and o.name not in objs and not o.hide_render:
                o.hide_render = True; hidden.append(o)
    for n in ("Cube",):
        pass
    bpy.ops.render.render(write_still=True)
    for o in hidden: o.hide_render = False
    return path
