"""Public NASA CMR (Common Metadata Repository) client.

Queries real NASA satellite granules over Lake Maracaibo without requiring
Earthdata Login credentials. Returns structured, verifiable records with
official Granule IDs, timestamps, cloud cover, and browse/download links.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional, Tuple
import requests

from core.config import DATASETS, DatasetSpec

CMR_GRANULES_URL = "https://cmr.earthdata.nasa.gov/search/granules.json"


def _extract_links(links: List[Dict[str, Any]]) -> Tuple[Optional[str], Optional[str]]:
    """Extract primary data download link and browse/thumbnail image link."""
    data_url = None
    browse_url = None
    for link in links or []:
        rel = link.get("rel", "")
        href = link.get("href", "")
        if not href.startswith("http"):
            continue
        if "data#" in rel and data_url is None:
            data_url = href
        elif "browse#" in rel and browse_url is None:
            browse_url = href
    return data_url, browse_url


def search_dataset_granules(
    spec: DatasetSpec,
    bbox: Tuple[float, float, float, float],
    start_date: date,
    end_date: date,
    page_size: int = 50,
    timeout: int = 20,
) -> List[Dict[str, Any]]:
    """Query NASA CMR for granules of a single DatasetSpec."""
    west, south, east, north = bbox
    params = {
        "short_name": spec.short_name,
        "bounding_box": f"{west},{south},{east},{north}",
        "temporal": f"{start_date.isoformat()}T00:00:00Z,{end_date.isoformat()}T23:59:59Z",
        "page_size": page_size,
        "sort_key": "-start_date",
    }

    resp = requests.get(CMR_GRANULES_URL, params=params, timeout=timeout)
    resp.raise_for_status()
    entries = resp.json().get("feed", {}).get("entry", [])

    records: List[Dict[str, Any]] = []
    for item in entries:
        data_url, browse_url = _extract_links(item.get("links", []))
        cloud_raw = item.get("cloud_cover")
        try:
            cloud_cover = float(cloud_raw) if cloud_raw is not None else None
        except (TypeError, ValueError):
            cloud_cover = None

        time_start = item.get("time_start", "")
        records.append(
            {
                "domain": spec.domain,
                "dataset_key": spec.key,
                "short_name": spec.short_name,
                "sensor": spec.sensor,
                "resolution": spec.resolution,
                "granule_id": item.get("id", ""),
                "producer_id": item.get("producer_granule_id") or item.get("title", ""),
                "time_start": time_start,
                "time_end": item.get("time_end", ""),
                "obs_date": time_start[:10] if time_start else "",
                "cloud_cover": cloud_cover,
                "day_night": item.get("day_night_flag", ""),
                "data_url": data_url,
                "browse_url": browse_url,
                "boxes": item.get("boxes", []),
                "polygons": item.get("polygons", []),
            }
        )
    return records


def query_all_domains(
    bbox: Tuple[float, float, float, float],
    start_date: date,
    end_date: date,
    dataset_keys: Optional[List[str]] = None,
    page_size: int = 50,
) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Query NASA CMR across selected Air, Land, and Water datasets.

    Returns (records, errors) so partial availability never breaks the pipeline.
    """
    keys = dataset_keys or list(DATASETS.keys())
    all_records: List[Dict[str, Any]] = []
    errors: List[str] = []

    for key in keys:
        spec = DATASETS[key]
        try:
            recs = search_dataset_granules(
                spec=spec,
                bbox=bbox,
                start_date=start_date,
                end_date=end_date,
                page_size=page_size,
            )
            all_records.extend(recs)
        except Exception as exc:
            errors.append(f"{spec.short_name}: {exc}")

    return all_records, errors
