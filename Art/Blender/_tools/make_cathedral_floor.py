# Construieste podeaua catedralei (dale neregulate) si decalurile pictate, cu exportere FBX spre Assets.
# Coordonate: centrul podelei = (0, 0, 29) in Unity; y Blender = 29 - z Unity.
import bpy, bmesh, math, random

ASSETS = "//..\\..\\..\\..\\Assets\\World\\Models\\Catedrala\\"
STONE_TEX = "//..\\..\\..\\..\\Assets\\World\\Textures\\ThroneStone\\ThroneStone_Color.png"
DECAL_TEX = "//..\\..\\..\\..\\Assets\\World\\Textures\\FloorDecals\\T_FloorDecals_Color.png"
HALF_X = 23.0
HALF_Y = 34.0
AISLE = 2.4
KERB = 0.3
TEX_METERS = 2.0
random.seed(11)


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)


def make_material(name, texture_path, use_alpha):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(texture_path, check_existing=True)
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    if use_alpha:
        mat.node_tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    return mat


def stone_uv(x, y, offset, turns):
    u = x / TEX_METERS
    v = y / TEX_METERS
    for i in range(turns):
        u, v = -v, u
    return (u + offset[0], v + offset[1])


def add_slab(bm, uv_layer, x0, y0, x1, y1):
    gap = 0.004
    chamfer = 0.012
    depth = 0.005
    offset = (random.random(), random.random())
    turns = random.randint(0, 3)
    bottom = [(x0 + gap, y0 + gap), (x1 - gap, y0 + gap), (x1 - gap, y1 - gap), (x0 + gap, y1 - gap)]
    top = [(x0 + gap + chamfer, y0 + gap + chamfer), (x1 - gap - chamfer, y0 + gap + chamfer), (x1 - gap - chamfer, y1 - gap - chamfer), (x0 + gap + chamfer, y1 - gap - chamfer)]
    vb = [bm.verts.new((p[0], p[1], -depth)) for p in bottom]
    vt = [bm.verts.new((p[0], p[1], 0.0)) for p in top]
    faces = [bm.faces.new(vt)]
    for i in range(4):
        j = (i + 1) % 4
        faces.append(bm.faces.new((vb[i], vb[j], vt[j], vt[i])))
    for face in faces:
        for loop in face.loops:
            loop[uv_layer].uv = stone_uv(loop.vert.co.x, loop.vert.co.y, offset, turns)


def fill_rows(bm, uv_layer, x_start, x_end, row_min, row_max, len_min, len_max):
    y = -HALF_Y
    while y < HALF_Y - 0.01:
        row = min(random.uniform(row_min, row_max), HALF_Y - y)
        x = x_start
        while x < x_end - 0.01:
            length = min(random.uniform(len_min, len_max), x_end - x)
            if x_end - (x + length) < len_min * 0.5:
                length = x_end - x
            add_slab(bm, uv_layer, x, y, x + length, y + row)
            x += length
        y += row


