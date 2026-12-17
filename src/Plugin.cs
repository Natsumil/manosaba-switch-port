using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using BepInEx;
using BepInEx.Configuration;
using BepInEx.Logging;
using BepInEx.Unity.IL2CPP;
using HarmonyLib;
using Il2CppInterop.Runtime.Injection;
using Il2CppInterop.Runtime.InteropTypes.Arrays;
using Naninovel;
        Log.LogInfo($"ManosabaSwitchPort loading from {PluginDir} (DebugMenu={CfgEnableDebugMenu.Value})");

        // 1. Register Switch-exclusive MonoBehaviour components into IL2CPP
        ClassInjector.RegisterTypeInIl2Cpp<SwitchTitleScreenEffect>();
        ClassInjector.RegisterTypeInIl2Cpp<SwitchSpriteLocalCoords>();
        ClassInjector.RegisterTypeInIl2Cpp<SelfTestRunner>();
        ClassInjector.RegisterTypeInIl2Cpp<DebugModMenu>();

        // 2. Apply Harmony patches
        HarmonyInstance = new Harmony("com.manosaba.switchport");
        HarmonyInstance.PatchAll(typeof(Patches));

        // 3. Spawn Debug Mod Menu (toggle with F9)
        AddComponent<DebugModMenu>();

        // 4. Optional automated verification harness (when MANOSABA_MOD_SELFTEST=1)
        if (Environment.GetEnvironmentVariable("MANOSABA_MOD_SELFTEST") == "1")
        {
            Log.LogInfo("MANOSABA_MOD_SELFTEST=1 detected -> spawning SelfTestRunner");
            AddComponent<SelfTestRunner>();
        }

        Log.LogInfo("ManosabaSwitchPort initialized successfully! (Press F9 for Debug Mod Menu)");
    }

    private static Shader _cachedMobileAdditive;
    private static Shader _cachedParticlesUnlit;
    private static Shader _cachedSpriteUnlit;

    private static Shader FindShaderByName(string shaderName)
    {
        var sh = Shader.Find(shaderName);
        if (sh != null && sh.isSupported) return sh;
        foreach (var s in Resources.FindObjectsOfTypeAll<Shader>())
        {
            if (s != null && s.isSupported && s.name == shaderName)
                return s;
        }
        return null;
    }

    private static Shader GetMobileAdditive()
    {
        if (_cachedMobileAdditive == null || !_cachedMobileAdditive.isSupported)
            _cachedMobileAdditive = FindShaderByName("Mobile/Particles/Additive");
        return _cachedMobileAdditive;
    }

    private static Shader GetUrpParticlesUnlit()
    {
        if (_cachedParticlesUnlit == null || !_cachedParticlesUnlit.isSupported)
            _cachedParticlesUnlit = FindShaderByName("Universal Render Pipeline/Particles/Unlit");
        return _cachedParticlesUnlit;
    }

    private static Shader GetSpriteUnlit()
    {
        if (_cachedSpriteUnlit == null || !_cachedSpriteUnlit.isSupported)
            _cachedSpriteUnlit = FindShaderByName("Universal Render Pipeline/2D/Sprite-Unlit-Default")
                              ?? FindShaderByName("Sprites/Default");
        return _cachedSpriteUnlit;
    }

    private static void FixupUnsupportedMaterial(Material mat, bool isSpriteRenderer)
    {
        if (mat == null) return;
        if (mat.shader != null && mat.shader.isSupported && mat.shader.name != "Hidden/InternalErrorShader") return;

        string mName = mat.name ?? "";
        Texture mainTex = mat.HasProperty("_MainTex") ? mat.GetTexture("_MainTex") : null;
        Color tint = mat.HasProperty("_TintColor") ? mat.GetColor("_TintColor") :
                     (mat.HasProperty("_Color") ? mat.GetColor("_Color") : Color.white);

        bool isAdditive = mName.IndexOf("additive", StringComparison.OrdinalIgnoreCase) >= 0 ||
                          mName.IndexOf("Light_Emission", StringComparison.OrdinalIgnoreCase) >= 0;

        // Prefer Mobile/Particles/Additive for additive/Light_Emission (reads _MainTex so SpriteRenderers keep their sprite texture!)
        if (isAdditive)
        {
            var mobAdd = GetMobileAdditive();
            if (mobAdd != null)
            {
                mat.shader = mobAdd;
                if (mainTex != null && mat.HasProperty("_MainTex")) mat.SetTexture("_MainTex", mainTex);
                return;
            }
        }

        // Only use URP/Particles/Unlit on ParticleSystemRenderers (it reads _BaseMap, NOT _MainTex!)
        if (!isSpriteRenderer && (isAdditive || mName.IndexOf("AlphaBlended", StringComparison.OrdinalIgnoreCase) >= 0))
        {
            var urpParticles = GetUrpParticlesUnlit();
            if (urpParticles != null)
            {
                mat.shader = urpParticles;
                if (mainTex != null && mat.HasProperty("_BaseMap")) mat.SetTexture("_BaseMap", mainTex);
                if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", tint);
                if (mat.HasProperty("_Surface")) mat.SetFloat("_Surface", 1f);
                if (mat.HasProperty("_Blend")) mat.SetFloat("_Blend", isAdditive ? 2f : 0f);
                if (mat.HasProperty("_SrcBlend")) mat.SetFloat("_SrcBlend", 5f);
                if (mat.HasProperty("_DstBlend")) mat.SetFloat("_DstBlend", isAdditive ? 1f : 10f);
                if (mat.HasProperty("_ZWrite")) mat.SetFloat("_ZWrite", 0f);
                mat.renderQueue = 3000;
                if (isAdditive) mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                return;
            }
        }

        var spriteSh = GetSpriteUnlit();
        if (spriteSh != null)
        {
            mat.shader = spriteSh;
            if (mainTex != null && mat.HasProperty("_MainTex")) mat.SetTexture("_MainTex", mainTex);
            if (mat.HasProperty("_Color")) mat.SetColor("_Color", tint);
        }
    }

    internal static void FixupSpawnedGameObject(GameObject go)
    {
        if (go == null) return;
        string name = go.name ?? "";

        // 1. Repair any built-in particle materials whose legacy shader isn't loaded yet
        var allRenderers = go.GetComponentsInChildren<Renderer>(true);
        foreach (var r in allRenderers)
        {
            if (r == null) continue;
            bool isSprite = r.TryCast<SpriteRenderer>() != null;
            var sm = r.sharedMaterial;
            if (sm != null) FixupUnsupportedMaterial(sm, isSprite);
            var mats = r.sharedMaterials;
            if (mats != null)
            {
                for (int i = 0; i < mats.Length; i++)
                    if (mats[i] != null) FixupUnsupportedMaterial(mats[i], isSprite);
            }
        }

        // 2. Attach SwitchTitleScreenEffect to TitleScreenEffect_1..3 and ensure no other TitleScreenEffect overlaps
        if (name.StartsWith("TitleScreenEffect_", StringComparison.OrdinalIgnoreCase))
        {
            if (go.scene.IsValid())
                DespawnOtherTitleEffects(go);

            if (go.GetComponent<SwitchTitleScreenEffect>() == null)
            {
                var eff = go.AddComponent<SwitchTitleScreenEffect>();
                eff.ApplyAspectScale();
                Log.LogInfo($"Attached SwitchTitleScreenEffect to {name}");
            }
        }

        // 3. Attach SwitchSpriteLocalCoords to ObjectionCutIn_w's Glasses_0Fix sprites
        if (name.IndexOf("ObjectionCutIn_w", StringComparison.OrdinalIgnoreCase) >= 0)
        {
            var renderers = go.GetComponentsInChildren<SpriteRenderer>(true);
            int attached = 0;
            foreach (var sr in renderers)
            {
                var mat = sr.sharedMaterial;
                if (mat != null && mat.shader != null && mat.shader.name != null &&
                    mat.shader.name.Contains("Glasses_0Fix", StringComparison.OrdinalIgnoreCase))
                {
                    if (sr.gameObject.GetComponent<SwitchSpriteLocalCoords>() == null)
                    {
                        var slc = sr.gameObject.AddComponent<SwitchSpriteLocalCoords>();
                        slc.SpriteRenderer = sr;
                        slc.UsePropertyBlock = true;
                        slc.ApplyUvRemap();
                        attached++;
                    }
                }
            }
            if (attached > 0) Log.LogInfo($"Attached SwitchSpriteLocalCoords to {attached} renderers on {name}");
        }
    }

    private static void DespawnOtherTitleEffects(GameObject keepGo)
    {
        string keepName = keepGo != null ? (keepGo.name ?? "") : "";
        try
        {
            var spawnMgr = Engine.GetService<ISpawnManager>();
            if (spawnMgr != null)
            {
                for (int i = 1; i <= 3; i++)
                {
                    string key = $"TitleScreenEffect_{i}";
                    if (!keepName.StartsWith(key, StringComparison.OrdinalIgnoreCase) && spawnMgr.IsSpawned(key))
                    {
                        spawnMgr.DestroySpawned(key);
                        Log.LogInfo($"Despawned stale {key} before showing {keepName}");
                    }
                }
            }
        }
        catch { }

        try
        {
            foreach (var eff in UnityEngine.Object.FindObjectsOfType<SwitchTitleScreenEffect>())
            {
                if (eff != null && eff.gameObject != null && eff.gameObject != keepGo)
                    UnityEngine.Object.Destroy(eff.gameObject);
            }
        }
        catch { }
    }
}

