"""Planar measurements on projected polygon layers."""

import math
from collections import Counter

from shapely import MultiPolygon, Polygon, is_valid_reason

from .pairs import Match, audit
from .report import Report


def reason(g):
    if g is None:
        return "Missing geometry"
    if g.is_empty:
        return "Empty geometry"
    if not isinstance(g, (Polygon, MultiPolygon)):
        return "Expected polygon"
    if not g.is_valid:
        return is_valid_reason(g)
    if not math.isfinite(g.area) or g.area <= 0:
        return "Unusable area"
    return ""


def aspect(g):
    a, b, c, *_ = g.minimum_rotated_rectangle.exterior.coords
    sides = [math.dist(a[:2], b[:2]), math.dist(b[:2], c[:2])]
    return max(sides) / min(sides) if min(sides) > 0 else math.nan


def inspect(
    frame,
    tile_column="tile_id",
    *,
    min_area=0,
    overlap_threshold=0.8,
    sliver_area=2,
    sliver_ratio=8,
):
    """Flag cross-tile pairs and small crowns. min_area is in square metres."""

    if frame.empty:
        raise ValueError("No input features")
    if not frame.crs or not frame.crs.is_projected:
        raise ValueError("Use a local projected CRS before inspection")
    if tile_column not in frame or frame[tile_column].isna().any():
        raise ValueError(f"Missing tile column or null IDs in {tile_column}")
    if not math.isfinite(min_area) or min_area < 0:
        raise ValueError("min_area must be finite and nonnegative")
    if any(c.lower().startswith("cc_") for c in frame.columns):
        raise ValueError("Rename existing cc_ columns before inspection")
    factors = [axis.unit_conversion_factor for axis in frame.crs.axis_info[:2]]
    if len(factors) != 2 or not all(math.isfinite(f) and f > 0 for f in factors):
        raise ValueError("Unknown CRS units")
    if (
        not math.isfinite(sliver_area)
        or sliver_area < 0
        or not math.isfinite(sliver_ratio)
        or sliver_ratio < 1
    ):
        raise ValueError("Use a finite nonnegative sliver area and a finite ratio >= 1")
    tiles = frame[tile_column].astype(str).str.strip()
    if (tiles == "").any():
        raise ValueError("Blank tile ID")
    out = frame.copy()
    out["cc_id"] = range(len(out))
    out["cc_issue"] = [reason(g) for g in frame.geometry]
    good = out.cc_issue == ""
    ids = out.cc_id[good].tolist()
    geom = frame.geometry.iloc[ids]
    pairs = [
        Match(ids[p.left], ids[p.right], p.iou, p.coverage)
        for p in audit(geom, tiles.iloc[ids], min_coverage=overlap_threshold)
    ]
    counts = Counter(i for p in pairs for i in (p.left, p.right))
    out["cc_hits"] = [counts[i] for i in out.cc_id]
    for key, values in {
        "cc_m2": geom.area * math.prod(factors),
        "cc_circ": 4 * math.pi * geom.area / geom.length**2,
        "cc_ratio": [aspect(g) for g in geom],
        "cc_solid": geom.area / geom.convex_hull.area,
    }.items():
        out[key] = math.nan
        out.loc[good, key] = list(values)
    out["cc_small"] = out.cc_m2 < min_area
    out["cc_sliver"] = (out.cc_m2 <= sliver_area) & (out.cc_ratio >= sliver_ratio)
    out["cc_outlier"] = False
    bounds = None
    if len(ids) >= 4:
        q1, q3 = out.cc_m2.quantile([0.25, 0.75])
        spread = 1.5 * (q3 - q1)
        bounds = (q1 - spread, q3 + spread)
        out["cc_outlier"] = good & ~out.cc_m2.between(*bounds)
    out["cc_review"] = (
        ~good | (out.cc_hits > 0) | out.cc_small | out.cc_sliver | out.cc_outlier
    )
    return Report(
        out, pairs, overlap_threshold, bounds, min_area, sliver_area, sliver_ratio
    )
