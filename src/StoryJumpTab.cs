using System;
using System.Collections.Generic;
using System.Linq;
using Naninovel;
using UnityEngine;
using WitchTrials.Models;
using WitchTrials.Views;

namespace ManosabaSwitchPort;

/// <summary>
/// Full Story Jump / Scene & Line Navigator for the Debug Mod Menu ("Scenes" tab).
/// Dynamically indexes all 440 Naninovel scripts from SwitchAddressables.Manifest,
/// supports chapter/type/keyword filtering, live line scrubbing, #Label jumping,
/// and one-click jumping to Switch CutIn/Still highlights inside the current script.
/// </summary>
internal sealed class StoryJumpTab
{
    private static readonly (string Label, string GroupKey)[] GroupTabs =
    {
        ("Presets", "__PRESETS__"),
        ("1-1", "Act01_Chapter01"), ("1-2", "Act01_Chapter02"), ("1-3", "Act01_Chapter03"),
        ("1-4", "Act01_Chapter04"), ("1-5", "Act01_Chapter05"),
        ("2-1", "Act02_Chapter01"), ("2-2", "Act02_Chapter02"), ("2-3", "Act02_Chapter03"),
        ("2-4", "Act02_Chapter04"), ("2-5", "Act02_Chapter05"), ("2-6", "Act02_Chapter06"),
        ("Common", "Common"), ("System", "System"), ("Debug", "Debug"), ("All", "__ALL__"),
    };

    private static readonly string[] TypeFilters = { "All", "Adv", "Trial", "Bad" };

    private static readonly (string Label, string ScriptPath)[] ScenePresets =
    {
        ("Title Screen (System_Title)", "System/System_Title"),
        ("Bad End / OpenLoadUi (System_BadEnd)", "System/System_BadEnd"),
        ("Ch1 ExecutionButton (Act01_Ch01_Adv35)", "Act01_Chapter01/Act01_Chapter01_Adv35"),
        ("Ch1 Early CutinSmall (Act01_Ch01_Trial12)", "Act01_Chapter01/Act01_Chapter01_Trial12"),
        ("Ch2 Sherry CutinSmall (Act01_Ch02_Trial05)", "Act01_Chapter02/Act01_Chapter02_Trial05"),
        ("Ch3 Alisa CutinSmall (Act01_Ch03_Trial06)", "Act01_Chapter03/Act01_Chapter03_Trial06"),
        ("Still 730_1 (Act01_Ch03_Bad02)", "Act01_Chapter03/Act01_Chapter03_Bad02"),
        ("Stills 710_1..8 & 770_1 (Act01_Ch05_Adv07)", "Act01_Chapter05/Act01_Chapter05_Adv07"),
        ("Still 740_1 (Act01_Ch05_Bad02)", "Act01_Chapter05/Act01_Chapter05_Bad02"),
        ("Stills 750_1..2 (Act02_Ch03_Adv12)", "Act02_Chapter03/Act02_Chapter03_Adv12"),
        ("Still 750_2 (Act02_Ch04_Adv13)", "Act02_Chapter04/Act02_Chapter04_Adv13"),
        ("Still 720_1 (Act02_Ch04_Bad01)", "Act02_Chapter04/Act02_Chapter04_Bad01"),
        ("Still 760_1 (Act02_Ch04_Adv16)", "Act02_Chapter04/Act02_Chapter04_Adv16"),
        ("CutinW1 (Act02_Ch06_Trial01)", "Act02_Chapter06/Act02_Chapter06_Trial01"),
        ("CutinW2 (Act02_Ch06_Trial02)", "Act02_Chapter06/Act02_Chapter06_Trial02"),
        ("CutinW3 (Act02_Ch06_Trial06)", "Act02_Chapter06/Act02_Chapter06_Trial06"),
        ("CutinW4 (Act02_Ch06_Trial07)", "Act02_Chapter06/Act02_Chapter06_Trial07"),
        ("All CutinSmall + Voices (Act02_Ch06_Trial09)", "Act02_Chapter06/Act02_Chapter06_Trial09"),
    };

