<div align="center">

<p>
  <a href="./README.md">English</a> &nbsp;|&nbsp; <a href="./README.ja.md">日本語</a> &nbsp;|&nbsp; <a href="./README.zh-CN.md">简体中文</a> &nbsp;|&nbsp; <strong>繁體中文</strong> &nbsp;|&nbsp; <a href="./README.ko.md">한국어</a>
</p>

# ⚖️ ManosabaSwitchPort

**將 Nintendo Switch 版《魔法少女的魔女審判》（魔法少女ノ魔女裁判）新增內容移植至 Steam (PC) 版的 BepInEx 6 外掛與本地資源轉換工具**

[![Release](https://img.shields.io/github/v/release/Natsumil/manosaba-switch-port?style=for-the-badge&color=8b1e3f)](https://github.com/Natsumil/manosaba-switch-port/releases/latest)
[![Platform](https://img.shields.io/badge/Steam-Ver.%201.1.2-1b2838?style=for-the-badge&logo=steam)](https://store.steampowered.com/)
[![BepInEx](https://img.shields.io/badge/BepInEx-6%20IL2CPP-4a6fa5?style=for-the-badge)](https://builds.bepinex.dev/projects/bepinex_be)
[![Unity](https://img.shields.io/badge/Unity-6000.0.48f1%20D3D11-222222?style=for-the-badge&logo=unity)](https://unity.com/)
[![Assets](https://img.shields.io/badge/Game%20Assets-Zero%20Included-2e7d32?style=for-the-badge)](#版權與無資源聲明)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](./LICENSE)

<br/>

<img src="./docs/images/title_screen.jpg" alt="在 Steam PC 版上運行的通關後第3張標題CG 3_1 與 TitleScreenEffect_3" width="88%" />

<sub>*在 Steam (Direct3D 11) 上原生運行的通關後第 3 張標題 CG（`3_1`）及即時標題特效 `TitleScreenEffect_3`。*</sub>

</div>

---

## 🎬 實機展示 — 小型特寫切入（Steam PC / D3D11）

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_ema.gif" alt="櫻羽艾瑪 小型切入" width="100%" /><br/>
      <sub><b>櫻羽艾瑪</b>（<code>CutinSmall_Ema</code>）</sub>
    </td>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_meruru.gif" alt="冰上梅露露 小型切入" width="100%" /><br/>
      <sub><b>冰上梅露露</b>（<code>CutinSmall_Meruru</code>）</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_alisa.gif" alt="紫藤亞里沙 小型切入" width="100%" /><br/>
      <sub><b>紫藤亞里沙</b>（<code>CutinSmall_Alisa</code>）</sub>
    </td>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_sherry.gif" alt="橘雪莉 小型切入" width="100%" /><br/>
      <sub><b>橘雪莉</b>（<code>CutinSmall_Sherry</code>）</sub>
    </td>
  </tr>
</table>

<p align="center">
  <sub>*完整收錄全部 13 位少女的小型切入演出，在 Steam Ver. 1.1.2 上透過自訂 <code>GreyScale</code> / <code>Background_Moya</code> / <code>Chara_Shadow</code> / <code>GlassBreakRadial</code> D3D11 著色器原生運行。*</sub>
</p>

---

## 版權與無資源聲明

> [!IMPORTANT]
> 本儲存庫**不包含任何**受版權保護的遊戲資源（無貼圖、音訊、著色器、劇本或 AssetBundle），也**不包含任何**金鑰、解密程式碼或 DRM 繞過邏輯。
> 使用者須自行準備合法擁有的 **Steam 版遊戲** 以及**已解包的 Switch 版 RomFS 資料夾**，所有格式轉換與著色器編譯均在本地 PC 上完成。

---

## ✨ 移植內容一覽（Steam 原版 vs. ManosabaSwitchPort）

| 類別 | Steam 原版 | 安裝 ManosabaSwitchPort 後 |
| :--- | :---: | :--- |
| **事件 CG 與畫廊** | 61 張 | **69 張**（新增 8 組劇情 CG / 共 16 張貼圖：`3_1`, `710_1–8`, `720_1`, `730_1`, `740_1`, `750_1–2`, `760_1`, `770_1` ＋ Switch 版畫廊排序） |
| **法庭小型切入演出** | 無 | **全部 13 位少女**（`CutinSmall_Alisa` – `CutinSmall_Sherry`），支援角色專屬 `GreyScale` 色彩曲線與 `Background_Moya` D3D11 著色器 |
| **雙人切入與雙人異議** | 僅原版 | **4 種雙人切入（`CutinW1`–`W4`）** ＋ **`ObjectionCutIn_w`**（支援 `SwitchSpriteLocalCoords` 彩繪玻璃 UV 重映射） |
| **法庭語音與音效** | 僅原版 | **新增 9 條共通法庭語音** ＋ **新增 5 種音效**（玻璃裂紋 / 破碎 / 閃光等） |
| **標題畫面動態特效** | 靜態 | **3 種即時標題特效**（`TitleScreenEffect_1`–`3`：`Fog` / `Fog_Hiro` / `Noise`）＋ 通關後第 3 張標題 CG `3_1` |
| **劇情腳本演出修正** | 原版腳本 | **全部 24 個 Switch 腳本包**（自動套用 Steam 相容補丁：`ExecutionUI → ExecutionButton`、防止 Escape 鍵 `ToggleUI` 黑畫面） |
| **原版檔案安全性** | — | **100% 無損安裝** — 僅安裝於 `BepInEx\plugins\ManosabaSwitchPort\` 下，不改動任何遊戲本體檔案 |

---

## ⚙️ 本地轉換流程

```mermaid
flowchart LR
    SW["已解包的 Switch RomFS<br/>(83 AssetBundles + catalog.bin)"] --> CONV["convert_switch_assets.py<br/>• Unity 6000.0.72f1 → 6000.0.48f1<br/>• Tegra X1 Block-Linear 貼圖解混<br/>• 腳本相容與外部 CAB 自動替換"]
    ST["本地 Steam 版遊戲<br/>(Ver. 1.1.2)"] --> SHAD["build_d3d11_shaders.py<br/>• 9 種自訂 HLSL → DXBC (ctypes d3dcompiler_47)<br/>• 沿用 Steam 原生 URP 著色器"]
    CONV --> OUT["BepInEx/plugins/ManosabaSwitchPort/<br/>• 83 個轉換後資源包 + manifest.json<br/>• ManosabaSwitchPort.dll"]
    SHAD --> OUT
    OUT --> RUN["執行期掛載 (BepInEx 6 IL2CPP)<br/>• Priority-0 Addressables Locator<br/>• CacheLocations 原地合併<br/>• SwitchTitleScreenEffect & SwitchSpriteLocalCoords"]
```

---

## 📦 環境需求

1. **Steam 版《魔法少女的魔女審判》**（`Ver. 1.1.2`）
2. **BepInEx 6 (Unity.IL2CPP / win-x64)**
   - 前往 [BepInEx Bleeding Edge](https://builds.bepinex.dev/projects/bepinex_be) 下載 `BepInEx-Unity.IL2CPP-win-x64` 並解壓縮至 `manosaba.exe` 同層資料夾。
3. **Python 3.10+**（[python.org](https://www.python.org/)）— **僅需標準函式庫，無需 `pip install`！**
4. 自行準備的**已解包 Switch 版 RomFS 資料夾**（內含 `Data\StreamingAssets\aa\Switch\` 與 `catalog.bin`）

> [!TIP]
> **無需額外套件、無需 Node.js、無需 .NET SDK！**
> 貼圖解混與 LZ4 壓縮完全以純 Python 3 實作，9 種自訂 D3D11 著色器透過 `ctypes` 直接呼叫 Windows 內建的 `d3dcompiler_47.dll` 編譯（全程約 7 秒）。

---

## 🚀 快速開始

1. 前往 [**Releases**](https://github.com/Natsumil/manosaba-switch-port/releases/latest) 下載最新的 **`ManosabaSwitchPort_Public_v1.0.0.zip`** 並解壓縮。
2. 雙擊執行 **`setup.bat`**。
3. 確認自動偵測到的 Steam 遊戲資料夾（或手動拖入包含 `manosaba.exe` 的資料夾）。
4. 拖入您**已解包的 Switch 版 RomFS 資料夾**並按下 **Enter**。
5. 等待約 10 秒完成全部資源轉換與著色器編譯後，直接透過 Steam 啟動遊戲即可！

---

## 🛠️ 設定與選用除錯選單

安裝完成後可編輯 `BepInEx\config\com.manosaba.switchport.cfg`：

```ini
[Debug]
EnableDebugMenu = false  # 設為 true 後可在遊戲中按 F9 開啟除錯選單
```

<details>
<summary><strong>📋 點擊檢視 F9 除錯選單功能（選用）</strong></summary>

將 `EnableDebugMenu` 設為 `true` 後，遊戲中隨時按 **`F9`** 可開啟 5 分頁除錯視窗：
- **CutIns**: 任意畫面即時預覽全部 13 位角色的 `CutinSmall_*`、`CutinW1`–`W4` 與 `ObjectionCutIn_w`。
- **Title**: 預覽 `TitleScreenEffect_1`–`3` 或切換 `g_gameProgress`（`0` / `6` / `12`）並支援一鍵還原。
- **Stills**: 預覽新增 16 張 Switch CG，一鍵解鎖全部 69 個畫廊欄位。
- **Audio**: 試聽新增 5 種音效與 9 條共通法庭語音。
- **Scenes**: 全 440 個劇情腳本瀏覽器（支援章節/類型篩選、指定行號與 `#標籤` 跳轉、自動執行 `*_TrialInit` 初始化法庭）。

</details>

<details>
<summary><strong>❓ 常見問題</strong></summary>

- **遊戲以原版啟動（MOD 未生效）**: 請確認 BepInEx 6（`winhttp.dll` 與 `BepInEx\`）已直接解壓縮到 `manosaba.exe` 同層資料夾，並檢查 `BepInEx\LogOutput.log`。
- **Steam Deck / Linux (Proton)**: 在 Steam 啟動選項中加入 `WINEDLLOVERRIDES="winhttp=n,b" %command%`。
- **移除安裝**: 直接刪除 `BepInEx\plugins\ManosabaSwitchPort\` 資料夾即可，原版檔案與存檔不受任何影響。

</details>

---

## 📄 授權條款

本專案採用 [MIT License](./LICENSE) 授權。