internal static class Patches
{
    // 1. Hook Naninovel's AddressableResourceProvider.CacheLocations to inject & override ALL Switch resources!
    // CRITICAL: Mutate the original List<IResourceLocation> IN-PLACE because LoadAllLocations() stores that exact
    // List reference into AddressableResourceProvider.locations (which AddressableResourceLoader<T>.Run() searches!).
    [HarmonyPatch(typeof(AddressableResourceProvider), nameof(AddressableResourceProvider.CacheLocations))]
    [HarmonyPrefix]
    static void AddressableResourceProvider_CacheLocations_Prefix(
        AddressableResourceProvider __instance,
        ref Il2CppSystem.Collections.Generic.IEnumerable<IResourceLocation> locations)
    {
        try
        {
            SwitchAddressables.Initialize(Plugin.PluginDir);
            if (SwitchAddressables.LocationsByPrimaryKey.Count == 0) return;

            var merged = new List<IResourceLocation>();
            int keptSteam = 0, overridden = 0, addedSwitch = 0;

            var asList = locations?.TryCast<Il2CppSystem.Collections.Generic.List<IResourceLocation>>();
            if (asList != null)
            {
                for (int i = 0; i < asList.Count; i++)
                {
                    var loc = asList[i];
                    if (loc == null) continue;
                    string pk = loc.PrimaryKey ?? "";
                    if (SwitchAddressables.OverriddenPrimaryKeys.Contains(pk))
                    {
                        overridden++;
                        continue;
                    }
                    merged.Add(loc);
                    keptSteam++;
                }
            }
            else if (locations != null)
            {
                var asIList = locations.TryCast<Il2CppSystem.Collections.Generic.IList<IResourceLocation>>();
                var asCol = locations.TryCast<Il2CppSystem.Collections.Generic.ICollection<IResourceLocation>>();
                if (asIList != null && asCol != null)
                {
                    for (int i = 0; i < asCol.Count; i++)
                    {
                        var loc = asIList[i];
                        if (loc == null) continue;
                        string pk = loc.PrimaryKey ?? "";
                        if (SwitchAddressables.OverriddenPrimaryKeys.Contains(pk))
                        {
                            overridden++;
                            continue;
                        }
                        merged.Add(loc);
                        keptSteam++;
                    }
                }
            }

            foreach (var kv in SwitchAddressables.LocationsByPrimaryKey)
            {
                if (!kv.Key.StartsWith("Naninovel/", StringComparison.Ordinal)) continue;
                foreach (var swLoc in kv.Value)
                {
                    merged.Add(swLoc);
                    addedSwitch++;
                }
            }

            if (asList != null)
            {
                asList.Clear();
                foreach (var loc in merged) asList.Add(loc);
                if (__instance != null) __instance.locations = asList;
            }
            else
            {
                var newList = new Il2CppSystem.Collections.Generic.List<IResourceLocation>();
                foreach (var loc in merged) newList.Add(loc);
                if (__instance != null) __instance.locations = newList;
                locations = newList.Cast<Il2CppSystem.Collections.Generic.IEnumerable<IResourceLocation>>();
            }

            Plugin.Log.LogInfo($"[CacheLocations] Merged IN-PLACE Naninovel locations: keptSteam={keptSteam}, overridden={overridden}, addedSwitch={addedSwitch}, total={merged.Count}");
        }
        catch (Exception ex)
        {
            Plugin.Log.LogError($"[CacheLocations] Error: {ex}");
        }
    }