    private readonly Action _clearSpawned;
    private readonly Action<string> _setStatus;

    private bool _indexLoaded;
    private readonly List<string> _allScripts = new();
    private readonly Dictionary<string, List<string>> _scriptsByGroup = new(StringComparer.Ordinal);

    private int _selectedGroupIdx;
    private int _selectedTypeFilter;
    private string _searchQuery = "";
    private string _customScript = "Act01_Chapter01/Act01_Chapter01_Adv01";
    private string _lineInput = "1";
    private bool _showLandmarks = true;
    private bool _autoInitTrial = true;

    private string _lastInitTrialChapter = "";
    private (string TargetPath, int LineIndex, string ExpectedTrial00, string ChapterPrefix, float StartTime)? _pendingTrialJump;

    private string _cachedScriptPath = "";
    private readonly List<(string Label, int LineIndex)> _cachedLabels = new();
    private readonly List<(string Tag, int LineIndex)> _cachedHighlights = new();

    public StoryJumpTab(Action clearSpawned, Action<string> setStatus)
    {
        _clearSpawned = clearSpawned;
        _setStatus = setStatus;
    }

    public void Tick()
    {
        if (!_pendingTrialJump.HasValue) return;
        var pending = _pendingTrialJump.Value;

        // Safety timeout if TrialInit was interrupted manually
        if (Time.unscaledTime - pending.StartTime > 15f)
        {
            _pendingTrialJump = null;
            return;
        }

        try
        {
            var player = Engine.GetService<IScriptPlayer>();
            string curPath = player?.PlayedScript?.Path;
            if (string.Equals(curPath, pending.ExpectedTrial00, StringComparison.OrdinalIgnoreCase))
            {
                _pendingTrialJump = null;
                _lastInitTrialChapter = pending.ChapterPrefix;
                if (!string.Equals(pending.TargetPath, pending.ExpectedTrial00, StringComparison.OrdinalIgnoreCase) || pending.LineIndex > 0)
                {
                    if (pending.LineIndex > 0)
                        ScriptPlayerExtensions.LoadAndPlayAtLine(player, pending.TargetPath, pending.LineIndex, 0);
                    else
                        ScriptPlayerExtensions.LoadAndPlay(player, pending.TargetPath, 0);
                    _setStatus($"TrialInit done -> Jumped to {pending.TargetPath}!");
                    Plugin.Log.LogInfo($"[StoryJump] TrialInit finished -> redirected to {pending.TargetPath} (line={pending.LineIndex})");
                }
            }
        }
        catch (Exception ex)
        {
            _pendingTrialJump = null;
            Plugin.Log.LogWarning($"[StoryJump] Tick redirect warning: {ex.Message}");
        }
    }

    private void EnsureScriptIndex()
    {
        if (_indexLoaded) return;
        SwitchAddressables.Initialize(Plugin.PluginDir);
        if (SwitchAddressables.Manifest?.entries == null) return;

        const string prefix = "Naninovel/Scripts/";
        var seen = new HashSet<string>(StringComparer.Ordinal);
        foreach (var e in SwitchAddressables.Manifest.entries)
        {
            if (e.primaryKey == null || !e.primaryKey.StartsWith(prefix, StringComparison.Ordinal)) continue;
            string sp = e.primaryKey.Substring(prefix.Length);
            if (!seen.Add(sp)) continue;
            _allScripts.Add(sp);
            string grp = sp.Contains('/') ? sp.Substring(0, sp.IndexOf('/')) : "Other";
            if (!_scriptsByGroup.TryGetValue(grp, out var list))
            {
                list = new List<string>();
                _scriptsByGroup[grp] = list;
            }
            list.Add(sp);
        }
        _allScripts.Sort(CompareScriptPaths);
        foreach (var list in _scriptsByGroup.Values) list.Sort(CompareScriptPaths);
        _indexLoaded = true;
    }

