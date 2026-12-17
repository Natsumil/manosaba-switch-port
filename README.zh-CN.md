<div align="center">

<p>
  <a href="./README.md">English</a> &nbsp;|&nbsp; <a href="./README.ja.md">日本語</a> &nbsp;|&nbsp; <strong>简体中文</strong> &nbsp;|&nbsp; <a href="./README.zh-TW.md">繁體中文</a> &nbsp;|&nbsp; <a href="./README.ko.md">한국어</a>
</p>

# ⚖️ ManosabaSwitchPort

**将 Nintendo Switch 版《魔法少女的魔女审判》（魔法少女ノ魔女裁判）新增内容移植至 Steam (PC) 版的 BepInEx 6 插件与本地资源转换工具**

[![Release](https://img.shields.io/github/v/release/Natsumil/manosaba-switch-port?style=for-the-badge&color=8b1e3f)](https://github.com/Natsumil/manosaba-switch-port/releases/latest)
[![Platform](https://img.shields.io/badge/Steam-Ver.%201.1.2-1b2838?style=for-the-badge&logo=steam)](https://store.steampowered.com/)
[![BepInEx](https://img.shields.io/badge/BepInEx-6%20IL2CPP-4a6fa5?style=for-the-badge)](https://builds.bepinex.dev/projects/bepinex_be)
[![Unity](https://img.shields.io/badge/Unity-6000.0.48f1%20D3D11-222222?style=for-the-badge&logo=unity)](https://unity.com/)
[![Assets](https://img.shields.io/badge/Game%20Assets-Zero%20Included-2e7d32?style=for-the-badge)](#版权与无资源声明)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](./LICENSE)

<br/>

<img src="./docs/images/title_screen.jpg" alt="在 Steam PC 版上运行的通关后第3张标题CG 3_1 与 TitleScreenEffect_3" width="88%" />

<sub>*在 Steam (Direct3D 11) 上原生运行的通关后第 3 张标题 CG（`3_1`）及实时标题特效 `TitleScreenEffect_3`。*</sub>

</div>

---

## 🎬 实机演示 — 小型特写切入（Steam PC / D3D11）

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_ema.gif" alt="樱羽艾玛 小型切入" width="100%" /><br/>
      <sub><b>樱羽艾玛</b>（<code>CutinSmall_Ema</code>）</sub>
    </td>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_meruru.gif" alt="冰上梅露露 小型切入" width="100%" /><br/>
      <sub><b>冰上梅露露</b>（<code>CutinSmall_Meruru</code>）</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_alisa.gif" alt="紫藤亚里沙 小型切入" width="100%" /><br/>
      <sub><b>紫藤亚里沙</b>（<code>CutinSmall_Alisa</code>）</sub>
    </td>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_sherry.gif" alt="橘雪莉 小型切入" width="100%" /><br/>
      <sub><b>橘雪莉</b>（<code>CutinSmall_Sherry</code>）</sub>
    </td>
  </tr>
</table>

<p align="center">
  <sub>*完整收录全部 13 名少女的小型切入演出，在 Steam Ver. 1.1.2 上通过自定义 <code>GreyScale</code> / <code>Background_Moya</code> / <code>Chara_Shadow</code> / <code>GlassBreakRadial</code> D3D11 着色器原生运行。*</sub>
</p>

---

## 版权与无资源声明

> [!IMPORTANT]
> 本仓库**不包含任何**受版权保护的游戏资源（无贴图、音频、着色器、脚本或 AssetBundle），也**不包含任何**密钥、解密代码或 DRM 绕过逻辑。
> 使用者须自行准备合法拥有的 **Steam 版游戏** 以及**已解包的 Switch 版 RomFS 文件夹**，所有格式转换与着色器编译均在本地 PC 完成。

---

## ✨ 移植内容一览（Steam 原版 vs. ManosabaSwitchPort）

| 类别 | Steam 原版 | 安装 ManosabaSwitchPort 后 |
| :--- | :---: | :--- |
| **事件 CG 与画廊** | 61 张 | **69 张**（新增 8 组剧情 CG / 共 16 张贴图：`3_1`, `710_1–8`, `720_1`, `730_1`, `740_1`, `750_1–2`, `760_1`, `770_1` ＋ Switch 版画廊排序） |
| **法庭小型切入演出** | 无 | **全部 13 名少女**（`CutinSmall_Alisa` – `CutinSmall_Sherry`），支持角色专属 `GreyScale` 色彩曲线与 `Background_Moya` D3D11 着色器 |
| **双人切入与双人异议** | 仅原版 | **4 种双人切入（`CutinW1`–`W4`）** ＋ **`ObjectionCutIn_w`**（支持 `SwitchSpriteLocalCoords` 彩绘玻璃 UV 重映射） |
| **法庭语音与音效** | 仅原版 | **新增 9 条共通法庭语音** ＋ **新增 5 种音效**（玻璃裂纹 / 破碎 / 闪光等） |
| **标题画面动态特效** | 静态 | **3 种实时标题特效**（`TitleScreenEffect_1`–`3`：`Fog` / `Fog_Hiro` / `Noise`）＋ 通关后第 3 张标题 CG `3_1` |
| **剧情脚本演出修正** | 原版脚本 | **全部 24 个 Switch 脚本包**（自动适配 Steam 兼容性补丁：`ExecutionUI → ExecutionButton`、防止 Escape 键 `ToggleUI` 黑屏） |
| **原版文件安全性** | — | **100% 无损安装** — 仅安装在 `BepInEx\plugins\ManosabaSwitchPort\` 下，不修改任何游戏本体文件 |

---

## ⚙️ 本地转换流程

```mermaid
flowchart LR
    SW["已解包的 Switch RomFS<br/>(83 AssetBundles + catalog.bin)"] --> CONV["convert_switch_assets.py<br/>• Unity 6000.0.72f1 → 6000.0.48f1<br/>• Tegra X1 Block-Linear 贴图解混<br/>• 脚本兼容与外部 CAB 自动替换"]
    ST["本地 Steam 版游戏<br/>(Ver. 1.1.2)"] --> SHAD["build_d3d11_shaders.py<br/>• 9 种自定义 HLSL → DXBC (ctypes d3dcompiler_47)<br/>• 复用 Steam 原生 URP 着色器"]
    CONV --> OUT["BepInEx/plugins/ManosabaSwitchPort/<br/>• 83 个转换后资源包 + manifest.json<br/>• ManosabaSwitchPort.dll"]
    SHAD --> OUT
    OUT --> RUN["运行时加载 (BepInEx 6 IL2CPP)<br/>• Priority-0 Addressables Locator<br/>• CacheLocations 原地合并<br/>• SwitchTitleScreenEffect & SwitchSpriteLocalCoords"]
```

---

## 📦 环境要求

1. **Steam 版《魔法少女的魔女审判》**（`Ver. 1.1.2`）
2. **BepInEx 6 (Unity.IL2CPP / win-x64)**
   - 前往 [BepInEx Bleeding Edge](https://builds.bepinex.dev/projects/bepinex_be) 下载 `BepInEx-Unity.IL2CPP-win-x64` 并解压到 `manosaba.exe` 同级目录。
3. **Python 3.10+**（[python.org](https://www.python.org/)）— **仅需标准库，无需 `pip install`！**
4. 自行准备的**已解包 Switch 版 RomFS 文件夹**（内含 `Data\StreamingAssets\aa\Switch\` 与 `catalog.bin`）

> [!TIP]
> **无需第三方依赖、无需 Node.js、无需 .NET SDK！**
> 贴图解混与 LZ4 压缩完全以纯 Python 3 实现，9 种自定义 D3D11 着色器通过 `ctypes` 直接调用 Windows 自带的 `d3dcompiler_47.dll` 编译（全程约 7 秒）。

---

## 🚀 快速开始

1. 前往 [**Releases**](https://github.com/Natsumil/manosaba-switch-port/releases/latest) 下载最新的 **`ManosabaSwitchPort_Public_v1.0.0.zip`** 并解压。
2. 双击运行 **`setup.bat`**。
3. 确认自动检测到的 Steam 游戏目录（或手动拖入包含 `manosaba.exe` 的文件夹）。
4. 拖入您**已解包的 Switch 版 RomFS 文件夹**并按 **Enter**。
5. 等待约 10 秒完成全部资源转换与着色器编译后，直接从 Steam 启动游戏即可！

---

## 🛠️ 配置与可选调试菜单

安装完成后可编辑 `BepInEx\config\com.manosaba.switchport.cfg`：

```ini
[Debug]
EnableDebugMenu = false  # 改为 true 后可在游戏中按 F9 打开调试菜单
```

<details>
<summary><strong>📋 点击查看 F9 调试菜单功能（可选）</strong></summary>

将 `EnableDebugMenu` 设为 `true` 后，游戏中随时按 **`F9`** 可打开 5 标签页调试窗口：
- **CutIns**: 任意画面即时预览全部 13 名角色的 `CutinSmall_*`、`CutinW1`–`W4` 与 `ObjectionCutIn_w`。
- **Title**: 预览 `TitleScreenEffect_1`–`3` 或切换 `g_gameProgress`（`0` / `6` / `12`）并支持一键还原。
- **Stills**: 预览新增 16 张 Switch CG，一键解锁全部 69 个画廊栏位。
- **Audio**: 试听新增 5 种音效与 9 条共通法庭语音。
- **Scenes**: 全 440 个剧情脚本浏览器（支持章节/类型筛选、指定行号与 `#标签` 跳转、自动执行 `*_TrialInit` 初始化法庭）。

</details>

<details>
<summary><strong>❓ 常见问题</strong></summary>

- **游戏以原版启动（MOD 未生效）**: 请确认 BepInEx 6（`winhttp.dll` 与 `BepInEx\`）已直接解压到 `manosaba.exe` 同级目录，并检查 `BepInEx\LogOutput.log`。
- **Steam Deck / Linux (Proton)**: 在 Steam 启动选项中添加 `WINEDLLOVERRIDES="winhttp=n,b" %command%`。
- **卸载**: 直接删除 `BepInEx\plugins\ManosabaSwitchPort\` 文件夹即可，原版文件与存档不受任何影响。

</details>

---

## 📄 开源协议

本项目基于 [MIT License](./LICENSE) 开源。
