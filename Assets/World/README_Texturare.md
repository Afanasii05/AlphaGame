# Texturare – cum lucram (AlphaGame)

## Unde stau lucrurile
| Ce | Unde | Nume |
|---|---|---|
| Seturi de texturi comune (piatra, metal, lemn, pamant) | `Assets/World/Textures/<Set>/` | `<Set>_Color.png`, `<Set>_NormalGL.png`, `<Set>_Roughness.png`, `<Set>_AmbientOcclusion.png`, `<Set>_Metalness.png` |
| Materiale comune | `Assets/World/Materials/` | `M_<Nume>.mat` |
| Modele de mediu (FBX) | `Assets/World/Models/` | `SM_<Nume>.fbx` |
| Prefab-uri de mediu | `Assets/World/Prefabs/` | `SM_<Nume>.prefab` |
| Texturi UNICE (pictate/bake pe un singur obiect: boss, arma, personaj) | langa obiect, ex. `Assets/Enemies/<Boss>/Textures/` | `T_<Obiect>_BaseColor` etc. |

Regula de aur: **o textura exista o singura data**. Daca un set e deja in `World/Textures`, nu il copia in alt folder – leaga materialul de el.
Atentie: scripturile de constructie a arenelor (Arena1Builder, Arena2ArtSetup) citesc din `World/Textures/<Set>/<Set>_Color.png` – nu redenumi si nu muta seturile existente.

## 1. Set nou de texturi (ex. de pe ambientCG, varianta 2K-PNG)
1. Creeaza folderul `Assets/World/Textures/<Set>/` (ex. `Rock070`).
2. Copiaza DOAR: `Color`, `NormalGL`, `Roughness` (+ `AmbientOcclusion`, `Metalness` daca exista). NU: `NormalDX`, `Displacement`, imaginea de preview.
3. Redenumeste-le `<Set>_Color.png`, `<Set>_NormalGL.png` ... (scoate `_2K-PNG`).
4. Setarile de import (Normal Map, sRGB oprit la Roughness/AO, 2048) se pun **automat**.

## 2. Material din set
Click dreapta pe folderul setului → **Texture Library → Creeaza material din set**.
Apare `Assets/World/Materials/M_<Set>.mat` (URP/Lit, cu Smoothness calculat automat din Roughness in `<Set>_MS.png`).

## 3. Varietate fara texturi noi – Material Variant
Click dreapta pe un material din biblioteca → **Create → Material Variant**. Schimbi doar ce vrei (culoare, Tiling, Smoothness, Moss).
Exemplu: `M_GothicColumn` = variant al lui `M_Limestone`, cu Tiling 3.1. Daca se schimba `M_Limestone`, se schimba si coloana.
Pentru piatra din lume foloseste variante ale materialelor cu shader-ul `World/MossLit` (`M_Limestone`, `M_RuinStone`...) – asa primesti si muschiul pe fetele de sus.

## 4. Model din Blender → Unity
1. In Blender, da-i materialului **exact numele** materialului din biblioteca (ex. `M_GothicColumn`, `M_Limestone`).
2. Pivotul (originea) la baza obiectului, obiectul la (0,0,0), Scale aplicat.
3. File → Export → FBX: Selected Objects; Apply Scalings = FBX All; Forward = -Z; Up = Y; Apply Transform bifat; Path Mode = Auto; Embed Textures debifat; Smoothing = Face.
4. Salveaza in `Assets/World/Models/SM_<Nume>.fbx`. Unity leaga **automat** materialele cu acelasi nume (vezi in Console mesajul `[TextureLibrary]`).
   Pentru un model mai vechi: click dreapta pe FBX → **Texture Library → Leaga materialele modelului de biblioteca**.
5. Fa prefab-ul in `Assets/World/Prefabs/` (colider simplu: Box/Capsule, nu Mesh Collider cand se poate).

## Catalogul (ce avem)
`Assets/World/TextureCatalog.json` – generat automat la orice schimbare in `World/Textures`, `World/Materials`, `World/Models`.
Pentru fiecare set: categorie, culoare medie, harti, ce materiale il folosesc. Pentru fiecare material: shader, parinte, tiling si `tilesPerMeter` (cat de des se repeta textura pe metru pe modelele reale).
Poti edita doar sectiunea `overrides` (categorie/tags/notite per set). Manual: **Tools → Texture Library → Regenereaza catalogul**.
O textura noua identica cu una existenta (oriunde in proiect) apare in Console ca `[TextureLibrary] DUPLICAT`.

## Tiling corect (blocurile de piatra de aceeasi marime peste tot)
Pe zidurile existente, Limestone se repeta o data la ~1.6 m. Dupa Average Islands Scale in Blender, potriveste Tiling-ul variantei pana arata la fel ca zidul de langa (coloana: 3.1).

## Nu face
- Nu copia texturi in folderele armelor/prefab-urilor „ca sa fie la indemana”.
- Nu duplica assets din Explorer (copy-paste) – primesc alt ID. Muta/duplica din Unity.
- Comite mereu si fisierele `.meta`.
- Verificare oricand: **Tools → Texture Library → Verifica setarile de import ale bibliotecii**.
