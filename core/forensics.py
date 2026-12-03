"""Cross-domain forensic correlation & verifiable dossier engine.

Aligns Air, Land, and Water satellite observations over Lake Maracaibo,
identifies multi-domain co-occurrence windows (including temporal lag),
evaluates ARSET cloud-cover quality (<20%), and exports reproducible
forensic dossiers with official NASA Granule IDs.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
import json
from typing import Any, Dict, List
import pandas as pd

from core.config import RegionOfInterest


DOMAIN_LABELS = {
    "air": "Aire (NO₂ / CH₄ / Aerosoles)",
    "land": "Tierra (Estrés Evaporativo / Hiperespectral)",
    "water": "Agua (Clorofila-a / Sedimentos / Óptica)",
}


def records_to_dataframe(records: List[Dict[str, Any]]) -> pd.DataFrame:
    """Convert raw CMR granule records to a clean, sorted DataFrame."""
    if not records:
        return pd.DataFrame(
            columns=[
                "domain",
                "dataset_key",
                "short_name",
                "sensor",
                "resolution",
                "granule_id",
                "producer_id",
                "time_start",
                "time_end",
                "obs_date",
                "cloud_cover",
                "day_night",
                "data_url",
                "browse_url",
            ]
        )

    df = pd.DataFrame(records)
    df["obs_dt"] = pd.to_datetime(df["obs_date"], errors="coerce")
    df = df.sort_values(["obs_dt", "domain", "short_name"], ascending=[False, True, True])
    return df.reset_index(drop=True)


def find_cross_domain_windows(
    df: pd.DataFrame,
    lag_days: int = 3,
) -> List[Dict[str, Any]]:
    """Find dates where observations from >=2 domains occur within ±lag_days.

    This captures both simultaneous anomalies (e.g. gas flaring + thermal spike)
    and lagged cross-domain responses (e.g. land runoff -> coastal algal bloom).
    """
    if df.empty or df["obs_dt"].isna().all():
        return []

    valid = df.dropna(subset=["obs_dt"]).copy()
    unique_dates = sorted(valid["obs_dt"].unique(), reverse=True)
    windows: List[Dict[str, Any]] = []
    seen_signatures = set()

    for anchor in unique_dates:
        low = anchor - pd.Timedelta(days=lag_days)
        high = anchor + pd.Timedelta(days=lag_days)
        subset = valid[(valid["obs_dt"] >= low) & (valid["obs_dt"] <= high)]
        domains_present = sorted(subset["domain"].unique().tolist())

        if len(domains_present) < 2:
            continue

        sig = (
            pd.Timestamp(anchor).strftime("%Y-%m-%d"),
            tuple(domains_present),
            len(subset),
        )
        if sig in seen_signatures:
            continue
        seen_signatures.add(sig)

        plumes = subset[subset["short_name"] == "EMITL2BCH4PLM"]
        clear_sky = subset[subset["cloud_cover"].isna() | (subset["cloud_cover"] <= 20.0)]

        windows.append(
            {
                "anchor_date": pd.Timestamp(anchor).strftime("%Y-%m-%d"),
                "window_start": pd.Timestamp(low).strftime("%Y-%m-%d"),
                "window_end": pd.Timestamp(high).strftime("%Y-%m-%d"),
                "domains": domains_present,
                "domain_count": len(domains_present),
                "granule_count": int(len(subset)),
                "clear_sky_count": int(len(clear_sky)),
                "methane_plumes_detected": int(len(plumes)),
                "sensors": sorted(subset["sensor"].unique().tolist()),
                "granule_ids": subset["granule_id"].tolist()[:15],
            }
        )

    windows.sort(
        key=lambda w: (w["domain_count"], w["methane_plumes_detected"], w["granule_count"]),
        reverse=True,
    )
    return windows[:20]


def compute_forensic_summary(
    df: pd.DataFrame,
    region: RegionOfInterest,
    start_date: date,
    end_date: date,
    lag_days: int = 3,
    max_cloud_cover: float = 20.0,
) -> Dict[str, Any]:
    """Compute cross-domain forensic metrics and evidence readiness score (0-100)."""
    total = int(len(df))
    by_domain = {
        d: int((df["domain"] == d).sum()) if not df.empty else 0
        for d in ("air", "land", "water")
    }
    domains_active = sum(1 for v in by_domain.values() if v > 0)

    if not df.empty:
        clear_df = df[df["cloud_cover"].isna() | (df["cloud_cover"] <= max_cloud_cover)]
        clear_count = int(len(clear_df))
        plume_count = int((df["short_name"] == "EMITL2BCH4PLM").sum())
    else:
        clear_count = 0
        plume_count = 0

    windows = find_cross_domain_windows(df, lag_days=lag_days)
    tri_domain_windows = sum(1 for w in windows if w["domain_count"] == 3)

    # Composite Forensic Evidence Readiness Score (0 - 100)
    score = 0
    score += domains_active * 20  # up to 60 pts for Air + Land + Water presence
    if tri_domain_windows > 0:
        score += 20
    elif len(windows) > 0:
        score += 10
    if total > 0:
        clear_ratio = clear_count / total
        score += int(round(clear_ratio * 10))
    if plume_count > 0:
        score += 10
    score = min(100, score)

    return {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "region": {
            "key": region.key,
            "name": region.name,
            "bbox_w_s_e_n": list(region.bbox),
        },
        "query_period": {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "lag_days": lag_days,
            "cloud_threshold_pct": max_cloud_cover,
        },
        "metrics": {
            "total_granules": total,
            "by_domain": by_domain,
            "domains_active": domains_active,
            "clear_sky_granules": clear_count,
            "methane_plume_granules": plume_count,
            "cross_domain_windows_found": len(windows),
            "tri_domain_windows_found": tri_domain_windows,
            "forensic_evidence_score": score,
        },
        "top_windows": windows[:10],
    }


def build_dossier_json(summary: Dict[str, Any], df: pd.DataFrame) -> str:
    """Export a complete, verifiable JSON forensic dossier."""
    export_cols = [
        "domain",
        "short_name",
        "sensor",
        "resolution",
        "obs_date",
        "granule_id",
        "producer_id",
        "cloud_cover",
        "data_url",
        "browse_url",
    ]
    granules = df[export_cols].to_dict(orient="records") if not df.empty else []
    payload = {
        "schema": "maracaibo-cross-domain-forensics/v1",
        "summary": summary,
        "verifiable_nasa_granules": granules,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def build_dossier_markdown(summary: Dict[str, Any], df: pd.DataFrame) -> str:
    """Export a human-readable Markdown forensic report with official NASA IDs."""
    m = summary["metrics"]
    r = summary["region"]
    p = summary["query_period"]

    lines = [
        f"# Dossier Forense Ambiental — {r['name']}",
        "",
        f"- **Generado (UTC):** `{summary['generated_at_utc']}`",
        f"- **Bounding Box (W, S, E, N):** `{r['bbox_w_s_e_n']}`",
        f"- **Período analizado:** `{p['start_date']}` a `{p['end_date']}` (ventana de correlación: `±{p['lag_days']} días`)",
        f"- **Umbral de nubes (recomendación NASA ARSET):** `≤ {p['cloud_threshold_pct']}%`",
        f"- **Índice de Evidencia Forense Compuesta:** **{m['forensic_evidence_score']} / 100**",
        "",
        "## 1. Cobertura por Dominio (Aire + Tierra + Agua)",
        "",
        "| Dominio | Escenas NASA encontradas |",
        "|---|---:|",
        f"| Aire (NO₂ / CH₄) | {m['by_domain']['air']} |",
        f"| Tierra (ECOSTRESS / EMIT) | {m['by_domain']['land']} |",
        f"| Agua (PACE OCI) | {m['by_domain']['water']} |",
        f"| **Total** | **{m['total_granules']}** |",
        "",
        f"- Escenas con baja nubosidad o sin máscara de nube reportada: **{m['clear_sky_granules']}**",
        f"- Escenas de plumas de metano detectadas (NASA EMIT): **{m['methane_plume_granules']}**",
        f"- Ventanas de coincidencia multi-dominio: **{m['cross_domain_windows_found']}** (de las cuales **{m['tri_domain_windows_found']}** cruzan los 3 dominios)",
        "",
        "## 2. Principales Ventanas de Correlación Cruzada",
        "",
    ]

    if summary["top_windows"]:
        lines.append("| Fecha ancla | Rango | Dominios | Escenas | Plumas CH₄ | Sensores |")
        lines.append("|---|---|---|---:|---:|---|")
        for w in summary["top_windows"]:
            doms = ", ".join(w["domains"])
            sens = ", ".join(w["sensors"])
            lines.append(
                f"| {w['anchor_date']} | {w['window_start']} → {w['window_end']} | {doms} | "
                f"{w['granule_count']} | {w['methane_plumes_detected']} | {sens} |"
            )
    else:
        lines.append("_No se encontraron ventanas multi-dominio en el rango seleccionado._")

    lines.extend(
        [
            "",
            "## 3. Evidencia Satelital Verificable (NASA Granule IDs)",
            "",
        ]
    )

    if not df.empty:
        lines.append("| Fecha | Dominio | Colección | Sensor | Nubes (%) | NASA Granule ID |")
        lines.append("|---|---|---|---|---:|---|")
        for _, row in df.head(40).iterrows():
            cc = f"{row['cloud_cover']:.1f}" if pd.notna(row["cloud_cover"]) else "N/A"
            lines.append(
                f"| {row['obs_date']} | {row['domain']} | `{row['short_name']}` | "
                f"{row['sensor']} | {cc} | `{row['granule_id']}` |"
            )
    else:
        lines.append("_Sin escenas disponibles para los filtros actuales._")

    lines.extend(
        [
            "",
            "---",
            "_Generado por Maracaibo Cross-Domain Environmental Forensics (Fase A) usando datos públicos oficiales de NASA CMR._",
        ]
    )
    return "\n".join(lines)
