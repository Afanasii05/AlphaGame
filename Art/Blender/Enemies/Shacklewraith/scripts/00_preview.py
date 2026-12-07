
PREVIEW_COL = {
    "bone": (0.82, 0.76, 0.62, 1), "tooth": (0.9, 0.86, 0.72, 1), "eye": (0.3, 1.0, 0.45, 1),
    "iron": (0.35, 0.33, 0.32, 1), "cloth": (0.16, 0.19, 0.18, 1), "leather": (0.38, 0.22, 0.12, 1),
    "blade": (0.6, 0.62, 0.65, 1), "grip": (0.3, 0.2, 0.12, 1), "mail": (0.45, 0.45, 0.47, 1),
    "wood": (0.5, 0.38, 0.25, 1), "fletch": (0.5, 0.08, 0.06, 1), "soul": (0.3, 1.0, 0.5, 1),
    "spirit": (0.15, 0.45, 0.3, 1),
}
def preview(center=(0, 0, 1.4), dist=3.0, yaw=-30, pitch=8, persp=True, xray=False):
    for o in col().objects:
        if o.type == 'MESH':
            o.color = PREVIEW_COL.get(o.get("mat", ""), (1, 0, 1, 1))
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                sp = area.spaces.active
                sp.shading.type = 'SOLID'; sp.shading.color_type = 'OBJECT'
                sp.shading.light = 'STUDIO'; sp.shading.show_cavity = True
                sp.shading.cavity_type = 'WORLD'
                sp.shading.show_xray = xray
                sp.overlay.show_overlays = False
                r3 = sp.region_3d
                r3.view_perspective = 'PERSP' if persp else 'ORTHO'
                q = Quaternion((0, 0, 1), math.radians(yaw)) @ Quaternion((1, 0, 0), math.radians(90 - pitch))
                r3.view_rotation = q
                r3.view_location = V(center)
                r3.view_distance = dist
                sp.lens = 50
                area.tag_redraw()
