"""Authenticated NASA ECOSTRESS 70m Land Surface Temperature (LST) Analyzer.

Downloads clear-sky ECO_L2T_LSTE GeoTIFFs over Cabimas (Estado Zulia, Venezuela)
via earthaccess, converts Kelvin to Celsius, masks lake water pixels using the
official ECOSTRESS water/cloud mask, and identifies the coolest thermal refuges
and hottest urban heat islands in Cabimas at 70 m resolution.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, Tuple
import numpy as np
import rasterio
from rasterio.warp import transform
import requests

from core.earthdata_client import download_granule_urls, has_earthdata_credentials

CMR_GRANULES_URL = "https://cmr.earthdata.nasa.gov/search/granules.json"

# Cabimas urban + La Salina coastal bounding box (W, S, E, N)
CABIMAS_BBOX = (-71.49, 10.34, -71.39, 10.44)


def find_best_ecostress_lst_granule(
    bbox: Tuple[float, float, float, float] = CABIMAS_BBOX,
    start_iso: str = "2026-01-01T00:00:00Z",
    end_iso: str = "2026-12-03T23:59:59Z",
) -> Optional[Dict[str, Any]]:
    """Find the clearest daytime ECOSTRESS L2T LSTE granule over Cabimas."""
    west, south, east, north = bbox
    resp = requests.get(
        CMR_GRANULES_URL,
        params={
            "short_name": "ECO_L2T_LSTE",
            "bounding_box": f"{west},{south},{east},{north}",
            "temporal": f"{start_iso},{end_iso}",
            "page_size": 50,
            "sort_key": "-start_date",
        },
        timeout=20,
    )
    resp.raise_for_status()
    entries = resp.json().get("feed", {}).get("entry", [])

    candidates = []
    for e in entries:
        lst_url = None
        water_url = None
        cloud_url = None
        for link in e.get("links", []):
            href = link.get("href", "")
            rel = link.get("rel", "")
            if not href.startswith("http") or "data#" not in rel:
                continue
            if href.endswith("_LST.tif"):
                lst_url = href
            elif href.endswith("_water.tif"):
                water_url = href
            elif href.endswith("_cloud.tif"):
                cloud_url = href
        if not lst_url:
            continue

        cc_raw = e.get("cloud_cover")
        cc = float(cc_raw) if cc_raw is not None else 50.0
        dn = (e.get("day_night_flag") or "").upper()
        candidates.append(
            {
                "granule_id": e.get("id", ""),
                "producer_id": e.get("producer_granule_id") or e.get("title", ""),
                "time_start": e.get("time_start", ""),
                "cloud_cover": cc,
                "day_night": dn,
                "lst_url": lst_url,
                "water_url": water_url,
                "cloud_url": cloud_url,
            }
        )

    if not candidates:
        return None

    # Prefer daytime low-cloud scenes
    candidates.sort(key=lambda c: (0 if c["day_night"] == "DAY" else 1, c["cloud_cover"]))
    return candidates[0]


def analyze_cabimas_lst(
    output_dir: str = "data/ecostress_cabimas",
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Download and analyze the best 70m ECOSTRESS LST granule over Cabimas."""
    if not has_earthdata_credentials():
        return None, "Faltan credenciales de NASA Earthdata en .env."

    granule = find_best_ecostress_lst_granule()
    if not granule:
        return None, "No se encontraron escenas ECO_L2T_LSTE sobre Cabimas en 2026."

    urls = [u for u in (granule["lst_url"], granule["water_url"], granule["cloud_url"]) if u]
    files, err = download_granule_urls(urls, output_dir=output_dir)
    if err:
        return None, err

    dest = Path(output_dir)
    lst_path = next((Path(f) for f in files if f.endswith("_LST.tif")), None)
    water_path = next((Path(f) for f in files if f.endswith("_water.tif")), None)
    cloud_path = next((Path(f) for f in files if f.endswith("_cloud.tif")), None)

    if not lst_path or not lst_path.exists():
        return None, "No se pudo localizar el archivo _LST.tif descargado."

    west, south, east, north = CABIMAS_BBOX

    with rasterio.open(lst_path) as src:
        # Project Cabimas WGS84 bbox into raster CRS (typically UTM)
        xs, ys = transform("EPSG:4326", src.crs, [west, east], [south, north])
        row_top, col_left = src.index(min(xs), max(ys))
        row_bot, col_right = src.index(max(xs), min(ys))

        r0, r1 = max(0, min(row_top, row_bot)), min(src.height, max(row_top, row_bot))
        c0, c1 = max(0, min(col_left, col_right)), min(src.width, max(col_left, col_right))

        window = rasterio.windows.Window(c0, r0, c1 - c0, r1 - r0)
        lst_raw = src.read(1, window=window).astype(np.float64)
        win_transform = src.window_transform(window)

        # ECOSTRESS L2T LSTE stores Kelvin directly (valid ~250-350 K) or scaled by 0.02 if uint16
        if np.nanmax(lst_raw) > 1000:
            lst_k = lst_raw * 0.02
        else:
            lst_k = lst_raw
        lst_c = lst_k - 273.15

        valid = np.isfinite(lst_c) & (lst_c > 15.0) & (lst_c < 65.0)

        if water_path and water_path.exists():
            with rasterio.open(water_path) as wsrc:
                wmask = wsrc.read(1, window=window)
                valid &= wmask == 0

        if cloud_path and cloud_path.exists():
            with rasterio.open(cloud_path) as csrc:
                cmask = csrc.read(1, window=window)
                valid &= cmask == 0

        vals = lst_c[valid]
        if vals.size == 0:
            return None, "Todos los píxeles de tierra sobre Cabimas estaban cubiertos por nubes/agua."

        rows, cols = np.where(valid)
        order = np.argsort(vals)

        def idx_to_latlon(k: int) -> Tuple[float, float, float]:
            rr, cc = int(rows[k]), int(cols[k])
            x, y = rasterio.transform.xy(win_transform, rr, cc)
            lons, lats = transform(src.crs, "EPSG:4326", [x], [y])
            return round(float(lats[0]), 5), round(float(lons[0]), 5), round(float(vals[k]), 2)

        coolest_pts = [idx_to_latlon(int(i)) for i in order[:5]]
        hottest_pts = [idx_to_latlon(int(i)) for i in order[-5:][::-1]]

        result = {
            "granule_id": granule["granule_id"],
            "producer_id": granule["producer_id"],
            "time_start": granule["time_start"],
            "day_night": granule["day_night"],
            "cloud_cover_scene_pct": granule["cloud_cover"],
            "bbox_w_s_e_n": list(CABIMAS_BBOX),
            "valid_land_pixels_70m": int(vals.size),
            "min_temp_c": round(float(np.min(vals)), 2),
            "p05_temp_c": round(float(np.percentile(vals, 5)), 2),
            "mean_temp_c": round(float(np.mean(vals)), 2),
            "p95_temp_c": round(float(np.percentile(vals, 95)), 2),
            "max_temp_c": round(float(np.max(vals)), 2),
            "urban_heat_spread_c": round(float(np.percentile(vals, 95) - np.percentile(vals, 5)), 2),
            "coolest_points_lat_lon_c": coolest_pts,
            "hottest_points_lat_lon_c": hottest_pts,
        }
        return result, None


if __name__ == "__main__":
    res, error = analyze_cabimas_lst()
    if error:
        print("ERROR:", error)
    else:
        import json
        print(json.dumps(res, indent=2, ensure_ascii=False))
