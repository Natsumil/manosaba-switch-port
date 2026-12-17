"""Pure-Python UnityFS unpacker/packer, LZ4 raw block codec, SerializedFile v22 parser/rebuilder,
and Tegra X1 Block-Linear texture deswizzler (zero external dependencies)."""

from __future__ import annotations

import hashlib
import struct
from pathlib import Path
from typing import Any

# Optional acceleration if user happens to have `lz4` installed; otherwise pure-Python fallback is used.
try:
    import lz4.block as _lz4_block  # type: ignore
except ImportError:
    _lz4_block = None


# ============================================================
# 1. LZ4 Raw Block Decompress & Compress (zero external deps)
# ============================================================
def lz4_decompress(src: bytes | memoryview, dst_size: int) -> bytes:
    if _lz4_block is not None:
        return _lz4_block.decompress(bytes(src), uncompressed_size=dst_size)

    src_mv = memoryview(src)
    dst = bytearray(dst_size)
    si = 0
    di = 0
    s_len = len(src_mv)
    while si < s_len and di < dst_size:
        token = src_mv[si]
        si += 1
        lit_len = token >> 4
        if lit_len == 15:
            while True:
                b = src_mv[si]
                si += 1
                lit_len += b
                if b != 255:
                    break
        if lit_len:
            dst[di : di + lit_len] = src_mv[si : si + lit_len]
            si += lit_len
            di += lit_len
        if si >= s_len or di >= dst_size:
            break
        offset = src_mv[si] | (src_mv[si + 1] << 8)
        si += 2
        match_len = (token & 0x0F) + 4
        if (token & 0x0F) == 15:
            while True:
                b = src_mv[si]
                si += 1
                match_len += b
                if b != 255:
                    break
        ref = di - offset
        if offset >= match_len:
            dst[di : di + match_len] = dst[ref : ref + match_len]
            di += match_len
        else:
            for _ in range(match_len):
                dst[di] = dst[ref]
                di += 1
                ref += 1
    return bytes(dst[:di])


def lz4_compress_raw_block(src: bytes) -> bytes:
    if _lz4_block is not None:
        return _lz4_block.compress(src, store_size=False)

    n = len(src)
    if n == 0:
        return b""
    hdr = bytearray()
    if n < 15:
        hdr.append(n << 4)
    else:
        hdr.append(0xF0)
        rem = n - 15
        while rem >= 255:
            hdr.append(255)
            rem -= 255
        hdr.append(rem)
    return bytes(hdr) + src


# ============================================================
# 2. String helpers
# ============================================================
def read_cstr(buf: bytes | memoryview, pos: int) -> tuple[str, int]:
    b = bytes(buf) if isinstance(buf, memoryview) else buf
    end = b.index(0, pos)
    return b[pos:end].decode("utf-8", errors="replace"), end + 1


def read_unity_string(buf: bytes | memoryview, pos: int) -> tuple[str, int]:
    (length,) = struct.unpack_from("<i", buf, pos)
    pos += 4
    s = bytes(buf[pos : pos + length]).decode("utf-8", errors="replace")
    pos += (length + 3) & ~3
    return s, pos


def make_unity_string(s: str) -> bytes:
    sb = s.encode("utf-8")
    pad = (4 - (len(sb) & 3)) & 3
    return struct.pack("<i", len(sb)) + sb + (b"\x00" * pad)