    private static int CompareScriptPaths(string a, string b)
    {
        // Place *_TrialInit right before *_Trial00 inside the same chapter
        bool aInit = a.EndsWith("_TrialInit", StringComparison.Ordinal);
        bool bInit = b.EndsWith("_TrialInit", StringComparison.Ordinal);
        if (aInit != bInit)
        {
            string aKey = aInit ? a.Replace("_TrialInit", "_Trial00_") : a;
            string bKey = bInit ? b.Replace("_TrialInit", "_Trial00_") : b;
            int cmp = StringComparer.Ordinal.Compare(aKey, bKey);
            if (cmp == 0) return aInit ? -1 : 1;
            return cmp;
        }
        return StringComparer.Ordinal.Compare(a, b);
    }

    public void Draw()
    {
        EnsureScriptIndex();
        DrawCurrentPlaybackControls();
        DrawCustomJumpBar();
        DrawGroupAndFilterSelectors();
        DrawScriptList();
    }

    private void DrawCurrentPlaybackControls()
    {
        IScriptPlayer player = null;
        try { player = Engine.GetService<IScriptPlayer>(); } catch { }

        var curScript = player?.PlayedScript;
        string curPath = curScript != null ? curScript.Path : "(none)";
        int playedIdx = player != null ? player.PlayedIndex : 0;
        int totalCmds = player?.Playlist != null ? player.Playlist.Count : 0;
        int curLineNum = 0;
        try
        {
            if (player?.Playlist != null && playedIdx >= 0 && playedIdx < totalCmds)
                curLineNum = player.Playlist[playedIdx].PlaybackSpot.LineNumber;
        }
        catch { }

        GUILayout.Label($"<b>Now Playing:</b> {curPath}  (Cmd {playedIdx}/{totalCmds}, Line {curLineNum})");

        if (player != null && curScript != null)
        {
            GUILayout.BeginHorizontal();
            if (GUILayout.Button("<< -50")) ScrubPlaylist(player, playedIdx - 50);
            if (GUILayout.Button("< -10")) ScrubPlaylist(player, playedIdx - 10);
            if (GUILayout.Button("+10 >")) ScrubPlaylist(player, playedIdx + 10);
            if (GUILayout.Button("+50 >>")) ScrubPlaylist(player, playedIdx + 50);
            bool skipOn = player.SkipActive;
            GUI.backgroundColor = skipOn ? new Color(0.5f, 1f, 0.5f) : Color.white;
            if (GUILayout.Button(skipOn ? "Skip: ON" : "Skip: OFF"))
                player.SetSkipEnabled(!skipOn);
            GUI.backgroundColor = Color.white;
            GUILayout.EndHorizontal();

            GUILayout.BeginHorizontal();
            GUILayout.Label("Line:", GUILayout.Width(38));
            _lineInput = GUILayout.TextField(_lineInput, GUILayout.Width(70));
            if (GUILayout.Button("Jump Line", GUILayout.Width(85)))
            {
                if (int.TryParse(_lineInput.Trim(), out int lineNo) && lineNo >= 1)
                    JumpToCurrentLine(player, lineNo - 1);
                else
                    _setStatus("[ERR] Enter a positive 1-based line number.");
            }
            if (GUILayout.Button(_showLandmarks ? "Hide Labels" : "Show Labels", GUILayout.Width(95)))
                _showLandmarks = !_showLandmarks;
            if (GUILayout.Button("Clear Chars", GUILayout.Width(90)))
            {
                ClearAllCharacters();
                _setStatus("Cleared all character actors.");
            }
            GUILayout.EndHorizontal();

            GUILayout.BeginHorizontal();
            GUI.backgroundColor = _autoInitTrial ? new Color(0.5f, 1f, 0.5f) : Color.white;
            if (GUILayout.Button(_autoInitTrial ? "[ON] Auto TrialInit (fix 3D stand positions)" : "[OFF] Auto TrialInit"))
                _autoInitTrial = !_autoInitTrial;
            GUI.backgroundColor = Color.white;
            GUILayout.EndHorizontal();

            if (_showLandmarks)
            {
                RefreshLandmarksIfNeeded(curScript);
                if (_cachedLabels.Count > 0)
                {
                    GUILayout.Label($"<b>Labels in current script ({_cachedLabels.Count})</b>");
                    DrawPairGrid(_cachedLabels, 3, item => $"#{item.Label} (L{item.LineIndex + 1})", item => JumpToCurrentLine(player, item.LineIndex));
                }
                if (_cachedHighlights.Count > 0)
                {
                    GUILayout.Label($"<b>Switch Highlights in current script ({_cachedHighlights.Count})</b>");
                    DrawPairGrid(_cachedHighlights, 2, item => $"L{item.LineIndex + 1}: {item.Tag}", item => JumpToCurrentLine(player, Math.Max(0, item.LineIndex - 1)));
                }
            }
        }
    }

