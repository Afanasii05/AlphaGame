// Texture Library workflow (AlphaGame)
// Biblioteca comuna:  Assets/World/Textures/<Set>/<Set>_<Map>.png   +   Assets/World/Materials/M_<Nume>.mat
// Vezi Assets/World/README_Texturare.md pentru pasi.
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

public static class TextureLibrary
{
    public const string TexRoot = "Assets/World/Textures/";
    public const string MatRoot = "Assets/World/Materials/";
    /// Texturi importate prima data in sesiunea curenta (verificate de TextureCatalogWatcher pentru duplicate).
    public static readonly HashSet<string> NewTextures = new HashSet<string>();

    public enum MapKind { Color, Normal, NormalDX, Roughness, Metalness, AO, MS, Height, Unknown }

    public static MapKind Classify(string path)
    {
        string n = Path.GetFileNameWithoutExtension(path).ToLowerInvariant();
        if (n.EndsWith("_normaldx")) return MapKind.NormalDX;
        if (n.Contains("normal")) return MapKind.Normal;
        if (n.EndsWith("_ms") || n.Contains("metallicsmoothness")) return MapKind.MS;
        if (n.Contains("roughness")) return MapKind.Roughness;
        if (n.Contains("metalness") || n.EndsWith("_metallic")) return MapKind.Metalness;
        if (n.Contains("ambientocclusion") || n.EndsWith("_ao")) return MapKind.AO;
        if (n.Contains("displacement") || n.Contains("height")) return MapKind.Height;
        if (n.Contains("color") || n.Contains("albedo") || n.Contains("basemap") || n.Contains("diffuse")) return MapKind.Color;
        return MapKind.Unknown;
    }

    public static bool IsInLibrary(string path) => path.Replace('\\', '/').StartsWith(TexRoot);

    /// Aplica regulile standard. Returneaza true daca a schimbat ceva.
    public static bool ApplyRules(TextureImporter ti, string path, bool setDefaultSize)
    {
        var kind = Classify(path);
        bool changed = false;
        bool linear = kind != MapKind.Color && kind != MapKind.Unknown;
        if (kind == MapKind.Normal || kind == MapKind.NormalDX)
        {
            if (ti.textureType != TextureImporterType.NormalMap) { ti.textureType = TextureImporterType.NormalMap; changed = true; }
            if (kind == MapKind.NormalDX && !ti.flipGreenChannel) { ti.flipGreenChannel = true; changed = true; }
        }
        else if (kind != MapKind.Unknown && ti.textureType != TextureImporterType.Default)
        {
            ti.textureType = TextureImporterType.Default; changed = true;
        }
        if (kind != MapKind.Unknown && ti.sRGBTexture == linear) { ti.sRGBTexture = !linear; changed = true; }
        if (setDefaultSize && ti.maxTextureSize != 2048) { ti.maxTextureSize = 2048; changed = true; }
        if (!ti.mipmapEnabled) { ti.mipmapEnabled = true; changed = true; }
        return changed;
    }

    [MenuItem("Tools/Texture Library/Verifica setarile de import ale bibliotecii")]
    public static void FixLibraryImportSettings()
    {
        var fixedList = new List<string>();
        foreach (var guid in AssetDatabase.FindAssets("t:Texture2D", new[] { TexRoot.TrimEnd('/') }))
        {
            string p = AssetDatabase.GUIDToAssetPath(guid);
            if (AssetImporter.GetAtPath(p) is TextureImporter ti && ApplyRules(ti, p, false))
            {
                ti.SaveAndReimport();
                fixedList.Add(p);
            }
        }
        string msg = fixedList.Count == 0 ? "Toate texturile din biblioteca au setari corecte." :
            "Am corectat " + fixedList.Count + " texturi:\n" + string.Join("\n", fixedList);
        Debug.Log("[TextureLibrary] " + msg);
        EditorUtility.DisplayDialog("Texture Library", msg.Length > 1500 ? msg.Substring(0, 1500) + "..." : msg, "OK");
    }

    // ---------- Material din set ----------

    static string SelectedSetFolder()
    {
        var o = Selection.activeObject; if (o == null) return null;
        string p = AssetDatabase.GetAssetPath(o);
        if (string.IsNullOrEmpty(p)) return null;
        if (!AssetDatabase.IsValidFolder(p)) p = Path.GetDirectoryName(p).Replace('\\', '/');
        return IsInLibrary(p + "/") && p.TrimEnd('/') != TexRoot.TrimEnd('/') ? p : null;
    }

