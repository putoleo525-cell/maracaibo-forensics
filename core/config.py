"""Configuration for Lake Maracaibo ROI, sub-zones, NASA CMR datasets, and NASA GIBS layers."""

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class RegionOfInterest:
    key: str
    name: str
    description: str
    # (west_lon, south_lat, east_lon, north_lat) — NASA CMR bounding_box format
    bbox: Tuple[float, float, float, float]
    center: Tuple[float, float]  # (lat, lon)
    zoom: int


@dataclass(frozen=True)
class DatasetSpec:
    key: str
    domain: str  # "air" | "land" | "water"
    short_name: str
    label: str
    sensor: str
    resolution: str
    description: str


# Lake Maracaibo Regions of Interest (Estado Zulia, Venezuela)
REGIONS: Dict[str, RegionOfInterest] = {
    "maracaibo_full": RegionOfInterest(
        key="maracaibo_full",
        name="Lago de Maracaibo (Cuenca Completa)",
        description="Cobertura completa del Lago de Maracaibo, Costa Oriental, Maracaibo y delta del Catatumbo.",
        bbox=(-72.4, 8.9, -70.8, 11.1),
        center=(9.95, -71.55),
        zoom=8,
    ),
    "cabimas_salina": RegionOfInterest(
        key="cabimas_salina",
        name="Cabimas / La Salina (Terminal y Costa)",
        description="Terminal lacustre La Salina, patio de tanques y frente costero/urbano de Cabimas.",
        bbox=(-71.55, 10.28, -71.36, 10.45),
        center=(10.37, -71.45),
        zoom=12,
    ),
    "col_oil": RegionOfInterest(
        key="col_oil",
        name="Costa Oriental del Lago (COL / Cabimas–Lagunillas)",
        description="Zona de infraestructura petrolera, quema de gas (flaring) y costa oriental.",
        bbox=(-71.65, 9.85, -71.05, 10.55),
        center=(10.20, -71.35),
        zoom=10,
    ),
    "catatumbo_south": RegionOfInterest(
        key="catatumbo_south",
        name="Delta del Catatumbo y Sur del Lago",
        description="Aporte de sedimentos, nutrientes agrícolas, manglares y humedales.",
        bbox=(-72.35, 8.95, -71.35, 9.70),
        center=(9.32, -71.85),
        zoom=9,
    ),
    "strait_north": RegionOfInterest(
        key="strait_north",
        name="Estrecho de Maracaibo y Bahía El Tablazo",
        description="Área metropolitana de Maracaibo, intercambio con el Golfo de Venezuela y floraciones costeras.",
        bbox=(-71.85, 10.45, -71.25, 11.05),
        center=(10.72, -71.58),
        zoom=10,
    ),
}