    private void DrawCustomJumpBar()
    {
        GUILayout.Label("<b>Direct Script + Line Jump</b>");
        GUILayout.BeginHorizontal();
        _customScript = GUILayout.TextField(_customScript);
        if (GUILayout.Button("Go", GUILayout.Width(48)))
            JumpToScript(_customScript, 0);
        if (GUILayout.Button("Go@Line", GUILayout.Width(70)))
        {
            int lineIdx = int.TryParse(_lineInput.Trim(), out int ln) && ln >= 1 ? ln - 1 : 0;
            JumpToScript(_customScript, lineIdx);
        }
        GUILayout.EndHorizontal();
    }

    private void DrawGroupAndFilterSelectors()
    {
        GUILayout.Label($"<b>Story Browser ({_allScripts.Count} scripts)</b>");
        // Chapter/group grid (8 cols x 2 rows)
        for (int i = 0; i < GroupTabs.Length; i += 8)
        {
            GUILayout.BeginHorizontal();
            for (int c = 0; c < 8 && i + c < GroupTabs.Length; c++)
            {
                int idx = i + c;
                GUI.backgroundColor = (_selectedGroupIdx == idx) ? new Color(0.4f, 0.8f, 1f) : Color.white;
                if (GUILayout.Button(GroupTabs[idx].Label))
                    _selectedGroupIdx = idx;
            }
            GUI.backgroundColor = Color.white;
            GUILayout.EndHorizontal();
        }

        // Sub-filter + Search row (for non-preset groups)
        if (_selectedGroupIdx != 0)
        {
            GUILayout.BeginHorizontal();
            for (int t = 0; t < TypeFilters.Length; t++)
            {
                GUI.backgroundColor = (_selectedTypeFilter == t) ? new Color(0.7f, 0.95f, 0.6f) : Color.white;
                if (GUILayout.Button(TypeFilters[t], GUILayout.Width(52)))
                    _selectedTypeFilter = t;
            }
            GUI.backgroundColor = Color.white;
            GUILayout.Label("Search:", GUILayout.Width(50));
            _searchQuery = GUILayout.TextField(_searchQuery);
            if (!string.IsNullOrEmpty(_searchQuery) && GUILayout.Button("X", GUILayout.Width(24)))
                _searchQuery = "";
            GUILayout.EndHorizontal();
        }
    }

    private void DrawScriptList()
    {
        string grpKey = GroupTabs[_selectedGroupIdx].GroupKey;
        if (grpKey == "__PRESETS__")
        {
            foreach (var (label, scriptPath) in ScenePresets)
            {
                if (GUILayout.Button(label))
                    JumpToScript(scriptPath, 0);
            }
            return;
        }

        IEnumerable<string> source = grpKey == "__ALL__"
            ? _allScripts
            : (_scriptsByGroup.TryGetValue(grpKey, out var list) ? list : Enumerable.Empty<string>());

        if (_selectedTypeFilter > 0)
        {
            string kind = TypeFilters[_selectedTypeFilter]; // Adv / Trial / Bad
            source = source.Where(s => s.IndexOf("_" + kind, StringComparison.OrdinalIgnoreCase) >= 0 ||
                                       s.IndexOf(kind, StringComparison.OrdinalIgnoreCase) >= 0);
        }

        string q = _searchQuery?.Trim() ?? "";
        if (q.Length > 0)
            source = source.Where(s => s.IndexOf(q, StringComparison.OrdinalIgnoreCase) >= 0);

        var filtered = source.ToList();
        if (filtered.Count == 0)
        {
            GUILayout.Label("(No matching scripts)");
            return;
        }

        bool isSingleChapter = grpKey.StartsWith("Act", StringComparison.Ordinal);
        int cols = isSingleChapter ? 4 : 2;
        DrawPairGrid(filtered, cols, sp => FormatShortScriptName(sp, isSingleChapter), sp =>
        {
            _customScript = sp;
            JumpToScript(sp, 0);
        });
    }

