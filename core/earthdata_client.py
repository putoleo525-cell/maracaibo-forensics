"""Optional authenticated NASA Earthdata connector via earthaccess.

Once the user confirms their NASA Earthdata Login account (urs.earthdata.nasa.gov)
and adds EARTHDATA_USERNAME / EARTHDATA_PASSWORD to .env, this module enables
direct NetCDF/GeoTIFF granule downloads for pixel-level spectral analysis.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional, Tuple
from dotenv import load_dotenv

load_dotenv()


def has_earthdata_credentials() -> bool:
    """Return True if EARTHDATA_USERNAME and EARTHDATA_PASSWORD are set."""
    return bool(os.getenv("EARTHDATA_USERNAME") and os.getenv("EARTHDATA_PASSWORD"))


def download_granule_urls(
    urls: List[str],
    output_dir: str = "data/granules",
) -> Tuple[List[str], Optional[str]]:
    """Download NASA granule files using earthaccess if credentials are configured."""
    if not has_earthdata_credentials():
        return [], (
            "Credenciales de NASA Earthdata no configuradas en .env "
            "(EARTHDATA_USERNAME / EARTHDATA_PASSWORD)."
        )

    try:
        import earthaccess  # lazy import so public mode stays lightweight

        auth = earthaccess.login(strategy="environment")
        if not auth.authenticated:
            return [], "No se pudo autenticar en NASA Earthdata. Verifica tu usuario y contraseña."

        dest = Path(output_dir)
        dest.mkdir(parents=True, exist_ok=True)
        files = earthaccess.download(urls, local_path=str(dest))
        return [str(f) for f in files], None
    except Exception as exc:
        return [], f"Error descargando desde NASA Earthdata: {exc}"
