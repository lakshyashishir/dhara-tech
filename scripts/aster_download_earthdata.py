"""
Dhara Geo - ASTER L1T Download via NASA Earthdata
==================================================
BEFORE RUNNING:
1. Create free account at https://urs.earthdata.nasa.gov/users/new
2. Install earthaccess: pip install earthaccess
3. Accept ASTER LP DAAC EULA at: https://lpdaac.usgs.gov

Then run: python aster_download_earthdata.py
"""
import earthaccess
from pathlib import Path

# ---- CONFIGURATION ----
ASTER_DIR = Path(__file__).parent.parent / "data/raw/remote_sensing/aster"
ASTER_DIR.mkdir(parents=True, exist_ok=True)

# Karnataka AOI
BBOX = (75.5, 13.0, 78.0, 14.5)  # (west, south, east, north)

# Date range (prefer dry season: Nov-Mar, cloud-free)
DATE_RANGE = ("2021-11-01", "2024-03-31")
MAX_SCENES = 10  # download top N least-cloudy scenes
# ---- END CONFIG ----


def main():
    print("ASTER Download via NASA Earthdata")
    print("=" * 40)

    # Authenticate (uses ~/.netrc or interactive login)
    auth = earthaccess.login(strategy="netrc")
    if not auth:
        auth = earthaccess.login(strategy="interactive")

    print(f"\nSearching ASTER L1T for Karnataka AOI...")
    results = earthaccess.search_data(
        short_name="AST_L1T",
        bounding_box=BBOX,
        temporal=DATE_RANGE,
        cloud_cover=(0, 15),  # <15% cloud cover
        count=MAX_SCENES,
    )
    print(f"Found {len(results)} scenes")

    if not results:
        print("No scenes found. Try expanding date range or cloud cover threshold.")
        return

    # Download
    print(f"\nDownloading {len(results)} scenes to {ASTER_DIR}...")
    files = earthaccess.download(results, local_path=ASTER_DIR)
    print(f"\n✓ Downloaded {len(files)} files:")
    for f in files:
        p = Path(f)
        print(f"  {p.name} ({p.stat().st_size/1e6:.1f} MB)")


if __name__ == "__main__":
    main()
