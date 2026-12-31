"""Pairwise checks on segmented crowns in a common projected CRS."""

from dataclasses import dataclass

from shapely import MultiPolygon, Polygon, STRtree


@dataclass(frozen=True)
class Match:
    left: int
    right: int
    iou: float
    coverage: float


def audit(polygons, tile_ids, *, min_coverage=0.8):
    """Yield cross-tile matches by zero-based input position.

    Coverage is intersection area divided by the smaller polygon's area.
    Use nonempty string tile IDs and projected coordinates.
    """
    if not 0 < min_coverage <= 1:
        raise ValueError("min_coverage must be in (0, 1]")
    shapes, tiles = list(polygons), list(tile_ids)
    if len(shapes) != len(tiles):
        raise ValueError("Provide one tile ID per polygon")
    for i, (shape, tile) in enumerate(zip(shapes, tiles)):
        if not isinstance(tile, str) or not tile.strip():
            raise ValueError(f"Missing or invalid tile ID at position {i}")
        if (
            not isinstance(shape, (Polygon, MultiPolygon))
            or shape.is_empty
            or not shape.is_valid
        ):
            raise ValueError(f"Expected a valid nonempty polygon at position {i}")

    tree = STRtree(shapes)
    for i, a in enumerate(shapes):
        for j in sorted(map(int, tree.query(a))):
            if j <= i or tiles[i] == tiles[j]:
                continue
            b = shapes[j]
            overlap = a.intersection(b).area
            coverage = overlap / min(a.area, b.area)
            if coverage >= min_coverage:
                yield Match(i, j, overlap / (a.area + b.area - overlap), coverage)
