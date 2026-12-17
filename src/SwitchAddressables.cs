using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using Il2CppInterop.Runtime;
using Il2CppInterop.Runtime.InteropTypes.Arrays;
using UnityEngine;
using UnityEngine.AddressableAssets;
using UnityEngine.AddressableAssets.ResourceLocators;
using UnityEngine.ResourceManagement.ResourceLocations;
using UnityEngine.ResourceManagement.ResourceProviders;

namespace ManosabaSwitchPort;

public class SwitchManifest
{
    public Dictionary<string, SwitchBundleInfo> bundles { get; set; } = new();
    public List<SwitchAssetEntry> entries { get; set; } = new();
}

public class SwitchBundleInfo
{
    public string cab { get; set; } = "";
    public List<string> deps { get; set; } = new();
}

public class SwitchAssetEntry
{
    public string primaryKey { get; set; } = "";
    public string internalId { get; set; } = "";
    public string bundle { get; set; } = "";
    public string type { get; set; } = "";
}

public static class SwitchAddressables
{
    public const string AssetBundleProviderId = "UnityEngine.ResourceManagement.ResourceProviders.AssetBundleProvider";
    public const string BundledAssetProviderId = "UnityEngine.ResourceManagement.ResourceProviders.BundledAssetProvider";

    public static SwitchManifest Manifest { get; private set; }
    public static ResourceLocationMap LocatorMap { get; private set; }
    public static Dictionary<string, List<IResourceLocation>> LocationsByPrimaryKey { get; } = new(StringComparer.Ordinal);
    public static Dictionary<string, IResourceLocation> BundleLocations { get; } = new(StringComparer.OrdinalIgnoreCase);
    public static HashSet<string> OverriddenPrimaryKeys { get; } = new(StringComparer.Ordinal);

    private static bool _initialized;

    public static void Initialize(string pluginDir)
    {
        if (_initialized) return;
        _initialized = true;

        string manifestPath = Path.Combine(pluginDir, "manifest.json");
        string bundlesDir = Path.Combine(pluginDir, "bundles");
        if (!File.Exists(manifestPath))
        {
            Plugin.Log.LogError($"manifest.json not found at: {manifestPath}");
            return;
        }

        string json = File.ReadAllText(manifestPath);
        Manifest = JsonSerializer.Deserialize<SwitchManifest>(json);
        if (Manifest == null)
        {
            Plugin.Log.LogError("Failed to deserialize manifest.json");
            return;
        }

        // 1. Create ResourceLocationBase for each converted Switch bundle
        var abResType = Il2CppType.Of<IAssetBundleResource>();
        foreach (var kv in Manifest.bundles)
        {
            string bName = kv.Key;
            string fullPath = Path.Combine(bundlesDir, bName);
            if (!File.Exists(fullPath))
            {
                Plugin.Log.LogWarning($"Missing converted bundle: {fullPath}");
                continue;
            }

            var opts = new AssetBundleRequestOptions();
            opts.BundleName = "switchport_" + bName;
            opts.Hash = "";
            opts.Crc = 0;
            opts.UseCrcForCachedBundle = false;
            opts.BundleSize = new FileInfo(fullPath).Length;

            var loc = new ResourceLocationBase(
                bName,
                fullPath,
                AssetBundleProviderId,
                abResType,
                new Il2CppReferenceArray<IResourceLocation>(0)
            );
            loc.Data = opts;
            BundleLocations[bName] = loc.Cast<IResourceLocation>();
        }

        // 2. Wire up bundle dependencies + create asset ResourceLocationBase entries
        LocatorMap = new ResourceLocationMap("ManosabaSwitchPortCatalog", Manifest.entries.Count + 16);

        int addedCount = 0, naninovelCount = 0;
        foreach (var entry in Manifest.entries)
        {
            if (!BundleLocations.TryGetValue(entry.bundle, out var mainBundleLoc))
                continue;

            // Collect transitive bundle dependencies (main bundle MUST be index 0 for BundledAssetProvider!)
            var depList = new List<IResourceLocation> { mainBundleLoc };
            var visited = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { entry.bundle };
            CollectDeps(entry.bundle, depList, visited);

            var depsArr = new Il2CppReferenceArray<IResourceLocation>(depList.Count);
            for (int i = 0; i < depList.Count; i++) depsArr[i] = depList[i];

            var il2cppType = ResolveIl2CppType(entry.type);
            var assetLoc = new ResourceLocationBase(
                entry.primaryKey,
                entry.internalId,
                BundledAssetProviderId,
                il2cppType,
                depsArr
            );
            assetLoc.PrimaryKey = entry.primaryKey;
            var iLoc = assetLoc.Cast<IResourceLocation>();

            if (!LocationsByPrimaryKey.TryGetValue(entry.primaryKey, out var list))
            {
                list = new List<IResourceLocation>();
                LocationsByPrimaryKey[entry.primaryKey] = list;
            }
            list.Add(iLoc);
            OverriddenPrimaryKeys.Add(entry.primaryKey);

            // Register under PrimaryKey and InternalId in ResourceLocationMap
            LocatorMap.Add(entry.primaryKey, iLoc);
            if (!string.Equals(entry.internalId, entry.primaryKey, StringComparison.Ordinal))
                LocatorMap.Add(entry.internalId, iLoc);

            if (entry.primaryKey.StartsWith("Naninovel/", StringComparison.Ordinal))
                naninovelCount++;
            addedCount++;
        }

        // Note: Do NOT add the "Naninovel" label to LocatorMap here!
        // Because LocatorMap is promoted to index 0 of Addressables.m_ResourceLocators, keeping "Naninovel"
        // out of LocatorMap lets LoadResourceLocationsAsync("Naninovel") fall through to Steam's main catalog
        // (28,630 entries), after which our CacheLocations hook merges & overrides with all 752 Switch entries.
        Addressables.AddResourceLocator(LocatorMap.Cast<IResourceLocator>());
        PromoteLocatorToFront("ManosabaSwitchPortCatalog");
        Plugin.Log.LogInfo($"Registered SwitchPort ResourceLocationMap at priority 0: {BundleLocations.Count} bundles, {addedCount} asset entries ({naninovelCount} Naninovel-labeled).");
    }

