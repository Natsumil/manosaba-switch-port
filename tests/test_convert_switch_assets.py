import struct
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import convert_switch_assets as converter
from unityfs import make_unity_string


def make_texture(name, raw, *, fmt=4, mip_count=1, blob=None, stream_offset=0, gap=0):
    """Build the Texture2D fields used by process_textures_in_bundle."""
    prefix = make_unity_string(name)
    p0 = len(prefix)
    data = bytearray(p0 + 84)
    data[:p0] = prefix
    struct.pack_into("<iiiiii", data, p0 + 4, 8, 8, len(raw), 0, fmt, mip_count)
    data[p0 + 29] = 1
    if blob is None:
        data += struct.pack("<i", 0)
    else:
        data += struct.pack("<i", len(blob)) + blob
        data += b"\0" * (-len(blob) & 3)
    data += b"\0" * (4 + gap)
    path = b"archive:/CAB-test/test.resS"
    data += struct.pack("<QIi", stream_offset, len(raw), len(path)) + path
    return {"class_id": 28, "path_id": 1, "data": bytes(data)}


def tex_name(obj):
    return obj["data"][4 : 4 + struct.unpack_from("<i", obj["data"])[0]].decode()


def stream_metadata(obj):
    data = obj["data"]
    idx = data.find(b"archive:/")
    return struct.unpack_from("<QI", data, idx - 16)


class ProcessTexturesTests(unittest.TestCase):
    def test_aligns_each_texture_and_reads_max_block_height(self):
        raw_a, raw_b, raw_c = b"abc", b"12345", b"uvwxyz!"
        blob = struct.pack("<IIII", 0, 32, 2, 65543)
        a = make_texture("A", raw_a, stream_offset=8)
        b = make_texture("B", raw_b, blob=blob, stream_offset=32)
        c = make_texture("C", raw_c, fmt=29, stream_offset=80)
        res_s = bytearray(128)
        for offset, raw in ((8, raw_a), (32, raw_b), (80, raw_c)):
            res_s[offset : offset + len(raw)] = raw

        deswizzle = Mock(side_effect=lambda raw, *args: raw[::-1])
        with patch.object(converter, "deswizzle_texture_all_mips", deswizzle):
            output, count = converter.process_textures_in_bundle(
                {"objects": [c, b, a]}, bytes(res_s)
            )

        self.assertEqual(count, 1)
        deswizzle.assert_called_once_with(raw_b, 8, 8, 4, 1, 2)
        self.assertEqual(output, raw_a + b"\0" * 13 + raw_b[::-1] + b"\0" * 11 + raw_c)
        self.assertEqual(stream_metadata(a), (0, 3))
        self.assertEqual(stream_metadata(b), (16, 5))
        self.assertEqual(stream_metadata(c), (32, 7))
        for obj in (a, b, c):
            p0 = (4 + struct.unpack_from("<i", obj["data"])[0] + 3) & ~3
            self.assertEqual(struct.unpack_from("<i", obj["data"], p0 + 12)[0], stream_metadata(obj)[1])
            self.assertEqual(obj["data"][p0 + 29], 0)

    def test_adjacent_blob_without_tegra_header_is_untouched(self):
        raw = b"texture-data"
        # Inline platform data is not necessarily Tegra block-linear metadata,
        # even when it is large and stored directly before m_StreamData.
        obj = make_texture("raw", raw, blob=bytes(24))
        before = dict(obj)
        deswizzle = Mock()
        with patch.object(converter, "deswizzle_texture_all_mips", deswizzle):
            output, count = converter.process_textures_in_bundle({"objects": [obj]}, raw)

        self.assertEqual((output, count), (raw, 0))
        self.assertEqual(obj, before)
        deswizzle.assert_not_called()

    def test_short_blob_is_not_swizzled_metadata(self):
        raw = b"texture-data"
        obj = make_texture("raw", raw, blob=bytes(12))
        before = dict(obj)
        deswizzle = Mock()
        with patch.object(converter, "deswizzle_texture_all_mips", deswizzle):
            output, count = converter.process_textures_in_bundle({"objects": [obj]}, raw)

        self.assertEqual((output, count), (raw, 0))
        self.assertEqual(obj, before)
        deswizzle.assert_not_called()


if __name__ == "__main__":
    unittest.main()
