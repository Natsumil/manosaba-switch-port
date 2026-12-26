"""Convert the 83 required Switch UnityFS AssetBundles to Steam PC format (6000.0.48f1 / Win64).
- Deswizzles all Tegra X1 Block-Linear Texture2Ds and strips m_PlatformBlob
- Patches Switch Naninovel script bundles for Steam compatibility
- Remaps external monoscripts / unitybuiltinassets CABs dynamically for Ver. 1.1.2 / 1.1.1
- Generates manifest.json from Switch's catalog.bin
Zero external dependencies (Python 3.10+ standard library only)."""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from pathlib import Path
from typing import Any

from unityfs import (
    deswizzle_texture_all_mips,
    make_unity_string,
    pack_unityfs,
    parse_full_serialized_file,
    read_unity_string,
    rebuild_serialized_file,
    unpack_unityfs,
)


def replace_unity_string_all(buf: bytes, old_str: str, new_str: str) -> tuple[bytes, int]:
    old_bin = make_unity_string(old_str)
    new_bin = make_unity_string(new_str)
    count = buf.count(old_bin)
    if count == 0:
        return buf, 0
    return buf.replace(old_bin, new_bin), count


def replace_managed_ref_type(
    buf: bytes, old_cls: str, old_ns: str, old_asm: str, new_cls: str, new_ns: str, new_asm: str
) -> tuple[bytes, int]:
    old_bin = make_unity_string(old_cls) + make_unity_string(old_ns) + make_unity_string(old_asm)
    new_bin = make_unity_string(new_cls) + make_unity_string(new_ns) + make_unity_string(new_asm)
    count = buf.count(old_bin)
    if count == 0:
        return buf, 0
    return buf.replace(old_bin, new_bin), count


