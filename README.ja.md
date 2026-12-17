<div align="center">

<p>
  <a href="./README.md">English</a> &nbsp;|&nbsp; <strong>日本語</strong> &nbsp;|&nbsp; <a href="./README.zh-CN.md">简体中文</a> &nbsp;|&nbsp; <a href="./README.zh-TW.md">繁體中文</a> &nbsp;|&nbsp; <a href="./README.ko.md">한국어</a>
</p>

# ⚖️ ManosabaSwitchPort

**Nintendo Switch 版『魔法少女ノ魔女裁判』の追加要素を Steam（PC）版へ移植する BepInEx 6 プラグイン＆ローカル変換ツール**

[![Release](https://img.shields.io/github/v/release/Natsumil/manosaba-switch-port?style=for-the-badge&color=8b1e3f)](https://github.com/Natsumil/manosaba-switch-port/releases/latest)
[![Platform](https://img.shields.io/badge/Steam-Ver.%201.1.2-1b2838?style=for-the-badge&logo=steam)](https://store.steampowered.com/)
[![BepInEx](https://img.shields.io/badge/BepInEx-6%20IL2CPP-4a6fa5?style=for-the-badge)](https://builds.bepinex.dev/projects/bepinex_be)
[![Unity](https://img.shields.io/badge/Unity-6000.0.48f1%20D3D11-222222?style=for-the-badge&logo=unity)](https://unity.com/)
[![Assets](https://img.shields.io/badge/Game%20Assets-Zero%20Included-2e7d32?style=for-the-badge)](#権利アセット非同梱について)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](./LICENSE)

<br/>

<img src="./docs/images/title_screen.jpg" alt="Steam PC版上で動作するクリア後3枚目タイトルスチル3_1とTitleScreenEffect_3" width="88%" />

<sub>※ Steam（Direct3D 11）上で動作しているクリア後 3 枚目タイトルスチル（`3_1`）およびリアルタイム演出 `TitleScreenEffect_3`</sub>

</div>

---

## 🎬 実機動作プレビュー — スモールカットイン（Steam PC / D3D11）

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_ema.gif" alt="エマ スモールカットイン" width="100%" /><br/>
      <sub><b>桜羽エマ</b>（<code>CutinSmall_Ema</code>）</sub>
    </td>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_meruru.gif" alt="メルル スモールカットイン" width="100%" /><br/>
      <sub><b>氷上メルル</b>（<code>CutinSmall_Meruru</code>）</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_alisa.gif" alt="アリサ スモールカットイン" width="100%" /><br/>
      <sub><b>紫藤アリサ</b>（<code>CutinSmall_Alisa</code>）</sub>
    </td>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_sherry.gif" alt="シェリー スモールカットイン" width="100%" /><br/>
      <sub><b>橘シェリー</b>（<code>CutinSmall_Sherry</code>）</sub>
    </td>
  </tr>
</table>

<p align="center">
  <sub>※ 全 13 少女分のスモールカットインを移植済み（カスタム D3D11 シェーダー <code>GreyScale</code> / <code>Background_Moya</code> / <code>Chara_Shadow</code> / <code>GlassBreakRadial</code> 動作・Steam Ver. 1.1.2）</sub>
</p>

---

## 権利・アセット非同梱について

> [!IMPORTANT]
> 本リポジトリにはゲーム本体のアセット（画像・音声・シェーダー・シナリオ・AssetBundle 等）、暗号鍵、暗号解除コード、DRM 回避処理は **一切含まれていません**。
> ユーザー自身が所有する **Steam 版ゲーム本体** と **展開済みの Switch 版 RomFS フォルダ** を用い、すべての形式変換・シェーダーコンパイルをお手元の PC 上でローカル実行する構成です。

---

## ✨ 移植される要素（Steam バニラ版との比較）

| カテゴリ | Steam バニラ版 | ManosabaSwitchPort 導入後 |
| :--- | :---: | :--- |
| **イベントスチル＆ギャラリー** | 61 枠 | **69 枠**（新規 8 シーン / 全 16 テクスチャ：`3_1`, `710_1–8`, `720_1`, `730_1`, `740_1`, `750_1–2`, `760_1`, `770_1` ＋ Switch 版ギャラリー順） |
| **スモールカットイン（裁判）** | なし | **全 13 少女分**（`CutinSmall_Alisa` 〜 `CutinSmall_Sherry`）各キャラ固有 `GreyScale` カラーカーブ＆`Background_Moya` D3D11 シェーダー完全再現 |
| **デュオ＆異議あり W 演出** | 通常のみ | **デュオカットイン 4 種（`CutinW1`〜`W4`）** ＋ **`ObjectionCutIn_w`**（`SwitchSpriteLocalCoords` によるステンドグラス UV リマップ対応） |
| **新規ボイス＆効果音** | 通常のみ | **新規共通裁判ボイス 9 種** ＆ **新規 SE 5 種**（ガラスひび割れ・破砕・キラリン等） |
| **タイトル画面エフェクト** | 静止画 | **アニメーションエフェクト 3 種**（`TitleScreenEffect_1`〜`3`：`Fog` / `Fog_Hiro` / `Noise`）＋ クリア後スチル `3_1` |
| **シナリオ演出差分** | PC 版 | **Switch 版スクリプト全 24 バンドル**（`ExecutionUI → ExecutionButton` 変換・Escape `ToggleUI` 暗転防止パッチ済み） |
| **ゲーム本体への影響** | — | **完全非破壊**（`BepInEx\plugins\ManosabaSwitchPort\` 配下のみで完結・既存セーブ互換） |

---

## ⚙️ 変換パイプラインの仕組み

```mermaid
flowchart LR
    SW["展開済み Switch RomFS<br/>(83 AssetBundle + catalog.bin)"] --> CONV["convert_switch_assets.py<br/>• Unity 6000.0.72f1 → 6000.0.48f1<br/>• Tegra X1 Block-Linear テクスチャ展開<br/>• スクリプト＆外部 CAB 自動書換"]
    ST["ローカル Steam 版<br/>(Ver. 1.1.2)"] --> SHAD["build_d3d11_shaders.py<br/>• カスタム HLSL 9種 → DXBC (ctypes d3dcompiler_47)<br/>• Steam 純正 URP シェーダー移植"]
    CONV --> OUT["BepInEx/plugins/ManosabaSwitchPort/<br/>• 変換済み 83 バンドル + manifest.json<br/>• ManosabaSwitchPort.dll"]
    SHAD --> OUT
    OUT --> RUN["ランタイム動作 (BepInEx 6 IL2CPP)<br/>• Priority-0 Addressables Locator 登録<br/>• CacheLocations インプレース統合<br/>• SwitchTitleScreenEffect / SwitchSpriteLocalCoords"]
```

---

## 📦 必要なもの

1. **Steam 版『魔法少女ノ魔女裁判』**（`Ver. 1.1.2`）
2. **BepInEx 6 (Unity.IL2CPP / win-x64)**
   - [BepInEx Bleeding Edge](https://builds.bepinex.dev/projects/bepinex_be) から `BepInEx-Unity.IL2CPP-win-x64` を取得し、`manosaba.exe` と同じフォルダへ展開してください。
3. **Python 3.10+**（[python.org](https://www.python.org/)）— **標準ライブラリのみ・`pip install` 一切不要！**
4. ご自身で用意した **展開済み Switch 版 RomFS フォルダ**（`Data\StreamingAssets\aa\Switch\` および `catalog.bin` を含むフォルダ）

> [!TIP]
> **外部パッケージ不要・Node.js 不要・.NET SDK 不要！**
> テクスチャ展開や LZ4 処理は Pure Python 3 で完結し、カスタム D3D11 シェーダー 9 種は `ctypes` 経由で Windows 標準の `d3dcompiler_47.dll` を直接呼び出してコンパイルします（全体で約 7 秒）。

---

## 🚀 導入手順

1. [**Releases**](https://github.com/Natsumil/manosaba-switch-port/releases/latest) から最新の **`ManosabaSwitchPort_Public_v1.0.0.zip`** をダウンロードして展開します。
2. **`setup.bat`** をダブルクリックします。
3. 自動検出された Steam 版フォルダを確認（見つからない場合は `manosaba.exe` のあるフォルダをドラッグ＆ドロップ）します。
4. **展開済みの Switch 版 RomFS フォルダ** をドラッグ＆ドロップして **Enter** を押します。
5. 約 15 秒で全 83 バンドルの変換・シェーダー生成・プラグイン配置が完了します。通常通り Steam から起動してください！

---

## 🛠️ 設定変更 ＆ デバッグメニュー（任意）

導入後、`BepInEx\config\com.manosaba.switchport.cfg` で設定を変更できます：

```ini
[Debug]
EnableDebugMenu = false  # true にするとゲーム中 F9 キーでデバッグメニューを開けます
```

<details>
<summary><strong>📋 F9 デバッグメニューの機能一覧（クリックで展開）</strong></summary>

`EnableDebugMenu = true` にすると、ゲーム中いつでも **`F9`** キーで 5 タブ構成の検証用メニューを開けます：
- **CutIns**: 全 13 キャラの `CutinSmall_*`、`CutinW1`〜`W4`、`ObjectionCutIn_w` を任意の画面から即再生。
- **Title**: `TitleScreenEffect_1`〜`3` のプレビューおよび `g_gameProgress`（`0` / `6` / `12`）のワンクリック切替＆復元。
- **Stills**: 新規 Switch スチル 16 枚のプレビュー＋ギャラリー 69 枠一括解放。
- **Audio**: 新規 SE 5 種・新規共通裁判ボイス 9 種の試聴。
- **Scenes**: 全 440 スクリプト対応のストーリーブラウザ（章・パート絞込、任意行・`#ラベル` ジャンプ、`*_TrialInit` 自動経由、Switch 追加演出ハイライトジャンプ）。

</details>

<details>
<summary><strong>🔧 技術仕様 ＆ ディレクトリ構成</strong></summary>

- `setup.bat` / `tools/setup.py` — Steam Ver. 1.1.2 向け対話型セットアップウィザード
- `tools/unityfs.py` — Pure-Python UnityFS / SerializedFile v22 リパッカー・LZ4 コーデック・Tegra X1 Block-Linear デスウィズラー
- `tools/typetree_codec.py` — Unity TypeTree バイナリ読み書きコーデック
- `tools/convert_switch_assets.py` — 必要 83 バンドルの抽出変換・スクリプト互換パッチ・外部 CAB 自動書換・`manifest.json` 生成
- `tools/build_d3d11_shaders.py` — `ctypes` 経由で Windows 標準 `d3dcompiler_47.dll` を直接呼び出すカスタム URP ShaderGraph 9 種（`Background_Moya`, `Background_Moya_w`, `GreyScale`, `Chara_Shadow`, `GlassBreakRadial`, `Iuminescence_Silhouette_W`, `Fog`, `Fog_Hiro`, `Noise`）D3D11 ビルダー
- `plugins/ManosabaSwitchPort.dll` — ビルド済み BepInEx 6 IL2CPP プラグイン DLL（Steam Ver. 1.1.2）
- `src/` — プラグイン C# 全ソースコード

</details>

<details>
<summary><strong>❓ トラブルシューティング</strong></summary>

- **MOD が反映されない（バニラで起動する）**: `manosaba.exe` と同じ階層に `winhttp.dll` と `BepInEx\` フォルダがあるか確認し、`BepInEx\LogOutput.log` を確認してください。
- **Steam Deck / Linux (Proton)**: Steam の起動オプションに `WINEDLLOVERRIDES="winhttp=n,b" %command%` を追加してください。
- **アンインストール**: `BepInEx\plugins\ManosabaSwitchPort\` を削除するだけで完全に元に戻せます（セーブデータや本体ファイルは一切改変しません）。

</details>

---

## 📄 ライセンス

[MIT License](./LICENSE)
