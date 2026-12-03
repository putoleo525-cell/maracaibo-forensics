# `case_02_cabimas_thermal_70m.log`
**Estudio Térmico Urbano a 70 Metros — Islas de Calor y Refugios Térmicos en Cabimas / La Salina (Estado Zulia)**  
*Fuente: NASA JPL ECOSTRESS L2T LSTE (`ECO_L2T_LSTE` V003) — `G4410417038-LPCLOUD`*  
*Fecha y hora de observación: `2026-11-09T22:04:12Z` (`18:04` VET, atardecer)*

---

## 01. Resumen Cuantitativo (Tierra firme, agua y nubes enmascaradas)

Se descargó y procesó píxel a píxel el GeoTIFF oficial de **Temperatura Superficial Terrestre (LST)** de **NASA ECOSTRESS** (`ECOv003_L2T_LSTE_47334_005_18PZS_20261109T220412_01`) junto con sus máscaras oficiales de agua (`_water.tif`) y nubes (`_cloud.tif`) sobre el polígono urbano-costero de **Cabimas / La Salina** (`10.34°–10.44° N, -71.49° a -71.39° W`):

- **Píxeles válidos de tierra firme (70 m × 70 m):** `16,623`
- **Temperatura superficial mínima (punto más fresco):** **`29.89 °C`**
- **Percentil 5 (zonas frescas):** **`31.38 °C`**
- **Promedio urbano-costero de Cabimas:** **`33.38 °C`**
- **Percentil 95 (islas de calor):** **`35.58 °C`**
- **Temperatura superficial máxima (isla de calor extrema):** **`39.22 °C`**
- **Contraste térmico total (máx − mín):** **`+9.33 °C`** (`4.21 °C` entre P95 y P05)

---

## 02. Top 5 Puntos Más Frescos vs. Islas de Calor en Cabimas

### Refugios térmicos (menor temperatura superficial registrada)
| # | Latitud | Longitud | LST (°C) | Zona aproximada |
|---:|---:|---:|---:|---|
| 1 | `10.41826` | `-71.39588` | **29.89 °C** | Noreste de Cabimas (periferia vegetada) |
| 2 | `10.43298` | `-71.41231` | **30.02 °C** | Norte-Noreste de Cabimas |
| 3 | `10.43360` | `-71.41102` | **30.06 °C** | Norte-Noreste de Cabimas |
| 4 | `10.41444` | `-71.39337` | **30.09 °C** | Este-Noreste de Cabimas |
| 5 | `10.44063` | `-71.41796` | **30.10 °C** | Borde Norte de Cabimas |

### Islas de calor extremas (mayor retención térmica al atardecer)
| # | Latitud | Longitud | LST (°C) | Zona aproximada |
|---:|---:|---:|---:|---|
| 1 | `10.37779` | `-71.44996` | **39.22 °C** | Sector La Salina / área industrial-urbana |
| 2 | `10.37717` | `-71.45060` | **39.08 °C** | Sector La Salina / área industrial-urbana |
| 3 | `10.37716` | `-71.44997` | **39.03 °C** | Sector La Salina / área industrial-urbana |
| 4 | `10.37780` | `-71.45060` | **38.94 °C** | Sector La Salina / área industrial-urbana |
| 5 | `10.37842` | `-71.44995` | **38.49 °C** | Sector La Salina / área industrial-urbana |

---

## 03. Nota Metodológica y Aplicaciones

- **LST vs. Temperatura del aire:** ECOSTRESS mide la temperatura radiométrica de la superficie (asfalto, techos metálicos, patios industriales, suelo, dosel vegetal). A las `18:04` hora local, la brecha de **`+9.33 °C`** revela la fuerte **inercia térmica** de las superficies industriales/impermeables de **La Salina** frente a las zonas con mayor cobertura vegetal del noreste de Cabimas.
- **Utilidad práctica:** Base cuantitativa a 70 m para planificación urbana, corredores de arborización y mitigación de estrés térmico en comunidades costeras del Zulia.

*Reproducible con `python -m core.thermal_analyzer` (`Maracaibo Cross-Domain Environmental Forensics`).*
