"""
Dhara Geo - Karnataka REE Demo
Script 07: Sentinel-2 L2A Download via Microsoft Planetary Computer

NO ACCOUNT REQUIRED. Uses the public Microsoft Planetary Computer STAC catalog
which auto-signs URLs with short-lived SAS tokens.

Downloads Sentinel-2 L2A bands for the Karnataka AOI:
  B02 (Blue 10m), B03 (Green 10m), B04 (Red 10m), B08 (NIR 10m)
  B11 (SWIR1 20m), B12 (SWIR2 20m), SCL (Scene Classification 20m)

These give us:
  - NDVI (B08-B04)/(B08+B04) — vegetation mask
  - Iron Oxide Ratio (B04/B02) — ferric alteration
  - Clay Index (B11/B12) — clay minerals
  - Ferrous minerals (B11/B08) — Fe2+ bearing minerals
"""
import sys
import json
import shutil
from pathlib import Path
from datetime import datetime

import numpy as np
import requests

sys.path.insert(0, str(Path(__file__).parent))
from config import AOI_BBOX, SENTINEL_DIR, RASTERS_DIR, PROCESSED_DIR

try:
    import pystac_client
    import planetary_computer
    import rasterio
    from rasterio.merge import merge
    from rasterio.mask import mask
    from rasterio.warp import calculate_default_transform, reproject, Resampling
    from shapely.geometry import box, mapping
    LIBS_OK = True
except ImportError as e:
    print(f"Missing lib: {e}")
    LIBS_OK = False

# ──────────────────────────────────────────────────────────────
# Config
# ──────────────────────────────────────────────────────────────
BBOX = AOI_BBOX  # (west, south, east, north) = (75.5, 13.0, 78.0, 14.5)

# Bands to download (10m + 20m res)
BANDS_10M = ["B02", "B03", "B04", "B08"]          # Blue, Green, Red, NIR
BANDS_20M = ["B05", "B06", "B07", "B11", "B12", "SCL"]   # Red Edge 1-3, SWIR1, SWIR2, SCL

# Search parameters
DATE_RANGE = ("2023-11-01", "2024-03-31")   # Dry season for Karnataka
MAX_CLOUD = 15                               # <15% cloud cover
MAX_SCENES = 4                               # Top N clearest scenes

TARGET_CRS = "EPSG:32643"
TARGET_RES = 30  # meters (resample 20m bands to 30m for consistency with DEM)

LOG_FILE = SENTINEL_DIR / "download_log.jsonl"
SENTINEL_DIR.mkdir(parents=True, exist_ok=True)
(SENTINEL_DIR / "tiles").mkdir(parents=True, exist_ok=True)


def log(msg: str, status: str = "info"):
    icon = {"info": "→", "success": "✓", "error": "✗", "skip": "⊘"}.get(status, "→")
    print(f"  {icon}  {msg}")
    entry = {"time": datetime.utcnow().isoformat(), "status": status, "msg": msg}
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")


def search_sentinel2():
    """Search Planetary Computer for cloud-free Sentinel-2 scenes."""
    log("Connecting to Microsoft Planetary Computer STAC catalog...")
    catalog = pystac_client.Client.open(
        "https://planetarycomputer.microsoft.com/api/stac/v1",
        modifier=planetary_computer.sign_inplace,
    )

    log(f"Searching S2 L2A: bbox={BBOX}, dates={DATE_RANGE}, cloud<{MAX_CLOUD}%")
    search = catalog.search(
        collections=["sentinel-2-l2a"],
        bbox=list(BBOX),
        datetime=f"{DATE_RANGE[0]}/{DATE_RANGE[1]}",
        query={"eo:cloud_cover": {"lt": MAX_CLOUD}},
        sortby="+eo:cloud_cover",
        max_items=MAX_SCENES * 3,  # fetch extra to filter duplicates
    )

    items = list(search.items())
    log(f"Found {len(items)} scenes before dedup")

    if not items:
        log("No scenes found. Widening search...", "info")
        search = catalog.search(
            collections=["sentinel-2-l2a"],
            bbox=list(BBOX),
            datetime="2022-11-01/2024-03-31",
            query={"eo:cloud_cover": {"lt": 30}},
            sortby="+eo:cloud_cover",
            max_items=MAX_SCENES * 2,
        )
        items = list(search.items())
        log(f"Widened search: {len(items)} scenes")

    # Deduplicate by tile ID, keep least cloudy per tile
    seen_tiles = {}
    for item in items:
        tile = item.properties.get("s2:mgrs_tile", item.id)
        cloud = item.properties.get("eo:cloud_cover", 100)
        if tile not in seen_tiles or cloud < seen_tiles[tile][1]:
            seen_tiles[tile] = (item, cloud)

    selected = [v[0] for v in sorted(seen_tiles.values(), key=lambda x: x[1])[:MAX_SCENES]]
    log(f"Selected {len(selected)} scenes (best per tile):", "success")
    for item in selected:
        cloud = item.properties.get("eo:cloud_cover", "?")
        date = item.properties.get("datetime", "")[:10]
        tile = item.properties.get("s2:mgrs_tile", "?")
        log(f"  {item.id}  |  tile={tile}  |  cloud={cloud:.1f}%  |  date={date}")

    return selected