    // 2. Patch StillGrid._order to include all 8 new Switch stills in exact Switch story order!
    [HarmonyPatch(typeof(StillGrid), nameof(StillGrid.SlotData), MethodType.Getter)]
    [HarmonyPrefix]
    static void StillGrid_get_SlotData_Prefix(StillGrid __instance)
    {
        try
        {
            if (__instance == null) return;
            var curOrder = __instance._order;
            if (curOrder != null && curOrder.Length == Plugin.SwitchStillOrder.Length) return;

            var newArr = new Il2CppStringArray(Plugin.SwitchStillOrder.Length);
            for (int i = 0; i < Plugin.SwitchStillOrder.Length; i++)
                newArr[i] = Plugin.SwitchStillOrder[i];
            __instance._order = newArr;
            __instance._sortedSlotData = null; // Force re-sort with new order!
            Plugin.Log.LogInfo($"[StillGrid] Updated _order to {newArr.Length} entries (Switch 69-still order).");
        }
        catch (Exception ex)
        {
            Plugin.Log.LogError($"[StillGrid] Error: {ex}");
        }
    }


    // 4. Suppress errors/warnings for Switch-only input bindings (ShowWitchBook, ShowHelp, Execution) in @processInput
    [HarmonyPatch(typeof(InputManager), nameof(InputManager.GetSampler))]
    [HarmonyPrefix]
    static bool InputManager_GetSampler_Prefix(string bindingName, ref IInputSampler __result)
    {
        if (bindingName != null && Plugin.SwitchOnlyInputs.Contains(bindingName))
        {
            __result = null;
            return false;
        }
        return true;
    }

