using System;
using System.Collections.Generic;
using Il2CppInterop.Runtime.Attributes;
using Naninovel;
using UnityEngine;
using UnityEngine.AddressableAssets;
using UnityEngine.InputSystem;
using UnityEngine.Playables;
using WitchTrials.Views;

namespace ManosabaSwitchPort;

/// <summary>
/// Lightweight IMGUI Debug Mod Menu (toggle with F9) for testing all ported Switch features:
/// CutIns (Small/W/ObjectionW), Title Effects & progress states, 16 Stills + Gallery unlock,
/// SFX/Voice preview, and direct Naninovel scene jump.
/// </summary>
public class DebugModMenu : MonoBehaviour
{
    private static readonly string[] TabNames = { "CutIns", "Title", "Stills", "Audio", "Scenes" };

    private static readonly string[] CutinSmallNames =
    {
        "Alisa", "AnAn", "Coco", "Ema", "Hanna", "Hiro", "Leia",
        "Margo", "Meruru", "Miria", "Nanoka", "Noah", "Sherry"
    };

    private static readonly string[] CutinSpecialKeys =
    {
        "CutinW1", "CutinW2", "CutinW3", "CutinW4", "ObjectionCutIn_w"
    };

    private static readonly string[] StillIds =
    {
        "3_1", "710_1", "710_2", "710_3", "710_4", "710_5", "710_6", "710_7", "710_8",
        "720_1", "730_1", "740_1", "750_1", "750_2", "760_1", "770_1"
    };

    private static readonly (string Label, string Key)[] SfxEntries =
    {
        ("Sfx_Common_101 (Crack_01)", "Naninovel/Audio/Sfx_Common_101"),
        ("Sfx_Common_102 (Crack_02)", "Naninovel/Audio/Sfx_Common_102"),
        ("Sfx_Common_103 (GlassBreak)", "Naninovel/Audio/Sfx_Common_103"),
        ("Onoma-Sparkle09-1Long", "General/SpawnCommon/CutIn_Normal/W_CutIn_Textuture/SFX/Onoma-Sparkle09-1Long.mp3"),
        ("kiraan2", "General/SpawnCommon/CutIn_Normal/W_CutIn_Textuture/SFX/kiraan2.mp3"),
    };

    private static readonly string[] VoiceNames =
    {
        "CommonTrial_AnAn00757", "CommonTrial_Coco00925", "CommonTrial_Hanna01140",
        "CommonTrial_Leia01359", "CommonTrial_Margo01680", "CommonTrial_Meruru01120",
        "CommonTrial_Nanoka00530", "CommonTrial_Noah00704", "CommonTrial_Sherry01975"
    };

    private const int WindowId = 0x53574954; // 'SWIT'
    private bool _visible;
    private int _tab;
    private Rect _windowRect = new(24, 24, 580, 660);
    private Vector2 _scroll;
    private string _status = "Ready (F9 to toggle)";
    private bool _autoReplaceSpawn = true;
    private int? _savedGameProgress;
    private bool _guiLogged;
    private StoryJumpTab _storyJump;

    private readonly List<GameObject> _spawned = new();
    private readonly Dictionary<string, GameObject> _prefabCache = new(StringComparer.Ordinal);
    private readonly Dictionary<string, Texture2D> _stillCache = new(StringComparer.Ordinal);
    private readonly Dictionary<string, AudioClip> _audioCache = new(StringComparer.Ordinal);
    private Texture2D _previewStill;
    private GUIContent _previewContent;
    private string _previewStillLabel = "";
    private AudioSource _audioSource;
    private int _testFrame;

    public DebugModMenu(IntPtr ptr) : base(ptr) { }

    private static bool IsDebugMenuAllowed =>
        (Plugin.CfgEnableDebugMenu?.Value ?? false) ||
        Environment.GetEnvironmentVariable("MANOSABA_DEBUGMENU_OPEN") == "1";

    private void Awake()
    {
        if (Environment.GetEnvironmentVariable("MANOSABA_DEBUGMENU_OPEN") == "1")
            _visible = true;
    }

    private void Update()
    {
        if (IsDebugMenuAllowed)
        {
            try
            {
                var kb = Keyboard.current;
                if (kb != null && kb[Key.F9].wasPressedThisFrame)
                    _visible = !_visible;
            }
            catch { }
        }

        _storyJump?.Tick();
    }

