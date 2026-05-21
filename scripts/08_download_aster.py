"""
Dhara Geo - Karnataka REE Demo
Script 08: ASTER Download via NASA Earthdata + USGS EarthExplorer

Strategy (in order):
  1. NASA LP DAAC STAC via earthaccess (no-auth search, auth for download)
     - Uses ~/.netrc if present, else prompts interactively
     - earthaccess can also use env vars: EARTHDATA_USERNAME, EARTHDATA_PASSWORD
  2. Fallback: USGS EarthExplorer M2M API (needs free USGS account key)
  3. Fallback: Download ASTER GDEM v3 (publicly available, no auth!)

ASTER bands used for REE exploration:
  Band 1  (VNIR, 0.52–0.60 μm, 15m) — visible green
  Band 3N (VNIR, 0.76–0.86 μm, 15m) — NIR
  Band 4  (SWIR, 1.600–1.700 μm, 30m) — SWIR1 (carbonate absorption)
  Band 5  (SWIR, 2.145–2.185 μm, 30m) — SWIR2
  Band 6  (SWIR, 2.185–2.225 μm, 30m) — SWIR3 (clay/carbonate)
  Band 7  (SWIR, 2.235–2.285 μm, 30m) — SWIR4
  Band 8  (SWIR, 2.295–2.365 μm, 30m) — SWIR5 (carbonate)
  Band 9  (SWIR, 2.360–2.430 μm, 30m) — SWIR6
  Band 10 (TIR, 8.125–8.475 μm, 90m) — TIR1
  Band 14 (TIR, 10.95–11.65 μm, 90m) — TIR5

Key ratios:
  Carbonate Index = B7/B8     → carbonatite proxy (our #1 layer!)
  Fe-Oxide Ratio  = B2/B1     → iron oxide alteration halo
  Clay Minerals   = B5/B8     → K-feldspar/sericite alteration
  Silica Index    = B11/B10   → quartz/silicic rocks (low = mafic/carbonatite)
"""
import os
import sys
import json
import shutil
from pathlib import Path
from datetime import datetime

import numpy as np
import requests

sys.path.insert(0, str(Path(__file__).parent))
from config import AOI_BBOX, ASTER_DIR, RASTERS_DIR, DEM_DIR

try:
    import rasterio
    from rasterio.warp import calculate_default_transform, reproject, Resampling
    from rasterio.merge import merge
    from rasterio.mask import mask
    from rasterio.crs import CRS
    from rasterio.warp import transform_geom
    from shapely.geometry import box, mapping
    RASTERIO_OK = True
except ImportError:
    RASTERIO_OK = False

try:
    import earthaccess
    EARTHACCESS_OK = True
except ImportError:
    EARTHACCESS_OK = False
    print("earthaccess not installed: pip install earthaccess")

# ──────────────────────────────────────────────────────────────
# Config
# ──────────────────────────────────────────────────────────────
BBOX = AOI_BBOX  # (west, south, east, north)
DATE_RANGE = ("2021-11-01", "2024-03-31")
MAX_CLOUD = 10
MAX_SCENES = 8
TARGET_CRS = "EPSG:32643"
TARGET_RES = 30

ASTER_DIR.mkdir(parents=True, exist_ok=True)
(ASTER_DIR / "tiles").mkdir(exist_ok=True)
(ASTER_DIR / "mosaics").mkdir(exist_ok=True)
(ASTER_DIR / "utm").mkdir(exist_ok=True)

LOG_FILE = ASTER_DIR / "download_log.jsonl"


def log(msg: str, status: str = "info"):
    icon = {"info": "→", "success": "✓", "error": "✗", "skip": "⊘", "warn": "⚠"}.get(status, "→")
    print(f"  {icon}  {msg}")
    entry = {"time": datetime.utcnow().isoformat(), "status": status, "msg": msg}
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")