def process_textures_in_bundle(sf: dict[str, Any], res_s_buf: bytes | None) -> tuple[bytes | None, int]:
    if not res_s_buf:
        return res_s_buf, 0

    tex_entries = []
    for o in sf["objects"]:
        if o["class_id"] != 28:
            continue
        d = o["data"]
        name, p = read_unity_string(d, 0)
        p += 4  # m_ForcedFallbackFormat(4) + downscale(1)+mipLimit(1)+pad(2)? Wait: p0 = after name!
        # Layout after m_Name (aligned):
        #   +0: m_ForcedFallbackFormat(4)
        #   +4: m_Width(4), +8: m_Height(4), +12: m_CompleteImageSize(4), +16: m_MipsStripped(4)
        #   +20: m_TextureFormat(4), +24: m_MipCount(4), +28: m_IsReadable(1), +29: m_IsPreProcessed(1)
        p0 = p - 4
        width, height, img_sz, _, fmt, mip_cnt = struct.unpack_from("<iiiiii", d, p0 + 4)
        is_pre_proc = d[p0 + 29]
        idx_arch = d.find(b"archive:/")
        if idx_arch < 0:
            continue
        stream_off, stream_sz, path_len = struct.unpack_from("<QIi", d, idx_arch - 16)
        blob_pos = p0 + 84
        (blob_len,) = struct.unpack_from("<i", d, blob_pos)
        blob_aligned = (blob_len + 3) & ~3
        stream_offset_pos = idx_arch - 16
        is_swizzled = False
        max_bh_log2 = 4
        if blob_len >= 16 and blob_pos + 4 + blob_aligned + 4 == stream_offset_pos:
            # Recognize the Tegra block-linear header rather than treating
            # any platform blob adjacent to m_StreamData as swizzled.
            version, header_size, max_bh, flags = struct.unpack_from("<IIII", d, blob_pos + 4)
            if version == 0 and header_size == 32 and flags == 0x10007 and 0 <= max_bh <= 5:
                is_swizzled = True
                max_bh_log2 = max_bh
        tex_entries.append(
            {
                "obj": o,
                "name": name,
                "p0": p0,
                "width": width,
                "height": height,
                "fmt": fmt,
                "mip_cnt": mip_cnt,
                "is_pre_proc": is_pre_proc,
                "blob_pos": blob_pos,
                "blob_len": blob_len,
                "max_bh_log2": max_bh_log2,
                "stream_off": stream_off,
                "stream_sz": stream_sz,
                "idx_arch": idx_arch,
                "path_len": path_len,
                "is_swizzled": is_swizzled,
            }
        )

    if not any(t["is_swizzled"] for t in tex_entries):
        return res_s_buf, 0

    tex_entries.sort(key=lambda x: x["stream_off"])
    new_chunks = []
    cur_off = 0
    deswizzled = 0

    for t in tex_entries:
        raw_tex = res_s_buf[t["stream_off"] : t["stream_off"] + t["stream_sz"]]
        if t["is_swizzled"]:
            out_tex = deswizzle_texture_all_mips(raw_tex, t["width"], t["height"], t["fmt"], t["mip_cnt"], t["max_bh_log2"])
            deswizzled += 1
        else:
            out_tex = raw_tex

        # GPU texture upload pointers must be 16-byte aligned. Leave zero
        # padding between textures in the rebuilt .resS resource stream.
        pad = (-cur_off) & 15
        if pad:
            new_chunks.append(b"\x00" * pad)
            cur_off += pad
        new_off = cur_off
        new_sz = len(out_tex)
        new_chunks.append(out_tex)
        cur_off += new_sz

        d = bytearray(t["obj"]["data"])
        struct.pack_into("<i", d, t["p0"] + 12, new_sz)  # m_CompleteImageSize
        d[t["p0"] + 29] = 0  # m_IsPreProcessed = 0
        struct.pack_into("<QI", d, t["idx_arch"] - 16, new_off, new_sz)

        if t["is_swizzled"]:
            blob_aligned = (t["blob_len"] + 3) & ~3
            # Zero out m_PlatformBlob array (len=0) + inline image data (len=0) cleanly
            before = bytes(d[: t["blob_pos"]])
            after = bytes(d[t["blob_pos"] + 4 + blob_aligned :])
            d = bytearray(before + struct.pack("<i", 0) + after)

        t["obj"]["data"] = bytes(d)

    return b"".join(new_chunks), deswizzled


def patch_scripts_in_bundle(sf: dict[str, Any]) -> int:
    exec_ui = 0
    for o in sf["objects"]:
        if o["class_id"] != 114:
            continue
        d, c = replace_unity_string_all(o["data"], "ExecutionUI", "ExecutionButton")
        exec_ui += c
        o["data"] = d
    return exec_ui


def read_bundle_cab(aa_dir: Path, suffix: str) -> str | None:
    for f in aa_dir.iterdir():
        if f.name.endswith(suffix):
            head = f.read_bytes()[:4096].decode("latin1")
            m = re.search(r"CAB-[0-9a-f]{32}", head)
            if m:
                return m.group(0)
    return None


