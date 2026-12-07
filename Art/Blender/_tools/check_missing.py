# Listeaza texturile lipsa din fiecare .blend din relink_jobs.txt
import bpy, os, sys
jobs_file = sys.argv[sys.argv.index("--") + 1]
for line in open(jobs_file, encoding="utf-8"):
    if "|" not in line:
        continue
    path = line.split("|")[0]
    bpy.ops.wm.open_mainfile(filepath=path)
    missing = []
    for img in bpy.data.images:
        if img.packed_file or img.source not in {"FILE", "SEQUENCE", "TILED"}:
            continue
        if not os.path.exists(bpy.path.abspath(img.filepath)):
            missing.append(img.filepath)
    print("CHECK", len(missing), os.path.basename(path), missing[:3])