# ============================================================
# 3. UnityFS Unpacker & Packer
# ============================================================
def unpack_unityfs(bundle_path: str | Path) -> dict[str, Any]:
    b = Path(bundle_path).read_bytes()
    sig, pos = read_cstr(b, 0)
    if sig != "UnityFS":
        raise ValueError(f"Not a UnityFS bundle: {sig!r}")
    (format_ver,) = struct.unpack_from(">I", b, pos)
    pos += 4
    _, pos = read_cstr(b, pos)  # unityVer
    unity_rev, pos = read_cstr(b, pos)
    size, comp_bi_sz, uncomp_bi_sz, flags = struct.unpack_from(">qIII", b, pos)
    pos += 20

    if format_ver >= 7:
        pos = (pos + 15) & ~15

    if flags & 0x80:
        bi_raw = b[len(b) - comp_bi_sz :]
        data_start = pos
    else:
        bi_raw = b[pos : pos + comp_bi_sz]
        data_start = pos + comp_bi_sz

    comp_type = flags & 0x3F
    if comp_type == 0:
        bi = bi_raw
    elif comp_type in (2, 3):
        bi = lz4_decompress(bi_raw, uncomp_bi_sz)
    else:
        raise ValueError(f"Unsupported BlocksInfo compression: {comp_type}")

    bp = 16  # skip 16-byte hash
    (block_count,) = struct.unpack_from(">i", bi, bp)
    bp += 4
    blocks = []
    for _ in range(block_count):
        u_sz, c_sz, b_flags = struct.unpack_from(">IIH", bi, bp)
        bp += 10
        blocks.append((u_sz, c_sz, b_flags))

    (node_count,) = struct.unpack_from(">i", bi, bp)
    bp += 4
    nodes = []
    for _ in range(node_count):
        off, n_sz, n_flags = struct.unpack_from(">qqI", bi, bp)
        bp += 20
        name, bp = read_cstr(bi, bp)
        nodes.append({"offset": off, "size": n_sz, "flags": n_flags, "name": name})

    if flags & 0x200:
        data_start = (data_start + 15) & ~15

    chunks = []
    dp = data_start
    for u_sz, c_sz, b_flags in blocks:
        raw = b[dp : dp + c_sz]
        dp += c_sz
        bc = b_flags & 0x3F
        if bc == 0:
            chunks.append(raw)
        elif bc in (2, 3):
            chunks.append(lz4_decompress(raw, u_sz))
        else:
            raise ValueError(f"Unsupported block compression: {bc}")
    full_data = b"".join(chunks)

    files = {n["name"]: full_data[n["offset"] : n["offset"] + n["size"]] for n in nodes}
    return {"unity_rev": unity_rev, "flags": flags, "nodes": nodes, "files": files}


def pack_unityfs(nodes: list[dict[str, Any]], unity_rev: str = "6000.0.48f1") -> bytes:
    data_chunks = []
    node_entries = []
    cur_off = 0
    for n in nodes:
        d = n["data"]
        node_entries.append((cur_off, len(d), n["flags"], n["name"]))
        data_chunks.append(d)
        cur_off += len(d)
    full_data = b"".join(data_chunks)

    # BlocksInfo (uncompressed, single uncompressed data block for maximum compatibility & speed)
    bi = bytearray(16)  # 16-byte hash
    bi += struct.pack(">i", 1)
    bi += struct.pack(">IIH", len(full_data), len(full_data), 0x0040)
    bi += struct.pack(">i", len(node_entries))
    for off, sz, fl, name in node_entries:
        bi += struct.pack(">qqI", off, sz, fl)
        bi += name.encode("utf-8") + b"\x00"

    flags = 0x00000040 | 0x00000200
    head_fixed = b"UnityFS\x00" + struct.pack(">I", 8) + b"5.x.x\x00" + unity_rev.encode("utf-8") + b"\x00"
    header_len_unaligned = len(head_fixed) + 20
    header_len_aligned = (header_len_unaligned + 15) & ~15
    data_start_aligned = (header_len_aligned + len(bi) + 15) & ~15
    total_size = data_start_aligned + len(full_data)

    return (
        head_fixed
        + struct.pack(">qIII", total_size, len(bi), len(bi), flags)
        + b"\x00" * (header_len_aligned - header_len_unaligned)
        + bytes(bi)
        + b"\x00" * (data_start_aligned - (header_len_aligned + len(bi)))
        + full_data
    )


