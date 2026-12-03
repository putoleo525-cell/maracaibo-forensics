# 🛰️ Maracaibo Cross-Domain Environmental Forensics

Open-source **Air + Land + Water** satellite forensics engine over **Lake Maracaibo & Costa Oriental del Lago (Estado Zulia, Venezuela)**, built with Python and official **NASA Earthdata / CMR / GIBS** open datasets.

> Designed with a modular, framework-agnostic `core/` engine powering **Phase A (Streamlit interactive dashboard & CLI analyzers)** and ready to power **Phase B (FastAPI + Next.js)**.

---

## Key Verified Scientific Findings (Real NASA Data)

### 1. Hyperspectral Methane Plume Cluster — Lake Maracaibo (`2026-08-21`)
Full quantitative pixel-level analysis of **15 NASA JPL EMIT L2B (`EMITL2BCH4PLM` V002)** GeoTIFFs & GeoJSONs captured in a single 12-second ISS overpass (`Orbit 2623311`, `16:36:34–16:36:46 UTC`):
- **79% of all curated EMIT plumes (2022–2026)** in the Lake Maracaibo basin (`15` of `19`) occurred in this single overpass.
- **Total active methane plume area:** **`53.85 km²`** (`15,240` valid 60 m pixels).
- **Pareto LDAR insight:** Just **5 priority hotspots** (`6098`, `6140`, `6144`, `6132`, `6131`) account for **86.4% of total plume area (`46.51 km²`)**, with peak column enhancements up to **`11,523 ppm·m`** (`CH4_PlumeComplex-6098`, Bachaquero/COL South) and **`10,070 ppm·m`** (`CH4_PlumeComplex-6144`, offshore Tía Juana).
- 📄 Full report: [`reports/01_maracaibo_methane_plumes_2026_08_21.md`](reports/01_maracaibo_methane_plumes_2026_08_21.md)

### 2. Urban Heat Islands & Thermal Refuges at 70 m — Cabimas / La Salina (`2026-11-09`)
Pixel-level **NASA ECOSTRESS (`ECO_L2T_LSTE` V003, `G4410417038-LPCLOUD`)** Land Surface Temperature analysis (`16,623` cloud- and water-masked land pixels at 70 m):
- **Coolest thermal refuge:** **`29.89 °C`** (`10.41826, -71.39588`, vegetated NE Cabimas).
- **Hottest urban/industrial heat island:** **`39.22 °C`** (`10.37779, -71.44996`, La Salina sector) — a **`+9.33 °C`** surface temperature spread across the city.
- 📄 Full report: [`reports/02_cabimas_thermal_islands_ecostress_70m.md`](reports/02_cabimas_thermal_islands_ecostress_70m.md)

---

## Architecture

```text
maracaibo-forensics/
├── core/
│   ├── config.py             # Lake Maracaibo & Cabimas ROIs, NASA CMR datasets, GIBS WMTS layers
│   ├── nasa_cmr.py           # Public NASA CMR client (PACE OCI, EMIT, ECOSTRESS, TROPOMI — no auth)
│   ├── forensics.py          # Cross-domain temporal alignment, evidence scoring, verifiable dossiers
│   ├── earthdata_client.py   # Authenticated NASA Earthdata downloader (earthaccess)
│   ├── plume_analyzer.py     # Quantitative pixel-level EMIT CH4 GeoTIFF/GeoJSON analyzer
│   └── thermal_analyzer.py   # Quantitative 70m ECOSTRESS LST urban heat island analyzer
├── reports/
│   ├── 01_maracaibo_methane_plumes_2026_08_21.md
│   └── 02_cabimas_thermal_islands_ecostress_70m.md
├── app.py                    # Phase A interactive Streamlit dashboard (Esri + NASA GIBS + Plotly)
├── requirements.txt
└── .env.example
```

---

## Quickstart

```bash
git clone <your-repo-url>
cd maracaibo-forensics
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt

# 1. Run interactive Phase A dashboard (works immediately in Public Mode: NASA CMR + GIBS)
streamlit run app.py
```

### Optional: Quantitative Pixel-Level Downloads (NASA Earthdata)
Create a free account at [urs.earthdata.nasa.gov](https://urs.earthdata.nasa.gov/), copy `.env.example` to `.env`, set `EARTHDATA_USERNAME` and `EARTHDATA_PASSWORD`, and run:

```bash
python -m core.plume_analyzer
python -m core.thermal_analyzer
```

---

## Data Attribution
All satellite observations are open, publicly verifiable products from **NASA EOSDIS** (LP DAAC, OB.DAAC, GES DISC) and **ESA Copernicus Sentinel-5P**.
