import hashlib
from collections import Counter
import unittest
from windows_slicer_lab import frame_mesh, binary_stl, layer_count, PACKAGES

class WindowsFixtureTest(unittest.TestCase):
    def test_mesh_closed(self):
        v,f=frame_mesh()
        edges=Counter(tuple(sorted((face[i],face[(i+1)%3]))) for face in f for i in range(3))
        self.assertEqual(set(edges.values()),{2})
        self.assertEqual([round(max(p[i] for p in v)-min(p[i] for p in v),6) for i in range(3)],[20.,20.,5.])
        self.assertGreater(len(f),50)
    def test_stl_deterministic(self):
        v,f=frame_mesh();a=binary_stl(v,f)
        self.assertEqual(len(a),84+50*len(f))
        self.assertEqual(a,binary_stl(*frame_mesh()))
    def test_layers(self):
        self.assertEqual(layer_count(";LAYER_COUNT:25"),25)
        self.assertEqual(layer_count("; total layer number:25"),25)
        self.assertEqual(layer_count(";LAYER_CHANGE\n"*25),25)
        self.assertIsNone(layer_count(";no data"))
    def test_pinned_packages(self):
        self.assertTrue(all(len(v[1])==64 for v in PACKAGES.values()))
if __name__=="__main__":unittest.main()