    private static string FormatShortScriptName(string scriptPath, bool stripChapterPrefix)
    {
        int slash = scriptPath.IndexOf('/');
        string file = slash >= 0 ? scriptPath.Substring(slash + 1) : scriptPath;
        if (stripChapterPrefix)
        {
            // "Act01_Chapter01_Adv07" -> "Adv07"
            int lastUs = file.LastIndexOf('_');
            if (lastUs >= 0 && lastUs + 1 < file.Length)
                return file.Substring(lastUs + 1);
        }
        return file;
    }

    private void RefreshLandmarksIfNeeded(Naninovel.Script script)
    {
        if (script == null) return;
        string path = script.Path ?? "";
        if (string.Equals(_cachedScriptPath, path, StringComparison.Ordinal)) return;

        _cachedScriptPath = path;
        _cachedLabels.Clear();
        _cachedHighlights.Clear();

        try
        {
            var lines = script.Lines;
            if (lines != null)
            {
                var ro = lines.Cast<Il2CppSystem.Collections.Generic.IReadOnlyList<ScriptLine>>();
                int lineCount = lines.Cast<Il2CppSystem.Collections.Generic.IReadOnlyCollection<ScriptLine>>().Count;
                for (int i = 0; i < lineCount; i++)
                {
                    var lbl = ro[i]?.TryCast<LabelScriptLine>();
                    if (lbl != null && !string.IsNullOrEmpty(lbl.LabelText))
                        _cachedLabels.Add((lbl.LabelText, lbl.LineIndex));
                }
            }

            var cmds = script.ExtractCommands();
            if (cmds != null)
            {
                for (int i = 0; i < cmds.Count; i++)
                {
                    var c = cmds[i];
                    if (c == null) continue;
                    string tag = ExtractSwitchHighlightTag(c);
                    if (tag != null)
                        _cachedHighlights.Add((tag, c.PlaybackSpot.LineIndex));
                }
            }
        }
        catch (Exception ex)
        {
            Plugin.Log.LogWarning($"[StoryJump] RefreshLandmarks warning: {ex.Message}");
        }
    }

    private static string ExtractSwitchHighlightTag(Command c)
    {
        try
        {
            if (c.TryCast<GigaCreation.NaninovelExtender.ExtendedSpawn.SpawnExtended>() is var se && se != null && se.Path != null && se.Path.HasValue)
            {
                string p = se.Path.Value ?? "";
                if (IsHighlightSpawn(p)) return p;
            }
            else if (c.TryCast<Naninovel.Commands.Spawn>() is var sp && sp != null && sp.Path != null && sp.Path.HasValue)
            {
                string p = sp.Path.Value ?? "";
                if (IsHighlightSpawn(p)) return p;
            }
            else if (c.TryCast<Naninovel.Commands.ModifyBackground>() is var mb && mb != null && mb.AppearanceAndTransition != null && mb.AppearanceAndTransition.HasValue)
            {
                string ap = mb.AppearanceAndTransition.Name ?? "";
                if (ap == "3_1" || ap.StartsWith("710_", StringComparison.Ordinal) || ap.StartsWith("720_", StringComparison.Ordinal) ||
                    ap.StartsWith("730_", StringComparison.Ordinal) || ap.StartsWith("740_", StringComparison.Ordinal) ||
                    ap.StartsWith("750_", StringComparison.Ordinal) || ap.StartsWith("760_", StringComparison.Ordinal) ||
                    ap.StartsWith("770_", StringComparison.Ordinal))
                    return $"Still:{ap}";
            }
        }
        catch { }
        return null;
    }