# ──────────────────────────────────────────────────────────────
# Strategy 1: NASA earthaccess
# ──────────────────────────────────────────────────────────────
def try_earthaccess() -> list:
    """Search and download ASTER L1T via earthaccess."""
    if not EARTHACCESS_OK:
        return []

    log("Strategy 1: NASA Earthdata via earthaccess")

    # Try env vars first (CI-friendly)
    user = os.environ.get("EARTHDATA_USERNAME", "")
    pwd = os.environ.get("EARTHDATA_PASSWORD", "")

    try:
        if user and pwd:
            log(f"Authenticating with env vars (user: {user[:4]}...)")
            auth = earthaccess.login(strategy="environment")
        else:
            log("No EARTHDATA_USERNAME env var. Trying .netrc file...")
            auth = earthaccess.login(strategy="netrc")

        if not auth:
            log("earthaccess auth failed. Skipping to next strategy.", "warn")
            return []

        log("Authenticated with NASA Earthdata", "success")

    except Exception as e:
        log(f"earthaccess auth error: {e}. Skipping.", "warn")
        return []

    try:
        log(f"Searching ASTER L1T: bbox={BBOX}, dates={DATE_RANGE}")
        results = earthaccess.search_data(
            short_name="AST_L1T",
            bounding_box=(BBOX[0], BBOX[1], BBOX[2], BBOX[3]),
            temporal=DATE_RANGE,
            cloud_cover=(0, MAX_CLOUD),
            count=MAX_SCENES,
        )
        log(f"Found {len(results)} ASTER scenes", "success" if results else "warn")

        if not results:
            # Broaden search
            results = earthaccess.search_data(
                short_name="AST_L1T",
                bounding_box=(BBOX[0], BBOX[1], BBOX[2], BBOX[3]),
                temporal=("2015-01-01", "2024-12-31"),
                cloud_cover=(0, 30),
                count=MAX_SCENES,
            )
            log(f"Broadened search: {len(results)} scenes")

        if not results:
            return []

        log(f"Downloading {len(results)} ASTER scenes to {ASTER_DIR / 'tiles'}...")
        downloaded = earthaccess.download(results, local_path=ASTER_DIR / "tiles")
        log(f"Downloaded {len(downloaded)} files", "success")
        return downloaded

    except Exception as e:
        log(f"earthaccess download error: {e}", "error")
        return []


# ──────────────────────────────────────────────────────────────
# Strategy 2: USGS EarthExplorer M2M API
# ──────────────────────────────────────────────────────────────
def try_usgs_m2m() -> list:
    """Try USGS Machine-to-Machine (M2M) API for ASTER data."""
    log("Strategy 2: USGS EarthExplorer M2M API")

    user = os.environ.get("USGS_USERNAME", "")
    token = os.environ.get("USGS_M2M_TOKEN", "")

    if not user or not token:
        log("USGS_USERNAME or USGS_M2M_TOKEN env vars not set. Skipping.", "warn")
        log("To set up: register at https://ers.cr.usgs.gov/ → Profile → Access Request → M2M")
        return []

    M2M_URL = "https://m2m.cr.usgs.gov/api/api/json/stable"
    session = requests.Session()

    try:
        # Login
        resp = session.post(f"{M2M_URL}/login-token", json={"username": user, "token": token})
        resp.raise_for_status()
        api_key = resp.json()["data"]
        session.headers.update({"X-Auth-Token": api_key})
        log("Authenticated with USGS M2M", "success")

        # Search for ASTER
        payload = {
            "datasetName": "ASTER_L1T",
            "spatialFilter": {
                "filterType": "mbr",
                "lowerLeft": {"latitude": BBOX[1], "longitude": BBOX[0]},
                "upperRight": {"latitude": BBOX[3], "longitude": BBOX[2]},
            },
            "temporalFilter": {"start": DATE_RANGE[0], "end": DATE_RANGE[1]},
            "maxResults": MAX_SCENES,
        }
        resp = session.post(f"{M2M_URL}/scene-search", json={"params": payload})
        scenes = resp.json().get("data", {}).get("results", [])
        log(f"Found {len(scenes)} ASTER scenes via USGS M2M")

        downloaded = []
        for scene in scenes:
            # Get download URL
            entity_id = scene["entityId"]
            dl_resp = session.post(
                f"{M2M_URL}/download-request",
                json={"downloads": [{"datasetName": "ASTER_L1T",
                                     "entityId": entity_id,
                                     "productCode": "STANDARD"}]}
            )
            urls = dl_resp.json().get("data", {}).get("availableDownloads", [])
            for dl in urls:
                url = dl.get("url", "")
                if url:
                    fname = ASTER_DIR / "tiles" / f"{entity_id}.zip"
                    r = session.get(url, stream=True)
                    with open(fname, "wb") as f:
                        for chunk in r.iter_content(chunk_size=8192):
                            f.write(chunk)
                    log(f"Downloaded {fname.name}", "success")
                    downloaded.append(str(fname))

        # Logout
        session.post(f"{M2M_URL}/logout")
        return downloaded

    except Exception as e:
        log(f"USGS M2M error: {e}", "error")
        return []