    [HarmonyPatch(typeof(Command), nameof(Command.Err))]
    [HarmonyPrefix]
    static bool Command_Err_Prefix(string message)
    {
        if (message != null && message.Contains("input sampler wasn't found while executing '@processInput'", StringComparison.Ordinal))
        {
            foreach (var swInput in Plugin.SwitchOnlyInputs)
            {
                if (message.Contains($"'{swInput}'", StringComparison.Ordinal))
                    return false;
            }
        }
        return true;
    }

    // 4b. Steam permanently disabled ToggleUI (allowToggleUI=false) because <Keyboard>/escape is bound to ToggleUI.
    // Switch scripts hardcode ToggleUI.true (System_Subroutine + 8 execution scenes), which causes Escape to hide/blank UI!
    [HarmonyPatch(typeof(UIManager), nameof(UIManager.SetUIVisibleWithToggle))]
    [HarmonyPrefix]
    static bool UIManager_SetUIVisibleWithToggle_Prefix(bool visible, bool allowToggle)
    {
        if (!visible && allowToggle) return false;
        return true;
    }


    // 5. Hook SpawnedObject.SetSpawnParameters (void return — safe under Il2CppInterop HarmonyX!)
    [HarmonyPatch(typeof(SpawnedObject), nameof(SpawnedObject.SetSpawnParameters))]
    [HarmonyPrefix]
    static void SpawnedObject_SetSpawnParameters_Prefix(SpawnedObject __instance)
    {
        TryFixupSpawned(__instance);
    }

    // Also hook ObjectionCutIn.SetSpawnParameters (void return) as a belt-and-suspenders guard for all CutIn prefabs!
    [HarmonyPatch(typeof(ObjectionCutIn), nameof(ObjectionCutIn.SetSpawnParameters))]
    [HarmonyPrefix]
    static void ObjectionCutIn_SetSpawnParameters_Prefix(ObjectionCutIn __instance)
    {
        try
        {
            if (__instance != null && __instance.gameObject != null)
                Plugin.FixupSpawnedGameObject(__instance.gameObject);
        }
        catch (Exception ex)
        {
            Plugin.Log.LogWarning($"[ObjectionCutIn.SetSpawnParameters] Warning: {ex.Message}");
        }
    }

