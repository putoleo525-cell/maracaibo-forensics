"""Maracaibo Cross-Domain Environmental Forensics — Interactive Dashboard.

Connects live public NASA CMR (Air + Land + Water) and NASA GIBS satellite
imagery over Lake Maracaibo (Estado Zulia, Venezuela), renders exact 60m
NASA EMIT methane plume polygons, detects cross-domain co-occurrence windows,
displays verified pixel-level reports, and exports reproducible dossiers.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
import folium
import plotly.express as px
import streamlit as st
from streamlit_folium import st_folium

from core.config import DATASETS, GIBS_LAYERS, REGIONS, gibs_tile_url
from core.earthdata_client import has_earthdata_credentials
from core.forensics import (
    build_dossier_json,
    build_dossier_markdown,
    compute_forensic_summary,
    records_to_dataframe,
)
from core.nasa_cmr import query_all_domains

st.set_page_config(
    page_title="Maracaibo Environmental Forensics — NASA Air+Land+Water",
    page_icon="🛰️",
    layout="wide",
)

REPORTS_DIR = Path(__file__).parent / "reports"


@st.cache_data(ttl=900, show_spinner=False)
def cached_cmr_query(
    bbox: tuple[float, float, float, float],
    start_iso: str,
    end_iso: str,
    dataset_keys: tuple[str, ...],
):
    return query_all_domains(
        bbox=bbox,
        start_date=date.fromisoformat(start_iso),
        end_date=date.fromisoformat(end_iso),
        dataset_keys=list(dataset_keys),
        page_size=40,
    )


def main() -> None:
    st.title("🛰️ Maracaibo Cross-Domain Environmental Forensics")
    st.caption(
        "Motor forense ambiental abierto — Cruce simultáneo de **Aire + Tierra + Agua** "
        "con datos satelitales oficiales de la **NASA** sobre la **Cuenca del Lago de Maracaibo (Estado Zulia, Venezuela)**."
    )

    today = date.today()
    presets = {
        "plumes_aug2026": {
            "label": "🔥 Evento 21 Ago 2026 — 15 Plumas de Metano (NASA EMIT)",
            "region": "maracaibo_full",
            "start": date(2026, 8, 18),
            "end": date(2026, 8, 25),
        },
        "cabimas_thermal": {
            "label": "🌡️ Cabimas / La Salina — Ventana Tri-Dominio (Sep 2026)",
            "region": "cabimas_salina",
            "start": date(2026, 9, 18),
            "end": date(2026, 9, 26),
        },
        "recent_45d": {
            "label": "📅 Últimos 45 días (Monitoreo Reciente)",
            "region": "maracaibo_full",
            "start": today - timedelta(days=47),
            "end": today - timedelta(days=2),
        },
    }

    # ---------------- Sidebar Controls ----------------
    with st.sidebar:
        st.header("⚙️ Parámetros Forenses")

        preset_key = st.selectbox(
            "Caso de estudio / Preset",
            options=list(presets.keys()),
            format_func=lambda k: presets[k]["label"],
        )
        preset = presets[preset_key]

        region_keys = list(REGIONS.keys())
        region_key = st.selectbox(
            "Zona de estudio (Estado Zulia)",
            options=region_keys,
            index=region_keys.index(preset["region"]),
            format_func=lambda k: REGIONS[k].name,
        )
        region = REGIONS[region_key]
        st.caption(region.description)

        col_d1, col_d2 = st.columns(2)
        with col_d1:
            start_date = st.date_input("Desde", value=preset["start"], max_value=today)
        with col_d2:
            end_date = st.date_input("Hasta", value=min(preset["end"], today), max_value=today)

        if start_date > end_date:
            st.error("La fecha 'Desde' no puede ser mayor que 'Hasta'.")
            st.stop()

        lag_days = st.slider(
            "Ventana de correlación cruzada (± días)",
            min_value=1,
            max_value=7,
            value=3,
            help="Detecta coincidencias simultáneas o con desfase entre Aire, Tierra y Agua.",
        )

        max_cloud = st.slider(
            "Umbral de nubes ARSET (%)",
            min_value=5,
            max_value=100,
            value=20,
            step=5,
            help="NASA ARSET recomienda ≤20% de nubosidad para análisis óptico/hiperespectral.",
        )

        selected_datasets = st.multiselect(
            "Colecciones NASA CMR activas",
            options=list(DATASETS.keys()),
            default=list(DATASETS.keys()),
            format_func=lambda k: f"[{DATASETS[k].domain.upper()}] {DATASETS[k].label}",
        )

        st.divider()
        st.subheader("🗺️ Capa Satelital en Vivo (NASA GIBS)")
        gibs_key = st.selectbox(
            "Capa satelital opcional",
            options=list(GIBS_LAYERS.keys()),
            format_func=lambda k: GIBS_LAYERS[k]["name"],
        )
        gibs_date = st.date_input(
            "Fecha de imagen GIBS",
            value=min(end_date, today - timedelta(days=2)),
            max_value=today,
        )

        st.divider()
        if has_earthdata_credentials():
            st.success("NASA Earthdata: Autenticado (.env)")
        else:
            st.info("Modo Público Activo (NASA CMR + GIBS + Polígonos EMIT).")

        st.button("🔍 Actualizar Análisis", type="primary", use_container_width=True)

    if not selected_datasets:
        st.warning("Selecciona al menos una colección de la NASA en la barra lateral.")
        st.stop()

    with st.spinner("Consultando catálogo oficial de la NASA (CMR) sobre el Lago de Maracaibo..."):
        records, errors = cached_cmr_query(
            bbox=region.bbox,
            start_iso=start_date.isoformat(),
            end_iso=end_date.isoformat(),
            dataset_keys=tuple(selected_datasets),
        )

    if errors:
        with st.expander("⚠️ Avisos parciales de consulta CMR", expanded=False):
            for err in errors:
                st.write(f"- {err}")

    df = records_to_dataframe(records)
    summary = compute_forensic_summary(
        df=df,
        region=region,
        start_date=start_date,
        end_date=end_date,
        lag_days=lag_days,
        max_cloud_cover=float(max_cloud),
    )
    m = summary["metrics"]

    # ---------------- Top Forensic KPIs ----------------
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Índice Forense", f"{m['forensic_evidence_score']} / 100")
    k2.metric("🌫️ Aire (NO₂/CH₄)", m["by_domain"]["air"])
    k3.metric("🌱 Tierra (ECO/EMIT)", m["by_domain"]["land"])
    k4.metric("🌊 Agua (PACE OCI)", m["by_domain"]["water"])
    k5.metric("🔥 Plumas CH₄ (EMIT)", m["methane_plume_granules"])
    k6.metric("🔗 Ventanas Tri-Dominio", m["tri_domain_windows_found"])

    # ---------------- Main Tabs ----------------
    tab_map, tab_corr, tab_dossier, tab_reports = st.tabs(
        [
            "🗺️ Mapa Satelital Forense",
            "📈 Correlación Aire + Tierra + Agua",
            "📄 Evidencia y Dossier Verificable",
            "📑 Informes Científicos Verificados",
        ]
    )

    with tab_map:
        st.subheader(f"Vista Satelital — {region.name}")
        west, south, east, north = region.bbox
        fmap = folium.Map(
            location=list(region.center),
            zoom_start=region.zoom,
            max_zoom=18,
            tiles=None,
        )

        folium.TileLayer(
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            attr="Esri World Imagery",
            name="Satélite Alta Resolución (Esri — Zoom libre)",
            max_zoom=18,
            overlay=False,
            control=True,
        ).add_to(fmap)

        folium.TileLayer(
            tiles="OpenStreetMap",
            name="Mapa Callejero (OpenStreetMap)",
            max_zoom=19,
            overlay=False,
            control=True,
        ).add_to(fmap)

        tile_url = gibs_tile_url(gibs_key, gibs_date.isoformat())
        folium.TileLayer(
            tiles=tile_url,
            attr="NASA EOSDIS GIBS",
            name=f"Capa NASA GIBS: {GIBS_LAYERS[gibs_key]['name']}",
            max_native_zoom=int(GIBS_LAYERS[gibs_key]["max_native_zoom"]),
            max_zoom=18,
            overlay=True,
            control=True,
            show=False,
            opacity=0.65,
        ).add_to(fmap)

        folium.Rectangle(
            bounds=[[south, west], [north, east]],
            color="#00e5ff",
            weight=2,
            fill=False,
            tooltip=f"ROI: {region.name}",
        ).add_to(fmap)

        # Plot exact NASA EMIT Methane Plume polygons
        if not df.empty:
            plume_df = df[df["short_name"] == "EMITL2BCH4PLM"]
            for _, row in plume_df.iterrows():
                polys = row.get("polygons") or []
                for poly_group in polys:
                    if not poly_group:
                        continue
                    try:
                        nums = [float(v) for v in poly_group[0].split()]
                        coords = [(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
                        if len(coords) >= 3:
                            popup_html = (
                                f"<b>🔥 Pluma de Metano (NASA EMIT)</b><br>"
                                f"Fecha: {row['time_start']}<br>"
                                f"ID: <code>{row['granule_id']}</code><br>"
                                f"Coord: {coords[0][0]:.4f}, {coords[0][1]:.4f}"
                            )
                            if row.get("browse_url"):
                                popup_html += f"<br><a href='{row['browse_url']}' target='_blank'>Ver imagen NASA JPL</a>"
                            folium.Polygon(
                                locations=coords,
                                color="#ff2a00",
                                weight=2,
                                fill=True,
                                fill_color="#ff6b00",
                                fill_opacity=0.65,
                                tooltip=f"🔥 Pluma CH₄ | {row['obs_date']} | {row['granule_id']}",
                                popup=folium.Popup(popup_html, max_width=320),
                            ).add_to(fmap)
                    except Exception:
                        continue

        footprints_group = folium.FeatureGroup(name="Huellas de escenas NASA (cuadros)", show=False)
        domain_colors = {"air": "#ff6b6b", "land": "#51cf66", "water": "#339af0"}
        if not df.empty:
            for _, row in df[df["short_name"] != "EMITL2BCH4PLM"].head(15).iterrows():
                boxes = row.get("boxes") or []
                if not boxes:
                    continue
                try:
                    s_lat, w_lon, n_lat, e_lon = [float(v) for v in boxes[0].split()]
                    folium.Rectangle(
                        bounds=[[s_lat, w_lon], [n_lat, e_lon]],
                        color=domain_colors.get(row["domain"], "#ffd43b"),
                        weight=1,
                        fill=True,
                        fill_opacity=0.06,
                        tooltip=f"{row['domain'].upper()} | {row['short_name']} | {row['obs_date']}",
                    ).add_to(footprints_group)
                except Exception:
                    continue
        footprints_group.add_to(fmap)

        folium.LayerControl().add_to(fmap)
        st_folium(fmap, width=None, height=540, returned_objects=[])
        st.caption(
            "Haz clic en cualquier pluma roja/naranja para ver su `Granule ID` oficial de la NASA y la imagen de NASA JPL. "
            "Usa el botón de capas (arriba a la derecha del mapa) para activar NASA GIBS o huellas de escenas."
        )

    with tab_corr:
        st.subheader("Línea de Tiempo Multi-Dominio (Aire + Tierra + Agua)")
        if df.empty:
            st.info("No se encontraron escenas NASA CMR en este rango de fechas.")
        else:
            daily = (
                df.groupby(["obs_date", "domain"], as_index=False)
                .agg(escenas=("granule_id", "count"))
                .sort_values("obs_date")
            )
            fig = px.bar(
                daily,
                x="obs_date",
                y="escenas",
                color="domain",
                color_discrete_map={"air": "#ff6b6b", "land": "#51cf66", "water": "#339af0"},
                barmode="stack",
                labels={"obs_date": "Fecha de observación", "escenas": "Escenas NASA", "domain": "Dominio"},
                title="Cobertura diaria sincronizada por dominio",
            )
            fig.update_layout(height=360)
            st.plotly_chart(fig, use_container_width=True)

            st.subheader(f"Principales Ventanas de Coincidencia Cruzada (±{lag_days} días)")
            if summary["top_windows"]:
                st.dataframe(summary["top_windows"], use_container_width=True)
            else:
                st.info("No se detectaron ventanas con 2 o más dominios dentro del desfase configurado.")

    with tab_dossier:
        st.subheader("Dossier Forense Verificable (NASA Granule IDs)")
        st.write(
            "Cada reporte incluye las coordenadas exactas, parámetros de consulta y los **Granule IDs oficiales de la NASA** "
            "para verificación independiente por investigadores, ONGs o periodistas."
        )

        json_report = build_dossier_json(summary, df)
        md_report = build_dossier_markdown(summary, df)

        c_dl1, c_dl2 = st.columns(2)
        with c_dl1:
            st.download_button(
                label="⬇️ Descargar Dossier Forense (JSON)",
                data=json_report,
                file_name=f"maracaibo_forensics_{region.key}_{end_date.isoformat()}.json",
                mime="application/json",
                use_container_width=True,
            )
        with c_dl2:
            st.download_button(
                label="⬇️ Descargar Reporte Forense (Markdown)",
                data=md_report,
                file_name=f"maracaibo_forensics_{region.key}_{end_date.isoformat()}.md",
                mime="text/markdown",
                use_container_width=True,
            )

        if not df.empty:
            show_cols = [
                "obs_date",
                "domain",
                "short_name",
                "sensor",
                "resolution",
                "cloud_cover",
                "granule_id",
                "data_url",
            ]
            st.dataframe(df[show_cols], use_container_width=True, height=380)

    with tab_reports:
        st.subheader("Informes Cuantitativos Verificados (GeoTIFF + GeoJSON NASA JPL)")
        report_files = sorted(REPORTS_DIR.glob("*.md")) if REPORTS_DIR.exists() else []
        if not report_files:
            st.info("No se encontraron informes en la carpeta `reports/`.")
        else:
            chosen = st.selectbox(
                "Selecciona un informe técnico",
                options=report_files,
                format_func=lambda p: p.name,
            )
            st.markdown(chosen.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
