// Tools > Shorts Capture (9:16): record vertical gameplay clips straight into the ContentPipeline media library
// (NotiteClaude/ContentCreation/ContentPipeline/assets/clips/unity). The shortforge UI picks new clips up by itself.
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace AlphaGame.ContentCapture.EditorTools
{
    public class ShortsCaptureWindow : EditorWindow
    {
        const string P = "AlphaGame.Shorts.";
        static readonly string[] Sizes = { "1080 x 1920 (final)", "720 x 1280 (rapid)" };
        static readonly string[] ModeNames = { "Urmărește camera jocului", "Orbită în jurul țintei", "Fix (din Scene view)" };

        ShotMode _mode;
        int _size, _fps;
        float _max, _fov, _dist, _height, _look, _speed, _orbitFov;
        string _out, _ffmpeg, _prefix, _targetName;
        bool _autoArm;
        Transform _target;
        Vector2 _scroll;

        [MenuItem("Tools/Shorts Capture (9:16)")]
        static void Open() => GetWindow<ShortsCaptureWindow>("Shorts Capture").minSize = new Vector2(320, 420);

        static string DefaultOut() =>
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop),
                         "NotiteClaude", "ContentCreation", "ContentPipeline", "assets", "clips", "unity");

        /// <summary>Same lookup as shortforge (core.py): env, winget link, winget package, PATH.</summary>
        static string FindFfmpeg()
        {
            var env = Environment.GetEnvironmentVariable("SF_FFMPEG");
            if (!string.IsNullOrEmpty(env) && File.Exists(env)) return env;
            var la = Environment.GetEnvironmentVariable("LOCALAPPDATA") ?? "";
            var link = Path.Combine(la, "Microsoft", "WinGet", "Links", "ffmpeg.exe");
            if (File.Exists(link)) return link;
            var pk = Path.Combine(la, "Microsoft", "WinGet", "Packages");
            if (Directory.Exists(pk))
                foreach (var d in Directory.GetDirectories(pk, "Gyan.FFmpeg*"))
                {
                    var f = Directory.GetFiles(d, "ffmpeg.exe", SearchOption.AllDirectories).FirstOrDefault();
                    if (f != null) return f;
                }
            foreach (var dir in (Environment.GetEnvironmentVariable("PATH") ?? "").Split(Path.PathSeparator))
            {
                try { var f = Path.Combine(dir.Trim(), "ffmpeg.exe"); if (File.Exists(f)) return f; }
                catch (ArgumentException) { }
            }
            return "";
        }

        void OnEnable()
        {
            _mode = (ShotMode)EditorPrefs.GetInt(P + "mode", 0);
            _size = EditorPrefs.GetInt(P + "size", 0);
            _fps = EditorPrefs.GetInt(P + "fps", 30);
            _max = EditorPrefs.GetFloat(P + "max", 20f);
            _fov = EditorPrefs.GetFloat(P + "fov", 1f);
            _dist = EditorPrefs.GetFloat(P + "dist", 4f);
            _height = EditorPrefs.GetFloat(P + "height", 1.6f);
            _look = EditorPrefs.GetFloat(P + "look", 1.2f);
            _speed = EditorPrefs.GetFloat(P + "speed", 20f);
            _orbitFov = EditorPrefs.GetFloat(P + "orbitFov", 45f);
            _out = EditorPrefs.GetString(P + "out", DefaultOut());
            _prefix = EditorPrefs.GetString(P + "prefix", "unity");
            _ffmpeg = EditorPrefs.GetString(P + "ffmpeg", "");
            if (string.IsNullOrEmpty(_ffmpeg) || !File.Exists(_ffmpeg)) _ffmpeg = FindFfmpeg();
            _autoArm = EditorPrefs.GetBool(P + "autoArm", false);
            _targetName = EditorPrefs.GetString(P + "target", "");
            EditorApplication.playModeStateChanged += OnPlayMode;
        }

        void OnDisable()
        {
            EditorApplication.playModeStateChanged -= OnPlayMode;
            Save();
        }

        void Save()
        {
            EditorPrefs.SetInt(P + "mode", (int)_mode); EditorPrefs.SetInt(P + "size", _size); EditorPrefs.SetInt(P + "fps", _fps);
            EditorPrefs.SetFloat(P + "max", _max); EditorPrefs.SetFloat(P + "fov", _fov); EditorPrefs.SetFloat(P + "dist", _dist);
            EditorPrefs.SetFloat(P + "height", _height); EditorPrefs.SetFloat(P + "look", _look);
            EditorPrefs.SetFloat(P + "speed", _speed); EditorPrefs.SetFloat(P + "orbitFov", _orbitFov);
            EditorPrefs.SetString(P + "out", _out); EditorPrefs.SetString(P + "prefix", _prefix);
            EditorPrefs.SetString(P + "ffmpeg", _ffmpeg); EditorPrefs.SetBool(P + "autoArm", _autoArm);
            if (_target) _targetName = _target.name;
            EditorPrefs.SetString(P + "target", _targetName ?? "");
        }

        void OnPlayMode(PlayModeStateChange s)
        {
            if (s == PlayModeStateChange.EnteredPlayMode && _autoArm) Arm();
        }

        void Update()
        {
            if (EditorApplication.isPlaying && ShortsRecorder.Active) Repaint();   // live preview + frame counter
        }

        ShortsRecorder Arm()
        {
            var r = ShortsRecorder.Arm();
            Apply(r);
            r.Configure();
            return r;
        }

        void Apply(ShortsRecorder r)
        {
            if (r.IsRecording) return;
            r.width = _size == 0 ? 1080 : 720;
            r.height = _size == 0 ? 1920 : 1280;
            if (!_target && !string.IsNullOrEmpty(_targetName))      // scene references reset when entering Play
                _target = GameObject.Find(_targetName)?.transform;
            r.fps = _fps; r.maxSeconds = _max; r.mode = _mode; r.fovScale = _fov;
            r.target = _target; r.orbitDistance = _dist; r.orbitHeight = _height; r.orbitLookHeight = _look;
            r.orbitSpeed = _speed; r.orbitFov = _orbitFov;
            r.outputDir = _out; r.ffmpegPath = _ffmpeg; r.clipPrefix = string.IsNullOrWhiteSpace(_prefix) ? "unity" : _prefix.Trim();
            var sv = SceneView.lastActiveSceneView;
            if (_mode == ShotMode.FixedSceneView && sv && sv.camera)
            {
                r.fixedPos = sv.camera.transform.position;
                r.fixedRot = sv.camera.transform.rotation;
                r.fixedFov = sv.camera.fieldOfView;
            }
        }

        void OnGUI()
        {
            _scroll = EditorGUILayout.BeginScrollView(_scroll);
            var rec = ShortsRecorder.Active;
            EditorGUI.BeginChangeCheck();

            EditorGUILayout.LabelField("Cadru", EditorStyles.boldLabel);
            _mode = (ShotMode)EditorGUILayout.Popup("Cameră", (int)_mode, ModeNames);
            switch (_mode)
            {
                case ShotMode.FollowMainCamera:
                    _fov = EditorGUILayout.Slider(new GUIContent("Câmp vizual ×", "1 = decupaj 9:16 din centrul imaginii jocului; mai mare = vezi mai mult"), _fov, 0.6f, 1.8f);
                    break;
                case ShotMode.Orbit:
                    if (_target == null && Selection.activeTransform) _target = Selection.activeTransform;
                    _target = (Transform)EditorGUILayout.ObjectField("Țintă", _target, typeof(Transform), true);
                    _dist = EditorGUILayout.FloatField("Distanță (m)", _dist);
                    _height = EditorGUILayout.FloatField("Înălțime cameră (m)", _height);
                    _look = EditorGUILayout.FloatField("Privește la înălțimea (m)", _look);
                    _speed = EditorGUILayout.FloatField("Viteză (°/s)", _speed);
                    _orbitFov = EditorGUILayout.Slider("FOV", _orbitFov, 15f, 90f);
                    break;
                case ShotMode.FixedSceneView:
                    EditorGUILayout.HelpBox("Încadrează în Scene view, apoi apasă „Arată cadrul” – poziția se fixează în acel moment.", MessageType.None);
                    break;
            }

            EditorGUILayout.Space();
            EditorGUILayout.LabelField("Export", EditorStyles.boldLabel);
            _size = EditorGUILayout.Popup("Rezoluție", _size, Sizes);
            _fps = EditorGUILayout.IntPopup("FPS", _fps, new[] { "30", "60" }, new[] { 30, 60 });
            _max = EditorGUILayout.Slider("Oprește singur după (s)", _max, 3f, 60f);
            _prefix = EditorGUILayout.TextField(new GUIContent("Prefix nume", "ex. boss-axe → boss-axe_World_20261130_101500.mp4"), _prefix);
            using (new EditorGUILayout.HorizontalScope())
            {
                _out = EditorGUILayout.TextField("Folder", _out);
                if (GUILayout.Button("…", GUILayout.Width(26)))
                {
                    var p = EditorUtility.OpenFolderPanel("Folder pentru clipuri", _out, "");
                    if (!string.IsNullOrEmpty(p)) _out = p;
                }
            }
            using (new EditorGUILayout.HorizontalScope())
            {
                _ffmpeg = EditorGUILayout.TextField("FFmpeg", _ffmpeg);
                if (GUILayout.Button("Caută", GUILayout.Width(50))) _ffmpeg = FindFfmpeg();
            }
            if (string.IsNullOrEmpty(_ffmpeg) || !File.Exists(_ffmpeg))
                EditorGUILayout.HelpBox("FFmpeg nu a fost găsit. Instalează-l: winget install Gyan.FFmpeg", MessageType.Warning);
            _autoArm = EditorGUILayout.ToggleLeft("Pregătește camera automat la Play (F9 merge imediat)", _autoArm);

            if (EditorGUI.EndChangeCheck())
            {
                Save();
                if (rec && !rec.IsRecording) { Apply(rec); rec.Configure(); }
            }

            EditorGUILayout.Space();
            if (!EditorApplication.isPlaying)
            {
                EditorGUILayout.HelpBox("Intră în Play, apasă „Arată cadrul”, apoi F9 (în Game view) sau butonul de mai jos pornește/oprește înregistrarea. " +
                                        "Cât timp înregistrează, jocul poate merge mai lent – clipul iese totuși fluid.", MessageType.Info);
                if (GUILayout.Button("Intră în Play", GUILayout.Height(28))) EditorApplication.isPlaying = true;
            }
            else
            {
                using (new EditorGUILayout.HorizontalScope())
                {
                    if (!rec)
                    {
                        if (GUILayout.Button("Arată cadrul 9:16", GUILayout.Height(28))) Arm();
                    }
                    else
                    {
                        GUI.enabled = !rec.IsFinishing;
                        var label = rec.IsRecording ? "■  Oprește (F9)" : (rec.IsFinishing ? "Se salvează…" : "●  Înregistrează (F9)");
                        if (GUILayout.Button(label, GUILayout.Height(28))) { if (!rec.IsRecording) Apply(rec); rec.Toggle(); }
                        GUI.enabled = !rec.IsRecording;
                        if (GUILayout.Button("Ascunde cadrul", GUILayout.Height(28), GUILayout.Width(110))) ShortsRecorder.Disarm();
                        GUI.enabled = true;
                    }
                }
                if (rec)
                {
                    if (rec.IsRecording)
                        EditorGUILayout.LabelField($"● {rec.Frames / (float)rec.fps:0.0} s / {_max:0} s  ({rec.Frames} cadre)", EditorStyles.boldLabel);
                    if (rec.Preview)
                    {
                        var w = Mathf.Min(position.width - 20, 300);
                        var r = GUILayoutUtility.GetRect(w, w * 16f / 9f, GUILayout.ExpandWidth(false));
                        EditorGUI.DrawPreviewTexture(r, rec.Preview, null, ScaleMode.ScaleToFit);
                        // TikTok/Reels safe area: bottom ~20% (caption + buttons), right ~12% (action icons)
                        Handles.DrawSolidRectangleWithOutline(new Rect(r.x, r.yMax - r.height * 0.2f, r.width, r.height * 0.2f), new Color(0, 0, 0, .25f), Color.clear);
                        Handles.DrawSolidRectangleWithOutline(new Rect(r.xMax - r.width * 0.12f, r.y + r.height * 0.35f, r.width * 0.12f, r.height * 0.45f), new Color(0, 0, 0, .25f), Color.clear);
                    }
                    if (!string.IsNullOrEmpty(rec.LastError)) EditorGUILayout.HelpBox(rec.LastError, MessageType.Error);
                    if (!string.IsNullOrEmpty(rec.LastFile) && !rec.IsRecording)
                    {
                        EditorGUILayout.HelpBox("Salvat: " + Path.GetFileName(rec.LastFile) + "\nApare în biblioteca Media din shortforge UI.", MessageType.None);
                    }
                }
            }
            if (GUILayout.Button("Deschide folderul cu clipuri"))
            {
                Directory.CreateDirectory(_out);
                EditorUtility.RevealInFinder(_out);
            }
            EditorGUILayout.EndScrollView();
        }
    }
}
