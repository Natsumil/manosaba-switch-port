"""Interactive local setup wizard for ManosabaSwitchPort (Python 3.10+, zero pip dependencies)."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

try:
    import winreg
except ImportError:
    winreg = None


def find_steam_manosaba_dir() -> Path | None:
    if winreg is None:
        return None
    roots: list[str] = []
    for hive, subkey in (
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam"),
        (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
    ):
        try:
            with winreg.OpenKey(hive, subkey) as k:
                for name in ("InstallPath", "SteamPath"):
                    try:
                        val, _ = winreg.QueryValueEx(k, name)
                        if val and val not in roots:
                            roots.append(val)
                            break
                    except OSError:
                        pass
        except OSError:
            pass

    libs: list[str] = []
    for r in roots:
        if r not in libs:
            libs.append(r)
        vdf = Path(r) / "steamapps" / "libraryfolders.vdf"
        if vdf.is_file():
            txt = vdf.read_text(encoding="utf-8", errors="ignore")
            for m in re.finditer(r'"path"\s+"([^"]+)"', txt):
                p = m.group(1).replace("\\\\", "\\")
                if p not in libs:
                    libs.append(p)

    for lib in libs:
        common = Path(lib) / "steamapps" / "common"
        if not common.is_dir():
            continue
        for child in common.iterdir():
            if child.is_dir() and (child / "manosaba.exe").is_file():
                return child
    return None


def main() -> int:
    print("================================================================")
    print("  ManosabaSwitchPort - Local Asset Converter & Installer (v1.0.0)")
    print("  Zero game assets included / Pure Python 3 (no pip required)")
    print("================================================================\n")

    tools_dir = Path(__file__).resolve().parent
    kit_root = tools_dir.parent
    plugins_dir = kit_root / "plugins"
    nopause = bool(os.environ.get("MANOSABA_INSTALLER_NOPAUSE"))

    # 1. Locate Steam game folder
    game_dir_env = os.environ.get("MANOSABA_STEAM_DIR")
    game_dir: Path | None = Path(game_dir_env) if game_dir_env else find_steam_manosaba_dir()
    if game_dir and not game_dir_env:
        print(f"Detected Steam installation: {game_dir}")
        ans = input("Install to this folder? [Y/n]: ").strip()
        if ans.lower().startswith("n"):
            game_dir = None

    while not game_dir or not (game_dir / "manosaba.exe").is_file():
        if game_dir:
            print(f"[Error] manosaba.exe not found in: {game_dir}")
        raw = input("\nDrag & drop your Steam game folder (containing manosaba.exe) and press Enter:\n> ").strip().strip('"')
        if not raw:
            return 1
        game_dir = Path(raw)

    aa_dir = game_dir / "manosaba_Data" / "StreamingAssets" / "aa" / "StandaloneWindows64"
    mono_bundles = list(aa_dir.glob("*_monoscripts.bundle"))
    if not mono_bundles:
        print(f"[Error] *_monoscripts.bundle not found in: {aa_dir}")
        if not nopause:
            input("Press Enter to exit...")
        return 1

    mono_name = mono_bundles[0].name
    if not mono_name.startswith("55380811edfdb64537c6fcb0ac6baaca"):
        print(f"[Warning] Expected Steam Ver. 1.1.2, found ({mono_name}). Proceeding anyway.")
    else:
        print("Detected version: Steam Ver. 1.1.2")

    # 2. Locate user's extracted Switch RomFS folder
    sw_env = os.environ.get("MANOSABA_SWITCH_ROMFS")
    sw_input: Path | None = Path(sw_env) if sw_env else None
    sw_aa_root: Path | None = None
    while sw_aa_root is None:
        if sw_input is None:
            raw = input("\nDrag & drop your extracted Switch RomFS folder (containing Data\\StreamingAssets\\aa\\Switch) and press Enter:\n> ").strip().strip('"')
            if not raw:
                return 1
            sw_input = Path(raw)
        for cand in (sw_input / "Data" / "StreamingAssets" / "aa", sw_input / "StreamingAssets" / "aa", sw_input):
            if (cand / "Switch").is_dir() and (cand / "catalog.bin").is_file():
                sw_aa_root = cand
                break
        if sw_aa_root is None:
            print(f"[Error] Could not find Data\\StreamingAssets\\aa\\Switch + catalog.bin in: {sw_input}")
            sw_input = None

    out_mod_dir = game_dir / "BepInEx" / "plugins" / "ManosabaSwitchPort"
    out_mod_dir.mkdir(parents=True, exist_ok=True)

    # 3. Convert 83 Switch bundles -> Steam PC format
    print("\n=== Step 1/3: Converting 83 Switch AssetBundles to PC format... ===")
    r1 = subprocess.run(
        [
            sys.executable,
            str(tools_dir / "convert_switch_assets.py"),
            f"--switch-aa={sw_aa_root}",
            f"--steam-dir={game_dir}",
            f"--out-dir={out_mod_dir}",
        ]
    )
    if r1.returncode != 0:
        print("[Error] Asset conversion failed.")
        if not nopause:
            input("Press Enter to exit...")
        return r1.returncode

    # 4. Compile & patch D3D11 shaders
    print("\n=== Step 2/3: Compiling 9 custom D3D11 shaders & patching materials... ===")
    r2 = subprocess.run(
        [
            sys.executable,
            str(tools_dir / "build_d3d11_shaders.py"),
            f"--steam-dir={game_dir}",
            f"--out-dir={out_mod_dir}",
        ]
    )
    if r2.returncode != 0:
        print("[Error] D3D11 shader build failed.")
        if not nopause:
            input("Press Enter to exit...")
        return r2.returncode

    # 5. Copy plugin DLL & default config
    print("\n=== Step 3/3: Installing plugin DLL & default config... ===")
    shutil.copy2(plugins_dir / "ManosabaSwitchPort.dll", out_mod_dir / "ManosabaSwitchPort.dll")
    cfg_dir = game_dir / "BepInEx" / "config"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    cfg_path = cfg_dir / "com.manosaba.switchport.cfg"
    if not cfg_path.exists():
        cfg_path.write_text("[Debug]\nEnableDebugMenu = false\n", encoding="utf-8")

    print("\n================================================================")
    print("  Installation complete!")
    print("================================================================")
    print(f"Installed to: {out_mod_dir}")
    if not (game_dir / "winhttp.dll").is_file():
        print("\n[Note] BepInEx 6 (Unity.IL2CPP win-x64) is not yet installed in this folder.")
        print("       Extract BepInEx-Unity.IL2CPP-win-x64 next to manosaba.exe before launching.")
    else:
        print("\nLaunch the game normally via Steam!")

    if not nopause:
        input("\nPress Enter to exit...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
