<div align="center">

<p>
  <strong>English</strong> &nbsp;|&nbsp; <a href="./README.ja.md">日本語</a> &nbsp;|&nbsp; <a href="./README.zh-CN.md">简体中文</a> &nbsp;|&nbsp; <a href="./README.zh-TW.md">繁體中文</a> &nbsp;|&nbsp; <a href="./README.ko.md">한국어</a>
</p>

# ⚖️ ManosabaSwitchPort

**Nintendo Switch Additions Port Mod & Local Asset Converter for *Magical Girl Witch Trials* (*魔法少女ノ魔女裁判*) on Steam**

[![Release](https://img.shields.io/github/v/release/Natsumil/manosaba-switch-port?style=for-the-badge&color=8b1e3f)](https://github.com/Natsumil/manosaba-switch-port/releases/latest)
[![Platform](https://img.shields.io/badge/Steam-Ver.%201.1.2-1b2838?style=for-the-badge&logo=steam)](https://store.steampowered.com/)
[![BepInEx](https://img.shields.io/badge/BepInEx-6%20IL2CPP-4a6fa5?style=for-the-badge)](https://builds.bepinex.dev/projects/bepinex_be)
[![Unity](https://img.shields.io/badge/Unity-6000.0.48f1%20D3D11-222222?style=for-the-badge&logo=unity)](https://unity.com/)
[![Assets](https://img.shields.io/badge/Game%20Assets-Zero%20Included-2e7d32?style=for-the-badge)](#legal--asset-free-notice)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](./LICENSE)

<br/>

<img src="./docs/images/title_screen.jpg" alt="Title Screen Effect & Post-Ending Still 3_1 running on Steam PC" width="88%" />

<sub>*Post-ending 3rd Title Still (`3_1`) with real-time `TitleScreenEffect_3` shader running natively on Steam (Direct3D 11).*</sub>

</div>

---

## 🎬 In-Game Showcase — Small Cut-Ins (Steam PC / D3D11)

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_ema.gif" alt="Ema Small Cut-In" width="100%" /><br/>
      <sub><b>Ema</b> (<code>CutinSmall_Ema</code>)</sub>
    </td>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_meruru.gif" alt="Meruru Small Cut-In" width="100%" /><br/>
      <sub><b>Meruru</b> (<code>CutinSmall_Meruru</code>)</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_alisa.gif" alt="Alisa Small Cut-In" width="100%" /><br/>
      <sub><b>Alisa</b> (<code>CutinSmall_Alisa</code>)</sub>
    </td>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_sherry.gif" alt="Sherry Small Cut-In" width="100%" /><br/>
      <sub><b>Sherry</b> (<code>CutinSmall_Sherry</code>)</sub>
    </td>
  </tr>
</table>

<p align="center">
  <sub>*All 13 characters' Small Cut-Ins are included, running natively with custom <code>GreyScale</code>, <code>Background_Moya</code>, <code>Chara_Shadow</code>, and <code>GlassBreakRadial</code> D3D11 shaders on Steam Ver. 1.1.2.*</sub>
</p>

---

## Legal & Asset-Free Notice

> [!IMPORTANT]
> This repository contains **zero** copyrighted game assets (no textures, audio, shaders, scripts, or AssetBundles), **zero** encryption keys, **zero** decryption code, and **zero** DRM bypass logic.
> You must supply your own legally owned **Steam installation** and your own **already-extracted Nintendo Switch RomFS folder**. All format conversion and shader compilation happen locally on your PC.

---

## ✨ What Gets Ported (Steam Vanilla vs. ManosabaSwitchPort)

| Category | Steam Vanilla | With ManosabaSwitchPort |
| :--- | :---: | :--- |
| **Event Stills & Gallery** | 61 stills | **69 stills** (+8 new scenes / 16 textures: `3_1`, `710_1–8`, `720_1`, `730_1`, `740_1`, `750_1–2`, `760_1`, `770_1` + Switch Gallery ordering) |
| **Small Cut-Ins (Trial)** | — | **All 13 girls** (`CutinSmall_Alisa` – `CutinSmall_Sherry`) with per-character `GreyScale` color-curve & `Background_Moya` D3D11 shaders |
| **Duo & Objection Cut-Ins** | Base only | **4 Duo Cut-Ins (`CutinW1`–`W4`)** + **`ObjectionCutIn_w`** with UV-remapped stained glass (`SwitchSpriteLocalCoords`) |
| **Trial Voices & SFX** | Base only | **+9 new Common Trial voices** & **+5 new SFX** (glass crack / break / sparkle) |
| **Title Screen Effects** | Static | **3 animated Title Screen Effects** (`TitleScreenEffect_1`–`3`: `Fog`, `Fog_Hiro`, `Noise`) + post-ending still `3_1` |
| **Scenario Presentation** | Base scripts | **All 24 Switch script bundles** with automatic Steam compatibility patches (`ExecutionUI → ExecutionButton`, Escape `ToggleUI` guard) |
| **Original Game Files** | — | **100% Non-Destructive** — installed cleanly inside `BepInEx\plugins\ManosabaSwitchPort\` |

---

## ⚙️ How It Works (Local Conversion Pipeline)

```mermaid
flowchart LR
    SW["Extracted Switch RomFS<br/>(83 AssetBundles + catalog.bin)"] --> CONV["convert_switch_assets.py<br/>• Unity 6000.0.72f1 → 6000.0.48f1<br/>• Tegra X1 Block-Linear Deswizzle<br/>• Script & External CAB Patching"]
    ST["Local Steam Installation<br/>(Ver. 1.1.2)"] --> SHAD["build_d3d11_shaders.py<br/>• 9 Custom HLSL → DXBC (ctypes d3dcompiler_47)<br/>• Copy Native Steam URP Shaders"]
    CONV --> OUT["BepInEx/plugins/ManosabaSwitchPort/<br/>• 83 Converted Bundles + manifest.json<br/>• ManosabaSwitchPort.dll"]
    SHAD --> OUT
    OUT --> RUN["Runtime Hook (BepInEx 6 IL2CPP)<br/>• Priority-0 Addressables Locator<br/>• In-Place CacheLocations Merge<br/>• SwitchTitleScreenEffect & SwitchSpriteLocalCoords"]
```

---

## 📦 Requirements

1. **Steam version of *Magical Girl Witch Trials*** (`Ver. 1.1.2`)
2. **BepInEx 6 (Unity.IL2CPP / win-x64)**
   - Download `BepInEx-Unity.IL2CPP-win-x64` from [BepInEx Bleeding Edge](https://builds.bepinex.dev/projects/bepinex_be) and extract it next to `manosaba.exe`.
3. **Python 3.10+** ([python.org](https://www.python.org/)) — **standard library only, zero `pip install` needed!**
4. Your own **extracted Switch RomFS folder** containing `Data\StreamingAssets\aa\Switch\` and `Data\StreamingAssets\aa\catalog.bin`

> [!TIP]
> **Zero external packages, no Node.js, and no .NET SDK required!**
> Texture deswizzling and LZ4 block coding run in pure Python 3, and the 9 custom D3D11 pixel/vertex shaders are compiled directly via `ctypes` calling Windows' built-in `d3dcompiler_47.dll` (~7 seconds total).

---

## 🚀 Quick Start

1. Download the latest **`ManosabaSwitchPort_Public_v1.0.0.zip`** from [**Releases**](https://github.com/Natsumil/manosaba-switch-port/releases/latest) and extract it anywhere.
2. Double-click **`setup.bat`**.
3. Confirm the auto-detected Steam folder (or drag & drop the folder containing `manosaba.exe`).
4. Drag & drop your **extracted Switch RomFS folder** and press **Enter**.
5. Wait ~15 seconds for conversion & shader compilation to finish, then launch the game normally via Steam!

---

## 🛠️ Configuration & Optional Debug Menu

After installation, edit `BepInEx\config\com.manosaba.switchport.cfg`:

```ini
[Debug]
EnableDebugMenu = false  # Set to true to enable the in-game F9 Debug Mod Menu
```

<details>
<summary><strong>📋 Click to view F9 Debug Mod Menu features (optional)</strong></summary>

When `EnableDebugMenu = true`, press **`F9`** in-game to open a lightweight IMGUI overlay with 5 tabs:
- **CutIns**: Instantly preview all 13 `CutinSmall_*`, `CutinW1`–`W4`, and `ObjectionCutIn_w` on any screen.
- **Title**: Preview `TitleScreenEffect_1`–`3` or switch `g_gameProgress` (`0` / `6` / `12`) with one-click restore.
- **Stills**: Preview all 16 new Switch stills and unlock all 69 Gallery slots.
- **Audio**: Playtest all 5 new SFX and 9 new Common Trial voices.
- **Scenes**: Full 440-script story browser with chapter/type filters, line & `#label` jump, automatic `*_TrialInit` courtroom setup, and Switch highlight shortcuts.

</details>

<details>
<summary><strong>🔧 Technical Highlights & Directory Structure</strong></summary>

- `setup.bat` / `tools/setup.py` — Interactive Python setup wizard for Steam Ver. 1.1.2
- `tools/unityfs.py` — Pure-Python UnityFS + SerializedFile v22 rebuilder, LZ4 codec, and Tegra X1 Block-Linear texture deswizzler (`RGBA32`, `DXT1`, `DXT5`, `BC4`–`BC7`, `R8`)
- `tools/typetree_codec.py` — Generic Unity TypeTree binary reader/writer
- `tools/convert_switch_assets.py` — Selective 83-bundle converter, script compatibility patcher, external CAB remapper, and `manifest.json` generator
- `tools/build_d3d11_shaders.py` — Direct `ctypes` `d3dcompiler_47.dll` HLSL → DXBC compiler for all 9 custom URP ShaderGraph D3D11 shaders (`Background_Moya`, `Background_Moya_w`, `GreyScale`, `Chara_Shadow`, `GlassBreakRadial`, `Iuminescence_Silhouette_W`, `Fog`, `Fog_Hiro`, `Noise`)
- `plugins/ManosabaSwitchPort.dll` — Pre-built BepInEx 6 IL2CPP plugin DLL (Steam Ver. 1.1.2)
- `src/` — Complete C# source code of the BepInEx 6 plugin

</details>

<details>
<summary><strong>❓ Troubleshooting</strong></summary>

- **Game launches vanilla (no mod effect)**: Make sure BepInEx 6 (`winhttp.dll` + `BepInEx\`) is extracted directly next to `manosaba.exe`, and check `BepInEx\LogOutput.log`.
- **Steam Deck / Linux (Proton)**: Add `WINEDLLOVERRIDES="winhttp=n,b" %command%` to Steam launch options.
- **Uninstall**: Simply delete `BepInEx\plugins\ManosabaSwitchPort\` — your Steam game files and save data are never modified.

</details>

---

## 📄 License

Licensed under the [MIT License](./LICENSE).
