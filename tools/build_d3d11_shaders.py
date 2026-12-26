"""Compile the 9 custom URP ShaderGraph D3D11 shaders via Windows built-in d3dcompiler_47.dll (ctypes)
and patch general-materials_assets_all.bundle using native Steam shaders from the user's own Steam install.
Zero external dependencies (Python 3.10+ standard library only)."""

from __future__ import annotations

import argparse
import ctypes
import struct
from pathlib import Path
from typing import Any

from typetree_codec import extract_typetree, read_node, serialize_node
from unityfs import (
    lz4_compress_raw_block,
    lz4_decompress,
    pack_unityfs,
    parse_full_serialized_file,
    rebuild_serialized_file,
    unpack_unityfs,
)


# ============================================================
# 1. Native Windows d3dcompiler_47.dll HLSL -> DXBC compiler via ctypes
# ============================================================
class _ID3DBlobVtbl(ctypes.Structure):
    _fields_ = [
        ("QueryInterface", ctypes.c_void_p),
        ("AddRef", ctypes.c_void_p),
        ("Release", ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_void_p)),
        ("GetBufferPointer", ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p)),
        ("GetBufferSize", ctypes.CFUNCTYPE(ctypes.c_size_t, ctypes.c_void_p)),
    ]


class _ID3DBlob(ctypes.Structure):
    _fields_ = [("lpVtbl", ctypes.POINTER(_ID3DBlobVtbl))]


_d3dcompiler = ctypes.WinDLL("d3dcompiler_47.dll")
_D3DCompile = _d3dcompiler.D3DCompile
_D3DCompile.argtypes = [
    ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p,
    ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_char_p, ctypes.c_char_p,
    ctypes.c_uint32, ctypes.c_uint32,
    ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p),
]
_D3DCompile.restype = ctypes.c_long


def _read_and_release_blob(blob_ptr: int) -> bytes:
    blob = ctypes.cast(blob_ptr, ctypes.POINTER(_ID3DBlob)).contents
    vtbl = blob.lpVtbl.contents
    ptr = vtbl.GetBufferPointer(blob_ptr)
    sz = vtbl.GetBufferSize(blob_ptr)
    data = ctypes.string_at(ptr, sz)
    vtbl.Release(blob_ptr)
    return data


def compile_hlsl(name: str, src: str, entry: str, target: str) -> bytes:
    src_b = src.encode("utf-8")
    code_ptr = ctypes.c_void_p()
    err_ptr = ctypes.c_void_p()
    hr = _D3DCompile(
        src_b, len(src_b), f"{name}_{entry}.hlsl".encode("utf-8"),
        None, None, entry.encode("utf-8"), target.encode("utf-8"),
        1 << 15, 0, ctypes.byref(code_ptr), ctypes.byref(err_ptr),
    )
    if hr != 0:
        msg = _read_and_release_blob(err_ptr.value).decode("utf-8", errors="replace") if err_ptr.value else f"HR=0x{hr & 0xFFFFFFFF:X}"
        raise RuntimeError(f"D3DCompile failed for {name}/{entry}: {msg}")
    if err_ptr.value:
        _read_and_release_blob(err_ptr.value)
    return _read_and_release_blob(code_ptr.value)


# ============================================================
# 2. Custom URP ShaderGraph HLSL definitions (D3D11 ps_4_0 / vs_4_0)
# ============================================================
SIMPLE_NOISE_HLSL = """
float sg_hash(int2 p) {
    int y = p.y ^ 0x41C64E6D;
    int h = y * (p.x + y);
    uint u = (uint)((h ^ (int)((uint)h >> 5)) * 0x27D4EB2D);
    return (float)(u >> 8) * 5.96046519e-8;
}
float sg_valueNoise(float2 uv) {
    float2 i = floor(uv);
    float2 f = frac(uv);
    float2 u = f * f * (3.0 - 2.0 * f);
    int2 i0 = int2((int)i.x, (int)i.y);
    int2 i1 = i0 + int2(1, 1);
    float r0 = sg_hash(int2(i0.x, i0.y));
    float r1 = sg_hash(int2(i1.x, i0.y));
    float r2 = sg_hash(int2(i0.x, i1.y));
    float r3 = sg_hash(int2(i1.x, i1.y));
    return lerp(lerp(r0, r1, u.x), lerp(r2, r3, u.x), u.y);
}
float Unity_SimpleNoise(float2 uv, float scale) {
    float t = 0.0;
    t += sg_valueNoise(uv * (scale * 0.25)) * 0.5;
    t += sg_valueNoise(uv * (scale * 0.5)) * 0.25;
    t += sg_valueNoise(uv * scale) * 0.125;
    return t;
}
float3 LinearToSRGB_SG(float3 c) {
    float3 lo = c * 12.9232102;
    float3 hi = pow(max(abs(c), 1e-6), 0.41666666) * 1.055 - 0.055;
    return (c <= 0.0031308) ? lo : hi;
}
"""