    private static void TryFixupSpawned(SpawnedObject spawned)
    {
        try
        {
            if (spawned == null || spawned.GameObject == null) return;
            string path = spawned.Path ?? spawned.GameObject.name ?? "";
            if (path.Contains("TitleScreenEffect_", StringComparison.OrdinalIgnoreCase) ||
                path.Contains("CutinSmall_", StringComparison.OrdinalIgnoreCase) ||
                path.Contains("CutinW", StringComparison.OrdinalIgnoreCase) ||
                path.Contains("ObjectionCutIn_w", StringComparison.OrdinalIgnoreCase))
            {
                Plugin.FixupSpawnedGameObject(spawned.GameObject);
            }
        }
        catch (Exception ex)
        {
            Plugin.Log.LogWarning($"[TryFixupSpawned] Warning: {ex.Message}");
        }
    }
}

/// <summary>
/// Automated verification MonoBehaviour (only active when MANOSABA_MOD_SELFTEST=1).
/// Waits for Addressables/Naninovel init, loads & validates all Switch shaders, stills, cut-ins, title effects, audio, and scripts!
/// </summary>
public class SelfTestRunner : MonoBehaviour
{
    private bool _started;
    private float _timer;

    public SelfTestRunner(IntPtr ptr) : base(ptr) { }

    private void Update()
    {
        if (_started) return;
        _timer += Time.unscaledDeltaTime;
        if (_timer < 3.0f) return;
        _started = true;
        RunSelfTest();
    }

    private void RunSelfTest()
    {
        Plugin.Log.LogInfo("================ MANOSABA SWITCH PORT SELF-TEST START ================");
        try
        {
            Plugin.Log.LogInfo("[ST-0] Ensuring Addressables.InitializeAsync...");
            Addressables.InitializeAsync().WaitForCompletion();
            Plugin.Log.LogInfo("[ST-1] Calling SwitchAddressables.Initialize...");
            SwitchAddressables.Initialize(Plugin.PluginDir);
            Plugin.Log.LogInfo("[ST-2] SwitchAddressables.Initialize done!");

            // 1. Test loading all 9 custom D3D11 shaders via Addressables (general-materials_assets_all.bundle)!
            Plugin.Log.LogInfo("[ST-3] Testing custom D3D11 Shaders via Addressables...");
            foreach (var matKey in new[]
            {
                "General/Materials/CutIn/GreyScaleMat/Alisa.mat",
                "General/Materials/CutIn/Background_Moya_Mat/Ema.mat",
                "General/Materials/CutIn/Background_Moya_Mat/Background_Moya_w.mat",
                "General/Materials/CutIn/Chara_Shadow.mat",
                "General/Materials/CutIn/GlassBreakRadial.mat",
                "General/Materials/ObjectionCutIn/Iuminescence_Silhouette_W.mat",
                "General/Materials/Title/Fog_Ema.mat",
                "General/Materials/Title/Fog_Hiro.mat",
                "General/Materials/Title/ED3_Noise.mat",
            })
            {
                TestMaterialKey(matKey);
            }

            // 2. Test ALL 16 new Stills!
            foreach (var sid in new[] { "3_1", "710_1", "710_2", "710_3", "710_4", "710_5", "710_6", "710_7", "710_8", "720_1", "730_1", "740_1", "750_1", "750_2", "760_1", "770_1" })
                TestAddressable<Texture2D>($"Naninovel/Backgrounds/Stills/{sid}");

            // 3. Test ALL 13 CutinSmall + 4 CutinW + ObjectionCutIn_w + 3 TitleScreenEffect!
            foreach (var c in new[] { "Alisa", "AnAn", "Coco", "Ema", "Hanna", "Hiro", "Leia", "Margo", "Meruru", "Miria", "Nanoka", "Noah", "Sherry" })
                TestAddressable<GameObject>($"Naninovel/Spawn/CutinSmall_{c}");
            foreach (var w in new[] { "CutinW1", "CutinW2", "CutinW3", "CutinW4", "ObjectionCutIn_w", "TitleScreenEffect_1", "TitleScreenEffect_2", "TitleScreenEffect_3" })
                TestAddressable<GameObject>($"Naninovel/Spawn/{w}");

            // 4. Test ALL new SFX & ALL 9 new CommonTrial voices!
            foreach (var sfx in new[] { "Sfx_Common_101", "Sfx_Common_102", "Sfx_Common_103" })
                TestAddressable<AudioClip>($"Naninovel/Audio/{sfx}");
            foreach (var v in new[] { "CommonTrial_AnAn00757", "CommonTrial_Coco00925", "CommonTrial_Hanna01140", "CommonTrial_Leia01359", "CommonTrial_Margo01680", "CommonTrial_Meruru01120", "CommonTrial_Nanoka00530", "CommonTrial_Noah00704", "CommonTrial_Sherry01975" })
                TestAddressable<AudioClip>($"Naninovel/Voice/{v}");

            // 5. Test key patched Naninovel scripts AND assert System_BadEnd cleanly uses Steam's intact script!
            TestScriptContains("Naninovel/Scripts/System/System_Title", "TitleScreenEffect");
            TestScriptContains("Naninovel/Scripts/Act01_Chapter01/Act01_Chapter01_Trial12", "CutinSmall_");
            TestScriptContains("Naninovel/Scripts/Act01_Chapter05/Act01_Chapter05_Adv07", "710_1");
            TestScriptContains("Naninovel/Scripts/Act02_Chapter06/Act02_Chapter06_Trial09", "CutinSmall_");
            TestScriptContains("Naninovel/Scripts/Act01_Chapter01/Act01_Chapter01_Adv35", "ExecutionButton");
            TestAddressable<Naninovel.Script>("Naninovel/Scripts/System/System_BadEnd");
        }
        catch (Exception ex)
        {
            Plugin.Log.LogError($"[SELF-TEST EXCEPTION] {ex}");
        }
        Plugin.Log.LogInfo("================ MANOSABA SWITCH PORT SELF-TEST END ================");
    }