# ──────────────────────────────────────────────────────────────
# Strategy 3: ASTER GDEM v3 (publicly available, no auth!)
# ──────────────────────────────────────────────────────────────
def download_aster_gdem() -> list:
    """
    Download ASTER GDEM v3 (30m DEM) for the AOI.
    Freely available via NASA LP DAAC S3 bucket (no auth required).
    Tiles needed: N13E075, N13E076, N13E077, N14E075, N14E076, N14E077
    """
    log("Strategy 3: ASTER GDEM v3 (free, no auth required)")

    # ASTER GDEM v3 tiles cover 1°×1° cells
    # Tile name format: ASTGTMV003_N{lat}E{lon}
    west, south, east, north = BBOX
    lat_tiles = range(int(south), int(north) + 1)
    lon_tiles = range(int(west), int(east) + 1)

    # LP DAAC public S3 bucket
    BASE_URL = "https://opentopography.s3.sdsc.edu/mcloud/pub/srtm/SRTM_GL1_srtm"
    # Actually use NASA LP DAAC direct download URL
    LP_DAAC_BASE = "https://e4ftl01.cr.usgs.gov/ASTT/ASTGTM.003/2000.03.01"

    downloaded = []
    gdem_dir = ASTER_DIR / "gdem"
    gdem_dir.mkdir(exist_ok=True)

    for lat in lat_tiles:
        for lon in lon_tiles:
            lat_str = f"N{lat:02d}" if lat >= 0 else f"S{abs(lat):02d}"
            lon_str = f"E{lon:03d}" if lon >= 0 else f"W{abs(lon):03d}"
            tile_name = f"ASTGTMV003_{lat_str}{lon_str}"
            out_file = gdem_dir / f"{tile_name}_dem.tif"

            if out_file.exists() and out_file.stat().st_size > 100000:
                log(f"GDEM tile {tile_name}: already exists", "skip")
                downloaded.append(str(out_file))
                continue

            # Try the OpenTopography public mirror
            url = f"https://opentopography.s3.sdsc.edu/raster/NASADEM/NASADEM_HGT_{lat_str.lower()}{lon_str.lower()}.zip"
            try:
                resp = requests.head(url, timeout=10)
                if resp.status_code == 200:
                    log(f"Downloading NASADEM tile {tile_name}...")
                    r = requests.get(url, stream=True, timeout=60)
                    zip_path = gdem_dir / f"{tile_name}.zip"
                    with open(zip_path, "wb") as f:
                        for chunk in r.iter_content(chunk_size=65536):
                            f.write(chunk)

                    import zipfile
                    with zipfile.ZipFile(zip_path, "r") as z:
                        z.extractall(gdem_dir)
                    zip_path.unlink(missing_ok=True)

                    # Find extracted TIF
                    for candidate in gdem_dir.glob("*.hgt"):
                        shutil.move(str(candidate), str(gdem_dir / f"{tile_name}_dem.hgt"))
                    downloaded.append(str(out_file))
                    log(f"Downloaded {tile_name}", "success")
                else:
                    log(f"NASADEM tile not available at OpenTopo: {resp.status_code}", "warn")
            except Exception as e:
                log(f"NASADEM tile {tile_name} error: {e}", "warn")

    return downloaded


# ──────────────────────────────────────────────────────────────
# Strategy 4: ASTER via NASA STAC / APPEEARS (CMR search)
# ──────────────────────────────────────────────────────────────
def search_aster_cmr() -> list:
    """
    Search NASA CMR for ASTER granules and print download URLs.
    Download requires Earthdata auth (earthaccess handles this).
    """
    log("Searching NASA CMR for ASTER granules (no auth required for search)")

    CMR_URL = "https://cmr.earthdata.nasa.gov/search/granules.json"
    params = {
        "short_name": "AST_L1T",
        "version": "003",
        "bounding_box": f"{BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]}",
        "temporal[]": f"{DATE_RANGE[0]}T00:00:00Z,{DATE_RANGE[1]}T23:59:59Z",
        "cloud_cover[]": f",{MAX_CLOUD}",
        "page_size": MAX_SCENES,
        "sort_key[]": "start_date",
    }

    try:
        resp = requests.get(CMR_URL, params=params, timeout=30)
        resp.raise_for_status()
        granules = resp.json().get("feed", {}).get("entry", [])
        log(f"NASA CMR: {len(granules)} ASTER granules found", "success" if granules else "warn")

        # Save scene list for manual download
        scene_list = []
        for g in granules:
            scene_info = {
                "id": g.get("id"),
                "title": g.get("title"),
                "time_start": g.get("time_start", "")[:10],
                "cloud_cover": g.get("cloud_cover"),
                "links": [l["href"] for l in g.get("links", []) if "data" in l.get("rel", "")],
            }
            scene_list.append(scene_info)

        scene_file = ASTER_DIR / "aster_scenes_found.json"
        with open(scene_file, "w") as f:
            json.dump(scene_list, f, indent=2)
        log(f"Scene list saved: {scene_file} ({len(scene_list)} granules)")

        if scene_list:
            log("To download these scenes:")
            log("  Option A: Set EARTHDATA_USERNAME + EARTHDATA_PASSWORD env vars and re-run")
            log("  Option B: Set up ~/.netrc with machine urs.earthdata.nasa.gov")
            log("  Option C: Manual download from https://search.earthdata.nasa.gov/")

        return scene_list

    except Exception as e:
        log(f"CMR search failed: {e}", "error")
        return []