    private static void PromoteLocatorToFront(string locatorId)
    {
        try
        {
            var impl = Addressables.m_AddressablesInstance;
            if (impl == null || impl.m_ResourceLocators == null) return;
            var list = impl.m_ResourceLocators;
            for (int i = 1; i < list.Count; i++)
            {
                var info = list[i];
                if (info?.Locator != null && info.Locator.LocatorId == locatorId)
                {
                    list.RemoveAt(i);
                    list.Insert(0, info);
                    Plugin.Log.LogInfo($"Promoted locator '{locatorId}' from index {i} -> 0 (total locators={list.Count}).");
                    return;
                }
            }
        }
        catch (Exception ex)
        {
            Plugin.Log.LogError($"PromoteLocatorToFront failed: {ex}");
        }
    }

    private static void CollectDeps(string bundleName, List<IResourceLocation> outDeps, HashSet<string> visited)
    {
        if (!Manifest.bundles.TryGetValue(bundleName, out var info) || info.deps == null) return;
        foreach (var dep in info.deps)
        {
            if (visited.Add(dep) && BundleLocations.TryGetValue(dep, out var depLoc))
            {
                outDeps.Add(depLoc);
                CollectDeps(dep, outDeps, visited);
            }
        }
    }

    private static Il2CppSystem.Type ResolveIl2CppType(string typeName)
    {
        return typeName switch
        {
            "UnityEngine.Texture2D" => Il2CppType.Of<Texture2D>(),
            "UnityEngine.Sprite" => Il2CppType.Of<Sprite>(),
            "UnityEngine.GameObject" => Il2CppType.Of<GameObject>(),
            "UnityEngine.AudioClip" => Il2CppType.Of<AudioClip>(),
            "UnityEngine.Material" => Il2CppType.Of<Material>(),
            "UnityEngine.Shader" => Il2CppType.Of<Shader>(),
            "Naninovel.Script" => Il2CppType.Of<Naninovel.Script>(),
            _ => Il2CppType.Of<UnityEngine.Object>(),
        };
    }
}
