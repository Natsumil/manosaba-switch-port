====================================================================
  魔法少女ノ魔女裁判 - Switch版要素移植MOD (ManosabaSwitchPort)
  公開配布用キット v1.0.0（コード＋形式変換ツールのみ・アセット非同梱）
====================================================================

■ このパッケージについて
  本パッケージにはゲーム本体のアセット（画像・音声・シェーダー・
  シナリオデータ等）、暗号鍵、暗号解除・DRM 回避処理は一切含まれていません。
  ご自身で所有する Steam 版および展開済み Switch 版 RomFS データから、
  PC 用 MOD ファイルをローカル環境で変換・生成するためのプログラムのみを
  収録しています。

■ 必要なもの
  1. Steam 版『魔法少女ノ魔女裁判』（Ver. 1.1.2）
  2. BepInEx 6 (Unity.IL2CPP / win-x64)
     ※ https://builds.bepinex.dev/projects/bepinex_be から
       「BepInEx-Unity.IL2CPP-win-x64」を取得し、manosaba.exe と
       同じフォルダへ展開しておいてください。
  3. Python 3.10+ (https://www.python.org/) ※追加 pip パッケージ不要
  4. ご自身で用意した展開済み Switch 版 RomFS フォルダ
     （Data\StreamingAssets\aa\Switch\ および catalog.bin を含むフォルダ）
     ※Node.js や .NET SDK は不要です（Windows 標準の d3dcompiler_47.dll を使用）。

■ 導入手順
  1. この ZIP を任意のフォルダに展開します。
  2. 「setup.bat」をダブルクリックします。
  3. Steam 版のゲームフォルダ（自動検出されます）と、
     展開済みの Switch 版 RomFS フォルダをドラッグ＆ドロップします。
  4. 全83バンドル変換 → Tegra テクスチャ展開 → D3D11 シェーダー再コンパイル →
     プラグイン DLL の配置まで自動で完了します。
  5. 通常通り Steam からゲームを起動してお楽しみください！

■ 設定変更（BepInEx\config\com.manosaba.switchport.cfg）
  [Debug]
  EnableDebugMenu = false  # true にするとゲーム中 F9 でデバッグメニューを開けます

■ 同梱ソースコード
  src\ フォルダに BepInEx プラグインの完全な C# ソースコードが入っています。
  tools\ フォルダに UnityFS リパッカー・Tegra X1 デスウィズラー・
  TypeTree コーデック・D3D11 シェーダービルダーの JavaScript ソースが入っています。
