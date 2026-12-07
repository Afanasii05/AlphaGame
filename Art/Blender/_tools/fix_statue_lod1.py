# LOD1: dupa decimare, glyph-urile (M_GlyphGlow) se pun inapoi nedecimate, din SM_Statue.
import bpy

lod = bpy.data.objects["SM_Statue_LOD1"]
statue = bpy.data.objects["SM_Statue"]
glyph_mat = bpy.data.materials["M_GlyphGlow"]

def glyph_selection(group):
    node = group.nodes.new("GeometryNodeMaterialSelection")
    node.inputs["Material"].default_value = glyph_mat
    return node

def make_keep_glyph_group():
    group = bpy.data.node_groups.new("LOD_KeepGlyph", "GeometryNodeTree")
    group.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    group.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    inp = group.nodes.new("NodeGroupInput")
    out = group.nodes.new("NodeGroupOutput")
    delete = group.nodes.new("GeometryNodeDeleteGeometry")
    delete.domain = "FACE"
    group.links.new(inp.outputs[0], delete.inputs["Geometry"])
    group.links.new(glyph_selection(group).outputs["Selection"], delete.inputs["Selection"])
    info = group.nodes.new("GeometryNodeObjectInfo")
    info.transform_space = "ORIGINAL"
    info.inputs["Object"].default_value = statue
    separate = group.nodes.new("GeometryNodeSeparateGeometry")
    separate.domain = "FACE"
    group.links.new(info.outputs["Geometry"], separate.inputs["Geometry"])
    group.links.new(glyph_selection(group).outputs["Selection"], separate.inputs["Selection"])
    join = group.nodes.new("GeometryNodeJoinGeometry")
    group.links.new(separate.outputs["Selection"], join.inputs[0])
    group.links.new(delete.outputs[0], join.inputs[0])
    group.links.new(join.outputs[0], out.inputs[0])
    return group

decimate = lod.modifiers["LOD1 Decimate"]
decimate.vertex_group = ""
keep = lod.modifiers.new("Glyph nedecimat", "NODES")
keep.node_group = make_keep_glyph_group()

coll = bpy.data.collections["SM_Statue_LOD1"]
props = coll.exporters[0].export_properties
real_path = props.filepath
props.filepath = "//..\\..\\..\\..\\Assets\\_tmp_check\\SM_Statue_LOD1.fbx"
with bpy.context.temp_override(collection=coll):
    bpy.ops.collection.export_all()
props.filepath = real_path
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_mainfile()
print("INFO mods", [m.name for m in lod.modifiers], real_path)