MOYA_HLSL = SIMPLE_NOISE_HLSL + """
cbuffer Globals : register(b0) { float4 _Time; };
cbuffer UnityPerMaterial : register(b1) {
    float4 _FogColorA;
    float4 _FogColorB;
    float4 _AccentColor;
    float _FogAmount;
    float _SwirlSpeed;
};
struct PSIn { float4 pos : SV_POSITION; float4 uv : INTERP0; float4 color : INTERP1; };
float4 frag(PSIn i) : SV_Target {
    float2 uv = i.uv.xy;
    float t = _Time.y * _SwirlSpeed;
    float s1 = Unity_SimpleNoise(uv + t, 10.0);
    float s2 = Unity_SimpleNoise(uv - t + 1.0, 10.0);
    float s3 = Unity_SimpleNoise(uv, 30.0);
    float swirl = s1 + s2 + s3;
    float n = Unity_SimpleNoise(uv + swirl, 30.0);
    if (n - _FogAmount < 0.0) discard;
    float3 rgb = lerp(_FogColorA.rgb, _FogColorB.rgb, swirl * n);
    return float4(rgb, n);
}"""

SHADER_SPECS = [
    {
        "name": "Shader Graphs/Chara_Shadow",
        "use_sprite_color": False,
        "cb_globals": [{"name": "_GlobalMipBias", "off": 64, "dim": 2}],
        "cb_mat": [{"name": "_Color", "off": 0, "dim": 4}, {"name": "_Float", "off": 16, "dim": 1}],
        "textures": [{"name": "_MainTex", "slot": 0}],
        "hlsl": """
cbuffer Globals : register(b0) { float4 _PadG[4]; float4 _GlobalMipBias; };
cbuffer UnityPerMaterial : register(b1) { float4 _Color; float _Float; };
Texture2D _MainTex : register(t0);
SamplerState sampler_MainTex : register(s0);
struct PSIn { float4 pos : SV_POSITION; float4 uv : INTERP0; float4 color : INTERP1; };
float4 frag(PSIn i) : SV_Target {
    float a = _MainTex.SampleBias(sampler_MainTex, i.uv.xy, _GlobalMipBias.x).a * _Float;
    float3 rgb = _Color.rgb * a + (1.0 - a);
    return float4(rgb, a);
}""",
    },
    {
        "name": "Shader Graphs/Iuminescence_Silhouette_W",
        "use_sprite_color": False,
        "cb_globals": [{"name": "_GlobalMipBias", "off": 64, "dim": 2}],
        "cb_mat": [
            {"name": "_Color", "off": 0, "dim": 4},
            {"name": "_Tick", "off": 16, "dim": 1},
            {"name": "_transparent", "off": 20, "dim": 1},
        ],
        "textures": [{"name": "_MainTex", "slot": 0}],
        "hlsl": """
cbuffer Globals : register(b0) { float4 _PadG[4]; float4 _GlobalMipBias; };
cbuffer UnityPerMaterial : register(b1) { float4 _Color; float _Tick; float _transparent; };
Texture2D _MainTex : register(t0);
SamplerState sampler_MainTex : register(s0);
struct PSIn { float4 pos : SV_POSITION; float4 uv : INTERP0; float4 color : INTERP1; };
float4 frag(PSIn i) : SV_Target {
    float3 t = _MainTex.SampleBias(sampler_MainTex, i.uv.xy, _GlobalMipBias.x).rgb;
    return float4(t * _Color.rgb, t.r * _transparent);
}""",
    },
    {
        "name": "Shader Graphs/GreyScale",
        "use_sprite_color": True,
        "vs_hlsl": """
cbuffer Globals : register(b0) { float4 _PadG[78]; float4x4 unity_MatrixVP; };
cbuffer UnityPerDraw : register(b1) { float4x4 unity_ObjectToWorld; float4 _PadD[39]; float4 unity_SpriteColor; float4 unity_SpriteProps; };
struct VSIn { float3 pos : POSITION; float4 col : COLOR; float2 uv : TEXCOORD0; };
struct VSOut { float4 pos : SV_POSITION; float4 col : COLOR; float2 uv : TEXCOORD0; };
VSOut vert(VSIn v) {
    VSOut o;
    float3 p = float3(v.pos.xy * unity_SpriteProps.xy, v.pos.z);
    float4 wp = mul(unity_ObjectToWorld, float4(p, 1.0));
    o.pos = mul(unity_MatrixVP, wp);
    o.col = v.col * unity_SpriteColor;
    o.uv = v.uv;
    return o;
}""",
        "cb_globals": [{"name": "_GlobalMipBias", "off": 64, "dim": 2}],
        "cb_mat": [
            {"name": "_Color", "off": 0, "dim": 4},
            {"name": "_Opacity", "off": 16, "dim": 1},
            {"name": "_CurveIntensity", "off": 20, "dim": 1},
        ],
        "textures": [{"name": "_MainTex", "slot": 0}, {"name": "_CurveTexture", "slot": 1}],
        "hlsl": """
cbuffer Globals : register(b0) { float4 _PadG[4]; float4 _GlobalMipBias; };
cbuffer UnityPerMaterial : register(b1) { float4 _Color; float _Opacity; float _CurveIntensity; };
Texture2D _MainTex : register(t0);
SamplerState sampler_MainTex : register(s0);
Texture2D _CurveTexture : register(t1);
SamplerState sampler_CurveTexture : register(s1);
struct PSIn { float4 pos : SV_POSITION; float4 col : COLOR; float2 uv : TEXCOORD0; };
float4 frag(PSIn i) : SV_Target {
    float4 tex = _MainTex.SampleBias(sampler_MainTex, i.uv, _GlobalMipBias.x);
    float a = tex.a * i.col.a * _Opacity;
    if (a <= 0.0001) discard;
    float3 curve = _CurveTexture.SampleBias(sampler_CurveTexture, float2(tex.r, 0.1), _GlobalMipBias.x).rgb;
    float3 rgb = lerp(tex.rgb, curve, _CurveIntensity) * i.col.rgb;
    return float4(max(0.0, rgb), max(0.0, a));
}""",
    },
    {
        "name": "Shader Graphs/GlassBreakRadial",
        "use_sprite_color": False,
        "cb_globals": [{"name": "_GlobalMipBias", "off": 64, "dim": 2}],
        "cb_mat": [
            {"name": "_Color", "off": 0, "dim": 4},
            {"name": "_EclipseFlame", "off": 16, "dim": 4},
            {"name": "_Tick", "off": 32, "dim": 1},
        ],
        "textures": [{"name": "_MainTex", "slot": 0}],
        "hlsl": SIMPLE_NOISE_HLSL + """
cbuffer Globals : register(b0) { float4 _PadG[4]; float4 _GlobalMipBias; };
cbuffer UnityPerMaterial : register(b1) { float4 _Color; float4 _EclipseFlame; float _Tick; };
Texture2D _MainTex : register(t0);
SamplerState sampler_MainTex : register(s0);
struct PSIn { float4 pos : SV_POSITION; float4 uv : INTERP0; float4 color : INTERP1; };
float4 frag(PSIn i) : SV_Target {
    float3 tex = _MainTex.SampleBias(sampler_MainTex, i.uv.xy, _GlobalMipBias.x).rgb;
    float n = Unity_SimpleNoise(i.uv.xy, 55.9);
    float mask = ((_Tick + 0.005) >= (n * (1.0 - i.uv.x)) ? 1.0 : 0.0) * tex.r;
    if (mask <= 0.0001) discard;
    float3 col = LinearToSRGB_SG(_Color.rgb);
    return float4(col * tex, mask);
}""",
    },
    {
        "name": "Shader Graphs/Background_Moya",
        "use_sprite_color": False,
        "cb_globals": [{"name": "_Time", "off": 0, "dim": 4}],
        "cb_mat": [
            {"name": "_FogColorA", "off": 0, "dim": 4},
            {"name": "_FogColorB", "off": 16, "dim": 4},
            {"name": "_AccentColor", "off": 32, "dim": 4},
            {"name": "_FogAmount", "off": 48, "dim": 1},
            {"name": "_SwirlSpeed", "off": 52, "dim": 1},
        ],
        "textures": [],
        "hlsl": MOYA_HLSL,
    },
    {
        "name": "Shader Graphs/Background_Moya_w",
        "use_sprite_color": False,
        "cb_globals": [{"name": "_Time", "off": 0, "dim": 4}],
        "cb_mat": [
            {"name": "_FogColorA", "off": 0, "dim": 4},
            {"name": "_FogColorB", "off": 16, "dim": 4},
            {"name": "_AccentColor", "off": 32, "dim": 4},
            {"name": "_FogAmount", "off": 48, "dim": 1},
            {"name": "_SwirlSpeed", "off": 52, "dim": 1},
        ],
        "textures": [],
        "hlsl": MOYA_HLSL,
    },
    {
        "name": "Shader Graphs/Fog",
        "use_sprite_color": False,
        "cb_globals": [{"name": "_Time", "off": 0, "dim": 4}],
        "cb_mat": [
            {"name": "_Color", "off": 0, "dim": 4},
            {"name": "_Scale", "off": 16, "dim": 4},
            {"name": "_Float", "off": 32, "dim": 1},
        ],
        "textures": [],
        "hlsl": SIMPLE_NOISE_HLSL + """
cbuffer Globals : register(b0) { float4 _Time; };
cbuffer UnityPerMaterial : register(b1) { float4 _Color; float4 _Scale; float _Float; };
struct PSIn { float4 pos : SV_POSITION; float4 uv : INTERP0; float4 color : INTERP1; };
float4 frag(PSIn i) : SV_Target {
    float2 uv = i.uv.xy;
    float t = _Time.y * -0.05;
    float2 sc = (_Scale.x > 0.001) ? float2(_Scale.x, (_Scale.y > 0.001 ? _Scale.y : _Scale.x)) : float2(1.0, 1.0);
    float2 suv = uv * sc + t;
    float n1 = Unity_SimpleNoise(suv, 17.9) + Unity_SimpleNoise(suv * 0.5 - t * 1.5, 17.9);
    float n2 = Unity_SimpleNoise(suv + float2(0.3, -0.2) - t, 15.0) + Unity_SimpleNoise(suv * 1.2 + t, 15.0);
    float radial = saturate((length(uv - 0.5) * 2.0 - 0.04) * 0.7518797);
    float rSmooth = radial * radial * (3.0 - 2.0 * radial);
    float f = saturate((n2 * (n1 - 0.65)) * 0.543478);
    float v = n2 * f * f * (3.0 - 2.0 * f);
    return float4(v * _Color.rgb, v * rSmooth * _Float);
}""",
    },
    {
        "name": "Shader Graphs/Fog_Hiro",
        "use_sprite_color": False,
        "cb_globals": [{"name": "_Time", "off": 0, "dim": 4}],
        "cb_mat": [
            {"name": "_Color", "off": 0, "dim": 4},
            {"name": "_Scale", "off": 16, "dim": 4},
            {"name": "_Float", "off": 32, "dim": 1},
            {"name": "_fineness", "off": 36, "dim": 1},
        ],
        "textures": [],
        "hlsl": SIMPLE_NOISE_HLSL + """
cbuffer Globals : register(b0) { float4 _Time; };
cbuffer UnityPerMaterial : register(b1) { float4 _Color; float4 _Scale; float _Float; float _fineness; };
struct PSIn { float4 pos : SV_POSITION; float4 uv : INTERP0; float4 color : INTERP1; };
float4 frag(PSIn i) : SV_Target {
    float2 uv = i.uv.xy;
    float t = _Time.y * -0.05;
    float2 sc = (_Scale.x > 0.001) ? float2(_Scale.x, (_Scale.y > 0.001 ? _Scale.y : _Scale.x)) : float2(1.0, 1.0);
    float2 suv = uv * sc + t;
    float fine = (_fineness > 1.0) ? _fineness : 60.0;
    float n1 = Unity_SimpleNoise(suv, 17.9) + Unity_SimpleNoise(suv * 0.5 - t * 1.5, 17.9);
    float n2 = Unity_SimpleNoise(suv + float2(0.3, -0.2) - t, fine * 0.25) + Unity_SimpleNoise(suv * 1.2 + t, fine * 0.25);
    float radial = saturate((length(uv - 0.5) * 2.0 - 0.04) * 0.7518797);
    float rSmooth = radial * radial * (3.0 - 2.0 * radial);
    float f = saturate((n2 * (n1 - 0.65)) * 0.543478);
    float v = n2 * f * f * (3.0 - 2.0 * f);
    return float4(v * _Color.rgb, v * rSmooth * _Float);
}""",
    },
    {
        "name": "Shader Graphs/Noise",
        "use_sprite_color": False,
        "cb_globals": [{"name": "_Time", "off": 0, "dim": 4}],
        "cb_mat": [{"name": "_Color", "off": 0, "dim": 4}, {"name": "_Scale", "off": 16, "dim": 4}],
        "textures": [],
        "hlsl": SIMPLE_NOISE_HLSL + """
cbuffer Globals : register(b0) { float4 _Time; };
cbuffer UnityPerMaterial : register(b1) { float4 _Color; float4 _Scale; };
struct PSIn { float4 pos : SV_POSITION; float4 uv : INTERP0; float4 color : INTERP1; };
float4 frag(PSIn i) : SV_Target {
    float2 uv = i.uv.xy;
    float2 sc = (_Scale.x > 0.001) ? float2(_Scale.x, (_Scale.y > 0.001 ? _Scale.y : _Scale.x)) : float2(1.0, 1.0);
    float2 suv = uv * sc + _Time.y * 0.1 + 1.0;
    float low = Unity_SimpleNoise(suv, 20.0) + Unity_SimpleNoise(suv * 0.7 - _Time.y * 0.05, 20.0);
    float high = 1.0 - (Unity_SimpleNoise(suv, 750.0) + Unity_SimpleNoise(suv + 0.5, 1500.0)) * 0.5;
    float radial = saturate((length(uv - 0.5) * 2.0 - 0.41) * 1.3513514);
    float rSmooth = radial * radial * (3.0 - 2.0 * radial);
    float v = low * high;
    return float4(v * _Color.rgb, v * rSmooth * 0.3);
}""",
    },
]