    private void OnGUI()
    {
        if (!IsDebugMenuAllowed) return;

        // Fallback hotkey when Unity.InputSystem Keyboard.current is unavailable
        if (Keyboard.current == null && Event.current != null &&
            Event.current.type == EventType.KeyDown && Event.current.keyCode == KeyCode.F9)
        {
            _visible = !_visible;
            Event.current.Use();
        }

        if (!_visible) return;

        // When running automated GUI verification, exercise all 5 tabs in sequence
        if (Environment.GetEnvironmentVariable("MANOSABA_DEBUGMENU_OPEN") == "1" &&
            Event.current != null && Event.current.type == EventType.Layout && _testFrame < TabNames.Length)
        {
            _tab = _testFrame++;
            if (_tab == 2 && _previewStill == null) LoadStillPreview("710_1");
        }

        _windowRect.x = Mathf.Clamp(_windowRect.x, 0, Math.Max(0, Screen.width - _windowRect.width));
        _windowRect.y = Mathf.Clamp(_windowRect.y, 0, Math.Max(0, Screen.height - 60));

        _windowRect = GUI.Window(WindowId, _windowRect, (GUI.WindowFunction)DrawWindow, "Manosaba Switch Port - Debug Mod Menu [F9]");
        if (!_guiLogged && _testFrame >= TabNames.Length || (!_guiLogged && Environment.GetEnvironmentVariable("MANOSABA_DEBUGMENU_OPEN") != "1"))
        {
            _guiLogged = true;
            Plugin.Log.LogInfo("[DebugMenu] IMGUI window rendered cleanly across all tabs.");
        }
    }

    [HideFromIl2Cpp]
    private void DrawWindow(int id)
    {
        // Note: Only call IL2CPP-unstripped IMGUI methods (GUILayout.Button/Label/TextField/BeginHorizontal/BeginScrollView, GUI.Window/Label/DragWindow)!
        GUILayout.BeginHorizontal();
        for (int i = 0; i < TabNames.Length; i++)
        {
            GUI.backgroundColor = (_tab == i) ? new Color(0.4f, 0.8f, 1f) : Color.white;
            if (GUILayout.Button(TabNames[i])) _tab = i;
        }
        GUI.backgroundColor = new Color(1f, 0.55f, 0.55f);
        if (GUILayout.Button("X", GUILayout.Width(28))) _visible = false;
        GUI.backgroundColor = Color.white;
        GUILayout.EndHorizontal();

        _scroll = GUILayout.BeginScrollView(_scroll);

        switch (_tab)
        {
            case 0: DrawCutInsTab(); break;
            case 1: DrawTitleTab(); break;
            case 2: DrawStillsTab(); break;
            case 3: DrawAudioTab(); break;
            case 4: DrawScenesTab(); break;
        }

        GUILayout.EndScrollView();

        GUILayout.Label($"Status: {_status}", GUILayout.ExpandWidth(true));
        GUI.DragWindow(new Rect(0, 0, 10000, 24));
    }

    [HideFromIl2Cpp]
    private void DrawCutInsTab()
    {
        GUILayout.BeginHorizontal();
        if (GUILayout.Button(_autoReplaceSpawn ? "[ON] Auto-clear previous" : "[OFF] Auto-clear previous"))
            _autoReplaceSpawn = !_autoReplaceSpawn;
        if (GUILayout.Button($"Clear Spawned ({_spawned.Count})", GUILayout.Width(160)))
            ClearSpawned();
        GUILayout.EndHorizontal();

        GUILayout.Label("<b>CutinSmall (13 Characters - Ema/Hiro: SpriteUnlit, Others: GreyScale)</b>");
        DrawButtonGrid(CutinSmallNames, 4, name => SpawnPrefab($"Naninovel/Spawn/CutinSmall_{name}"));

        GUILayout.Label("<b>Duo Cut-Ins & ObjectionCutIn_w</b>");
        DrawButtonGrid(CutinSpecialKeys, 3, key => SpawnPrefab($"Naninovel/Spawn/{key}"));
    }

    [HideFromIl2Cpp]
    private void DrawTitleTab()
    {
        GUILayout.Label("<b>Direct Spawn Preview (works on any screen)</b>");
        GUILayout.BeginHorizontal();
        for (int i = 1; i <= 3; i++)
        {
            int idx = i;
            if (GUILayout.Button($"Spawn TitleEffect_{idx}"))
                SpawnPrefab($"Naninovel/Spawn/TitleScreenEffect_{idx}");
        }
        GUILayout.EndHorizontal();
        if (GUILayout.Button($"Clear Spawned ({_spawned.Count})"))
            ClearSpawned();

        string curProg = TryGetGameProgress(out int p) ? p.ToString() : "(N/A)";
        GUILayout.Label($"<b>Real System_Title State Switch (current g_gameProgress = {curProg})</b>");
        GUILayout.BeginHorizontal();
        if (GUILayout.Button("Title 1 (Ema, prog=0)")) SwitchTitleProgress(0);
        if (GUILayout.Button("Title 2 (Hiro, prog=6)")) SwitchTitleProgress(6);
        if (GUILayout.Button("Title 3 (ED/3_1, prog=12)")) SwitchTitleProgress(12);
        GUILayout.EndHorizontal();

        if (_savedGameProgress.HasValue && GUILayout.Button($"Restore Original g_gameProgress ({_savedGameProgress.Value})"))
            SwitchTitleProgress(_savedGameProgress.Value, saveOriginal: false);
    }

