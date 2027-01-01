import unittest
import geopandas as gpd
from shapely import box
from benchmark import simulate
from crowncheck import inspect
from demo import quality_sample


class ReviewTests(unittest.TestCase):
    def test_multiple_reasons(self):
        html = inspect(quality_sample(), min_area=2)._html()
        self.assertIn('data-tags="small sliver"', html)
        self.assertIn('data-tags="geometry"', html)

    def test_strip_pairs(self):
        frame = gpd.GeoDataFrame(geometry=[box(0,0,3,3), box(74,1,76,3)], crs=32614)
        parts, truth = simulate(frame)
        self.assertEqual(len(parts), 3)
        self.assertEqual(truth, {(1,2)})
        self.assertEqual(inspect(parts).pairs[0].coverage, 1)

    def test_strip_units(self):
        frame = gpd.GeoDataFrame(geometry=[box(0,0,150,10)], crs=2276)
        self.assertFalse(simulate(frame)[1])

    def test_bad_overlap(self):
        with self.assertRaises(ValueError):
            simulate(quality_sample(), overlap=76)