DIRECT_STEAM_MAP: dict[str, str] = {
    "Shader Graphs/Background_0Fix": "Shader Graphs/Background_0Fix",
    "Shader Graphs/Background_0Fix_Performant": "Shader Graphs/Background_0Fix",
    "Shader Graphs/Background": "Shader Graphs/Background_0Fix",
    "Shader Graphs/Glasses_0Fix": "Shader Graphs/Glasses_0Fix",
    "Shader Graphs/Glasses": "Shader Graphs/Glasses_0Fix",
    "Shader Graphs/Glass": "Shader Graphs/Glasses_0Fix",
    "Shader Graphs/Iuminescence_Silhouette_0Fix": "Shader Graphs/Iuminescence_Silhouette_0Fix",
    "Shader Graphs/Iuminescence_dezolve_0Fix": "Shader Graphs/Iuminescence_dezolve_0Fix",
    "Shader Graphs/Shadow_Fix": "Shader Graphs/Shadow_Fix",
    "Shader Graphs/Sprites_Default_Graph": "Universal Render Pipeline/2D/Sprite-Unlit-Default",
    "Universal Render Pipeline/2D/Sprite-Unlit-Default": "Universal Render Pipeline/2D/Sprite-Unlit-Default",
    "Universal Render Pipeline/Lit": "Universal Render Pipeline/Lit",
    "Universal Render Pipeline/Particles/Unlit": "Universal Render Pipeline/Particles/Unlit",
    "Hidden/Sprite_Default": "Universal Render Pipeline/2D/Sprite-Unlit-Default",
}


