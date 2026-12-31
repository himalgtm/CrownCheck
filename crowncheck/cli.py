"""Review overlapping predictions and polygon quality."""

from .quality import inspect


def main():
    import argparse

    import geopandas as gpd

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("output", help="New review directory")
    parser.add_argument("--layer")
    parser.add_argument("--tile-column", default="tile_id")
    parser.add_argument("--min-area", type=float, default=0, help="Square metres")
    parser.add_argument("--coverage", type=float, default=0.8)
    parser.add_argument(
        "--sliver-area",
        type=float,
        default=2,
        help="Maximum sliver area in square metres",
    )
    parser.add_argument(
        "--sliver-ratio", type=float, default=8, help="Minimum sliver aspect ratio"
    )
    args = parser.parse_args()
    try:
        frame = gpd.read_file(args.source, layer=args.layer)
        report = inspect(
            frame,
            args.tile_column,
            min_area=args.min_area,
            overlap_threshold=args.coverage,
            sliver_area=args.sliver_area,
            sliver_ratio=args.sliver_ratio,
        )
        report.export(args.output)
    except (ValueError, OSError, RuntimeError) as error:
        parser.error(str(error))
    print(report.summary())


if __name__ == "__main__":
    main()
