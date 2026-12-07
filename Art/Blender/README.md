# Art/Blender — surse Blender (pe git prin LFS, Unity nu le vede)

| Folder | Ce pui aici | FBX-ul merge în Unity la |
|---|---|---|
| Player/ | Lich (player) | Assets/World/Player/Art |
| Enemies/ | boși și inamici (Oathbound, Rootbound, Golem, Sentinel, Shacklewraith/) | Assets/Enemies/..., Assets/World/ArenaN/Art |
| Environment/ | kit-uri de arenă, tufișuri, Catedrala/ | Assets/World/..., Assets/Environment/... |
| Weapons/ | sabie, ciocan | Assets/Weapons/..., Assets/World/Common/Art |
| Export/ | exporturi vechi intermediare (FBX + texturi) | — |
| _Backup/ | versiuni vechi, .blend1 (ignorate de git) | — |
| _tools/ | relink_paths.py (repară căile texturilor după mutare), check_missing.py | — |

Reguli: un asset cu mai multe fișiere (scripturi, texturi) → subfolder propriu. Previews în `_preview/` (ignorat de git).
Workflow: editezi .blend aici → Collection Exporter scrie FBX-ul direct peste cel din Assets → Unity reimportă.

## Fișiere configurate cu export automat (Ctrl+S → FBX în Assets/World/Models/Catedrala)
- Environment/Catedrala/Statue.blend → SM_Statue.fbx + SM_Statue_LOD1.fbx (statuia completă, prefab SM_Statue_Complete)
- Environment/Catedrala/Statue_Niche.blend → SM_Statue_Niche.fbx + _LOD1 (statuia din nișe, prefab SM_Statue)
- Environment/Catedrala/CathedralFloor.blend → SM_CathedralFloor.fbx + SM_FloorDecals.fbx (podea + decaluri; atlas: Assets/World/Textures/FloorDecals)
- Podeaua se poate regenera cu _tools/make_cathedral_floor.py, iar atlasul cu _tools/make_floor_decals_atlas.py.
