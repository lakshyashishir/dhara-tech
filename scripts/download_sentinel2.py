"""
Dhara Geo — Sentinel-2 L2A Download via AWS EarthSearch
No credentials required. Data served from AWS public S3 (sentinel-cogs).

Downloads key spectral bands for Karnataka AOI:
  B02 (Blue 10m), B03 (Green 10m), B04 (Red 10m), B08 (NIR 10m)
  B11 (SWIR1 20m), B12 (SWIR2 20m) — for Fe-oxide / clay mapping
  B05, B06, B07 (Red Edge 20m) — for vegetation/mineral discrimination
  SCL (Scene Classification — cloud/shadow mask)

Usage:
    python scripts/download_sentinel2.py
"""
import sys
import json
import time
import requests
import numpy as np
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))
from config import AOI_BBOX, SENTINEL_DIR

try:
    import pystac_client
    import planetary_computer
    import rasterio
    from rasterio.enums import Resampling
    import rioxarray
    import xarray as xr
except ImportError as e:
    print(f"Missing package: {e}")
    sys.exit(1)

# ─────────────────────────────────────────────────
BBOX = [AOI_BBOX[0], AOI_BBOX[1], AOI_BBOX[2], AOI_BBOX[3]]  # W, S, E, N
DATE_RANGE = "2023-11-01/2024-03-15"   # Dry season Karnataka (Nov–Mar)
MAX_CLOUD_PCT = 15
MAX_SCENES = 6                          # Top-N least-cloudy
TARGET_RES_M = 20                       # Resample all bands to 20m

# Bands to download: (band_key, description, native_res)
BANDS = [
    ("B02", "Blue",       10),
    ("B03", "Green",      10),
    ("B04", "Red",        10),
    ("B08", "NIR",        10),
    ("B05", "RedEdge1",   20),
    ("B06", "RedEdge2",   20),
    ("B07", "RedEdge3",   20),
    ("B11", "SWIR1",      20),
    ("B12", "SWIR2",      20),
    ("SCL", "CloudMask",  20),
]

OUT_DIR = SENTINEL_DIR
OUT_DIR.mkdir(parents=True, exist_ok=True)
# ─────────────────────────────────────────────────


def search_scenes():
    """Search Microsoft Planetary Computer STAC for Sentinel-2 L2A."""
    print("Searching Planetary Computer STAC for Sentinel-2 L2A...")
    catalog = pystac_client.Client.open(
        "https://planetarycomputer.microsoft.com/api/stac/v1",
        modifier=planetary_computer.sign_inplace,
    )
    search = catalog.search(
        collections=["sentinel-2-l2a"],
        bbox=BBOX,
        datetime=DATE_RANGE,
        query={"eo:cloud_cover": {"lt": MAX_CLOUD_PCT}},
        max_items=MAX_SCENES * 3,  # fetch extra, we'll filter
    )
    items = list(search.items())
    if not items:
        print("  No items from Planetary Computer. Trying AWS EarthSearch...")
        return search_aws()

    # Sort by cloud cover ascending
    items.sort(key=lambda x: x.properties.get("eo:cloud_cover", 100))
    print(f"  Found {len(items)} scenes — selecting top {MAX_SCENES} least cloudy:")
    for item in items[:MAX_SCENES]:
        cc = item.properties.get("eo:cloud_cover", "?")
        print(f"    {item.id}  cloud={cc:.1f}%  date={item.datetime.date()}")
    return items[:MAX_SCENES]


def search_aws():
    """Fallback: AWS EarthSearch (Element84) STAC — completely public."""
    print("  Searching AWS EarthSearch (Element84)...")
    catalog = pystac_client.Client.open("https://earth-search.aws.element84.com/v1")
    search = catalog.search(
        collections=["sentinel-2-l2a"],
        bbox=BBOX,
        datetime=DATE_RANGE,
        query={"eo:cloud_cover": {"lt": MAX_CLOUD_PCT}},
        max_items=MAX_SCENES * 3,
    )
    items = list(search.items())
    items.sort(key=lambda x: x.properties.get("eo:cloud_cover", 100))
    print(f"  Found {len(items)} scenes")
    return items[:MAX_SCENES]


def download_band_cog(href: str, out_path: Path, scene_id: str, band: str) -> bool:
    """Download a single Cloud-Optimized GeoTIFF band, clipped to AOI."""
    if out_path.exists():
        print(f"    ↳ {band}: exists ({out_path.stat().st_size/1e6:.1f} MB)")
        return True
    try:
        import rasterio
        from rasterio.windows import from_bounds
        from rasterio.transform import from_bounds as tfb
        import rasterio.crs

        # Sign URL if needed (Planetary Computer)
        if "blob.core.windows.net" in href:
            try:
                href = planetary_computer.sign(href)
            except Exception:
                pass

        with rasterio.open(href) as src:
            # Compute window for AOI bbox
            aoi_bounds = rasterio.warp.transform_bounds(
                "EPSG:4326", src.crs,
                BBOX[0], BBOX[1], BBOX[2], BBOX[3]
            )
            window = from_bounds(*aoi_bounds, transform=src.transform)
            window = window.round_lengths().round_offsets()

            # Clamp window to valid range
            row_off = max(0, int(window.row_off))
            col_off = max(0, int(window.col_off))
            row_end = min(src.height, int(window.row_off + window.height))
            col_end = min(src.width, int(window.col_off + window.width))
            window = rasterio.windows.Window(
                col_off, row_off,
                col_end - col_off, row_end - row_off
            )

            data = src.read(1, window=window)
            win_transform = src.window_transform(window)
            profile = src.profile.copy()
            profile.update({
                "height": window.height, "width": window.width,
                "transform": win_transform, "driver": "GTiff",
                "compress": "lzw", "count": 1,
            })

        with rasterio.open(out_path, "w", **profile) as dst:
            dst.write(data, 1)

        size_mb = out_path.stat().st_size / 1e6
        print(f"    ✓ {band}: {data.shape[1]}×{data.shape[0]} px, {size_mb:.1f} MB")
        return True

    except Exception as e:
        print(f"    ✗ {band}: {e}")
        return False