# Official NASA CMR Collections across the 3 forensic domains
DATASETS: Dict[str, DatasetSpec] = {
    # WATER
    "pace_bgc": DatasetSpec(
        key="pace_bgc",
        domain="water",
        short_name="PACE_OCI_L2_BGC_NRT",
        label="PACE OCI — Clorofila-a y Biogeoquímica (L2 NRT)",
        sensor="PACE OCI (Hyperspectral)",
        resolution="1 km",
        description="Concentración de clorofila-a y propiedades biogeoquímicas (Near Real-Time) para detectar floraciones de cianobacterias (verdín).",
    ),
    "pace_aop": DatasetSpec(
        key="pace_aop",
        domain="water",
        short_name="PACE_OCI_L2_AOP_NRT",
        label="PACE OCI — Propiedades Ópticas / Sedimentos (L2 NRT)",
        sensor="PACE OCI (Hyperspectral)",
        resolution="1 km",
        description="Reflectancia de teledetección (Rrs) y coeficiente de atenuación difusa (Kd) (Near Real-Time) para turbidez y sedimentos.",
    ),
    # AIR
    "tropomi_no2": DatasetSpec(
        key="tropomi_no2",
        domain="air",
        short_name="S5P_L2__NO2____HiR",
        label="Sentinel-5P TROPOMI — NO₂ Troposférico (L2)",
        sensor="TROPOMI (Sentinel-5P)",
        resolution="5.5 × 3.5 km",
        description="Dióxido de nitrógeno troposférico asociado a combustión industrial, tráfico y quema de gas.",
    ),
    "emit_ch4": DatasetSpec(
        key="emit_ch4",
        domain="air",
        short_name="EMITL2BCH4ENH",
        label="NASA EMIT — Enriquecimiento de Metano CH₄ (L2B)",
        sensor="EMIT (ISS Hyperspectral)",
        resolution="60 m",
        description="Detección hiperespectral de concentraciones elevadas de metano (CH₄) desde la ISS.",
    ),
    "emit_ch4_plumes": DatasetSpec(
        key="emit_ch4_plumes",
        domain="air",
        short_name="EMITL2BCH4PLM",
        label="NASA EMIT — Plumas de Metano Detectadas (L2B)",
        sensor="EMIT (ISS Hyperspectral)",
        resolution="60 m",
        description="Complejos de plumas puntuales de metano identificadas por NASA JPL.",
    ),
    # LAND
    "ecostress_esi": DatasetSpec(
        key="ecostress_esi",
        domain="land",
        short_name="ECO_L4T_ESI",
        label="NASA ECOSTRESS — Índice de Estrés Evaporativo (L4)",
        sensor="ECOSTRESS (ISS Thermal)",
        resolution="70 m",
        description="Estrés hídrico y térmico de vegetación y suelos agrícolas/costeros.",
    ),
    "emit_rfl": DatasetSpec(
        key="emit_rfl",
        domain="land",
        short_name="EMITL2ARFL",
        label="NASA EMIT — Reflectancia Hiperespectral de Superficie (L2A)",
        sensor="EMIT (ISS Hyperspectral)",
        resolution="60 m",
        description="Cubos hiperespectrales (285 bandas, 380–2500 nm) para suelos, minerales y vegetación costera.",
    ),
}


# Public NASA GIBS WMTS Tile Layers (EPSG:3857 — no auth required)
GIBS_LAYERS: Dict[str, Dict[str, object]] = {
    "modis_true_color": {
        "name": "NASA MODIS Terra — Color Real (True Color)",
        "layer_id": "MODIS_Terra_CorrectedReflectance_TrueColor",
        "matrix_set": "GoogleMapsCompatible_Level9",
        "max_native_zoom": 9,
        "ext": "jpg",
        "domain": "reference",
    },
    "viirs_true_color": {
        "name": "NASA VIIRS SNPP — Color Real (True Color)",
        "layer_id": "VIIRS_SNPP_CorrectedReflectance_TrueColor",
        "matrix_set": "GoogleMapsCompatible_Level9",
        "max_native_zoom": 9,
        "ext": "jpg",
        "domain": "reference",
    },
    "modis_chlorophyll": {
        "name": "Agua — Clorofila-a (MODIS Aqua)",
        "layer_id": "MODIS_Aqua_L2_Chlorophyll_A",
        "matrix_set": "GoogleMapsCompatible_Level7",
        "max_native_zoom": 7,
        "ext": "png",
        "domain": "water",
    },
    "modis_aod": {
        "name": "Aire — Profundidad Óptica de Aerosoles (MODIS Terra)",
        "layer_id": "MODIS_Terra_Aerosol",
        "matrix_set": "GoogleMapsCompatible_Level6",
        "max_native_zoom": 6,
        "ext": "png",
        "domain": "air",
    },
    "modis_lst": {
        "name": "Tierra — Temperatura Superficial Diurna (MODIS Terra)",
        "layer_id": "MODIS_Terra_Land_Surface_Temp_Day",
        "matrix_set": "GoogleMapsCompatible_Level7",
        "max_native_zoom": 7,
        "ext": "png",
        "domain": "land",
    },
}


def gibs_tile_url(layer_key: str, date_str: str) -> str:
    """Return a public NASA GIBS WMTS tile URL template for Folium/Leaflet."""
    layer = GIBS_LAYERS[layer_key]
    return (
        "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/"
        f"{layer['layer_id']}/default/{date_str}/"
        f"{layer['matrix_set']}/{{z}}/{{y}}/{{x}}.{layer['ext']}"
    )
