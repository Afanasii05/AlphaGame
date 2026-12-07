# La fiecare Ctrl+S in Blender, exporta toate colectiile care au exporter (FBX direct in Assets).
# Instalare: copiaza fisierul in %APPDATA%\Blender Foundation\Blender\5.2\scripts\startup\ si reporneste Blender.
import bpy
from bpy.app.handlers import persistent


def file_has_exporters():
    for coll in bpy.data.collections:
        if len(coll.exporters) > 0:
            return True
    return False


@persistent
def export_after_save(dummy):
    if not file_has_exporters():
        return
    try:
        bpy.ops.wm.collection_export_all()
        print("Auto export: FBX actualizat")
    except Exception as error:
        print("Auto export a esuat:", error)


def register():
    if export_after_save not in bpy.app.handlers.save_post:
        bpy.app.handlers.save_post.append(export_after_save)


def unregister():
    if export_after_save in bpy.app.handlers.save_post:
        bpy.app.handlers.save_post.remove(export_after_save)
