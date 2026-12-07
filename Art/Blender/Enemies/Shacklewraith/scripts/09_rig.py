
def bind():
    body = bpy.data.objects["Shacklewraith"]; arm = bpy.data.objects["Shacklewraith_Rig"]
    for m in list(body.modifiers):
        if m.type == 'ARMATURE': body.modifiers.remove(m)
    md = body.modifiers.new("Armature", 'ARMATURE'); md.object = arm
    body.parent = arm; body.matrix_parent_inverse = arm.matrix_world.inverted()
    return body, arm

def bone_order(arm):
    out = []
    def rec(b):
        out.append(b.name)
        for c in b.children: rec(c)
    for b in arm.data.bones:
        if b.parent is None: rec(b)
    return out

def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)

def apply_pose(arm, pose):
    """pose: {bone: [ops]}; ops: ('W', axis, deg) world-axis rotation about bone head,
       ('L', axis, deg) local rotation, ('T', (x,y,z)) armature-space translation"""
    reset_pose(arm)
    bpy.context.view_layer.update()
    for name in bone_order(arm):
        ops = pose.get(name)
        if not ops: continue
        pb = arm.pose.bones[name]
        for op in ops:
            if op[0] == 'L':
                q = Quaternion(V(op[1]).normalized(), math.radians(op[2]))
                pb.rotation_quaternion = pb.rotation_quaternion @ q
                bpy.context.view_layer.update()
            elif op[0] == 'W':
                M = pb.matrix.copy()
                h = M.translation.copy()
                R = Matrix.Rotation(math.radians(op[2]), 4, V(op[1]).normalized())
                M2 = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ M
                pb.matrix = M2
                bpy.context.view_layer.update()
            elif op[0] == 'T':
                M = pb.matrix.copy(); M.translation += V(op[1]); pb.matrix = M
                bpy.context.view_layer.update()
            elif op[0] == 'S':
                pb.scale = op[1]; bpy.context.view_layer.update()

def key_all(arm, frame):
    for pb in arm.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=frame)
        pb.keyframe_insert("location", frame=frame)
        pb.keyframe_insert("scale", frame=frame)
