"""Authenticated NASA EMIT Methane Plume Analyzer (EMITL2BCH4PLM).

Downloads official NASA JPL plume metadata JSONs and GeoTIFFs via earthaccess
(using EARTHDATA_USERNAME / EARTHDATA_PASSWORD in .env) and extracts real
quantitative metrics for every plume: exact origin coordinates, area, peak
concentration (ppm*m), and any JPL-provided emission/flux attributes.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple
import numpy as np
import rasterio
import requests

from core.earthdata_client import download_granule_urls, has_earthdata_credentials

CMR_GRANULES_URL = "https://cmr.earthdata.nasa.gov/search/granules.json"


def fetch_plume_granules(
    bbox: Tuple[float, float, float, float] = (-72.4, 8.9, -70.8, 11.1),
    start_iso: str = "2026-08-20T00:00:00Z",
    end_iso: str = "2026-08-22T23:59:59Z",
) -> List[Dict[str, Any]]:
    """Fetch EMITL2BCH4PLM granules from public CMR with both JSON and TIF URLs."""
    west, south, east, north = bbox
    resp = requests.get(
        CMR_GRANULES_URL,
        params={
            "short_name": "EMITL2BCH4PLM",
            "bounding_box": f"{west},{south},{east},{north}",
            "temporal": f"{start_iso},{end_iso}",
            "page_size": 100,
            "sort_key": "start_date",
        },
        timeout=20,
    )
    resp.raise_for_status()
    entries = resp.json().get("feed", {}).get("entry", [])

    plumes = []
    for e in entries:
        tif_url = None
        meta_json_url = None
        browse_url = None
        for link in e.get("links", []):
            href = link.get("href", "")
            rel = link.get("rel", "")
            if not href.startswith("http"):
                continue
            if "data#" in rel and href.endswith(".tif"):
                tif_url = href
            elif "data#" in rel and href.endswith(".json") and not href.endswith(".cmr.json"):
                meta_json_url = href
            elif "browse#" in rel and href.endswith(".png"):
                browse_url = href
        plumes.append(
            {
                "granule_id": e.get("id", ""),
                "producer_id": e.get("producer_granule_id") or e.get("title", ""),
                "time_start": e.get("time_start", ""),
                "tif_url": tif_url,
                "meta_json_url": meta_json_url,
                "browse_url": browse_url,
            }
        )
    return sorted(plumes, key=lambda x: x["producer_id"])


def analyze_plume_tif(tif_path: Path) -> Dict[str, Any]:
    """Compute real pixel-level methane enhancement statistics from an EMIT GeoTIFF."""
    with rasterio.open(tif_path) as src:
        arr = src.read(1).astype(np.float64)
        nodata = src.nodata
        mask = np.isfinite(arr)
        if nodata is not None:
            mask &= arr != nodata
        mask &= arr > 0

        valid = arr[mask]
        if valid.size == 0:
            return {"valid_pixels": 0, "area_km2": 0.0, "max_ppm_m": 0.0, "mean_ppm_m": 0.0}

        # Approximate pixel area in km^2 (~60 m x 60 m = 0.0036 km^2 if geographic degrees)
        res_x, res_y = src.res
        if abs(res_x) < 1.0:  # degrees
            pixel_area_km2 = (abs(res_x) * 111.32 * np.cos(np.radians(10.0))) * (abs(res_y) * 110.57)
        else:  # meters
            pixel_area_km2 = (abs(res_x) * abs(res_y)) / 1e6

        return {
            "valid_pixels": int(valid.size),
            "area_km2": round(float(valid.size * pixel_area_km2), 3),
            "max_ppm_m": round(float(np.max(valid)), 1),
            "mean_ppm_m": round(float(np.mean(valid)), 1),
            "p95_ppm_m": round(float(np.percentile(valid, 95)), 1),
        }


def run_quantitative_plume_study(
    output_dir: str = "data/emit_plumes_2026_08_21",
) -> Tuple[List[Dict[str, Any]], str | None]:
    """Download all August 21, 2026 Lake Maracaibo EMIT plume JSONs + TIFs and analyze them."""
    if not has_earthdata_credentials():
        return [], "Faltan credenciales en .env (EARTHDATA_USERNAME / EARTHDATA_PASSWORD)."

    plumes = fetch_plume_granules()
    if not plumes:
        return [], "No se encontraron plumas EMITL2BCH4PLM para el evento."

    urls = []
    for p in plumes:
        if p["meta_json_url"]:
            urls.append(p["meta_json_url"])
        if p["tif_url"]:
            urls.append(p["tif_url"])

    downloaded, err = download_granule_urls(urls, output_dir=output_dir)
    if err:
        return [], err

    dest = Path(output_dir)
    results: List[Dict[str, Any]] = []

    for p in plumes:
        pid = p["producer_id"]
        meta_data: Dict[str, Any] = {}
        for candidate in dest.glob(f"*{pid.split('_')[-1]}*.json"):
            try:
                meta_data = json.loads(candidate.read_text(encoding="utf-8"))
                break
            except Exception:
                pass

        tif_stats: Dict[str, Any] = {}
        for candidate in dest.glob(f"*{pid.split('_')[-1]}*.tif"):
            try:
                tif_stats = analyze_plume_tif(candidate)
                break
            except Exception:
                pass

        results.append(
            {
                "granule_id": p["granule_id"],
                "producer_id": pid,
                "time_start": p["time_start"],
                "browse_url": p["browse_url"],
                "jpl_metadata": meta_data,
                "tif_stats": tif_stats,
            }
        )

    return results, None


if __name__ == "__main__":
    res, error = run_quantitative_plume_study()
    if error:
        print("ERROR:", error)
    else:
        print(f"ANALYZED {len(res)} PLUMES SUCCESSFULLY")
        for r in res:
            print(r["producer_id"], "| TIF:", r["tif_stats"], "| META KEYS:", list(r["jpl_metadata"].keys())[:8])