    private static bool IsHighlightSpawn(string path) =>
        path.StartsWith("CutinSmall_", StringComparison.OrdinalIgnoreCase) ||
        path.StartsWith("CutinW", StringComparison.OrdinalIgnoreCase) ||
        path.StartsWith("ObjectionCutIn_w", StringComparison.OrdinalIgnoreCase) ||
        path.StartsWith("TitleScreenEffect_", StringComparison.OrdinalIgnoreCase);

    private void ScrubPlaylist(IScriptPlayer player, int targetIndex)
    {
        try
        {
            int max = Math.Max(0, (player.Playlist?.Count ?? 1) - 1);
            int clamped = Mathf.Clamp(targetIndex, 0, max);
            player.Resume(new Il2CppSystem.Nullable<int>(clamped));
            _setStatus($"Jumped to playlist cmd {clamped}/{max}");
        }
        catch (Exception ex)
        {
            _setStatus($"[ERR] Scrub failed: {ex.Message}");
        }
    }

    private void JumpToCurrentLine(IScriptPlayer player, int lineIndex)
    {
        try
        {
            int maxLine = 0;
            if (player.PlayedScript?.Lines != null)
                maxLine = Math.Max(0, player.PlayedScript.Lines.Cast<Il2CppSystem.Collections.Generic.IReadOnlyCollection<ScriptLine>>().Count - 1);
            int clampedLine = Mathf.Clamp(lineIndex, 0, maxLine);
            ScriptPlayerExtensions.ResumeAtLine(player, clampedLine, 0);
            _setStatus($"Jumped to line {clampedLine + 1} in {player.PlayedScript?.Path}");
        }
        catch (Exception ex)
        {
            _setStatus($"[ERR] Line jump failed: {ex.Message}");
        }
    }

