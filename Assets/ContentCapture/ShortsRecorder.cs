#if UNITY_EDITOR
// Shorts capture (editor-only): renders a 9:16 camera into a RenderTexture and pipes raw frames to FFmpeg.
// Time.captureFramerate locks the game clock to the output fps, so the clip is perfectly smooth even when the
// laptop renders slower than real time (the game just runs in slow motion while recording).
// Created and controlled by Tools > Shorts Capture (Editor/ShortsCaptureWindow.cs). Not part of player builds.
using System;
using System.Collections;
using System.Diagnostics;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering.Universal;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

namespace AlphaGame.ContentCapture
{
    public enum ShotMode { FollowMainCamera, Orbit, FixedSceneView }

    [AddComponentMenu("")]
    [DefaultExecutionOrder(10000)]
    public class ShortsRecorder : MonoBehaviour
    {
        public static ShortsRecorder Active { get; private set; }

        [NonSerialized] public int width = 1080, height = 1920, fps = 30;
        [NonSerialized] public float maxSeconds = 20f;
        [NonSerialized] public ShotMode mode = ShotMode.FollowMainCamera;
        [NonSerialized] public float fovScale = 1f;             // follow mode: >1 shows more around the centre crop
        [NonSerialized] public Transform target;                // orbit mode
        [NonSerialized] public float orbitDistance = 4f, orbitHeight = 1.6f, orbitLookHeight = 1.2f, orbitSpeed = 20f, orbitFov = 45f;
        [NonSerialized] public Vector3 fixedPos;                // fixed mode (Scene view pose at arm time)
        [NonSerialized] public Quaternion fixedRot = Quaternion.identity;
        [NonSerialized] public float fixedFov = 50f;
        [NonSerialized] public string outputDir, ffmpegPath, clipPrefix = "unity";

        public bool IsRecording => _proc != null;
        public bool IsFinishing { get; private set; }
        public int Frames { get; private set; }
        public string LastFile { get; private set; }
        public string LastError { get; private set; }
        public RenderTexture Preview => _rt;

        Camera _cam;
        RenderTexture _rt;
        Texture2D _tex;
        byte[] _buf;
        Process _proc;
        Stream _stdin;
        string _file;
        int _prevCaptureRate;
        float _angle;
        readonly StringBuilder _err = new StringBuilder();

        public static ShortsRecorder Arm()
        {
            if (Active) return Active;
            var go = new GameObject("ShortsCam (capture)") { hideFlags = HideFlags.DontSave };
            DontDestroyOnLoad(go);
            return go.AddComponent<ShortsRecorder>();
        }

        public static void Disarm()
        {
            if (Active) Destroy(Active.gameObject);
        }

        void Awake()
        {
            Active = this;
            _cam = gameObject.AddComponent<Camera>();
            _cam.enabled = false;
        }

        void Start() => Configure();

        /// <summary>(Re)builds the render target and copies the look of the main camera. Call after changing size.</summary>
        public void Configure()
        {
            if (IsRecording) return;
            var main = Camera.main;
            if (main && main != _cam)
            {
                _cam.CopyFrom(main);
                var src = main.GetUniversalAdditionalCameraData();
                var dst = _cam.GetUniversalAdditionalCameraData();
                dst.renderPostProcessing = src.renderPostProcessing;
                dst.antialiasing = src.antialiasing;
                dst.renderShadows = src.renderShadows;
                dst.volumeLayerMask = src.volumeLayerMask;
                dst.volumeTrigger = src.volumeTrigger ? src.volumeTrigger : main.transform;
            }
            if (_rt == null || _rt.width != width || _rt.height != height)
            {
                if (_rt) { _rt.Release(); Destroy(_rt); }
                _rt = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB)
                    { name = "ShortsCam RT" };   // AA comes from the copied URP camera settings
                _rt.Create();
                if (_tex) Destroy(_tex);
                _tex = new Texture2D(width, height, TextureFormat.RGBA32, false, false);
                _buf = new byte[width * height * 4];
            }
            _cam.targetTexture = _rt;
            _cam.ResetAspect();
            _cam.depth = -100;
            _cam.enabled = true;
        }

        void Update()
        {
#if ENABLE_INPUT_SYSTEM
            var kb = Keyboard.current;
            if (kb != null && kb.f9Key.wasPressedThisFrame) Toggle();
#else
            if (Input.GetKeyDown(KeyCode.F9)) Toggle();
#endif
            if (mode == ShotMode.Orbit) _angle += orbitSpeed * Time.deltaTime;
        }