def download_band(item, band: str, out_dir: Path) -> Path | None:
    """Download a single band COG for a scene, crop to AOI."""
    out_file = out_dir / f"{item.id}_{band}.tif"
    if out_file.exists() and out_file.stat().st_size > 10000:
        log(f"{item.id}/{band}: already exists", "skip")
        return out_file

    if band not in item.assets:
        log(f"{item.id}/{band}: not in assets", "error")
        return None

    href = item.assets[band].href
    try:
        aoi_geom = box(*BBOX)

        with rasterio.open(href) as src:
            # Mask to AOI (in source CRS)
            from rasterio.crs import CRS
            from rasterio.warp import transform_geom

            src_crs = src.crs
            aoi_reproj = transform_geom("EPSG:4326", src_crs.to_string(), mapping(aoi_geom))

            out_image, out_transform = mask(src, [aoi_reproj], crop=True)
            out_meta = src.meta.copy()
            out_meta.update({
                "driver": "GTiff",
                "height": out_image.shape[1],
                "width": out_image.shape[2],
                "transform": out_transform,
                "compress": "deflate",
                "tiled": True,
            })

        with rasterio.open(out_file, "w", **out_meta) as dst:
            dst.write(out_image)

        size_mb = out_file.stat().st_size / 1e6
        log(f"{item.id}/{band}: saved {size_mb:.1f} MB", "success")
        return out_file

    except Exception as e:
        log(f"{item.id}/{band}: ERROR — {e}", "error")
        return None


def mosaic_band(band: str, tile_files: list[Path], out_path: Path) -> Path | None:
    """Merge multiple scene tiles into a single mosaic."""
    valid = [f for f in tile_files if f and f.exists()]
    if not valid:
        log(f"No valid tiles for band {band}", "error")
        return None

    if len(valid) == 1:
        shutil.copy2(valid[0], out_path)
        log(f"Band {band}: single tile → {out_path.name}", "success")
        return out_path

    datasets = [rasterio.open(f) for f in valid]
    try:
        mosaic, out_transform = merge(datasets, method="min")  # min cloud effect
        out_meta = datasets[0].meta.copy()
        out_meta.update({
            "driver": "GTiff",
            "height": mosaic.shape[1],
            "width": mosaic.shape[2],
            "transform": out_transform,
            "compress": "deflate",
            "tiled": True,
        })
        with rasterio.open(out_path, "w", **out_meta) as dst:
            dst.write(mosaic)
        size_mb = out_path.stat().st_size / 1e6
        log(f"Band {band}: mosaic {len(valid)} tiles → {out_path.name} ({size_mb:.1f} MB)",
            "success")
    finally:
        for ds in datasets:
            ds.close()
    return out_path


def reproject_to_utm(src_path: Path, out_path: Path, res: int = 30) -> Path | None:
    """Reproject mosaic to EPSG:32643 at target resolution."""
    try:
        with rasterio.open(src_path) as src:
            transform, width, height = calculate_default_transform(
                src.crs, TARGET_CRS, src.width, src.height,
                *src.bounds, resolution=res
            )
            out_meta = src.meta.copy()
            out_meta.update({
                "crs": TARGET_CRS,
                "transform": transform,
                "width": width,
                "height": height,
                "compress": "deflate",
                "tiled": True,
            })
            with rasterio.open(out_path, "w", **out_meta) as dst:
                for i in range(1, src.count + 1):
                    reproject(
                        source=rasterio.band(src, i),
                        destination=rasterio.band(dst, i),
                        src_transform=src.transform,
                        src_crs=src.crs,
                        dst_transform=transform,
                        dst_crs=TARGET_CRS,
                        resampling=Resampling.bilinear,
                    )
        size_mb = out_path.stat().st_size / 1e6
        log(f"Reprojected → {out_path.name} ({size_mb:.1f} MB)", "success")
        return out_path
    except Exception as e:
        log(f"Reproject failed: {e}", "error")
        return None


