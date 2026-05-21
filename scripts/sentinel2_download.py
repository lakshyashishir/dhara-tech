"""
Dhara Geo - Sentinel-2 L2A Download via Copernicus
===================================================
BEFORE RUNNING:
1. Create free account at https://scihub.copernicus.eu/dhus/#/self-registration
2. Install sentinelsat: pip install sentinelsat
3. Set env vars: SENTINEL_USER and SENTINEL_PASS

Or use Google Earth Engine (no download required):
  - Sign up at https://earthengine.google.com
  - Install: pip install earthengine-api
  - See script 01b_gee_download.py for GEE approach
"""
import os
from pathlib import Path
from datetime import date

try:
    from sentinelsat import SentinelAPI, read_geojson, geojson_to_wkt
except ImportError:
    print("Install sentinelsat: pip install sentinelsat")
    exit(1)

# ---- CONFIGURATION ----
SENTINEL_DIR = Path(__file__).parent.parent / "data/raw/remote_sensing/sentinel2"
SENTINEL_DIR.mkdir(parents=True, exist_ok=True)

COPERNICUS_USER = os.environ.get("SENTINEL_USER", "YOUR_USERNAME")
COPERNICUS_PASS = os.environ.get("SENTINEL_PASS", "YOUR_PASSWORD")

# Karnataka AOI as WKT
AOI_WKT = "POLYGON((75.5 13.0, 78.0 13.0, 78.0 14.5, 75.5 14.5, 75.5 13.0))"
DATE_FROM = date(2023, 11, 1)
DATE_TO = date(2024, 3, 31)
MAX_CLOUD = 10
# ---- END CONFIG ----


def main():
    api = SentinelAPI(COPERNICUS_USER, COPERNICUS_PASS)

    print("Searching Sentinel-2 L2A for Karnataka...")
    products = api.query(
        AOI_WKT,
        date=(DATE_FROM, DATE_TO),
        platformname="Sentinel-2",
        producttype="S2MSI2A",
        cloudcoverpercentage=(0, MAX_CLOUD),
    )
    print(f"Found {len(products)} products")

    # Sort by cloud cover, download top 5
    products_sorted = sorted(products.items(), key=lambda x: x[1]["cloudcoverpercentage"])[:5]
    product_ids = {k: v for k, v in products_sorted}

    api.download_all(product_ids, directory_path=SENTINEL_DIR)
    print(f"\n✓ Downloaded {len(product_ids)} scenes")


if __name__ == "__main__":
    main()
