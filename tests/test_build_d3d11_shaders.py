import struct
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import build_d3d11_shaders as shaders


class ReflectionBlobTests(unittest.TestCase):
    def test_uses_unity6_reflection_layout_and_constant_buffer_sizes(self):
        globals_size, material_size = 2080, 128
        blob = shaders.build_empty_refl_blob(globals_size, material_size)

        # Layout emitted by Unity 6 for a reflective shader program on D3D11:
        # a magic + program-type header, one padded name/size record per
        # constant buffer, then a terminating zero word. The old 92-byte
        # writer used program type 0, prepended a bogus count and had an
        # extra reserved word per buffer; Unity rejected it on shader load.
        expected = (
            struct.pack("<6I", 202012090, 3, 0, 0, 0, 0)
            + struct.pack("<I", len(b"$Globals")) + b"$Globals"
            + struct.pack("<3I", globals_size, 0, 0)
            + struct.pack("<I", len(b"UnityPerMaterial")) + b"UnityPerMaterial"
            + struct.pack("<3I", material_size, 0, 0)
            + struct.pack("<I", 0)
        )
        self.assertEqual(len(expected), 84)
        self.assertEqual(blob, expected)


if __name__ == "__main__":
    unittest.main()
