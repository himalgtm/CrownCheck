"""Create a fictional set of predictions in UTM zone 14N."""
import geopandas as gpd
from shapely import Point, box
from crowncheck import inspect

def sample():
    def crown(x, y, r):
        return Point(650000+x, 3670000+y).buffer(r)

    full = crown(0, 0, 4)
    clipped = full.intersection(box(650002, 3669995, 650006, 3670005))
    return gpd.GeoDataFrame(
        {"tile_id": ["west", "east", "west", "east", "east", "east"]},
        geometry=[full, clipped, crown(1, 14, 3), crown(1.4, 14, 3),
                  crown(10, 5, 2), crown(11, 15, .4)], crs=32614)

if __name__ == "__main__":
    report = inspect(sample(), min_area=2)
    report.export("demo-review")
    print(report.summary())