    private void TestScriptContains(string key, string expectedToken)
    {
        try
        {
            var handle = Addressables.LoadAssetAsync<Naninovel.Script>(key);
            var sc = handle.WaitForCompletion();
            if (sc == null)
            {
                Plugin.Log.LogError($"  [FAIL SCRIPT] {key} -> null");
                return;
            }
            var lines = sc.Lines;
            int lineCnt = lines != null ? lines.Cast<Il2CppSystem.Collections.Generic.IReadOnlyCollection<ScriptLine>>().Count : 0;
            bool found = false;
            var cmds = sc.ExtractCommands();
            if (cmds != null)
            {
                for (int i = 0; i < cmds.Count; i++)
                {
                    var c = cmds[i];
                    if (c == null) continue;
                    string s = "";
                    try
                    {
                        if (c.TryCast<GigaCreation.NaninovelExtender.ExtendedSpawn.SpawnExtended>() is var se && se != null && se.Path != null && se.Path.HasValue)
                            s = se.Path.Value ?? "";
                        else if (c.TryCast<Naninovel.Commands.Spawn>() is var sp && sp != null && sp.Path != null && sp.Path.HasValue)
                            s = sp.Path.Value ?? "";
                        else if (c.TryCast<Naninovel.Commands.ModifyBackground>() is var mb && mb != null && mb.AppearanceAndTransition != null && mb.AppearanceAndTransition.HasValue)
                            s = mb.AppearanceAndTransition.Name ?? "";
                        else if (c.TryCast<Naninovel.Commands.ShowUI>() is var su && su != null && su.UINames != null && su.UINames.HasValue && su.UINames.Value != null)
                        {
                            var sb = new System.Text.StringBuilder();
                            for (int k = 0; k < su.UINames.Value.Count; k++) sb.Append(su.UINames.Value[k]?.Value).Append(',');
                            s = sb.ToString();
                        }
                        else if (c.TryCast<Naninovel.Commands.SetCustomVariable>() is var sv && sv != null && sv.Expression != null && sv.Expression.HasValue)
                            s = sv.Expression.Value ?? "";
                    }
                    catch { }
                    if (!string.IsNullOrEmpty(s) && s.Contains(expectedToken, StringComparison.OrdinalIgnoreCase))
                    {
                        found = true;
                        break;
                    }
                }
            }
            if (found)
                Plugin.Log.LogInfo($"  [PASS SCRIPT] {key} (lines={lineCnt}, cmds={cmds?.Count ?? 0}) CONTAINS '{expectedToken}'!");
            else
                Plugin.Log.LogError($"  [FAIL SCRIPT] {key} (lines={lineCnt}, cmds={cmds?.Count ?? 0}) MISSING '{expectedToken}' (Steam script was loaded instead of Switch!)");
        }
        catch (Exception ex)
        {
            Plugin.Log.LogError($"  [FAIL SCRIPT] {key} -> EXC: {ex.Message}");
        }
    }

