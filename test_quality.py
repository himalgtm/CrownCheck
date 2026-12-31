import math
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import geopandas as gpd
import pandas as pd
from shapely import MultiPolygon, Point, Polygon, box
from shapely.affinity import rotate

from crowncheck import audit, inspect

square = box(0, 0, 1, 1)
bow = Polygon([(0, 0), (1, 1), (0, 1), (1, 0)])


def check(*shapes, **options):
    frame = gpd.GeoDataFrame(
        {"tile_id": list(range(len(shapes)))}, geometry=list(shapes), crs=32614
    )
    return inspect(frame, **options)


class QualityTests(unittest.TestCase):
    def test_square(self):
        r = check(square).features.iloc[0]
        self.assertAlmostEqual(r.cc_circ, math.pi / 4)
        self.assertEqual(r.cc_solid, 1)
        self.assertEqual(r.cc_ratio, 1)

    def test_rotation(self):
        r = check(rotate(box(0, 0, 5, 0.2), 33)).features.iloc[0]
        self.assertAlmostEqual(r.cc_ratio, 25)
        self.assertTrue(r.cc_sliver)

    def test_sliver_limits(self):
        g = box(0, 0, 4, 0.5)
        self.assertTrue(check(g).features.cc_sliver[0])
        self.assertFalse(check(g, sliver_area=1).features.cc_sliver[0])
        self.assertFalse(check(g, sliver_ratio=9).features.cc_sliver[0])

    def test_hole(self):
        g = box(0, 0, 3, 3).difference(box(1, 1, 2, 2))
        self.assertAlmostEqual(check(g).features.cc_solid[0], 8 / 9)

    def test_multipart(self):
        g = MultiPolygon([square, box(2, 0, 3, 1)])
        p = next(iter(audit([square, g], ["a", "b"])))
        self.assertEqual((p.coverage, p.iou), (1, 0.5))

    def test_invalid_preserves_ids(self):
        r = check(square, bow, square, min_area=2)
        self.assertIn("Self-intersection", r.features.cc_issue[1])
        self.assertEqual(r.pairs[0].right, 2)
        self.assertEqual(r.summary()["Total flagged"], 3)
        self.assertEqual(r.summary()["Small crowns"], 2)

    def test_no_usable_rows(self):
        r = check(None, Polygon(), Point(0, 0), bow)
        self.assertEqual(r.summary()["Geometry issues"], 4)
        self.assertTrue(r.features.cc_m2.isna().all())
        self.assertFalse(r.pairs)

    def test_area_fences(self):
        r = check(*([square] * 4), box(0, 0, 20, 20))
        self.assertEqual(r.features.cc_outlier.tolist(), [False] * 4 + [True])
        self.assertIsNone(check(square, square, square).fences)

    def test_invalid_settings(self):
        for kw in [
            {"sliver_area": -1},
            {"sliver_ratio": 0.5},
            {"sliver_area": math.nan},
        ]:
            with self.assertRaises(ValueError):
                check(square, **kw)

    def test_export(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "out"
            check(bow, square).export(folder)
            self.assertEqual(len(pd.read_csv(folder / "quality.csv")), 2)
            self.assertEqual(len(gpd.read_file(folder / "review.gpkg")), 2)
            self.assertIn(
                "Self-intersection", (folder / "report.html").read_text(encoding="utf8")
            )


class DemoTest(unittest.TestCase):
    def test_demo(self):
        from demo import quality_sample

        r = inspect(quality_sample(), min_area=2)
        self.assertEqual(r.summary()["Total flagged"], 8)
        self.assertEqual(r.summary()["Slivers"], 1)
        self.assertEqual(r.summary()["Area outliers"], 1)
