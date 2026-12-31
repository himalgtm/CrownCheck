"""Create a fictional set of predictions in UTM zone 14N."""

import geopandas as gpd
from shapely import Point, box
from crowncheck import inspect


def sample():
    def crown(x, y, r):
        return Point(650000 + x, 3670000 + y).buffer(r)

    full = crown(0, 0, 4)
    clipped = full.intersection(box(650002, 3669995, 650006, 3670005))
    return gpd.GeoDataFrame(
        {"tile_id": ["west", "east", "west", "east", "east", "east"]},
        geometry=[
            full,
            clipped,
            crown(1, 14, 3),
            crown(1.4, 14, 3),
            crown(10, 5, 2),
            crown(11, 15, 0.4),
        ],
        crs=32614,
    )


def quality_sample():
    from shapely import Polygon

    frame = sample()
    frame.loc[6] = ["east", box(650020, 3670000, 650025, 3670000.2)]
    frame.loc[7] = [
        "west",
        Polygon(
            [(650030, 3670000), (650031, 3670001), (650030, 3670001), (650031, 3670000)]
        ),
    ]
    frame.loc[8] = ["east", Point(650060, 3670000).buffer(15)]
    return gpd.GeoDataFrame(frame, geometry="geometry", crs=32614)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("output", nargs="?", default="demo-review")
    args = parser.parse_args()
    report = inspect(quality_sample(), min_area=2)
    report.export(args.output)
    print(report.summary())