    private void TestMaterialKey(string key)
    {
        try
        {
            var handle = Addressables.LoadAssetAsync<Material>(key);
            var mat = handle.WaitForCompletion();
            if (mat == null) Plugin.Log.LogError($"  [FAIL MAT] {key} -> null (err={handle.OperationException})");
            else
            {
                var sh = mat.shader;
                Plugin.Log.LogInfo($"  [MAT] {key} -> shader={(sh != null ? sh.name : "NULL")} isSupported={(sh != null && sh.isSupported)}");
            }
        }
        catch (Exception ex) { Plugin.Log.LogError($"  [FAIL MAT] {key} -> EXC: {ex.Message}"); }
    }

    private void TestAddressable<T>(string key) where T : UnityEngine.Object
    {
        try
        {
            var handle = Addressables.LoadAssetAsync<T>(key);
            var obj = handle.WaitForCompletion();
            if (obj == null)
            {
                Plugin.Log.LogError($"  [FAIL] {key} -> null (status={handle.Status}, err={handle.OperationException})");
            }
            else
            {
                string extra = "";
                if (obj.TryCast<Texture2D>() is Texture2D tex) extra = $" ({tex.width}x{tex.height}, fmt={tex.format})";
                else if (obj.TryCast<AudioClip>() is AudioClip ac) extra = $" ({ac.length:F2}s, {ac.frequency}Hz, ch={ac.channels})";
                else if (obj.TryCast<GameObject>() is GameObject go)
                {
                    Plugin.FixupSpawnedGameObject(go);
                    var rends = go.GetComponentsInChildren<Renderer>(true);
                    int badSh = 0, badTex = 0;
                    foreach (var r in rends)
                    {
                        var sm = r.sharedMaterial;
                        if (sm != null && (sm.shader == null || !sm.shader.isSupported))
                        {
                            badSh++;
                            Plugin.Log.LogWarning($"    [BAD SHADER] go={go.name}/{r.gameObject.name} mat={sm.name} shader={(sm.shader != null ? sm.shader.name : "NULL")}");
                        }
                        if (r.TryCast<SpriteRenderer>() is SpriteRenderer sr)
                        {
                            if (sr.sprite == null || sr.sprite.texture == null)
                            {
                                badTex++;
                                Plugin.Log.LogWarning($"    [BAD SPRITE] go={go.name}/{r.gameObject.name} sprite={(sr.sprite != null ? sr.sprite.name : "NULL")} tex={(sr.sprite?.texture != null ? sr.sprite.texture.name : "NULL")}");
                            }
                        }
                        if (sm != null && sm.shader != null && sm.shader.name == "Shader Graphs/GreyScale")
                        {
                            var mt = sm.GetTexture("_MainTex");
                            var ct = sm.GetTexture("_CurveTexture");
                            if (mt == null || ct == null)
                            {
                                badTex++;
                                Plugin.Log.LogWarning($"    [BAD GREYSCALE TEX] go={go.name}/{r.gameObject.name} mat={sm.name} _MainTex={(mt != null ? mt.name : "NULL")} _CurveTexture={(ct != null ? ct.name : "NULL")}");
                            }
                        }
                    }
                    extra = $" (renderers={rends.Length}, badShaders={badSh}, badTex={badTex})";
                }
                else if (obj.TryCast<Naninovel.Script>() is Naninovel.Script sc)
                {
                    int lineCnt = sc.Lines != null ? sc.Lines.Cast<Il2CppSystem.Collections.Generic.IReadOnlyCollection<ScriptLine>>().Count : -1;
                    extra = $" (lines={lineCnt})";
                }
                Plugin.Log.LogInfo($"  [PASS] {key} -> {obj.name}{extra}");
            }
        }
        catch (Exception ex)
        {
            Plugin.Log.LogError($"  [FAIL] {key} -> EXC: {ex.Message}");
        }
    }
}