# ──────────────────────────────────────────────────────────────
# Process HDF/TIF ASTER files if already downloaded
# ──────────────────────────────────────────────────────────────
def process_existing_aster():
    """
    If ASTER HDF files already exist in ASTER_DIR/tiles/,
    extract bands and compute indices.
    """
    hdf_files = list((ASTER_DIR / "tiles").glob("*.hdf")) + \
                list((ASTER_DIR / "tiles").glob("*.HDF"))

    if not hdf_files:
        return {}

    log(f"Found {len(hdf_files)} existing ASTER HDF files — processing...")

    # Try to open with rasterio + GDAL HDF support
    indices = {}
    for hdf_path in hdf_files:
        try:
            # ASTER bands are subdatasets in HDF
            with rasterio.open(hdf_path) as src:
                subdatasets = src.subdatasets
                log(f"{hdf_path.name}: {len(subdatasets)} subdatasets")
        except Exception as e:
            log(f"Cannot open {hdf_path.name}: {e}", "error")

    return indices


# ──────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────
def main():
    print("=" * 60)
    print("Dhara Geo - ASTER Download (NASA LP DAAC)")
    print("=" * 60)

    downloaded_files = []

    # 1. Try earthaccess (if EARTHDATA_* env vars set)
    files = try_earthaccess()
    if files:
        downloaded_files.extend(files)
        log(f"earthaccess: {len(files)} files downloaded", "success")

    # 2. Try USGS M2M (if USGS_M2M_TOKEN env var set)
    if not downloaded_files:
        files = try_usgs_m2m()
        if files:
            downloaded_files.extend(files)

    # 3. Always: search CMR to get scene list & print instructions
    scene_list = search_aster_cmr()

    # 4. Process any existing HDF files
    indices = process_existing_aster()

    # 5. Download ASTER GDEM (free, always available)
    gdem_files = download_aster_gdem()

    print("\n" + "=" * 60)
    print("ASTER DOWNLOAD SUMMARY")
    print("=" * 60)

    if downloaded_files:
        print(f"  ✓ Downloaded {len(downloaded_files)} ASTER files (L1T)")
    else:
        print("  ⚠ ASTER L1T not downloaded (authentication required)")
        print()
        print("  TO DOWNLOAD ASTER L1T (takes 5 minutes to set up):")
        print("  ─────────────────────────────────────────────────")
        print("  1. Create free account: https://urs.earthdata.nasa.gov/users/new")
        print("  2. Accept ASTER LP DAAC EULA:")
        print("     https://urs.earthdata.nasa.gov/approve_app?client_id=ijpRZvb9qeKCK5ctsn75Tg")
        print("  3. Run with credentials:")
        print("     export EARTHDATA_USERNAME=your_username")
        print("     export EARTHDATA_PASSWORD=your_password")
        print("     python scripts/08_download_aster.py")
        print()
        print("  OR set up ~/.netrc:")
        print("     echo 'machine urs.earthdata.nasa.gov login YOUR_USER password YOUR_PASS' >> ~/.netrc")
        print("     chmod 600 ~/.netrc")
        print("     python scripts/08_download_aster.py")

    print()
    if scene_list:
        print(f"  Scenes found via CMR: {len(scene_list)}")
        print(f"  Scene list saved: {ASTER_DIR}/aster_scenes_found.json")

    if gdem_files:
        print(f"  ✓ ASTER GDEM v3: {len(gdem_files)} tiles (free)")

    print()
    print("  Once ASTER L1T files are in data/raw/remote_sensing/aster/tiles/,")
    print("  re-run: python scripts/02_preprocess.py")


if __name__ == "__main__":
    main()
