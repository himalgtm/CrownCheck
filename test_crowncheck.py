import unittest
from shapely import box, Polygon
from crowncheck import audit, Match


class AuditTests(unittest.TestCase):
    a = box(0, 0, 10, 10)

    def check_pair(self, b, **kwargs):
        return list(audit([self.a, b], ["west", "east"], **kwargs))

    def test_clipped(self):
        self.assertEqual(self.check_pair(box(8, 0, 10, 10)), [Match(0, 1, .2, 1)])

    def test_touching(self):
        self.assertFalse(self.check_pair(box(10, 0, 15, 5)))

    def test_threshold(self):
        b = box(2, 0, 12, 10)
        self.assertEqual(len(self.check_pair(b)), 1)
        self.assertFalse(self.check_pair(b, min_coverage=.81))

    def test_tile_filter_and_unique_pairs(self):
        hits = list(audit([self.a]*3, ["A", "A", "B"]))
        self.assertEqual(hits, [Match(0, 2, 1, 1), Match(1, 2, 1, 1)])

    def test_empty(self):
        self.assertEqual(list(audit([], [])), [])

    def test_invalid(self):
        for shapes, ids in [([self.a], []), ([Polygon()], ["a"]), ([self.a], [""])]:
            with self.assertRaises(ValueError):
                list(audit(shapes, ids))
        with self.assertRaises(ValueError):
            self.check_pair(self.a, min_coverage=0)


class FileTests(unittest.TestCase):
    def setUp(self):
        from demo import sample
        from crowncheck import inspect
        self.frame = sample()
        self.inspect = inspect

    def test_positions(self):
        self.frame.index = range(10,16)
        report = self.inspect(self.frame, min_area=2)
        self.assertEqual(report.features.cc_hits.tolist(), [1,1,1,1,0,0])
        self.assertEqual(report.summary()["Small crowns"], 1)
        self.assertNotIn("cc_hits", self.frame)

    def test_feet(self):
        frame = self.frame.set_crs(2276, allow_override=True)
        frame.geometry = [box(0,0,10,10)] * 6
        self.assertAlmostEqual(self.inspect(frame).features.cc_m2.iloc[0], 9.29034, places=4)

    def test_reject_geographic(self):
        with self.assertRaises(ValueError):
            self.inspect(self.frame.to_crs(4326))

    def test_missing_id(self):
        self.frame.loc[0, "tile_id"] = None
        with self.assertRaises(ValueError):
            self.inspect(self.frame)

    def test_export(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import geopandas as gpd
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "review"
            report = self.inspect(self.frame)
            report.export(path)
            saved = gpd.read_file(path / "review.gpkg")
            self.assertTrue(saved.geometry.equals(self.frame.geometry))
            self.assertEqual(saved.crs, self.frame.crs)
            self.assertEqual(len((path / "pairs.csv").read_text(encoding="utf-8").splitlines()), 3)
            self.assertEqual((path / "report.html").read_text(encoding="utf-8").count("<svg"), 2)
            with self.assertRaises(FileExistsError):
                report.export(path)