def build_d3d11_subprogram_entry(ptype: int, dxbc: bytes, num_tex: int, num_cbs: int, num_samp: int) -> bytes:
    wrap_hdr = bytearray(38)
    wrap_hdr[0] = 2
    wrap_hdr[1] = num_tex
    wrap_hdr[2] = num_cbs
    wrap_hdr[3] = num_samp
    hdr = struct.pack("<8I", 202012090, ptype, 10, 1, 0, 4, 0, len(wrap_hdr) + len(dxbc))
    return hdr + bytes(wrap_hdr) + dxbc + (b"\x00" * 10)


def build_empty_refl_blob(globals_sz: int, mat_sz: int) -> bytes:
    def padded_str(s: str) -> bytes:
        sb = s.encode("utf-8")
        return struct.pack("<I", len(sb)) + sb + b"\x00" * ((4 - (len(sb) & 3)) & 3)

    # Unity 6 reflection blobs are tagged as program type 3.  Each constant
    # buffer is its padded name followed by size and two reserved words; the
    # whole blob ends with a zero word.  The previous format here used type 0,
    # inserted a bogus buffer count, and added an extra word per buffer.
    hdr = struct.pack("<6I", 202012090, 3, 0, 0, 0, 0)
    return (
        hdr
        + padded_str("$Globals") + struct.pack("<3I", globals_sz, 0, 0)
        + padded_str("UnityPerMaterial") + struct.pack("<3I", mat_sz, 0, 0)
        + struct.pack("<I", 0)
    )


