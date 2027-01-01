"""Controlled overlap test on projected reference crowns, one row per tree."""
import argparse
from collections import defaultdict
from itertools import combinations

import geopandas as gpd
from shapely import box

from crowncheck import inspect


def simulate(frame, width=75, overlap=3):
    """Clip crowns into vertical strips with shared margins in metres."""
    if frame.empty or not frame.crs or not frame.crs.is_projected:
        raise ValueError("Use a nonempty projected reference layer")
    if not 0 < overlap < width or not frame.geometry.is_valid.all():
        raise ValueError("Need valid crowns and overlap between zero and width")
    unit = frame.crs.axis_info[0].unit_conversion_factor
    pitch, margin = width / unit, overlap / (2 * unit)
    xmin, ymin, xmax, ymax = frame.total_bounds
    parts = []
    groups = defaultdict(list)
    for tile in range(int((xmax-xmin) / pitch) + 1):
        start = xmin + tile * pitch
        strip = box(start-margin, ymin, start+pitch+margin, ymax)
        for idx in sorted(frame.sindex.query(strip)):
            cut = frame.geometry.iloc[idx].intersection(strip)
            if cut.area <= 0:
                continue
            if cut.geom_type == "GeometryCollection":
                from shapely.ops import unary_union
                cut = unary_union([g for g in cut.geoms if g.area > 0])
            groups[idx].append(len(parts))
            parts.append((int(idx), tile, cut))
    fragments = gpd.GeoDataFrame(parts, columns=["source_id","tile_id","geometry"],
                                  geometry="geometry", crs=frame.crs)
    truth = {pair for group in groups.values() for pair in combinations(group,2)}
    return fragments, truth


def evaluate(frame, output):
    fragments, truth = simulate(frame)
    print(len(frame), "reference crowns,", len(fragments), "fragments,", len(truth), "known pairs")
    report = inspect(fragments, overlap_threshold=0.8)
    report.export(output)
    for threshold in (.6,.8,.9):
        result = report if threshold == .8 else inspect(fragments, overlap_threshold=threshold)
        hits = {(p.left,p.right) for p in result.pairs}
        tp = len(hits & truth)
        print(threshold, "TP",tp,"FP",len(hits-truth),"FN",len(truth-hits),
              "precision", f"{tp/len(hits):.1%}" if hits else "undefined",
              "recall", f"{tp/len(truth):.1%}" if truth else "undefined")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("output")
    args = parser.parse_args()
    evaluate(gpd.read_file(args.source), args.output)
