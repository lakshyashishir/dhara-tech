"""
Dhara Geo — ASTER L1T Download via NASA Earthdata (earthaccess)
================================================================
Downloads ASTER Level-1T radiance data for Karnataka AOI.
Target: dry-season scenes (Nov–Mar) for cloud-free SWIR imagery.

REQUIRED: Free NASA Earthdata account
  → Sign up at: https://urs.earthdata.nasa.gov/users/new  (2 min, free)
  → Run once:   python scripts/download_aster.py --setup

After setup (credentials stored in ~/.netrc):
  → Run:        python scripts/download_aster.py

Key ASTER products:
  AST_L1T  — Level-1T Precision Terrain Corrected Registered AT-Sensor Radiance
              VNIR (3 bands @ 15m), SWIR (6 bands @ 30m), TIR (5 bands @ 90m)
              These SWIR bands are the gold-standard for carbonatite mapping.
"""
import sys
import json
import time
import netrc
import argparse
import getpass
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))
from config import AOI_BBOX, ASTER_DIR

try:
    import earthaccess
    import requests
except ImportError as e:
    print(f"Missing: {e}. Run: pip install earthaccess")
    sys.exit(1)

# ─────────────────────────────────────────────────
BBOX        = (AOI_BBOX[0], AOI_BBOX[1], AOI_BBOX[2], AOI_BBOX[3])  # W,S,E,N
DATE_RANGE  = ("2021-11-01", "2024-03-31")
MAX_CLOUD   = 10           # %
MAX_SCENES  = 12           # search quota; we'll download best-N
DOWNLOAD_N  = 8            # actually download top-N by cloud cover
SHORT_NAME  = "AST_L1T"    # ASTER L1T collection
VERSION     = "004"        # v004 is the current LP DAAC cloud-hosted version
# ─────────────────────────────────────────────────

OUT_DIR = ASTER_DIR
OUT_DIR.mkdir(parents=True, exist_ok=True)


def setup_credentials():
    """Interactively store NASA Earthdata credentials in ~/.netrc."""
    print("\n=== NASA Earthdata Credential Setup ===")
    print("Create your free account at: https://urs.earthdata.nasa.gov/users/new")
    print()
    username = input("Earthdata username: ").strip()
    password = getpass.getpass("Earthdata password: ")

    netrc_path = Path.home() / ".netrc"
    # Check if entry already exists
    existing = netrc_path.read_text() if netrc_path.exists() else ""
    if "urs.earthdata.nasa.gov" in existing:
        print("Existing earthdata entry found in ~/.netrc — overwriting...")
        lines = [l for l in existing.splitlines()
                 if "urs.earthdata.nasa.gov" not in l
                 and "login" not in l and "password" not in l]
        existing = "\n".join(lines).strip() + "\n"

    entry = (f"machine urs.earthdata.nasa.gov\n"
             f"    login {username}\n"
             f"    password {password}\n")
    with open(netrc_path, "w") as f:
        f.write(existing + entry)
    netrc_path.chmod(0o600)
    print(f"✓ Credentials saved to {netrc_path}")
    print("\nNow run: python scripts/download_aster.py")


def check_credentials() -> bool:
    """Check if NASA Earthdata credentials are stored."""
    try:
        n = netrc.netrc()
        auth = n.authenticators("urs.earthdata.nasa.gov")
        if auth and auth[0] and auth[2]:
            return True
    except Exception:
        pass
    return False


def search_aster() -> list:
    """Search NASA CMR for ASTER L1T granules over Karnataka."""
    print(f"Searching NASA CMR for ASTER L1T over Karnataka...")
    print(f"  AOI: {BBOX}  |  Dates: {DATE_RANGE}  |  Cloud: <{MAX_CLOUD}%")

    # First try cloud-filtered search
    results = earthaccess.search_data(
        short_name=SHORT_NAME,
        bounding_box=BBOX,
        temporal=DATE_RANGE,
        cloud_cover=(0, MAX_CLOUD),
        count=MAX_SCENES,
    )

    if not results:
        print("  No scenes with cloud filter. Trying all cloud cover...")
        results = earthaccess.search_data(
            short_name=SHORT_NAME,
            bounding_box=BBOX,
            temporal=DATE_RANGE,
            count=MAX_SCENES,
        )

    # Sort by cloud cover
    try:
        results.sort(key=lambda x: float(x.get("umm", {}).get("CloudCover", 100) or 100))
    except Exception:
        pass

    return results


def download_scenes(results: list) -> list:
    """Download ASTER granules using earthaccess."""
    to_download = results[:DOWNLOAD_N]
    print(f"\nDownloading {len(to_download)} scenes to {OUT_DIR}...")

    downloaded_files = earthaccess.download(to_download, local_path=OUT_DIR)
    return downloaded_files


