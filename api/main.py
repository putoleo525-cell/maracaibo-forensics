"""Phase B — FastAPI REST Backend for Maracaibo Cross-Domain Environmental Forensics.

Exposes the framework-agnostic `core/` engine as clean JSON endpoints ready for
Next.js / React frontends or external scientific/NGO integrations.

Run locally:
    uvicorn api.main:app --reload --port 8000
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import date, timedelta
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from core.config import DATASETS, GIBS_LAYERS, REGIONS
from core.forensics import compute_forensic_summary, records_to_dataframe
from core.nasa_cmr import query_all_domains

app = FastAPI(
    title="Maracaibo Cross-Domain Environmental Forensics API",
    version="1.0.0",
    description="Open-source NASA CMR (Air + Land + Water) forensic correlation API for the Lake Maracaibo Basin.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"


@app.get("/health")
def health():
    return {"status": "ok", "service": "maracaibo-forensics-api"}


@app.get("/regions")
def list_regions():
    return {k: asdict(v) for k, v in REGIONS.items()}


@app.get("/datasets")
def list_datasets():
    return {
        "cmr_datasets": {k: asdict(v) for k, v in DATASETS.items()},
        "gibs_layers": GIBS_LAYERS,
    }


@app.get("/forensics")
def run_forensics(
    region: str = Query("maracaibo_full", description="Region key from /regions"),
    start_date: Optional[date] = Query(None, description="ISO start date (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="ISO end date (YYYY-MM-DD)"),
    lag_days: int = Query(3, ge=1, le=14),
    max_cloud_cover: float = Query(20.0, ge=0.0, le=100.0),
    datasets: Optional[List[str]] = Query(None),
):
    if region not in REGIONS:
        raise HTTPException(status_code=404, detail=f"Unknown region '{region}'. Valid: {list(REGIONS.keys())}")

    roi = REGIONS[region]
    end_d = end_date or (date.today() - timedelta(days=2))
    start_d = start_date or (end_d - timedelta(days=30))
    if start_d > end_d:
        raise HTTPException(status_code=400, detail="start_date must be <= end_date")

    keys = datasets or list(DATASETS.keys())
    invalid = [k for k in keys if k not in DATASETS]
    if invalid:
        raise HTTPException(status_code=400, detail=f"Unknown dataset keys: {invalid}")

    records, errors = query_all_domains(roi.bbox, start_d, end_d, dataset_keys=keys, page_size=50)
    df = records_to_dataframe(records)
    summary = compute_forensic_summary(df, roi, start_d, end_d, lag_days=lag_days, max_cloud_cover=max_cloud_cover)

    return {
        "summary": summary,
        "errors": errors,
        "granule_count": len(records),
        "granules": records[:100],
    }


@app.get("/reports")
def list_reports():
    if not REPORTS_DIR.exists():
        return {"reports": []}
    items = []
    for p in sorted(REPORTS_DIR.glob("*.md")):
        items.append({"filename": p.name, "content": p.read_text(encoding="utf-8")})
    return {"reports": items}
