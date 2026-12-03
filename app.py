"""Phase A — Maracaibo Cross-Domain Environmental Forensics (Streamlit App).

Connects live public NASA CMR (Air + Land + Water) and NASA GIBS satellite
imagery over Lake Maracaibo (Estado Zulia, Venezuela), detects cross-domain
co-occurrence windows, and exports verifiable forensic dossiers.
"""

from __future__ import annotations

from datetime import date, timedelta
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
        "Motor forense ambiental abierto (Fase A) — Cruce simultáneo de **Aire + Tierra + Agua** "
        "con datos satelitales oficiales de la **NASA** sobre el **Lago de Maracaibo (Estado Zulia, Venezuela)**."
    )

    # ---------------- Sidebar Controls ----------------
    with st.sidebar:
        st.header("⚙️ Parámetros Forenses")

        region_key = st.selectbox(
            "Zona de estudio (Estado Zulia)",
            options=list(REGIONS.keys()),
            format_func=lambda k: REGIONS[k].name,
        )
        region = REGIONS[region_key]
        st.caption(region.description)

        today = date.today()
        default_end = today - timedelta(days=2)
        default_start = default_end - timedelta(days=45)

        col_d1, col_d2 = st.columns(2)
        with col_d1:
            start_date = st.date_input("Desde", value=default_start, max_value=today)
        with col_d2:
            end_date = st.date_input("Hasta", value=default_end, max_value=today)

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
            "Capa satelital",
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
            st.info(
                "Modo Público Activo (NASA CMR + GIBS). "
                "Cuando confirmes tu cuenta Earthdata, agrégala en `.env` para descargar NetCDF crudos."
            )

        run_query = st.button("🔍 Ejecutar Análisis Forense", type="primary", use_container_width=True)

    # Run query on first load or when button is pressed
    if run_query or "forensics_loaded" not in st.session_state:
        st.session_state["forensics_loaded"] = True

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
    tab_map, tab_corr, tab_dossier = st.tabs(
        [
            "🗺️ Mapa Satelital (NASA GIBS)",
            "📈 Correlación Aire + Tierra + Agua",
            "📄 Evidencia y Dossier Forense",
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

        # Free high-resolution satellite base map (zoom up to 18, no API key required)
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

        # Plot exact NASA EMIT Methane Plume polygons in bright orange/red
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
                                f"Centro aprox: {coords[0][0]:.4f}, {coords[0][1]:.4f}"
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

        # Put satellite scene footprints in an optional toggleable layer (off by default to avoid clutter)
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
            f"Capa GIBS activa: **{GIBS_LAYERS[gibs_key]['name']}** ({gibs_date.isoformat()}) · "
            f"Bounding Box: `{region.bbox}`"
        )

    with tab_corr:
        st.subheader("Línea de Tiempo Multi-Dominio (Aire + Tierra + Agua)")
        if df.empty:
            st.info("No se encontraron escenas NASA CMR en este rango de fechas. Amplía el rango en la barra lateral.")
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


if __name__ == "__main__":
    main()