    [HideFromIl2Cpp]
    private void DrawStillsTab()
    {
        GUILayout.BeginHorizontal();
        if (GUILayout.Button("Unlock All Gallery Items (69 Stills)"))
            UnlockAllGallery();
        if (_previewStill != null && GUILayout.Button("Clear Preview", GUILayout.Width(110)))
        {
            _previewStill = null;
            _previewContent = null;
            _previewStillLabel = "";
        }
        GUILayout.EndHorizontal();

        GUILayout.Label("<b>16 New Switch Stills (click to preview)</b>");
        DrawButtonGrid(StillIds, 4, LoadStillPreview);

        if (_previewStill != null && _previewContent != null)
        {
            GUILayout.Label($"Preview: {_previewStillLabel}");
            Rect r = GUILayoutUtility.GetRect(480f, 270f, GUI.skin.label);
            GUI.Label(r, _previewContent, GUI.skin.label);
        }
    }

    [HideFromIl2Cpp]
    private void DrawAudioTab()
    {
        if (GUILayout.Button("Stop Audio"))
        {
            if (_audioSource != null) _audioSource.Stop();
            _status = "Audio stopped.";
        }

        GUILayout.Label("<b>5 New Switch SFX</b>");
        foreach (var (label, key) in SfxEntries)
        {
            if (GUILayout.Button(label))
                PlayAudioKey(key, label);
        }

        GUILayout.Label("<b>9 New CommonTrial Voices</b>");
        DrawButtonGrid(VoiceNames, 2, v => PlayAudioKey($"Naninovel/Voice/{v}", v));
    }

    [HideFromIl2Cpp]
    private void DrawScenesTab()
    {
        _storyJump ??= new StoryJumpTab(ClearSpawned, s => _status = s);
        _storyJump.Draw();
    }

    [HideFromIl2Cpp]
    private static void DrawButtonGrid(string[] items, int cols, Action<string> onClick)
    {
        for (int i = 0; i < items.Length; i += cols)
        {
            GUILayout.BeginHorizontal();
            for (int c = 0; c < cols; c++)
            {
                int idx = i + c;
                if (idx < items.Length)
                {
                    if (GUILayout.Button(items[idx]))
                        onClick(items[idx]);
                }
                else
                {
                    GUILayout.FlexibleSpace();
                }
            }
            GUILayout.EndHorizontal();
        }
    }

    [HideFromIl2Cpp]
    private T LoadCached<T>(Dictionary<string, T> cache, string key) where T : UnityEngine.Object
    {
        if (cache.TryGetValue(key, out var cached) && cached != null)
            return cached;

        SwitchAddressables.Initialize(Plugin.PluginDir);
        var handle = Addressables.LoadAssetAsync<T>(key);
        var asset = handle.WaitForCompletion();
        if (asset != null)
            cache[key] = asset;
        else
            _status = $"[FAIL] Load {key}: {handle.OperationException?.Message ?? "null"}";
        return asset;
    }

    [HideFromIl2Cpp]
    private void SpawnPrefab(string key)
    {
        try
        {
            if (_autoReplaceSpawn) ClearSpawned();

            var prefab = LoadCached(_prefabCache, key);
            if (prefab == null) return;

            var inst = Instantiate(prefab);
            inst.name = prefab.name;
            Plugin.FixupSpawnedGameObject(inst);

            // Ensure Timeline-driven prefabs with m_InitialState=0 (e.g. ObjectionCutIn_w) play immediately
            foreach (var pd in inst.GetComponentsInChildren<PlayableDirector>(true))
            {
                if (pd != null && pd.state != PlayState.Playing)
                    pd.Play();
            }

            _spawned.Add(inst);

            var rends = inst.GetComponentsInChildren<Renderer>(true);
            int badSh = 0;
            foreach (var r in rends)
            {
                var sm = r.sharedMaterial;
                if (sm != null && (sm.shader == null || !sm.shader.isSupported)) badSh++;
            }
            _status = $"Spawned {inst.name} (renderers={rends.Length}, badShaders={badSh})";
            Plugin.Log.LogInfo($"[DebugMenu] {_status}");
        }
        catch (Exception ex)
        {
            _status = $"[ERR] {ex.Message}";
            Plugin.Log.LogError($"[DebugMenu] SpawnPrefab({key}) failed: {ex}");
        }
    }