def download_scene(item) -> dict:
    """Download all required bands for one scene."""
    scene_id = item.id
    scene_dir = OUT_DIR / scene_id
    scene_dir.mkdir(parents=True, exist_ok=True)

    cc = item.properties.get("eo:cloud_cover", "?")
    dt = item.datetime.strftime("%Y-%m-%d") if item.datetime else "unknown"
    print(f"\n  Scene: {scene_id}")
    print(f"  Date: {dt}  Cloud cover: {cc}%")
    print(f"  Output dir: {scene_dir.name}/")

    # Save scene metadata
    meta = {
        "scene_id": scene_id,
        "date": dt,
        "cloud_cover": cc,
        "bbox": BBOX,
        "bands_downloaded": [],
    }
    downloaded = []

    assets = item.assets
    for band_key, desc, native_res in BANDS:
        # Find asset URL — different STAC sources use different key conventions
        href = None
        for key_try in [band_key, band_key.lower(), f"band_{band_key}", f"visual"]:
            if key_try in assets:
                href = assets[key_try].href
                break

        if href is None:
            print(f"    - {band_key}: not in scene assets (skipping)")
            continue

        out_path = scene_dir / f"{band_key}.tif"
        ok = download_band_cog(href, out_path, scene_id, band_key)
        if ok:
            downloaded.append(band_key)
            meta["bands_downloaded"].append({"band": band_key, "desc": desc,
                                              "file": str(out_path)})

    # Save metadata
    with open(scene_dir / "metadata.json", "w") as f:
        json.dump(meta, f, indent=2)

    return {"scene_id": scene_id, "bands": downloaded, "dir": str(scene_dir)}


def build_mosaic(scene_results: list):
    """Stack bands across scenes and compute cloud-free mosaic per band."""
    print("\nBuilding cloud-free mosaic per band...")
    mosaic_dir = OUT_DIR / "mosaic"
    mosaic_dir.mkdir(exist_ok=True)

    import rasterio
    from rasterio.merge import merge as rio_merge

    # Collect per-band files across scenes
    band_files: dict = {}
    for res in scene_results:
        scene_dir = Path(res["dir"])
        for tif in scene_dir.glob("B*.tif"):
            band = tif.stem
            band_files.setdefault(band, []).append(tif)

    for band, files in sorted(band_files.items()):
        out_path = mosaic_dir / f"karnataka_{band}_mosaic.tif"
        if out_path.exists():
            print(f"  {band}: mosaic exists")
            continue
        try:
            srcs = [rasterio.open(f) for f in files]
            mosaic, transform = rio_merge(srcs, method="min")  # min cloud effect
            profile = srcs[0].profile.copy()
            profile.update({
                "height": mosaic.shape[1], "width": mosaic.shape[2],
                "transform": transform, "compress": "lzw",
            })
            with rasterio.open(out_path, "w", **profile) as dst:
                dst.write(mosaic)
            for s in srcs:
                s.close()
            print(f"  ✓ {band} mosaic: {out_path.stat().st_size/1e6:.1f} MB")
        except Exception as e:
            print(f"  ✗ {band} mosaic failed: {e}")

    return mosaic_dir


def main():
    print("=" * 60)
    print("Dhara Geo — Sentinel-2 L2A Downloader")
    print(f"AOI: {BBOX}  |  Date: {DATE_RANGE}")
    print(f"Max cloud: {MAX_CLOUD_PCT}%  |  Output: {OUT_DIR}")
    print("=" * 60)

    # Search
    t0 = time.time()
    items = search_scenes()
    if not items:
        print("\n✗ No Sentinel-2 scenes found for this AOI/date range.")
        print("  Try expanding: MAX_CLOUD_PCT or DATE_RANGE")
        return

    # Download
    print(f"\nDownloading {len(items)} scenes...")
    results = []
    for i, item in enumerate(items, 1):
        print(f"\n[{i}/{len(items)}]", end="")
        res = download_scene(item)
        results.append(res)

    # Mosaic
    mosaic_dir = build_mosaic(results)

    # Summary
    elapsed = time.time() - t0
    total_size = sum(
        f.stat().st_size for d in [Path(r["dir"]) for r in results]
        for f in d.rglob("*.tif")
    )
    print(f"\n{'='*60}")
    print(f"✓ Sentinel-2 download complete")
    print(f"  Scenes: {len(results)}")
    print(f"  Total size: {total_size/1e9:.2f} GB")
    print(f"  Time: {elapsed/60:.1f} min")
    print(f"  Mosaic dir: {mosaic_dir}")
    print(f"\nNext step:")
    print(f"  python scripts/02_preprocess.py  # picks up Sentinel-2 automatically")

    # Save summary
    summary = {
        "download_date": datetime.now().isoformat(),
        "scenes": results,
        "total_size_gb": total_size / 1e9,
        "mosaic_dir": str(mosaic_dir),
    }
    with open(OUT_DIR / "download_summary.json", "w") as f:
        json.dump(summary, f, indent=2)


if __name__ == "__main__":
    main()