def build_floor():
    mesh = bpy.data.meshes.new("SM_CathedralFloor")
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    grout = [bm.verts.new((-HALF_X, -HALF_Y, -0.006)), bm.verts.new((HALF_X, -HALF_Y, -0.006)), bm.verts.new((HALF_X, HALF_Y, -0.006)), bm.verts.new((-HALF_X, HALF_Y, -0.006))]
    face = bm.faces.new(grout)
    for loop in face.loops:
        loop[uv_layer].uv = stone_uv(loop.vert.co.x, loop.vert.co.y, (0.3, 0.7), 0)
    fill_rows(bm, uv_layer, -AISLE, AISLE, 1.6, 2.4, AISLE, AISLE)
    fill_rows(bm, uv_layer, -AISLE - KERB, -AISLE, 1.0, 1.4, KERB, KERB)
    fill_rows(bm, uv_layer, AISLE, AISLE + KERB, 1.0, 1.4, KERB, KERB)
    fill_rows(bm, uv_layer, -HALF_X, -AISLE - KERB, 0.9, 1.5, 1.0, 2.6)
    fill_rows(bm, uv_layer, AISLE + KERB, HALF_X, 0.9, 1.5, 1.0, 2.6)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def atlas_cell(index):
    if index == 0:
        return (0.0, 0.5, 0.5)
    if index == 1:
        return (0.5, 0.5, 0.5)
    if index < 6:
        i = index - 2
        return ((i % 2) * 0.25, 0.5 - (i // 2 + 1) * 0.25, 0.25)
    i = index - 6
    return (0.5 + (i % 2) * 0.25, 0.5 - (i // 2 + 1) * 0.25, 0.25)


def add_decal(bm, uv_layer, cell, x_unity, z_unity, size, angle):
    cx = x_unity
    cy = 29.0 - z_unity
    u0, v0, span = atlas_cell(cell)
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    verts = []
    for c in corners:
        dx = c[0] * size / 2
        dy = c[1] * size / 2
        rx = dx * math.cos(angle) - dy * math.sin(angle)
        ry = dx * math.sin(angle) + dy * math.cos(angle)
        verts.append(bm.verts.new((cx + rx, cy + ry, 0.004)))
    face = bm.faces.new(verts)
    for loop, c in zip(face.loops, corners):
        loop[uv_layer].uv = (u0 + (c[0] + 1) / 2 * span, v0 + (c[1] + 1) / 2 * span)


def far_from(x, z, points, distance):
    for p in points:
        if math.hypot(x - p[0], z - p[1]) < distance:
            return False
    return True


def build_decals():
    mesh = bpy.data.meshes.new("SM_FloorDecals")
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    add_decal(bm, uv_layer, 0, 0.0, 19.0, 6.4, 0.0)
    add_decal(bm, uv_layer, 1, 0.0, 2.6, 3.4, 0.0)
    aisle = [7.0, 10.5, 14.0]
    for i in range(3):
        add_decal(bm, uv_layer, 2 + i % 4, 0.0, aisle[i], 0.9, math.pi)
    niches = [11.5, 24.2, 34.6, 47.3]
    for i in range(4):
        add_decal(bm, uv_layer, 2 + (i + 1) % 4, -19.2, niches[i], 0.8, -math.pi / 2)
        add_decal(bm, uv_layer, 2 + (i + 2) % 4, 19.2, niches[i], 0.8, math.pi / 2)
    keep_clear = [(0.0, 19.0, 4.2), (0.3, 25.7, 3.2), (0.0, 2.6, 2.6)]
    placed = []
    tries = 0
    while len(placed) < 26 and tries < 2000:
        tries += 1
        x = random.uniform(-18.0, 18.0)
        z = random.uniform(-1.0, 58.0)
        ok = True
        for k in keep_clear:
            if math.hypot(x - k[0], z - k[1]) < k[2]:
                ok = False
        if abs(x) < 5.5 and 27.5 < z < 38.0:
            ok = False
        if not ok or not far_from(x, z, placed, 2.5):
            continue
        placed.append((x, z))
        add_decal(bm, uv_layer, 6 + random.randint(0, 3), x, z, random.uniform(0.5, 1.4), random.uniform(0, math.pi * 2))
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def add_object(name, mesh, material):
    coll = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    obj = bpy.data.objects.new(name, mesh)
    mesh.materials.append(material)
    coll.objects.link(obj)
    return coll


def add_exporter(coll, path):
    with bpy.context.temp_override(collection=coll):
        bpy.ops.collection.exporter_add(name="IO_FH_fbx")
    props = coll.exporters[0].export_properties
    props.filepath = path
    props.object_types = {"MESH"}
    props.apply_scale_options = "FBX_SCALE_UNITS"
    props.axis_forward = "-Z"
    props.axis_up = "Y"
    props.bake_space_transform = True
    props.use_mesh_modifiers = True
    props.mesh_smooth_type = "FACE"
    props.add_leaf_bones = False
    props.bake_anim = False
    props.path_mode = "AUTO"
    props.embed_textures = False


TARGET = "C:\\Users\\Fanel\\GameUnity\\AlphaGame\\My project\\Art\\Blender\\Environment\\Catedrala\\CathedralFloor.blend"

clear_scene()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=TARGET)
stone = make_material("M_CathedralFloor", STONE_TEX, False)
decal_mat = make_material("M_FloorDecals", DECAL_TEX, True)
floor_coll = add_object("SM_CathedralFloor", build_floor(), stone)
decal_coll = add_object("SM_FloorDecals", build_decals(), decal_mat)
add_exporter(floor_coll, ASSETS + "SM_CathedralFloor.fbx")
add_exporter(decal_coll, ASSETS + "SM_FloorDecals.fbx")
for coll in [floor_coll, decal_coll]:
    with bpy.context.temp_override(collection=coll):
        bpy.ops.collection.export_all()
bpy.ops.wm.save_mainfile()
floor = bpy.data.objects["SM_CathedralFloor"].data
decals = bpy.data.objects["SM_FloorDecals"].data
print("INFO floor faces", len(floor.polygons), "decals", len(decals.polygons))
