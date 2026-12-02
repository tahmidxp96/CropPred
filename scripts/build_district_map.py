"""Turn district boundaries (GeoJSON) into small SVG paths for the site's map.

Source: geoBoundaries gbOpen BGD ADM2 (simplified), from Bangladesh Bureau of
Statistics / OCHA ROAP, licensed CC BY 3.0 IGO:
https://www.geoboundaries.org  (file geoBoundaries-BGD-ADM2_simplified.geojson)

Writes public/data/district_shapes.json:
    {"viewBox": "0 0 W H", "attribution": "...", "districts": {name: "M...Z", ...}}

Usage: python scripts/build_district_map.py path/to/geoBoundaries-BGD-ADM2_simplified.geojson
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.features import normalize_district_name  # noqa: E402
from src.utils.coordinates import DISTRICT_COORDINATES  # noqa: E402

WIDTH = 360
TOLERANCE = 0.6  # simplification tolerance in output pixels
ATTRIBUTION = "District boundaries: geoBoundaries (BBS, OCHA ROAP), CC BY 3.0 IGO"


def rdp(points, eps):
    """Ramer-Douglas-Peucker line simplification."""
    if len(points) < 3:
        return points
    (x1, y1), (x2, y2) = points[0], points[-1]
    dx, dy = x2 - x1, y2 - y1
    norm = math.hypot(dx, dy) or 1e-12
    best, idx = 0.0, 0
    for i in range(1, len(points) - 1):
        px, py = points[i]
        d = abs(dy * px - dx * py + x2 * y1 - y2 * x1) / norm
        if d > best:
            best, idx = d, i
    if best <= eps:
        return [points[0], points[-1]]
    return rdp(points[: idx + 1], eps)[:-1] + rdp(points[idx:], eps)


def polygons(geom):
    if geom["type"] == "Polygon":
        return [geom["coordinates"]]
    return geom["coordinates"]


def main(path):
    gj = json.loads(Path(path).read_text())
    lons = [x for f in gj["features"] for poly in polygons(f["geometry"]) for ring in poly for x, _ in ring]
    lats = [y for f in gj["features"] for poly in polygons(f["geometry"]) for ring in poly for _, y in ring]
    lon0, lon1, lat0, lat1 = min(lons), max(lons), min(lats), max(lats)
    kx = math.cos(math.radians((lat0 + lat1) / 2))  # equirectangular, true scale at mid-latitude
    scale = WIDTH / ((lon1 - lon0) * kx)
    height = math.ceil((lat1 - lat0) * scale)

    def project(lon, lat):
        return ((lon - lon0) * kx * scale, (lat1 - lat) * scale)

    shapes = {}
    for f in gj["features"]:
        name = normalize_district_name(f["properties"]["shapeName"])
        if name not in DISTRICT_COORDINATES:
            raise ValueError(f"unmatched district {f['properties']['shapeName']!r}")
        parts = []
        for poly in polygons(f["geometry"]):
            for ring in poly:
                ring = [project(*p) for p in ring]
                # A closed ring starts and ends on the same point, so split it at the
                # point farthest from the start and simplify the two halves.
                far = max(range(len(ring)), key=lambda i: math.dist(ring[0], ring[i]))
                pts = rdp(ring[: far + 1], TOLERANCE)[:-1] + rdp(ring[far:], TOLERANCE)
                if len(pts) < 4:
                    continue
                parts.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts[:-1]) + "Z")
        shapes[name] = "".join(parts)
    missing = set(DISTRICT_COORDINATES) - set(shapes)
    if missing:
        raise ValueError(f"no shape for {sorted(missing)}")

    out = Path(__file__).resolve().parent.parent / "public" / "data" / "district_shapes.json"
    out.write_text(json.dumps(
        {"viewBox": f"0 0 {WIDTH} {height}", "attribution": ATTRIBUTION, "districts": dict(sorted(shapes.items()))},
        separators=(",", ":"),
    ))
    print(f"Wrote {out} ({out.stat().st_size / 1024:.0f} KB, {len(shapes)} districts)")


if __name__ == "__main__":
    main(sys.argv[1])
