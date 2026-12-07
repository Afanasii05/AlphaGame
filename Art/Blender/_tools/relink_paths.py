# Repara caile relative (texturi, librarii) dupa mutarea unor .blend.
# Rulare: blender --background --factory-startup --python relink_paths.py -- relink_jobs.txt
# relink_jobs.txt: pe fiecare rand  cale_noua.blend|folder_vechi
import bpy, os, sys

def fix_file(new_path, old_dir):
    bpy.ops.wm.open_mainfile(filepath=new_path)
    fixed = 0
    blocks = list(bpy.data.images) + list(bpy.data.libraries) + list(bpy.data.fonts) + list(bpy.data.sounds)
    for block in blocks:
        path = block.filepath
        if not path.startswith("//"):
            continue
        full = os.path.normpath(os.path.join(old_dir, path[2:].replace("\\", "/")))
        try:
            block.filepath = bpy.path.relpath(full)
        except ValueError:
            block.filepath = full
        fixed += 1
    bpy.ops.wm.save_mainfile()
    print("RELINK", fixed, new_path)

bpy.context.preferences.filepaths.save_version = 0
jobs_file = sys.argv[sys.argv.index("--") + 1]
for line in open(jobs_file, encoding="utf-8"):
    if "|" in line:
        new_path, old_dir = line.strip().split("|")
        fix_file(new_path, old_dir)