        void LateUpdate()   // runs after gameplay/Cinemachine (execution order 10000)
        {
            switch (mode)
            {
                case ShotMode.FollowMainCamera:
                    var main = Camera.main;
                    if (main && main != _cam)
                    {
                        transform.SetPositionAndRotation(main.transform.position, main.transform.rotation);
                        _cam.fieldOfView = Mathf.Clamp(main.fieldOfView * fovScale, 5f, 120f);
                        _cam.nearClipPlane = main.nearClipPlane;
                        _cam.farClipPlane = main.farClipPlane;
                    }
                    break;
                case ShotMode.Orbit:
                    if (target)
                    {
                        var pos = target.position + Quaternion.Euler(0f, _angle, 0f) * new Vector3(0f, orbitHeight, -orbitDistance);
                        transform.position = pos;
                        transform.LookAt(target.position + Vector3.up * orbitLookHeight);
                        _cam.fieldOfView = orbitFov;
                    }
                    break;
                case ShotMode.FixedSceneView:
                    transform.SetPositionAndRotation(fixedPos, fixedRot);
                    _cam.fieldOfView = fixedFov;
                    break;
            }
        }

        public void Toggle()
        {
            if (IsRecording) StopRecording(); else StartRecording();
        }

        public void StartRecording()
        {
            if (IsRecording || IsFinishing) return;
            LastError = null;
            if (string.IsNullOrEmpty(ffmpegPath) || !File.Exists(ffmpegPath) && ffmpegPath != "ffmpeg")
            {
                LastError = "FFmpeg not found - install it (winget install Gyan.FFmpeg) or set the path in the window.";
                UnityEngine.Debug.LogError("[ShortsCam] " + LastError);
                return;
            }
            Configure();
            Directory.CreateDirectory(outputDir);
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene().name.Replace(' ', '-');
            _file = Path.Combine(outputDir, $"{clipPrefix}_{scene}_{DateTime.Now:yyyyMMdd_HHmmss}.mp4");
            var args = $"-y -hide_banner -loglevel error -f rawvideo -pix_fmt rgba -s {width}x{height} -r {fps} -i - " +
                       $"-vf vflip -c:v libx264 -preset veryfast -crf 16 -pix_fmt yuv420p -movflags +faststart \"{_file}\"";
            try
            {
                _err.Clear();
                _proc = new Process
                {
                    StartInfo = new ProcessStartInfo(ffmpegPath, args)
                    {
                        UseShellExecute = false, CreateNoWindow = true,
                        RedirectStandardInput = true, RedirectStandardError = true,
                    },
                };
                _proc.ErrorDataReceived += (_, e) => { if (e.Data != null) lock (_err) _err.AppendLine(e.Data); };
                _proc.Start();
                _proc.BeginErrorReadLine();
                _stdin = _proc.StandardInput.BaseStream;
            }
            catch (Exception e)
            {
                LastError = "Could not start FFmpeg: " + e.Message;
                UnityEngine.Debug.LogError("[ShortsCam] " + LastError);
                _proc = null;
                return;
            }
            Frames = 0;
            _prevCaptureRate = Time.captureFramerate;
            Time.captureFramerate = fps;
            StartCoroutine(CaptureLoop());
            UnityEngine.Debug.Log($"[ShortsCam] recording {width}x{height}@{fps} -> {_file} (F9 to stop)");
        }

        IEnumerator CaptureLoop()
        {
            var eof = new WaitForEndOfFrame();
            while (IsRecording)
            {
                yield return eof;
                if (!IsRecording) yield break;
                var prev = RenderTexture.active;
                RenderTexture.active = _rt;
                _tex.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);
                RenderTexture.active = prev;
                _tex.GetRawTextureData<byte>().CopyTo(_buf);
                try
                {
                    _stdin.Write(_buf, 0, _buf.Length);
                }
                catch (Exception e)
                {
                    LastError = "FFmpeg stopped: " + e.Message + " " + _err;
                    UnityEngine.Debug.LogError("[ShortsCam] " + LastError);
                    StopRecording();
                    yield break;
                }
                Frames++;
                if (Frames >= maxSeconds * fps) StopRecording();
            }
        }

        public void StopRecording()
        {
            if (!IsRecording) return;
            Time.captureFramerate = _prevCaptureRate;
            var proc = _proc;
            var file = _file;
            var frames = Frames;
            _proc = null;
            IsFinishing = true;
            try { _stdin.Flush(); _stdin.Close(); } catch (Exception) { /* ffmpeg already gone */ }
            // finalising the mp4 takes a moment: wait off the main thread
            System.Threading.Tasks.Task.Run(() =>
            {
                var ok = proc.WaitForExit(60000) && proc.ExitCode == 0;
                if (ok) LastFile = file;
                else LastError = "FFmpeg failed: " + _err;
                IsFinishing = false;
                UnityEngine.Debug.Log(ok ? $"[ShortsCam] saved {frames} frames ({frames / (float)fps:0.0} s) -> {file}"
                                         : "[ShortsCam] " + LastError);
            });
        }

        void OnDestroy()
        {
            StopRecording();
            if (_rt) { _rt.Release(); Destroy(_rt); }
            if (_tex) Destroy(_tex);
            if (Active == this) Active = null;
        }
    }
}
#endif