def pack_subprogram_blob(entries: list[bytes]) -> bytes:
    n = len(entries)
    off = 4 + n * 12
    tbl = bytearray(struct.pack("<I", n))
    for e in entries:
        tbl += struct.pack("<III", off, len(e), 0)
        off += len(e)
    return bytes(tbl) + b"".join(entries)


def extract_vs_from_steam_shader(sh_entry: dict[str, Any], label: str) -> tuple[bytes, bytes]:
    so = sh_entry["obj"]
    d3d_idx = so["platforms"].index(4)
    off = so["offsets"][d3d_idx][0]
    cl = so["compressedLengths"][d3d_idx][0]
    dl = so["decompressedLengths"][d3d_idx][0]
    d0 = lz4_decompress(so["compressedBlob"][off : off + cl], dl)
    p0 = so["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"][0]
    vs_sub = next(s for s in p0["progVertex"]["m_PlayerSubPrograms"][3] if s["m_GpuProgramType"] == 15)
    vs_refl_idx = p0["progVertex"]["m_ParameterBlobIndices"][3][0]
    bi = vs_sub["m_BlobIndex"]
    r_off, r_len = struct.unpack_from("<II", d0, 4 + vs_refl_idx * 12)
    v_off, v_len = struct.unpack_from("<II", d0, 4 + bi * 12)
    print(f"Extracted Steam {label} VS dynamically! refl={r_len}B dxbcEntry={v_len}B")
    return d0[r_off : r_off + r_len], d0[v_off : v_off + v_len]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--steam-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    steam_aa = Path(args.steam_dir) / "manosaba_Data" / "StreamingAssets" / "aa" / "StandaloneWindows64"
    out_mat_bundle = Path(args.out_dir) / "bundles" / "general-materials_assets_all.bundle"
    print(f"[build_d3d11_shaders] Steam={steam_aa} -> {out_mat_bundle}")

    # 1. Collect Steam native D3D11 shaders
    steam_shaders: dict[str, dict[str, Any]] = {}
    builtin_bundle = next((f.name for f in steam_aa.iterdir() if f.name.endswith("_unitybuiltinassets.bundle")), None)
    for bname in ["naninovel-spawn_assets_all.bundle", "general-prefabs_assets_all.bundle", "naninovel-ui_assets_all.bundle", builtin_bundle]:
        if not bname or not (steam_aa / bname).is_file():
            continue
        ufs = unpack_unityfs(steam_aa / bname)
        sf_node = next(n for n in ufs["nodes"] if not n["name"].endswith((".resS", ".resource")))
        sf_buf = ufs["files"][sf_node["name"]]
        tt = extract_typetree(sf_buf, 48)
        if not tt:
            continue
        sf = parse_full_serialized_file(sf_buf)
        for o in sf["objects"]:
            if o["class_id"] != 48:
                continue
            obj = read_node(tt, o["data"], [0])
            nm = obj["m_ParsedForm"]["m_Name"]
            if nm not in steam_shaders:
                steam_shaders[nm] = {"obj": obj, "tt": tt}

    print(f"Loaded {len(steam_shaders)} Steam D3D11 shaders as templates/replacements!")
    shadow_tpl = steam_shaders["Shader Graphs/Shadow_Fix"]
    sprite_tpl = steam_shaders["Universal Render Pipeline/2D/Sprite-Unlit-Default"]
    steam_vs_refl, steam_vs_dxbc = extract_vs_from_steam_shader(shadow_tpl, "Shadow_Fix")
    sprite_vs_refl, sprite_vs_dxbc = extract_vs_from_steam_shader(sprite_tpl, "Sprite-Unlit-Default")

    # 2. Patch general-materials_assets_all.bundle
    mat_ufs = unpack_unityfs(out_mat_bundle)
    mat_sf_node = next(n for n in mat_ufs["nodes"] if not n["name"].endswith((".resS", ".resource")))
    mat_sf_buf = mat_ufs["files"][mat_sf_node["name"]]
    mat_tt = extract_typetree(mat_sf_buf, 48)
    mat_sf = parse_full_serialized_file(mat_sf_buf)

    spec_by_name = {s["name"]: s for s in SHADER_SPECS}
    pass_tt = (
        next(c for c in mat_tt["children"] if c["name"] == "m_ParsedForm")
        ["children"]
    )
    ss_tt = next(c for c in pass_tt if c["name"] == "m_SubShaders")["children"][0]["children"][1]
    pass_node_tt = next(c for c in ss_tt["children"] if c["name"] == "m_Passes")["children"][0]["children"][1]

    built_custom = copied_steam = fallback_steam = 0
    for o in mat_sf["objects"]:
        if o["class_id"] != 48:
            continue
        sw_obj = read_node(mat_tt, o["data"], [0])
        sw_name = sw_obj["m_ParsedForm"]["m_Name"]

        if sw_name in spec_by_name:
            spec = spec_by_name[sw_name]
            short_name = sw_name.replace("Shader Graphs/", "")
            ps_dxbc = compile_hlsl(short_name, spec["hlsl"], "frag", "ps_4_0")
            ps_entry = build_d3d11_subprogram_entry(17, ps_dxbc, len(spec["textures"]), 2, len(spec["textures"]))
            ps_refl = build_empty_refl_blob(2080, 128)

            vs_refl = steam_vs_refl if "vs_hlsl" in spec else (sprite_vs_refl if spec["use_sprite_color"] else steam_vs_refl)
            vs_entry = sprite_vs_dxbc if spec["use_sprite_color"] else steam_vs_dxbc
            if "vs_hlsl" in spec:
                vs_dxbc = compile_hlsl(short_name, spec["vs_hlsl"], "vert", "vs_4_0")
                orig_dx = sprite_vs_dxbc.index(b"DXBC")
                (orig_dx_len,) = struct.unpack_from("<I", sprite_vs_dxbc, orig_dx + 24)
                orig_trailer = sprite_vs_dxbc[orig_dx + orig_dx_len :]
                wrap_hdr = bytearray(38)
                wrap_hdr[0] = 2
                wrap_hdr[2] = 2  # $Globals + UnityPerDraw
                hdr = struct.pack("<8I", 202012090, 15, 16, 0, 0, 4, 0, len(wrap_hdr) + len(vs_dxbc))
                vs_entry = hdr + bytes(wrap_hdr) + vs_dxbc + orig_trailer

            decomp_blob = pack_subprogram_blob([vs_refl, vs_entry, ps_refl, ps_entry])
            comp_blob = lz4_compress_raw_block(decomp_blob)

            base_tpl = sprite_tpl if spec["use_sprite_color"] else shadow_tpl
            new_obj = read_node(mat_tt, serialize_node(base_tpl["tt"], base_tpl["obj"]), [0])
            new_obj["m_ParsedForm"]["m_Name"] = sw_name
            new_obj["m_ParsedForm"]["m_PropInfo"] = sw_obj["m_ParsedForm"]["m_PropInfo"]
            sw_passes = sw_obj["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"]
            pass0 = new_obj["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"][0]
            pass0["m_State"] = sw_passes[0]["m_State"]

            if "vs_hlsl" in spec:
                id_to_nm = {pair["second"]: pair["first"] for pair in pass0["m_NameIndices"]}
                pass0["progVertex"]["m_CommonParameters"]["m_ConstantBuffers"] = [
                    cb for cb in pass0["progVertex"]["m_CommonParameters"]["m_ConstantBuffers"]
                    if id_to_nm.get(cb["m_NameIndex"]) != "UnityPerMaterial"
                ]

            name_map: dict[str, int] = {}
            max_idx = -1
            for pair in pass0["m_NameIndices"]:
                name_map[pair["first"]] = pair["second"]
                if pair["second"] > max_idx:
                    max_idx = pair["second"]

            def get_idx(nm: str) -> int:
                nonlocal max_idx
                if nm not in name_map:
                    max_idx += 1
                    name_map[nm] = max_idx
                return name_map[nm]

            id_globals = get_idx("$Globals")
            id_mat = get_idx("UnityPerMaterial")
            fcp = pass0["progFragment"]["m_CommonParameters"]
            fcp["m_VectorParams"] = []
            fcp["m_MatrixParams"] = []
            fcp["m_BufferParams"] = []
            fcp["m_UAVParams"] = []
            fcp["m_Samplers"] = []
            fcp["m_TextureParams"] = [
                {"m_NameIndex": get_idx(t["name"]), "m_Index": t["slot"], "m_SamplerIndex": t["slot"], "m_MultiSampled": False, "m_Dim": 2}
                for t in spec["textures"]
            ]
            fcp["m_ConstantBuffers"] = [
                {
                    "m_NameIndex": id_globals,
                    "m_MatrixParams": [],
                    "m_VectorParams": [
                        {"m_NameIndex": get_idx(g["name"]), "m_Index": g["off"], "m_ArraySize": 0, "m_Type": 0, "m_Dim": g["dim"]}
                        for g in spec["cb_globals"]
                    ],
                    "m_StructParams": [],
                    "m_Size": 2080,
                    "m_IsPartialCB": True,
                },
                {
                    "m_NameIndex": id_mat,
                    "m_MatrixParams": [],
                    "m_VectorParams": [
                        {"m_NameIndex": get_idx(m["name"]), "m_Index": m["off"], "m_ArraySize": 0, "m_Type": 0, "m_Dim": m["dim"]}
                        for m in spec["cb_mat"]
                    ],
                    "m_StructParams": [],
                    "m_Size": 128,
                    "m_IsPartialCB": True,
                },
            ]
            fcp["m_ConstantBufferBindings"] = [
                {"m_NameIndex": id_globals, "m_Index": 0, "m_ArraySize": 1},
                {"m_NameIndex": id_mat, "m_Index": 1, "m_ArraySize": 1},
            ]
            pass0["m_NameIndices"] = [{"first": k, "second": v} for k, v in sorted(name_map.items())]

            pass0["progVertex"]["m_PlayerSubPrograms"] = [[], [], [], [{"m_BlobIndex": 1, "m_KeywordIndices": [], "m_ShaderRequirements": 1, "m_GpuProgramType": 15}]]
            pass0["progVertex"]["m_ParameterBlobIndices"] = [[], [], [], [0]]
            pass0["progFragment"]["m_PlayerSubPrograms"] = [[], [], [], [{"m_BlobIndex": 3, "m_KeywordIndices": [], "m_ShaderRequirements": 1, "m_GpuProgramType": 17}]]
            pass0["progFragment"]["m_ParameterBlobIndices"] = [[], [], [], [2]]

            out_passes = [pass0]
            p0_tags = pass0["m_State"]["m_Tags"]["tags"]
            p0_lm = next((t["second"] for t in p0_tags if t["first"].upper() == "LIGHTMODE"), None)
            if p0_lm == "Universal2D":
                sw_fwd = next(
                    (p for p in sw_passes if any(t["first"].upper() == "LIGHTMODE" and t["second"] == "UniversalForward" for t in p["m_State"]["m_Tags"]["tags"])),
                    None,
                )
                if sw_fwd:
                    pass_fwd = read_node(pass_node_tt, serialize_node(pass_node_tt, pass0), [0])
                    pass_fwd["m_State"] = sw_fwd["m_State"]
                    out_passes.append(pass_fwd)

            new_obj["m_ParsedForm"]["m_SubShaders"] = [new_obj["m_ParsedForm"]["m_SubShaders"][0]]
            new_obj["m_ParsedForm"]["m_SubShaders"][0]["m_Passes"] = out_passes
            new_obj["platforms"] = [4]
            new_obj["offsets"] = [[0]]
            new_obj["compressedLengths"] = [[len(comp_blob)]]
            new_obj["decompressedLengths"] = [[len(decomp_blob)]]
            new_obj["compressedBlob"] = comp_blob
            new_obj["stageCounts"] = [1]

            o["data"] = serialize_node(mat_tt, new_obj)
            built_custom += 1
            print(f"  [BUILT D3D11] {sw_name} (passes={len(out_passes)}, tex={len(spec['textures'])}, {len(o['data'])}B)")
            continue

        if sw_name in DIRECT_STEAM_MAP and DIRECT_STEAM_MAP[sw_name] in steam_shaders:
            st = steam_shaders[DIRECT_STEAM_MAP[sw_name]]
            cloned = read_node(mat_tt, serialize_node(st["tt"], st["obj"]), [0])
            cloned["m_ParsedForm"]["m_Name"] = sw_name
            o["data"] = serialize_node(mat_tt, cloned)
            copied_steam += 1
            continue

        if 4 not in sw_obj["platforms"]:
            cloned = read_node(mat_tt, serialize_node(sprite_tpl["tt"], sprite_tpl["obj"]), [0])
            cloned["m_ParsedForm"]["m_Name"] = sw_name
            o["data"] = serialize_node(mat_tt, cloned)
            fallback_steam += 1

    # Remap AlphaBlended material's shader PathID -> Steam Particles/Standard Unlit
    mat_obj_tt = extract_typetree(mat_sf_buf, 21)
    fixed_alpha = 0
    if mat_obj_tt:
        for o in mat_sf["objects"]:
            if o["class_id"] != 21:
                continue
            m = read_node(mat_obj_tt, o["data"], [0])
            if m["m_Shader"]["m_PathID"] == -2249964020961374388:
                m["m_Shader"]["m_PathID"] = -3179052830481969332
                o["data"] = serialize_node(mat_obj_tt, m)
                fixed_alpha += 1

    print(f"\nPatched general-materials_assets_all.bundle: {built_custom} custom D3D11 built, {copied_steam} Steam copied, {fallback_steam} fallback, {fixed_alpha} AlphaBlended remapped!")
    rebuilt_sf = rebuild_serialized_file(mat_sf, "6000.0.48f1", 19)
    out_nodes = [
        {"name": n["name"], "flags": n["flags"], "data": rebuilt_sf if n is mat_sf_node else mat_ufs["files"][n["name"]]}
        for n in mat_ufs["nodes"]
    ]
    out_mat_bundle.write_bytes(pack_unityfs(out_nodes, "6000.0.48f1"))
    print("Saved patched general-materials_assets_all.bundle!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