    [MenuItem("Assets/Texture Library/Creeaza material din set", true)]
    static bool CreateMaterialValidate() => SelectedSetFolder() != null;

    [MenuItem("Assets/Texture Library/Creeaza material din set", false, 20)]
    static void CreateMaterialMenu()
    {
        var m = CreateMaterialFromSet(SelectedSetFolder());
        if (m != null) { Selection.activeObject = m; EditorGUIUtility.PingObject(m); }
    }

    public static Material CreateMaterialFromSet(string folder)
    {
        string set = Path.GetFileName(folder.TrimEnd('/'));
        string matPath = MatRoot + "M_" + set + ".mat";
        var existing = AssetDatabase.LoadAssetAtPath<Material>(matPath);
        if (existing != null)
        {
            EditorUtility.DisplayDialog("Texture Library", "Exista deja " + matPath + ".\nPentru o varianta: click dreapta pe el > Create > Material Variant.", "OK");
            return existing;
        }

        Texture2D color = null, normal = null, rough = null, metal = null, ao = null, ms = null;
        string roughPath = null, metalPath = null;
        foreach (var guid in AssetDatabase.FindAssets("t:Texture2D", new[] { folder }))
        {
            string p = AssetDatabase.GUIDToAssetPath(guid);
            if (Path.GetDirectoryName(p).Replace('\\', '/') != folder.TrimEnd('/')) continue;
            var t = AssetDatabase.LoadAssetAtPath<Texture2D>(p);
            switch (Classify(p))
            {
                case MapKind.Color: color = t; break;
                case MapKind.Normal: normal = t; break;
                case MapKind.NormalDX: if (normal == null) normal = t; break;
                case MapKind.Roughness: rough = t; roughPath = p; break;
                case MapKind.Metalness: metal = t; metalPath = p; break;
                case MapKind.AO: ao = t; break;
                case MapKind.MS: ms = t; break;
            }
        }
        if (color == null)
        {
            EditorUtility.DisplayDialog("Texture Library", "Nu am gasit o textura de culoare (*_Color) in " + folder, "OK");
            return null;
        }
        if (ms == null && roughPath != null) ms = BuildMS(folder, set, roughPath, metalPath);

        var mat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
        mat.SetTexture("_BaseMap", color);
        mat.SetColor("_BaseColor", Color.white);
        if (normal != null) { mat.SetTexture("_BumpMap", normal); mat.EnableKeyword("_NORMALMAP"); }
        if (ms != null)
        {
            mat.SetTexture("_MetallicGlossMap", ms);
            mat.EnableKeyword("_METALLICSPECGLOSSMAP");
            mat.SetFloat("_SmoothnessTextureChannel", 0f);
            mat.SetFloat("_Smoothness", 1f);
            mat.SetFloat("_Metallic", 1f);
        }
        else { mat.SetFloat("_Smoothness", 0.2f); mat.SetFloat("_Metallic", 0f); }
        if (ao != null) { mat.SetTexture("_OcclusionMap", ao); mat.EnableKeyword("_OCCLUSIONMAP"); }
        Directory.CreateDirectory(MatRoot);
        AssetDatabase.CreateAsset(mat, matPath);
        AssetDatabase.SaveAssets();
        Debug.Log("[TextureLibrary] Creat " + matPath);
        return mat;
    }

    /// Unity URP Lit vrea Smoothness (= 1 - Roughness) in canalul Alpha si Metallic in canalul R.
    static Texture2D BuildMS(string folder, string set, string roughPath, string metalPath)
    {
        var r = new Texture2D(2, 2); r.LoadImage(File.ReadAllBytes(roughPath));
        Texture2D m = null;
        if (metalPath != null) { m = new Texture2D(2, 2); m.LoadImage(File.ReadAllBytes(metalPath)); }
        int w = r.width, h = r.height;
        var rp = r.GetPixels32();
        Color32[] mp = (m != null && m.width == w && m.height == h) ? m.GetPixels32() : null;
        var outp = new Color32[rp.Length];
        for (int i = 0; i < rp.Length; i++)
        {
            byte metallic = mp != null ? mp[i].r : (byte)0;
            outp[i] = new Color32(metallic, 0, 0, (byte)(255 - rp[i].r));
        }
        var tex = new Texture2D(w, h, TextureFormat.RGBA32, false, true);
        tex.SetPixels32(outp); tex.Apply();
        string outPath = folder.TrimEnd('/') + "/" + set + "_MS.png";
        File.WriteAllBytes(outPath, tex.EncodeToPNG());
        Object.DestroyImmediate(r); if (m != null) Object.DestroyImmediate(m); Object.DestroyImmediate(tex);
        AssetDatabase.ImportAsset(outPath);
        return AssetDatabase.LoadAssetAtPath<Texture2D>(outPath);
    }
}