def extract_metadata(results: list) -> list:
    """Extract scene metadata from search results."""
    meta_list = []
    for item in results:
        try:
            meta = {
                "concept_id": item.get("meta", {}).get("concept-id", ""),
                "producer_granule_id": item.get("umm", {}).get("GranuleUR", ""),
                "temporal": item.get("umm", {}).get("TemporalExtent", {}),
                "spatial": item.get("umm", {}).get("SpatialExtent", {}),
                "cloud_cover": item.get("umm", {}).get("CloudCover", "N/A"),
            }
            meta_list.append(meta)
        except Exception:
            pass
    return meta_list


def list_scenes_no_download(results: list):
    """Print scene list with download URLs — for manual download fallback."""
    print(f"\n{'='*60}")
    print("SCENE LIST (for manual download if auto-download fails)")
    print(f"{'='*60}")
    for i, item in enumerate(results, 1):
        try:
            granule_id = item.get("umm", {}).get("GranuleUR", f"scene_{i}")
            links = item.get("umm", {}).get("RelatedUrls", [])
            download_url = next(
                (l["URL"] for l in links if l.get("Type") == "GET DATA"), None
            )
            print(f"\n{i}. {granule_id}")
            if download_url:
                print(f"   URL: {download_url}")
        except Exception:
            print(f"   (could not extract URL)")

    print(f"\nManual download:")
    print(f"  1. Go to: https://search.earthdata.nasa.gov/search")
    print(f"  2. Search: ASTER L1T")
    print(f"  3. Draw bbox: W={BBOX[0]}, S={BBOX[1]}, E={BBOX[2]}, N={BBOX[3]}")
    print(f"  4. Filter date: {DATE_RANGE[0]} to {DATE_RANGE[1]}")
    print(f"  5. Download and place .hdf files in: {OUT_DIR}")


def main():
    parser = argparse.ArgumentParser(description="ASTER L1T Downloader")
    parser.add_argument("--setup", action="store_true",
                        help="Set up NASA Earthdata credentials")
    parser.add_argument("--search-only", action="store_true",
                        help="Search and print scene list without downloading")
    args = parser.parse_args()

    print("=" * 60)
    print("Dhara Geo — ASTER L1T Downloader")
    print("=" * 60)

    if args.setup:
        setup_credentials()
        return

    # Check credentials
    if not check_credentials():
        print("\n⚠  NASA Earthdata credentials not found in ~/.netrc")
        print("\nOptions:")
        print("  1. Auto-setup:  python scripts/download_aster.py --setup")
        print("  2. Sign up at:  https://urs.earthdata.nasa.gov/users/new")
        print("     Then re-run: python scripts/download_aster.py")
        print("\nProceeding in guest mode (search only — download may fail)...")

        try:
            earthaccess.login(strategy="guest")
        except Exception:
            pass
    else:
        print("✓ NASA Earthdata credentials found")
        try:
            earthaccess.login(strategy="netrc")
        except Exception as e:
            print(f"  Auth warning: {e} — proceeding anyway")

    # Search
    t0 = time.time()
    results = search_aster()

    if not results:
        print("\n✗ No ASTER scenes found.")
        print("  Check AOI / date range / network access")
        return

    print(f"\nFound {len(results)} scenes:")
    scene_meta = extract_metadata(results)
    for i, m in enumerate(scene_meta[:DOWNLOAD_N], 1):
        cc = m.get("cloud_cover", "?")
        print(f"  {i:2d}. {m.get('producer_granule_id', m.get('concept_id', 'unknown'))}  cloud={cc}")

    if args.search_only:
        list_scenes_no_download(results)
        return

    # Download
    print(f"\nAttempting download ({DOWNLOAD_N} scenes)...")
    try:
        downloaded_files = download_scenes(results)

        # Report
        elapsed = time.time() - t0
        total_size = sum(
            Path(f).stat().st_size for f in downloaded_files if Path(f).exists()
        )
        print(f"\n{'='*60}")
        print(f"✓ ASTER download complete")
        print(f"  Files: {len(downloaded_files)}")
        print(f"  Total: {total_size/1e9:.2f} GB")
        print(f"  Time: {elapsed/60:.1f} min")
        print(f"  Location: {OUT_DIR}")
        print(f"\nNext: python scripts/02_preprocess.py")

        summary = {
            "download_date": datetime.now().isoformat(),
            "scenes_found": len(results),
            "scenes_downloaded": len(downloaded_files),
            "files": [str(f) for f in downloaded_files],
            "total_size_gb": total_size / 1e9,
        }
        with open(OUT_DIR / "download_summary.json", "w") as f:
            json.dump(summary, f, indent=2)

    except Exception as e:
        print(f"\n✗ Download failed: {e}")
        print("\nFalling back to scene list for manual download:")
        list_scenes_no_download(results)
        print("\nTo fix auth issues:")
        print("  python scripts/download_aster.py --setup")


if __name__ == "__main__":
    main()