def parse_switch_catalog_entries(cat_path: Path, bundle_info_map: dict[str, Any]) -> dict[str, Any]:
    b = cat_path.read_bytes()
    (keys_offset,) = struct.unpack_from("<I", b, 8)
    (keys_byte_len,) = struct.unpack_from("<I", b, keys_offset - 4)
    num_pairs = keys_byte_len >> 3

    str_cache: dict[tuple[int, str], str] = {}

    def read_cat_str(enc_id: int, sep: str = "/", depth: int = 0) -> str:
        if enc_id == 0xFFFFFFFF or depth > 32:
            return ""
        ck = (enc_id, sep)
        if ck in str_cache:
            return str_cache[ck]
        is_dyn = (enc_id & 0x40000000) != 0
        is_uni = (enc_id & 0x80000000) != 0
        idx = enc_id & 0x3FFFFFFF
        if not is_dyn:
            if idx < 4 or idx >= len(b):
                return ""
            (length,) = struct.unpack_from("<I", b, idx - 4)
            if length > 65536 or idx + length > len(b):
                return ""
            res = b[idx : idx + length].decode("utf-16le" if is_uni else "utf-8", errors="replace")
        else:
            a, c = struct.unpack_from("<II", b, idx)
            sa = read_cat_str(a, sep, depth + 1)
            sc = read_cat_str(c | 0x40000000, sep, depth + 1) if c != 0xFFFFFFFF else ""
            res = sa if not sc else (sc if not sa else f"{sc}{sep}{sa}")
        str_cache[ck] = res
        return res

    # Map bundle filenames & CABs -> dependency graph
    cab_to_bundle = {info["cab"]: bn for bn, info in bundle_info_map.items()}
    bundles_out: dict[str, Any] = {}
    for bn, info in sorted(bundle_info_map.items()):
        deps = [cab_to_bundle[c] for c in info["ext_cabs"] if c in cab_to_bundle and cab_to_bundle[c] != bn]
        bundles_out[bn] = {"cab": info["cab"], "deps": sorted(set(deps))}

    asset_to_bundle: dict[str, str] = {}
    for bn, info in bundle_info_map.items():
        for ap in info["assets"]:
            asset_to_bundle[ap.lower()] = bn

    entries: dict[str, dict[str, str]] = {}
    for i in range(num_pairs):
        (l_off,) = struct.unpack_from("<I", b, keys_offset + i * 8 + 4)
        if l_off < 4 or l_off >= len(b):
            continue
        (list_byte_len,) = struct.unpack_from("<I", b, l_off - 4)
        if list_byte_len > 1_000_000:
            continue
        for j in range(list_byte_len >> 2):
            (loc_off,) = struct.unpack_from("<I", b, l_off + j * 4)
            if loc_off + 28 > len(b):
                continue
            pkey_id, iid_id, _, _, _, _, type_off = struct.unpack_from("<IIIIIII", b, loc_off)
            pkey = read_cat_str(pkey_id, "/")
            iid = read_cat_str(iid_id, "/")
            if not pkey or not iid or iid.endswith(".bundle"):
                continue
            bn = asset_to_bundle.get(iid.lower())
            if not bn:
                continue
            # Read ResourceType name
            rtype = "UnityEngine.Object"
            if 4 <= type_off + 8 <= len(b):
                asm_id, cls_id = struct.unpack_from("<II", b, type_off)
                cls_nm = read_cat_str(cls_id, ".")
                if cls_nm:
                    rtype = cls_nm
            key = f"{pkey}|{iid}|{rtype}"
            entries[key] = {"primaryKey": pkey, "internalId": iid, "bundle": bn, "type": rtype}

    return {
        "bundles": bundles_out,
        "entries": sorted(entries.values(), key=lambda x: x["primaryKey"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--switch-aa", required=True)
    parser.add_argument("--steam-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    switch_aa_root = Path(args.switch_aa)
    switch_aa = switch_aa_root / "Switch"
    switch_catalog = switch_aa_root / "catalog.bin"
    steam_aa = Path(args.steam_dir) / "manosaba_Data" / "StreamingAssets" / "aa" / "StandaloneWindows64"
    out_root = Path(args.out_dir)
    out_bundles = out_root / "bundles"
    out_bundles.mkdir(parents=True, exist_ok=True)

    required_bundles = set(json.loads((Path(__file__).parent / "required_bundles.json").read_text(encoding="utf-8")))
    print(f"[convert_switch_assets] Switch={switch_aa} -> {out_root}")

    ext_cab_remap: list[tuple[bytes, bytes]] = []
    st_mono_cab = read_bundle_cab(steam_aa, "_monoscripts.bundle")
    st_builtin_cab = read_bundle_cab(steam_aa, "_unitybuiltinassets.bundle")
    if st_mono_cab and st_mono_cab != "CAB-453800d550384885247ea13fa1524373":
        ext_cab_remap.append((b"CAB-453800d550384885247ea13fa1524373", st_mono_cab.encode("latin1")))
    if st_builtin_cab and st_builtin_cab != "CAB-6fab7e72677d2552c171d07fcbd52e49":
        ext_cab_remap.append((b"CAB-6fab7e72677d2552c171d07fcbd52e49", st_builtin_cab.encode("latin1")))

    files = sorted(f.name for f in switch_aa.iterdir() if f.name.endswith(".bundle") and f.name in required_bundles)
    print(f"Converting {len(files)} Switch bundles -> {out_bundles}...")

    total_deswizzled = 0
    total_exec = 0
    bundle_info_map: dict[str, Any] = {}

    for fname in files:
        ufs = unpack_unityfs(switch_aa / fname)
        sf_node = next(n for n in ufs["nodes"] if not n["name"].endswith((".resS", ".resource")))
        res_s_node = next((n for n in ufs["nodes"] if n["name"].endswith(".resS")), None)
        res_s_buf = ufs["files"][res_s_node["name"]] if res_s_node else None

        sf = parse_full_serialized_file(ufs["files"][sf_node["name"]])

        # Extract AssetBundle container paths & external CABs
        container_paths: list[str] = []
        for o in sf["objects"]:
            if o["class_id"] != 142:
                continue
            d = o["data"]
            _, p = read_unity_string(d, 0)
            (preload_cnt,) = struct.unpack_from("<i", d, p)
            p += 4 + preload_cnt * 12
            (cont_cnt,) = struct.unpack_from("<i", d, p)
            p += 4
            for _ in range(cont_cnt):
                ap, p = read_unity_string(d, p)
                p += 20
                if ap:
                    container_paths.append(ap)

        ext_cabs = sorted(
            set(re.findall(r"CAB-[0-9a-f]{32}", sf["meta_after_objs"].decode("latin1"))) - {sf_node["name"]}
        )

        # Deswizzle Tegra X1 textures
        res_s_buf, desw = process_textures_in_bundle(sf, res_s_buf)
        if desw > 0:
            total_deswizzled += desw
            print(f"  [Deswizzled {desw} tex] {fname}")

        # Patch scripts for Steam compatibility
        if fname.startswith("naninovel-scripts_"):
            total_exec += patch_scripts_in_bundle(sf)

        # Remap external monoscripts / unitybuiltinassets CABs for target Steam build
        for old_cab, new_cab in ext_cab_remap:
            sf["meta_after_objs"] = sf["meta_after_objs"].replace(old_cab, new_cab)

        rebuilt_sf = rebuild_serialized_file(sf, "6000.0.48f1", 19)
        out_nodes = []
        for n in ufs["nodes"]:
            if n is sf_node:
                out_nodes.append({"name": n["name"], "flags": n["flags"], "data": rebuilt_sf})
            elif n is res_s_node:
                out_nodes.append({"name": n["name"], "flags": n["flags"], "data": res_s_buf})
            else:
                out_nodes.append({"name": n["name"], "flags": n["flags"], "data": ufs["files"][n["name"]]})

        (out_bundles / fname).write_bytes(pack_unityfs(out_nodes, "6000.0.48f1"))
        bundle_info_map[fname] = {
            "cab": sf_node["name"],
            "ext_cabs": ext_cabs,
            "assets": sorted(set(container_paths)),
        }

    print(f"\nConverted {len(files)} bundles!")
    print(f"  Total deswizzled Tegra textures: {total_deswizzled}")
    print(f"  Script patches: ExecutionUI={total_exec}")

    manifest = parse_switch_catalog_entries(switch_catalog, bundle_info_map)
    (out_root / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nWrote manifest.json: {len(manifest['bundles'])} bundles, {len(manifest['entries'])} addressable entries!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
