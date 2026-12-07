// Catalogul bibliotecii de texturi -> Assets/World/TextureCatalog.json (generat automat, nu-l edita in afara de "overrides").
// Se regenereaza singur cand se schimba ceva in World/Textures, World/Materials sau World/Models.
// Manual: Tools > Texture Library > Regenereaza catalogul.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class TextureCatalog
{
    public const string CatalogPath = "Assets/World/TextureCatalog.json";
    public const string ModelRoot = "Assets/World/Models/";
    static bool busy;
    static readonly Dictionary<string, (string key, string hex, float lum)> colorCache = new Dictionary<string, (string, string, float)>();
    static readonly Dictionary<string, (long ticks, List<(string mat, double uv, double a)> parts)> modelCache = new Dictionary<string, (long, List<(string, double, double)>)>();

    [Serializable] public class Override { public string set; public string category; public string[] tags; public string notes; }
    [Serializable] public class SetEntry { public string name; public string category; public string[] tags; public string[] maps; public int res; public string avgColor; public float lum; public string[] usedBy; public int extUsers; public string[] sameMapsAs; public string notes; }
    [Serializable] public class MatEntry { public string name; public string category; public string shader; public string parent; public string[] sets; public float tiling; public float tilesPerMeter; public string tint; public int models; }
    [Serializable] public class Catalog { public string about; public Override[] overrides; public SetEntry[] sets; public MatEntry[] materials; public string[] otherTextureFolders; }

    static readonly (string cat, string[] keys)[] Cats =
    {
        ("fx", new[] { "glow", "glyph", "rune" }),
        ("sky", new[] { "sky" }),
        ("metal", new[] { "metal", "bronze", "iron", "steel", "rust" }),
        ("wood", new[] { "wood", "plank", "bark" }),
        ("fabric", new[] { "fabric", "leather", "cloth" }),
        ("masonry", new[] { "brick", "tile", "paving", "floorflag", "mosaic", "mortar" }),
        ("stone", new[] { "rock", "lime", "marble", "basalt", "cliff", "ruin", "fieldstone", "stone", "boulder", "statue", "column" }),
        ("ground", new[] { "ground", "gravel", "earth", "soil", "moss", "grass", "sand", "mud", "clay" }),
    };

    public static string Category(string name)
    {
        string n = name.ToLowerInvariant();
        foreach (var c in Cats) foreach (var k in c.keys) if (n.Contains(k)) return c.cat;
        return "misc";
    }

    [MenuItem("Tools/Texture Library/Regenereaza catalogul")]
    static void RegenerateMenu() => Debug.Log("[TextureLibrary] " + Regenerate());

    public static string Regenerate()
    {
        if (busy) return "busy";
        busy = true;
        try { return RegenerateInner(); }
        finally { busy = false; }
    }

    static string RegenerateInner()
    {
        Catalog old = null;
        if (File.Exists(CatalogPath)) { try { old = JsonUtility.FromJson<Catalog>(File.ReadAllText(CatalogPath)); } catch { } }
        var overrides = (old?.overrides ?? new Override[0]).Where(o => o != null && !string.IsNullOrEmpty(o.set)).ToArray();
        var ovr = overrides.GroupBy(o => o.set).ToDictionary(g => g.Key, g => g.First());

        // ---- seturi
        string texRoot = TextureLibrary.TexRoot.TrimEnd('/');
        var texToSet = new Dictionary<string, string>();
        var setFiles = new Dictionary<string, List<string>>();
        var sets = new List<SetEntry>();
        foreach (var dir in AssetDatabase.GetSubFolders(texRoot).OrderBy(d => d, StringComparer.Ordinal))
        {
            string name = Path.GetFileName(dir);
            var files = new List<string>(); string color = null; int res = 0;
            foreach (var g in AssetDatabase.FindAssets("t:Texture2D", new[] { dir }))
            {
                string p = AssetDatabase.GUIDToAssetPath(g);
                if (Path.GetDirectoryName(p).Replace('\\', '/') != dir) continue;
                files.Add(p); texToSet[p] = name;
                if (TextureLibrary.Classify(p) == TextureLibrary.MapKind.Color) color = p;
                if (AssetImporter.GetAtPath(p) is TextureImporter ti) { ti.GetSourceTextureWidthAndHeight(out int w, out int h); res = Mathf.Max(res, Mathf.Max(w, h)); }
            }
            setFiles[name] = files;
            var e = new SetEntry
            {
                name = name,
                category = ovr.TryGetValue(name, out var o) && !string.IsNullOrEmpty(o.category) ? o.category : Category(name),
                tags = ovr.TryGetValue(name, out o) && o.tags != null ? o.tags : new string[0],
                notes = ovr.TryGetValue(name, out o) ? o.notes : null,
                maps = files.Select(f => MapName(f)).Distinct().OrderBy(x => x, StringComparer.Ordinal).ToArray(),
                res = res
            };
            if (color != null)
            {
                var prev = old?.sets?.FirstOrDefault(s => s != null && s.name == name);
                if (prev != null && !string.IsNullOrEmpty(prev.avgColor) && File.Exists(CatalogPath) && File.GetLastWriteTimeUtc(color) < File.GetLastWriteTimeUtc(CatalogPath)) { e.avgColor = prev.avgColor; e.lum = prev.lum; }
                else { var c = AvgColor(color); e.avgColor = c.hex; e.lum = c.lum; }
            }
            sets.Add(e);
        }

        // harti identice intre seturi (aceeasi imagine sub alt nume)
        var libFiles = setFiles.SelectMany(kv => kv.Value).ToList();
        foreach (var grp in libFiles.GroupBy(f => new FileInfo(f).Length).Where(g => g.Count() > 1))
            foreach (var h in grp.GroupBy(Md5).Where(g => g.Count() > 1))
                foreach (var f in h)
                {
                    var e = sets.First(s => s.name == texToSet[f]);
                    var others = h.Where(x => x != f).Select(x => MapName(x) + "=" + texToSet[x]);
                    e.sameMapsAs = (e.sameMapsAs ?? new string[0]).Concat(others).Distinct().OrderBy(x => x, StringComparer.Ordinal).ToArray();
                }

        // ---- materiale (toate din proiect, pentru utilizari; detaliat doar cele din biblioteca)
        var setUsers = new Dictionary<string, SortedSet<string>>(); var extUsers = new Dictionary<string, int>();
        var mats = new List<MatEntry>();
        string matRoot = TextureLibrary.MatRoot.TrimEnd('/');
        foreach (var g in AssetDatabase.FindAssets("t:Material", new[] { "Assets" }))
        {
            string p = AssetDatabase.GUIDToAssetPath(g);
            if (!p.EndsWith(".mat")) continue;
            bool inLib = Path.GetDirectoryName(p).Replace('\\', '/') == matRoot;
            var used = AssetDatabase.GetDependencies(p, true).Where(texToSet.ContainsKey).Select(d => texToSet[d]).Distinct().OrderBy(x => x, StringComparer.Ordinal).ToArray();
            string mname = Path.GetFileNameWithoutExtension(p);
            foreach (var s in used)
            {
                if (inLib) { if (!setUsers.ContainsKey(s)) setUsers[s] = new SortedSet<string>(StringComparer.Ordinal); setUsers[s].Add(mname); }
                else extUsers[s] = (extUsers.TryGetValue(s, out int n) ? n : 0) + 1;
            }
            if (!inLib) continue;
            var m = AssetDatabase.LoadAssetAtPath<Material>(p); if (m == null) continue;
            string cat = Category(mname.StartsWith("M_") ? mname.Substring(2) : mname);
            if (cat == "misc" && used.Length > 0) { string main = used.FirstOrDefault(u => !u.StartsWith("Moss")) ?? used[0]; cat = sets.First(s => s.name == main).category; }
            mats.Add(new MatEntry
            {
                name = mname, category = cat,
                shader = m.shader != null ? m.shader.name : "",
                parent = m.parent != null ? m.parent.name : null,
                sets = used,
                tiling = m.HasProperty("_BaseMap") ? (float)Math.Round(m.GetTextureScale("_BaseMap").x, 3) : 1f,
                tint = m.HasProperty("_BaseColor") ? "#" + ColorUtility.ToHtmlStringRGB(m.GetColor("_BaseColor")) : null
            });
        }
        foreach (var e in sets)
        {
            e.usedBy = setUsers.TryGetValue(e.name, out var u) ? u.ToArray() : new string[0];
            e.extUsers = extUsers.TryGetValue(e.name, out int n) ? n : 0;
        }

        // ---- densitate reala pe modelele din World/Models: tilesPerMeter = (UV pe metru) * tiling
        var acc = new Dictionary<string, (double uv, double a, HashSet<string> models)>();
        foreach (var g in AssetDatabase.FindAssets("t:Model", new[] { ModelRoot.TrimEnd('/') }))
        {
            string mp = AssetDatabase.GUIDToAssetPath(g);
            long ticks = File.GetLastWriteTimeUtc(mp).Ticks ^ File.GetLastWriteTimeUtc(mp + ".meta").Ticks;
            if (!modelCache.TryGetValue(mp, out var cached) || cached.ticks != ticks)
            {
                cached = (ticks, MeasureModel(mp)); modelCache[mp] = cached;
            }
            foreach (var part in cached.parts)
            {
                if (!acc.TryGetValue(part.mat, out var x)) x = (0, 0, new HashSet<string>());
                x.uv += part.uv; x.a += part.a; x.models.Add(mp); acc[part.mat] = x;
            }
        }
        foreach (var m in mats)
            if (acc.TryGetValue(m.name, out var x) && x.a > 0.01)
            {
                m.tilesPerMeter = (float)Math.Round(Math.Sqrt(x.uv / x.a) * m.tiling, 3);
                m.models = x.models.Count;
            }
        mats.Sort((a, b) => string.CompareOrdinal(a.name, b.name));
        return RegenerateOthers(sets, mats, overrides);
    }

    static List<(string mat, double uv, double a)> MeasureModel(string mp)
    {
        var parts = new List<(string, double, double)>();
        {
            var go = AssetDatabase.LoadAssetAtPath<GameObject>(mp); if (go == null) return parts;
            foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true))
            {
                var mf = r.GetComponent<MeshFilter>(); var mesh = mf != null ? mf.sharedMesh : null;
                if (mesh == null || mesh.uv == null || mesh.uv.Length == 0) continue;
                var v = mesh.vertices; var uv = mesh.uv; var sc = r.transform.lossyScale;
                for (int s = 0; s < mesh.subMeshCount && s < r.sharedMaterials.Length; s++)
                {
                    var mat = r.sharedMaterials[s]; if (mat == null) continue;
                    var t = mesh.GetTriangles(s); double a3 = 0, a2 = 0;
                    for (int i = 0; i < t.Length; i += 3)
                    {
                        var p0 = Vector3.Scale(v[t[i]], sc); var p1 = Vector3.Scale(v[t[i + 1]], sc); var p2 = Vector3.Scale(v[t[i + 2]], sc);
                        a3 += Vector3.Cross(p1 - p0, p2 - p0).magnitude * 0.5;
                        Vector2 u0 = uv[t[i]], u1 = uv[t[i + 1]], u2 = uv[t[i + 2]];
                        a2 += Math.Abs((u1.x - u0.x) * (u2.y - u0.y) - (u2.x - u0.x) * (u1.y - u0.y)) * 0.5;
                    }
                    parts.Add((mat.name, a2, a3));
                }
            }
        }
        return parts;
    }

    static string RegenerateOthers(List<SetEntry> sets, List<MatEntry> mats, Override[] overrides)
    {

        // ---- alte foldere cu texturi (in afara bibliotecii)
        var other = AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets" }).Select(AssetDatabase.GUIDToAssetPath)
            .Where(p => !p.StartsWith(TextureLibrary.TexRoot)).GroupBy(p => Path.GetDirectoryName(p).Replace('\\', '/'))
            .OrderByDescending(gg => gg.Count()).ThenBy(gg => gg.Key, StringComparer.Ordinal).Select(gg => gg.Key + " (" + gg.Count() + ")").ToList();
        if (other.Count > 12) { int rest = other.Count - 12; other = other.Take(12).ToList(); other.Add("... +" + rest + " foldere mici"); }

        // ---- scriere compacta: o intrare pe linie
        var sb = new StringBuilder();
        sb.Append("{\n\"about\": ").Append(Q("Generat automat de Assets/Editor/TextureLibrary/TextureCatalog.cs. Editeaza doar 'overrides' (category/tags/notes per set). tilesPerMeter = repetari ale texturii pe metru, masurate pe modelele din World/Models.")).Append(",\n");
        sb.Append("\"overrides\": [").Append(string.Join(",", overrides.OrderBy(o => o.set, StringComparer.Ordinal).Select(o => "\n  " + JsonUtility.ToJson(o)))).Append(overrides.Length > 0 ? "\n" : "").Append("],\n");
        sb.Append("\"sets\": [").Append(string.Join(",", sets.Select(e => "\n  " + JsonUtility.ToJson(e)))).Append("\n],\n");
        sb.Append("\"materials\": [").Append(string.Join(",", mats.Select(e => "\n  " + JsonUtility.ToJson(e)))).Append("\n],\n");
        sb.Append("\"otherTextureFolders\": [").Append(string.Join(",", other.Select(o => "\n  " + Q(o)))).Append("\n]\n}\n");
        string json = sb.ToString();
        json = System.Text.RegularExpressions.Regex.Replace(json, @"-?\d+\.\d{4,}", mm => Math.Round(double.Parse(mm.Value, System.Globalization.CultureInfo.InvariantCulture), 3).ToString(System.Globalization.CultureInfo.InvariantCulture));
        json = System.Text.RegularExpressions.Regex.Replace(json, @",""(tags|sameMapsAs|usedBy|sets)"":\[\]", "");
        json = System.Text.RegularExpressions.Regex.Replace(json, @",""(notes|parent|tint)"":"""""  , "");
        json = System.Text.RegularExpressions.Regex.Replace(json, @",""(extUsers|models|tilesPerMeter)"":0(\.0)?(?=[,}])", "");
        if (!File.Exists(CatalogPath) || File.ReadAllText(CatalogPath) != json)
        {
            File.WriteAllText(CatalogPath, json, new UTF8Encoding(false));
            AssetDatabase.ImportAsset(CatalogPath);
            return "catalog actualizat: " + sets.Count + " seturi, " + mats.Count + " materiale";
        }
        return "catalog neschimbat";
    }

    /// Avertizeaza daca o textura noua e identica (byte cu byte) cu una existenta.
    public static string CheckDuplicate(string path)
    {
        if (!File.Exists(path)) return null;
        long len = new FileInfo(path).Length; string h = null;
        foreach (var g in AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets" }))
        {
            string p = AssetDatabase.GUIDToAssetPath(g);
            if (p == path || !File.Exists(p) || new FileInfo(p).Length != len) continue;
            h ??= Md5(path);
            if (Md5(p) == h)
            {
                Debug.LogWarning("[TextureLibrary] DUPLICAT: " + path + " e identic cu " + p + ". Foloseste textura existenta si sterge copia.");
                return p;
            }
        }
        return null;
    }

    static string MapName(string p)
    {
        var k = TextureLibrary.Classify(p);
        return k == TextureLibrary.MapKind.Unknown ? Path.GetFileNameWithoutExtension(p) : k.ToString();
    }

    static (string hex, float lum) AvgColor(string path)
    {
        var fi = new FileInfo(path); string key = fi.Length + ":" + fi.LastWriteTimeUtc.Ticks;
        if (colorCache.TryGetValue(path, out var c) && c.key == key) return (c.hex, c.lum);
        var t = new Texture2D(2, 2); t.LoadImage(File.ReadAllBytes(path));
        int step = Mathf.Max(1, t.width / 32); float r = 0, gg = 0, b = 0; int n = 0;
        for (int y = 0; y < t.height; y += step) for (int x = 0; x < t.width; x += step) { var px = t.GetPixel(x, y); r += px.r; gg += px.g; b += px.b; n++; }
        UnityEngine.Object.DestroyImmediate(t);
        var col = new Color(r / n, gg / n, b / n);
        float lum = (float)Math.Round(0.2126 * col.r + 0.7152 * col.g + 0.0722 * col.b, 2);
        string hex = "#" + ColorUtility.ToHtmlStringRGB(col);
        colorCache[path] = (key, hex, lum);
        return (hex, lum);
    }

    static string Md5(string p) { using (var m = MD5.Create()) return BitConverter.ToString(m.ComputeHash(File.ReadAllBytes(p))); }
    static string Q(string s) => "\"" + s.Replace("\\", "\\\\").Replace("\"", "\\\"") + "\"";
}

/// Regenereaza catalogul cand se schimba biblioteca si verifica duplicatele la texturile noi.
public class TextureCatalogWatcher : AssetPostprocessor
{
    static void OnPostprocessAllAssets(string[] imported, string[] deleted, string[] moved, string[] movedFrom)
    {
        foreach (var p in imported)
            if (TextureLibrary.NewTextures.Remove(p)) TextureCatalog.CheckDuplicate(p);

        bool touched = imported.Concat(deleted).Concat(moved).Concat(movedFrom).Any(p => p != TextureCatalog.CatalogPath &&
            (p.StartsWith(TextureLibrary.TexRoot) || p.StartsWith(TextureLibrary.MatRoot) || p.StartsWith(TextureCatalog.ModelRoot)));
        if (touched) TextureCatalog.Regenerate();
    }
}
