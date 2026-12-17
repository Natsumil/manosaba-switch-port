"""Generic Unity 6 SerializedFile TypeTree binary reader and serializer (zero external deps)."""

from __future__ import annotations

import struct
from typing import Any

COMMON_STRINGS: dict[int, str] = {
    0: "AABB", 5: "AnimationClip", 19: "AnimationCurve", 34: "AnimationState", 49: "Array", 55: "Base",
    60: "BitField", 69: "bitset", 76: "bool", 81: "char", 86: "ColorRGBA", 96: "Component", 106: "data",
    111: "deque", 117: "double", 124: "dynamic_array", 138: "FastPropertyName", 155: "first", 161: "float",
    167: "Font", 172: "GameObject", 183: "Generic Mono", 196: "GradientNEW", 208: "GUID", 213: "GUIStyle",
    222: "int", 226: "list", 231: "long long", 241: "map", 245: "Matrix4x4f", 256: "MdFour",
    263: "MonoBehaviour", 277: "MonoScript", 288: "m_ByteSize", 299: "m_Curve", 307: "m_EditorClassIdentifier",
    331: "m_EditorHideFlags", 349: "m_Enabled", 359: "m_ExtensionPtr", 374: "m_GameObject", 387: "m_Index",
    395: "m_IsArray", 405: "m_IsStatic", 416: "m_MetaFlag", 427: "m_Name", 434: "m_ObjectHideFlags",
    452: "m_PrefabInternal", 469: "m_PrefabParentObject", 490: "m_Script", 499: "m_StaticEditorFlags",
    519: "m_Type", 526: "m_Version", 536: "Object", 543: "pair", 548: "PPtr<Component>",
    564: "PPtr<GameObject>", 581: "PPtr<Material>", 596: "PPtr<MonoBehaviour>", 616: "PPtr<MonoScript>",
    633: "PPtr<Object>", 646: "PPtr<Prefab>", 659: "PPtr<Sprite>", 672: "PPtr<TextAsset>",
    688: "PPtr<Texture>", 702: "PPtr<Texture2D>", 718: "PPtr<Transform>", 734: "Prefab", 741: "Quaternionf",
    753: "Rectf", 759: "RectInt", 767: "RectOffset", 778: "second", 785: "set", 789: "short", 795: "size",
    800: "SInt16", 807: "SInt32", 814: "SInt64", 821: "SInt8", 827: "staticvector", 840: "string",
    847: "TextAsset", 857: "TextMesh", 866: "Texture", 874: "Texture2D", 884: "Transform",
    894: "TypelessData", 907: "UInt16", 914: "UInt32", 921: "UInt64", 928: "UInt8", 934: "unsigned int",
    947: "unsigned long long", 966: "unsigned short", 981: "vector", 988: "Vector2f", 997: "Vector3f",
    1006: "Vector4f", 1015: "m_ScriptingClassIdentifier", 1042: "Gradient", 1051: "Type*",
    1057: "int2_storage", 1070: "int3_storage", 1083: "BoundsInt", 1093: "m_CorrespondingSourceObject",
    1121: "m_PrefabInstance", 1138: "m_PrefabAsset", 1152: "FileSize", 1161: "Hash128",
}


def _read_cstr(b: bytes, p: int) -> str:
    e = b.index(0, p)
    return b[p:e].decode("utf-8", errors="replace")


def extract_typetree(buf: bytes, target_class_id: int) -> dict[str, Any] | None:
    pos = buf.index(0, 48) + 1 + 4 + 1
    (type_count,) = struct.unpack_from("<i", buf, pos)
    pos += 4
    for _ in range(type_count):
        (cid,) = struct.unpack_from("<i", buf, pos)
        pos += 4 + 1 + 2
        if cid == 114:
            pos += 16
        pos += 16
        num_nodes, str_buf_len = struct.unpack_from("<ii", buf, pos)
        pos += 8
        nodes_start = pos
        str_start = nodes_start + num_nodes * 32
        str_buf = buf[str_start : str_start + str_buf_len]
        pos = str_start + str_buf_len
        (dep_cnt,) = struct.unpack_from("<i", buf, pos)
        pos += 4 + dep_cnt * 4
        if cid == target_class_id:
            flat = []
            for k in range(num_nodes):
                no = nodes_start + k * 32
                level = buf[no + 2]
                t_flags = buf[no + 3]
                type_off, name_off, byte_size, _, meta_flags = struct.unpack_from("<IIiII", buf, no + 4)

                def get_s(off: int) -> str:
                    if off & 0x80000000:
                        return COMMON_STRINGS.get(off & 0x7FFFFFFF, f"C{off & 0x7FFFFFFF}")
                    return _read_cstr(str_buf, off)

                flat.append(
                    {
                        "level": level,
                        "t_flags": t_flags,
                        "type": get_s(type_off),
                        "name": get_s(name_off),
                        "byte_size": byte_size,
                        "meta_flags": meta_flags,
                        "children": [],
                    }
                )
            stack: list[dict[str, Any]] = []
            for node in flat:
                while stack and stack[-1]["level"] >= node["level"]:
                    stack.pop()
                if stack:
                    stack[-1]["children"].append(node)
                stack.append(node)
            return flat[0]
    return None