/// Texturile noi puse in biblioteca primesc automat setarile corecte (doar la primul import).
public class LibraryTexturePostprocessor : AssetPostprocessor
{
    void OnPreprocessTexture()
    {
        if (!assetImporter.importSettingsMissing) return;
        TextureLibrary.NewTextures.Add(assetPath);
        if (!TextureLibrary.IsInLibrary(assetPath)) return;
        TextureLibrary.ApplyRules((TextureImporter)assetImporter, assetPath, true);
    }
}

/// Modelele noi (FBX din Blender): materialele cu acelasi nume ca unul din Assets/World/Materials se leaga automat de el.
/// Se aplica DOAR la primul import al unui model (cand nu exista inca .meta), deci nu atinge modelele existente.
public class LibraryModelPostprocessor : AssetPostprocessor
{
    const string Pending = "TL_pending";
    const string Done = "TL_linked";

    void OnPreprocessModel()
    {
        if (assetImporter.importSettingsMissing && string.IsNullOrEmpty(assetImporter.userData))
            assetImporter.userData = Pending;
    }

    static void OnPostprocessAllAssets(string[] imported, string[] deleted, string[] moved, string[] movedFrom)
    {
        foreach (var p in imported)
        {
            if (!(AssetImporter.GetAtPath(p) is ModelImporter mi) || mi.userData != Pending) continue;
            LinkToLibrary(p, false);
        }
    }

    [MenuItem("Assets/Texture Library/Leaga materialele modelului de biblioteca", true)]
    static bool LinkMenuValidate() => Selection.activeObject != null && AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(Selection.activeObject)) is ModelImporter;

    [MenuItem("Assets/Texture Library/Leaga materialele modelului de biblioteca", false, 21)]
    static void LinkMenu()
    {
        foreach (var o in Selection.objects)
        {
            string p = AssetDatabase.GetAssetPath(o);
            if (AssetImporter.GetAtPath(p) is ModelImporter) LinkToLibrary(p, true);
        }
    }

    public static int LinkToLibrary(string path, bool verbose)
    {
        var mi = AssetImporter.GetAtPath(path) as ModelImporter; if (mi == null) return 0;
        var names = new HashSet<string>();
        foreach (var o in AssetDatabase.LoadAllAssetsAtPath(path)) if (o is Material m) names.Add(m.name);
        var go = AssetDatabase.LoadAssetAtPath<GameObject>(path);
        if (go != null) foreach (var r in go.GetComponentsInChildren<Renderer>(true)) foreach (var m in r.sharedMaterials) if (m != null) names.Add(m.name);
        var map = mi.GetExternalObjectMap();
        int added = 0; var missing = new List<string>();
        foreach (var n in names)
        {
            var id = new AssetImporter.SourceAssetIdentifier(typeof(Material), n);
            if (map.ContainsKey(id) && map[id] != null) continue;
            var lib = AssetDatabase.LoadAssetAtPath<Material>(TextureLibrary.MatRoot + n + ".mat");
            if (lib == null) { missing.Add(n); continue; }
            mi.AddRemap(id, lib); added++;
        }
        mi.userData = Done;
        mi.SaveAndReimport();
        string msg = path + ": " + added + " materiale legate de biblioteca" + (missing.Count > 0 ? "; fara pereche in " + TextureLibrary.MatRoot + ": " + string.Join(", ", missing) : "");
        Debug.Log("[TextureLibrary] " + msg);
        if (verbose) EditorUtility.DisplayDialog("Texture Library", msg, "OK");
        return added;
    }
}
