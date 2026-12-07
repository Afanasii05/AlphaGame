# Pregateste Statue.blend pentru export automat: 4 materiale ca in Unity, colectii cu exporter, LOD1 generat.
import bpy

ASSETS = "//..\\..\\..\\..\\Assets\\World\\Models\\Catedrala\\"
TEST_DIR = "//..\\..\\..\\..\\Assets\\_tmp_check\\"

statue = bpy.data.objects["SM_Statue"]

def get_collection(name):
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(coll)
    return coll

def move_to_collection(obj, coll):
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    coll.objects.link(obj)

def merge_materials():
    stone = bpy.data.materials["M_StatueStone"]
    rock = bpy.data.materials["M_MossRock"]
    stone.name = "M_StatueStoneVC"
    rock.name = "M_StatueRockVC"
    new_order = ["M_Bronze", "M_StatueStoneVC", "M_StatueRockVC", "M_GlyphGlow"]
    target = {
        "M_Bronze": "M_Bronze",
        "M_StatueStoneVC": "M_StatueStoneVC",
        "M_StatueStone_Skull": "M_StatueStoneVC",
        "M_StatueRockVC": "M_StatueRockVC",
        "M_Fieldstone": "M_StatueRockVC",
        "M_RuinStone": "M_StatueRockVC",
        "M_GlyphGlow": "M_GlyphGlow",
    }
    mesh = statue.data
    old_names = [m.name for m in mesh.materials]
    new_index = [new_order.index(target[n]) for n in old_names]
    indices = [new_index[poly.material_index] for poly in mesh.polygons]
    mesh.materials.clear()
    for name in new_order:
        mesh.materials.append(bpy.data.materials[name])
    attribute = mesh.attributes.get("material_index")
    if attribute is None:
        attribute = mesh.attributes.new("material_index", "INT", "FACE")
    attribute.data.foreach_set("value", indices)
    mesh.update()

def make_lod_source_nodes():
    group = bpy.data.node_groups.new("LOD_FromStatue", "GeometryNodeTree")
    group.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    info = group.nodes.new("GeometryNodeObjectInfo")
    info.transform_space = "ORIGINAL"
    info.inputs["Object"].default_value = statue
    output = group.nodes.new("NodeGroupOutput")
    group.links.new(info.outputs["Geometry"], output.inputs[0])
    return group

def make_lod1(coll):
    mesh = bpy.data.meshes.new("SM_Statue_LOD1")
    lod = bpy.data.objects.new("SM_Statue_LOD1", mesh)
    coll.objects.link(lod)
    nodes = lod.modifiers.new("Din SM_Statue", "NODES")
    nodes.node_group = make_lod_source_nodes()
    decimate = lod.modifiers.new("LOD1 Decimate", "DECIMATE")
    decimate.ratio = 0.35
    lod.hide_set(True)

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

def export_collection(coll):
    with bpy.context.temp_override(collection=coll):
        bpy.ops.collection.export_all()

def leave_edit_mode():
    if statue.mode != "OBJECT":
        bpy.context.view_layer.objects.active = statue
        with bpy.context.temp_override(active_object=statue, object=statue):
            bpy.ops.object.mode_set(mode="OBJECT")

leave_edit_mode()
print("INFO mode", statue.mode)
merge_materials()
lod0 = get_collection("SM_Statue")
lod1 = get_collection("SM_Statue_LOD1")
move_to_collection(statue, lod0)
make_lod1(lod1)
add_exporter(lod0, TEST_DIR + "SM_Statue.fbx")
add_exporter(lod1, TEST_DIR + "SM_Statue_LOD1.fbx")
export_collection(lod0)
export_collection(lod1)
lod0.exporters[0].export_properties.filepath = ASSETS + "SM_Statue.fbx"
lod1.exporters[0].export_properties.filepath = ASSETS + "SM_Statue_LOD1.fbx"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_mainfile()
print("INFO done", [m.name for m in statue.data.materials])