_PRIM_READ = {
    "SInt8": ("<b", 1),
    "UInt8": ("<B", 1),
    "char": ("<B", 1),
    "SInt16": ("<h", 2),
    "short": ("<h", 2),
    "UInt16": ("<H", 2),
    "unsigned short": ("<H", 2),
    "SInt32": ("<i", 4),
    "int": ("<i", 4),
    "UInt32": ("<I", 4),
    "unsigned int": ("<I", 4),
    "Type*": ("<I", 4),
    "SInt64": ("<q", 8),
    "long long": ("<q", 8),
    "UInt64": ("<Q", 8),
    "unsigned long long": ("<Q", 8),
    "FileSize": ("<Q", 8),
    "float": ("<f", 4),
    "double": ("<d", 8),
}


def read_node(node: dict[str, Any], buf: bytes, st: list[int]) -> Any:
    align = (node["meta_flags"] & 0x4000) != 0
    t = node["type"]
    if t in _PRIM_READ:
        fmt, sz = _PRIM_READ[t]
        (val,) = struct.unpack_from(fmt, buf, st[0])
        st[0] += sz
    elif t == "bool":
        val = buf[st[0]] != 0
        st[0] += 1
    elif t == "string":
        (length,) = struct.unpack_from("<i", buf, st[0])
        st[0] += 4
        val = buf[st[0] : st[0] + length].decode("utf-8", errors="replace")
        st[0] = (st[0] + length + 3) & ~3
    elif t == "Array":
        (length,) = struct.unpack_from("<i", buf, st[0])
        st[0] += 4
        elem = node["children"][1]
        if elem["type"] in ("UInt8", "SInt8", "char"):
            val = buf[st[0] : st[0] + length]
            st[0] += length
        else:
            val = [read_node(elem, buf, st) for _ in range(length)]
    elif len(node["children"]) == 1 and node["children"][0]["type"] == "Array":
        val = read_node(node["children"][0], buf, st)
    else:
        val = {ch["name"]: read_node(ch, buf, st) for ch in node["children"]}

    if align:
        st[0] = (st[0] + 3) & ~3
    return val


def _write_node(node: dict[str, Any], val: Any, out: bytearray) -> None:
    align = (node["meta_flags"] & 0x4000) != 0
    t = node["type"]
    if t in _PRIM_READ:
        fmt, _ = _PRIM_READ[t]
        if t in ("UInt32", "unsigned int", "Type*"):
            val = int(val) & 0xFFFFFFFF
        out += struct.pack(fmt, val)
    elif t == "bool":
        out.append(1 if val else 0)
    elif t == "string":
        sb = val.encode("utf-8")
        out += struct.pack("<i", len(sb)) + sb
        pad = (4 - (len(out) & 3)) & 3
        if pad:
            out += b"\x00" * pad
    elif t == "Array":
        elem = node["children"][1]
        if isinstance(val, (bytes, bytearray)):
            out += struct.pack("<i", len(val)) + val
        else:
            out += struct.pack("<i", len(val))
            for item in val:
                _write_node(elem, item, out)
    elif len(node["children"]) == 1 and node["children"][0]["type"] == "Array":
        _write_node(node["children"][0], val, out)
    else:
        for ch in node["children"]:
            _write_node(ch, val[ch["name"]], out)

    if align:
        pad = (4 - (len(out) & 3)) & 3
        if pad:
            out += b"\x00" * pad


def serialize_node(root: dict[str, Any], val: Any) -> bytes:
    out = bytearray()
    _write_node(root, val, out)
    return bytes(out)