def compute_spectral_indices(band_files: dict) -> dict:
    """
    Compute geologically relevant spectral indices from downloaded bands.
    Saves each as a float32 normalized raster in the rasters/ directory.
    """
    RASTERS_DIR.mkdir(parents=True, exist_ok=True)
    indices = {}

    def load(band):
        p = band_files.get(band)
        if p and Path(p).exists():
            with rasterio.open(p) as src:
                arr = src.read(1).astype(np.float32)
                arr[arr <= 0] = np.nan
                return arr, src.meta.copy()
        return None, None

    def save_index(name: str, arr: np.ndarray, meta: dict):
        meta.update({"dtype": "float32", "count": 1, "compress": "deflate"})
        out = RASTERS_DIR / f"s2_{name}.tif"
        with rasterio.open(out, "w", **meta) as dst:
            dst.write(arr[np.newaxis, ...])
        # Also save as .npy for pipeline compatibility
        norm = (arr - np.nanmin(arr)) / (np.nanmax(arr) - np.nanmin(arr) + 1e-10)
        np.save(RASTERS_DIR / f"s2_{name}.npy", norm.astype(np.float32))
        log(f"Index {name}: saved to {out.name}", "success")
        indices[name] = str(out)

    b4, meta = load("B04")   # Red
    b8, _ = load("B08")      # NIR
    b11, _ = load("B11")     # SWIR1
    b12, _ = load("B12")     # SWIR2
    b2, _ = load("B02")      # Blue
    b3, _ = load("B03")      # Green

    if b4 is not None and b8 is not None:
        # NDVI — vegetation mask / alteration proxy
        ndvi = (b8 - b4) / (b8 + b4 + 1e-10)
        save_index("ndvi", ndvi, meta)

    if b4 is not None and b2 is not None:
        # Iron Oxide Ratio (Crippen & Blom) — Fe3+ alteration, gossans
        io_ratio = b4 / (b2 + 1e-10)
        save_index("iron_oxide_ratio", io_ratio, meta)

    if b11 is not None and b12 is not None:
        # Clay Mineral Ratio — hydroxyl-bearing minerals (clays, micas)
        clay = b11 / (b12 + 1e-10)
        save_index("clay_mineral_ratio", clay, meta)

    if b11 is not None and b8 is not None:
        # Ferrous Iron (Fe2+) — mafic/ultramafic minerals
        ferrous = b11 / (b8 + 1e-10)
        save_index("ferrous_minerals", ferrous, meta)

    if b3 is not None and b11 is not None and b12 is not None:
        # Carbonate Index — similar to ASTER carbonate proxy
        carbonate = (b3 * b12) / (b11 ** 2 + 1e-10)
        save_index("s2_carbonate_proxy", carbonate, meta)

    log(f"Computed {len(indices)} spectral indices", "success")
    return indices


def main():
    print("=" * 60)
    print("Dhara Geo - Sentinel-2 Download (Microsoft Planetary Computer)")
    print("NO ACCOUNT REQUIRED")
    print("=" * 60)

    if not LIBS_OK:
        print("Required libraries not installed. Run:")
        print("  pip install pystac-client planetary-computer rasterio")
        return

    # Step 1: Search
    try:
        items = search_sentinel2()
    except Exception as e:
        log(f"Search failed: {e}", "error")
        print("\nIf you see a connection error, check your internet connection.")
        return

    if not items:
        log("No Sentinel-2 scenes found for AOI.", "error")
        return

    # Step 2: Download all bands
    tiles_dir = SENTINEL_DIR / "tiles"
    all_band_files = {b: [] for b in BANDS_10M + BANDS_20M}

    for item in items:
        log(f"\nDownloading scene: {item.id}")
        for band in BANDS_10M + BANDS_20M:
            f = download_band(item, band, tiles_dir)
            all_band_files[band].append(f)

    # Step 3: Mosaic each band
    log("\nMosaicking bands across scenes...")
    mosaic_dir = SENTINEL_DIR / "mosaics"
    mosaic_dir.mkdir(exist_ok=True)

    mosaic_files = {}
    for band in BANDS_10M + BANDS_20M:
        mosaic_path = mosaic_dir / f"S2_Karnataka_{band}_mosaic.tif"
        result = mosaic_band(band, all_band_files[band], mosaic_path)
        if result:
            mosaic_files[band] = result

    # Step 4: Reproject to UTM 43N at 30m
    log("\nReprojecting to EPSG:32643 at 30m...")
    utm_dir = SENTINEL_DIR / "utm"
    utm_dir.mkdir(exist_ok=True)

    utm_files = {}
    for band, mosaic_path in mosaic_files.items():
        utm_path = utm_dir / f"S2_Karnataka_{band}_UTM43N_30m.tif"
        result = reproject_to_utm(mosaic_path, utm_path, res=TARGET_RES)
        if result:
            utm_files[band] = result

    # Step 5: Compute spectral indices
    if utm_files:
        log("\nComputing spectral indices for REE exploration...")
        indices = compute_spectral_indices(utm_files)
    else:
        indices = {}
        log("No UTM files to compute indices from.", "error")

    # Step 6: Save manifest
    manifest = {
        "downloaded": datetime.utcnow().isoformat(),
        "scenes": [item.id for item in items],
        "bands_downloaded": list(utm_files.keys()),
        "spectral_indices": list(indices.keys()),
        "utm_files": {k: str(v) for k, v in utm_files.items()},
    }
    manifest_path = SENTINEL_DIR / "sentinel2_manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)

    print("\n" + "=" * 60)
    print("SENTINEL-2 DOWNLOAD COMPLETE")
    print("=" * 60)
    print(f"  Scenes:          {len(items)}")
    print(f"  Bands (UTM 30m): {len(utm_files)}")
    print(f"  Spectral indices: {len(indices)}")
    print(f"  Manifest: {manifest_path}")
    print(f"\nNext: Re-run scripts/02_preprocess.py to pick up new Sentinel-2 layers")


if __name__ == "__main__":
    main()
