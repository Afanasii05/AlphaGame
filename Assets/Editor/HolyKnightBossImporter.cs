// HolyKnightBossImporter.cs
// Setări automate pentru exporturile din Blender în Assets/Enemies/HolyKnightBoss/:
//   - SK_* (cavalerul) = Humanoid, SM_* (armele) = modele statice, scara 1
//   - texturi: *_Normal = Normal map, *_MaskMap = linear (sRGB off), max 4096 / 2048
// Materialele sunt externe (Materials/M_*.mat, URP/Lit) și sunt legate prin remap în .meta,
// deci la re-export din Blender rămân aceleași, iar texturile se actualizează singure.
#if UNITY_EDITOR
using System.IO;
using UnityEditor;

public class HolyKnightBossImporter : AssetPostprocessor
{
    const string Folder = "Assets/Enemies/HolyKnightBoss/";

    static bool InFolder(string path) => path.Replace('\\', '/').StartsWith(Folder);

    void OnPreprocessTexture()
    {
        if (!InFolder(assetPath)) return;
        var ti = (TextureImporter)assetImporter;
        string n = Path.GetFileNameWithoutExtension(assetPath);
        if (n.EndsWith("_Normal"))
            ti.textureType = TextureImporterType.NormalMap;
        else if (n.EndsWith("_MaskMap"))
        {
            ti.sRGBTexture = false;
            ti.alphaSource = TextureImporterAlphaSource.FromInput;
            ti.alphaIsTransparency = false;
        }
        ti.maxTextureSize = n.StartsWith("HolyKnightBoss_") ? 4096 : 2048;
    }

    void OnPreprocessModel()
    {
        string fn = Path.GetFileName(assetPath);
        // doar modelele exportate din Blender (SK_/SM_), la primul import; animațiile (ex. Mixamo) nu sunt atinse
        if (!InFolder(assetPath) || !assetImporter.importSettingsMissing || !(fn.StartsWith("SK_") || fn.StartsWith("SM_"))) return;
        var mi = (ModelImporter)assetImporter;
        mi.globalScale = 1f;
        mi.useFileScale = true;
        mi.importAnimation = false;
        mi.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
        mi.materialLocation = ModelImporterMaterialLocation.InPrefab;
        if (Path.GetFileName(assetPath).StartsWith("SK_"))
        {
            mi.animationType = ModelImporterAnimationType.Human;
            mi.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
        }
        else
        {
            mi.animationType = ModelImporterAnimationType.None;
        }
    }
}
#endif