# ============================================================
# 4. Tegra X1 Block-Linear Texture Deswizzler
# ============================================================
_FORMAT_BLOCK_INFO: dict[int, tuple[int, int, int]] = {
    1: (1, 1, 1),    # Alpha8
    3: (3, 1, 1),    # RGB24
    4: (4, 1, 1),    # RGBA32
    10: (8, 4, 4),   # DXT1 / BC1
    12: (16, 4, 4),  # DXT5 / BC3
    14: (4, 1, 1),   # BGRA32
    24: (16, 4, 4),  # BC6H
    25: (16, 4, 4),  # BC7
    26: (8, 4, 4),   # BC4
    27: (16, 4, 4),  # BC5
    63: (1, 1, 1),   # R8
}


def _div_ceil(a: int, b: int) -> int:
    return (a + b - 1) // b


def _get_block_height_gobs(height_blocks: int, max_bh_log2: int) -> int:
    bh = 1 << max_bh_log2
    while bh > 1 and (bh >> 1) * 8 >= height_blocks:
        bh >>= 1
    return bh


def deswizzle_tegra_mip(src: bytes | memoryview, width_px: int, height_px: int, fmt: int, max_bh_log2: int) -> tuple[bytes, int]:
    info = _FORMAT_BLOCK_INFO.get(fmt)
    if info is None:
        raise ValueError(f"Unsupported swizzled texture format: {fmt}")
    bpb, bw, bh = info
    w_blocks = _div_ceil(width_px, bw)
    h_blocks = _div_ceil(height_px, bh)

    gob_w = 64
    gob_h = 8
    block_height = _get_block_height_gobs(h_blocks, max_bh_log2)
    width_bytes = w_blocks * bpb
    gobs_x = _div_ceil(width_bytes, gob_w)
    blocks_y = _div_ceil(h_blocks, gob_h * block_height)

    gob_size = 512
    block_size = gob_size * block_height
    row_of_blocks_size = gobs_x * block_size
    bh_rows = gob_h * block_height

    src_mv = memoryview(src)
    src_len = len(src_mv)
    dst = bytearray(width_bytes * h_blocks)

    # Copy by 16-byte GOB sectors (4x-16x faster than per-pixel Python loops!)
    sectors_per_row = _div_ceil(width_bytes, 16)
    for y in range(h_blocks):
        by = y // bh_rows
        in_block_y = y % bh_rows
        gy = in_block_y // gob_h
        iy = in_block_y & 7
        y_gob_part = ((iy >> 1) << 6) + ((iy & 1) << 4)
        base_row_src = by * row_of_blocks_size + gy * gob_size + y_gob_part
        dst_row_off = y * width_bytes

        for s in range(sectors_per_row):
            xb = s << 4
            gx = xb >> 6
            ix = xb & 63
            in_gob_x = ((ix >> 5) << 8) + (((ix & 0x1F) >> 4) << 5)
            src_off = base_row_src + gx * block_size + in_gob_x
            copy_len = min(16, width_bytes - xb)
            if src_off + copy_len <= src_len:
                dst[dst_row_off + xb : dst_row_off + xb + copy_len] = src_mv[src_off : src_off + copy_len]

    return bytes(dst), blocks_y * row_of_blocks_size


def deswizzle_texture_all_mips(src: bytes, width: int, height: int, fmt: int, mip_count: int, max_bh_log2: int) -> bytes:
    chunks = []
    src_mv = memoryview(src)
    src_off = 0
    w, h = width, height
    for _ in range(mip_count):
        dst, sw_sz = deswizzle_tegra_mip(src_mv[src_off:], w, h, fmt, max_bh_log2)
        chunks.append(dst)
        src_off += sw_sz
        if w == 1 and h == 1:
            break
        w = max(1, w >> 1)
        h = max(1, h >> 1)
    return b"".join(chunks)


