
def min_z(body):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg); me = ev.to_mesh()
    mz = min((ev.matrix_world @ v.co).z for v in me.vertices)
    ev.to_mesh_clear(); return mz

def pelvis_fcurve(act):
    for fc in iter_fcurves(act):
        if fc.data_path == 'pose.bones["Pelvis"].location' and fc.array_index == 1:
            return fc

def iter_fcurves(act):
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])):
        for fc in act.fcurves: yield fc
        return
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves: yield fc

def ground_fix(arm, body, act, frames, floor=0.02, passes=3):
    arm.animation_data.action = act
    sc = bpy.context.scene
    fc = pelvis_fcurve(act)
    for _ in range(passes):
        for f in frames:
            sc.frame_set(f)
            mz = min_z(body)
            if mz < floor:
                for kp in fc.keyframe_points:
                    if abs(kp.co.x - f) < 0.01:
                        d = floor - mz
                        kp.co.y += d; kp.handle_left.y += d; kp.handle_right.y += d
        fc.update()