    public void JumpToScript(string scriptPath, int lineIndex = 0)
    {
        try
        {
            if (string.IsNullOrWhiteSpace(scriptPath)) return;
            string cleanPath = scriptPath.Trim();
            var player = Engine.GetService<IScriptPlayer>();
            if (player == null)
            {
                _setStatus("[ERR] Naninovel IScriptPlayer not initialized yet.");
                return;
            }

            _clearSpawned();
            _pendingTrialJump = null;

            // Always despawn any active TitleScreenEffect_1..3 (including when switching Title 1/2/3 via System_Title!)
            try
            {
                var spawnMgr = Engine.GetService<ISpawnManager>();
                if (spawnMgr != null)
                {
                    for (int i = 1; i <= 3; i++)
                    {
                        string tKey = $"TitleScreenEffect_{i}";
                        if (spawnMgr.IsSpawned(tKey)) spawnMgr.DestroySpawned(tKey);
                    }
                }
            }
            catch { }

            // Clean up Title UI and restore standard inputs when jumping from Title Screen into a story scene
            if (!cleanPath.EndsWith("System_Title", StringComparison.OrdinalIgnoreCase))
            {
                try { Engine.GetService<IUIManager>()?.GetUI("TitleUI")?.Hide(); } catch { }
                try
                {
                    var inputMgr = Engine.GetService<IInputManager>();
                    if (inputMgr != null)
                    {
                        inputMgr.ProcessInput = true;
                        foreach (var inp in new[] { "Continue", "Pause", "Skip", "ToggleSkip", "AutoPlay", "ShowBacklog", "Rollback" })
                        {
                            var s = inputMgr.GetSampler(inp);
                            if (s != null) s.Enabled = true;
                        }
                    }
                }
                catch { }
            }

            // Detect jumping into a chapter's TrialXX script: auto-run {chapter}_TrialInit first so 3D courtroom & all 13/14 stand positions are initialized!
            if (TryGetTrialChapterPrefix(cleanPath, out string chapterPrefix, out bool isTrialInit))
            {
                string curPath = player.PlayedScript?.Path ?? "";
                bool alreadyInChapterTrial = curPath.StartsWith($"{chapterPrefix}/{chapterPrefix}_Trial", StringComparison.OrdinalIgnoreCase)
                                             || string.Equals(_lastInitTrialChapter, chapterPrefix, StringComparison.OrdinalIgnoreCase);

                if (_autoInitTrial && !isTrialInit && !alreadyInChapterTrial)
                {
                    ClearAllCharacters();
                    string trialInitPath = $"{chapterPrefix}/{chapterPrefix}_TrialInit";
                    string trial00Path = $"{chapterPrefix}/{chapterPrefix}_Trial00";
                    _pendingTrialJump = (cleanPath, lineIndex, trial00Path, chapterPrefix, Time.unscaledTime);
                    ScriptPlayerExtensions.LoadAndPlay(player, trialInitPath, 0);
                    _setStatus($"Running {trialInitPath} -> {cleanPath}...");
                    Plugin.Log.LogInfo($"[StoryJump] Auto-running {trialInitPath} before {cleanPath} (lineIndex={lineIndex})");
                    return;
                }
                if (isTrialInit)
                {
                    ClearAllCharacters();
                    _lastInitTrialChapter = chapterPrefix;
                }
            }
            else
            {
                // Jumping to Adv/Bad/Common/System: clear lingering characters, exit 3D Trial Mode, and hide DebateUI
                _lastInitTrialChapter = "";
                ClearAllCharacters();
                try { Engine.GetService<IUIManager>()?.GetUI("DebateUI")?.Hide(); } catch { }
                try
                {
                    var wt = Engine.GetService<IWitchTrialsNaninovelManager>();
                    if (wt != null)
                    {
                        wt.ChangeDebateMode(false);
                        wt.ChangeTrialMode(false);
                    }
                }
                catch { }
            }

            if (lineIndex > 0)
                ScriptPlayerExtensions.LoadAndPlayAtLine(player, cleanPath, lineIndex, 0);
            else
                ScriptPlayerExtensions.LoadAndPlay(player, cleanPath, 0);

            _setStatus(lineIndex > 0 ? $"Jumping to {cleanPath} (Line {lineIndex + 1})..." : $"Jumping to {cleanPath}...");
            Plugin.Log.LogInfo($"[StoryJump] {cleanPath} (lineIndex={lineIndex})");
        }
        catch (Exception ex)
        {
            _setStatus($"[ERR] Jump failed: {ex.Message}");
            Plugin.Log.LogError($"[StoryJump] JumpToScript({scriptPath}) failed: {ex}");
        }
    }

    private static void ClearAllCharacters()
    {
        try
        {
            var cm = Engine.GetService<ICharacterManager>();
            cm?.Cast<IActorManager>()?.RemoveAllActors();
        }
        catch { }
    }

    private static bool TryGetTrialChapterPrefix(string scriptPath, out string chapterPrefix, out bool isTrialInit)
    {
        chapterPrefix = "";
        isTrialInit = false;
        int slash = scriptPath.IndexOf('/');
        if (slash <= 0) return false;
        string folder = scriptPath.Substring(0, slash);
        string file = scriptPath.Substring(slash + 1);
        if (!folder.StartsWith("Act", StringComparison.OrdinalIgnoreCase)) return false;
        if (!file.StartsWith(folder + "_Trial", StringComparison.OrdinalIgnoreCase)) return false;
        chapterPrefix = folder;
        isTrialInit = file.EndsWith("_TrialInit", StringComparison.OrdinalIgnoreCase);
        return true;
    }

    private static void DrawPairGrid<T>(IReadOnlyList<T> items, int cols, Func<T, string> labelFn, Action<T> onClick)
    {
        for (int i = 0; i < items.Count; i += cols)
        {
            GUILayout.BeginHorizontal();
            for (int c = 0; c < cols; c++)
            {
                int idx = i + c;
                if (idx < items.Count)
                {
                    if (GUILayout.Button(labelFn(items[idx])))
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
}