# ============================================================
# 5. Unity 6 SerializedFile v22 Parser & Rebuilder
# ============================================================
def parse_full_serialized_file(buf: bytes) -> dict[str, Any]:
    (version,) = struct.unpack_from(">I", buf, 8)
    if version < 22:
        raise ValueError(f"Expected SerializedFile v22+, got {version}")
    if buf[16] != 0:
        raise ValueError("Expected little-endian SerializedFile")
    (metadata_size,) = struct.unpack_from(">I", buf, 20)
    file_size, data_offset = struct.unpack_from(">qq", buf, 24)

    pos = 48
    unity_ver, pos = read_cstr(buf, pos)
    (target_platform,) = struct.unpack_from("<i", buf, pos)
    pos += 4
    enable_type_tree = buf[pos] != 0
    pos += 1

    (type_count,) = struct.unpack_from("<i", buf, pos)
    pos += 4
    types = []
    for _ in range(type_count):
        (class_id,) = struct.unpack_from("<i", buf, pos)
        pos += 4 + 1 + 2
        if class_id == 114:
            pos += 16
        pos += 16
        if enable_type_tree:
            num_nodes, str_buf_len = struct.unpack_from("<ii", buf, pos)
            pos += 8 + num_nodes * 32 + str_buf_len
            (dep_cnt,) = struct.unpack_from("<i", buf, pos)
            pos += 4 + dep_cnt * 4
        types.append({"class_id": class_id})

    meta_before_objs = buf[48:pos]
    (obj_count,) = struct.unpack_from("<i", buf, pos)
    pos += 4

    objects = []
    for _ in range(obj_count):
        pos = (pos + 3) & ~3
        path_id, byte_start, byte_size, type_idx = struct.unpack_from("<qqIi", buf, pos)
        pos += 24
        abs_off = data_offset + byte_start
        objects.append(
            {
                "path_id": path_id,
                "type_idx": type_idx,
                "class_id": types[type_idx]["class_id"],
                "data": buf[abs_off : abs_off + byte_size],
            }
        )

    meta_end = 48 + metadata_size
    meta_after_objs = buf[pos:meta_end]

    return {
        "version": version,
        "unity_ver": unity_ver,
        "target_platform": target_platform,
        "enable_type_tree": enable_type_tree,
        "types": types,
        "meta_before_objs": meta_before_objs,
        "meta_after_objs": meta_after_objs,
        "objects": objects,
    }


def rebuild_serialized_file(sf: dict[str, Any], new_unity_ver: str = "6000.0.48f1", new_platform: int = 19) -> bytes:
    old_meta = sf["meta_before_objs"]
    zero_idx = old_meta.index(0)
    new_ver_bytes = new_unity_ver.encode("utf-8") + b"\x00"
    rest_after_ver = bytearray(old_meta[zero_idx + 1 :])
    struct.pack_into("<i", rest_after_ver, 0, new_platform)
    patched_before = new_ver_bytes + bytes(rest_after_ver)

    obj_table = bytearray()
    obj_table += struct.pack("<i", len(sf["objects"]))
    data_chunks = []
    cur_data_off = 0

    for o in sf["objects"]:
        cur_data_off = (cur_data_off + 7) & ~7
        # Align object table entry to 4 bytes relative to start of file (48 + len(patched_before) + len(obj_table))
        abs_tbl_pos = 48 + len(patched_before) + len(obj_table)
        tbl_pad = (4 - (abs_tbl_pos & 3)) & 3
        if tbl_pad:
            obj_table += b"\x00" * tbl_pad
        obj_table += struct.pack("<qqIi", o["path_id"], cur_data_off, len(o["data"]), o["type_idx"])
        data_chunks.append((cur_data_off, o["data"]))
        cur_data_off += len(o["data"])

    meta_buf = patched_before + bytes(obj_table) + sf["meta_after_objs"]
    meta_size = len(meta_buf)
    data_offset = max(4096, (48 + meta_size + 15) & ~15)
    pre_data_pad = b"\x00" * (data_offset - (48 + meta_size))

    data_buf = bytearray(cur_data_off)
    for off, d in data_chunks:
        data_buf[off : off + len(d)] = d

    file_size = data_offset + len(data_buf)
    file_hdr = struct.pack(">IIIBBBBIIqqq", 0, 0, sf["version"], 0, 0, 0, 0, 0, meta_size, file_size, data_offset, 0)
    return file_hdr + meta_buf + pre_data_pad + bytes(data_buf)