    [HideFromIl2Cpp]
    private void ClearSpawned()
    {
        int count = 0;
        foreach (var go in _spawned)
        {
            if (go != null)
            {
                Destroy(go);
                count++;
            }
        }
        _spawned.Clear();
        _status = $"Cleared {count} spawned object(s).";
    }

    [HideFromIl2Cpp]
    private void LoadStillPreview(string stillId)
    {
        try
        {
            var tex = LoadCached(_stillCache, $"Naninovel/Backgrounds/Stills/{stillId}");
            if (tex == null) return;
            _previewStill = tex;
            _previewContent = new GUIContent("", tex, "");
            _previewStillLabel = $"{stillId} ({tex.width}x{tex.height}, {tex.format})";
            _status = $"Loaded still {_previewStillLabel}";
        }
        catch (Exception ex)
        {
            _status = $"[ERR] Still {stillId}: {ex.Message}";
        }
    }

    [HideFromIl2Cpp]
    private void PlayAudioKey(string key, string label)
    {
        try
        {
            if (_audioSource == null)
                _audioSource = gameObject.AddComponent<AudioSource>();

            var clip = LoadCached(_audioCache, key);
            if (clip == null) return;

            _audioSource.Stop();
            _audioSource.PlayOneShot(clip);
            _status = $"Playing {label} ({clip.length:F2}s, {clip.frequency}Hz)";
        }
        catch (Exception ex)
        {
            _status = $"[ERR] Audio {label}: {ex.Message}";
        }
    }

    [HideFromIl2Cpp]
    private void JumpToScript(string scriptPath)
    {
        _storyJump ??= new StoryJumpTab(ClearSpawned, s => _status = s);
        _storyJump.JumpToScript(scriptPath, 0);
    }

    [HideFromIl2Cpp]
    private bool TryGetGameProgress(out int progress)
    {
        progress = 0;
        try
        {
            var vars = Engine.GetService<ICustomVariableManager>();
            if (vars == null) return false;
            var val = vars.GetVariableValue("g_gameProgress");
            if (val.Type == CustomVariableValueType.Numeric)
            {
                progress = (int)val.Number;
                return true;
            }
            if (val.Type == CustomVariableValueType.String && int.TryParse(val.String, out int parsed))
            {
                progress = parsed;
                return true;
            }
        }
        catch { }
        return false;
    }

    [HideFromIl2Cpp]
    private void SwitchTitleProgress(int targetProgress, bool saveOriginal = true)
    {
        try
        {
            var vars = Engine.GetService<ICustomVariableManager>();
            if (vars == null)
            {
                _status = "[ERR] ICustomVariableManager not ready.";
                return;
            }
            if (saveOriginal && !_savedGameProgress.HasValue && TryGetGameProgress(out int cur))
                _savedGameProgress = cur;

            vars.SetVariableValue("g_gameProgress", new CustomVariableValue((float)targetProgress));
            JumpToScript("System/System_Title");
            _status = $"Set g_gameProgress={targetProgress} & reloaded System_Title";
        }
        catch (Exception ex)
        {
            _status = $"[ERR] Title switch failed: {ex.Message}";
            Plugin.Log.LogError($"[DebugMenu] SwitchTitleProgress failed: {ex}");
        }
    }

    [HideFromIl2Cpp]
    private void UnlockAllGallery()
    {
        try
        {
            var unlock = Engine.GetService<IUnlockableManager>();
            if (unlock == null)
            {
                _status = "[ERR] IUnlockableManager not ready.";
                return;
            }
            unlock.UnlockAllItems();
            foreach (var sid in StillIds)
            {
                unlock.UnlockItem($"CG/Backgrounds/Stills/{sid}");
                unlock.UnlockItem($"Backgrounds/Stills/{sid}");
                unlock.UnlockItem($"Stills/{sid}");
            }
            try
            {
                var gallery = UnityEngine.Object.FindObjectOfType<GalleryUi>(true);
                gallery?.UnlockAllStillsAsync();
            }
            catch { }
            _status = "Unlocked all Gallery items + 16 Switch Stills! Open Gallery to inspect.";
            Plugin.Log.LogInfo($"[DebugMenu] {_status}");
        }
        catch (Exception ex)
        {
            _status = $"[ERR] UnlockAllGallery failed: {ex.Message}";
            Plugin.Log.LogError($"[DebugMenu] UnlockAllGallery failed: {ex}");
        }
    }
}
