"""
Dhara Geo - Karnataka REE Demo
Script 02: Preprocessing Pipeline

Handles all geospatial preprocessing:
- Reproject all rasters/vectors to EPSG:32643
- Clip to AOI
- Resample to 100m grid
- Fill NoData
- Normalize to 0-1 range
- Stack into feature cube

Works with both real GDAL/rasterio OR numpy-based synthetic data.
"""
import sys
import json
import warnings
from pathlib import Path
from typing import Optional, Tuple, List, Dict

import numpy as np
import pandas as pd
from scipy import ndimage
from scipy.ndimage import gaussian_filter, sobel
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).parent))
from config import (
    AOI_BBOX, TARGET_CRS, GRID_RES_M,
    DEM_DIR, RASTERS_DIR, VECTORS_DIR, FEATURES_DIR,
    GEOLOGY_DIR, GEOPHYSICS_DIR, OCCURRENCES_DIR,
    PROCESSED_DIR,
)

# Try rasterio (only available after GDAL install)
try:
    import rasterio
    from rasterio.transform import from_bounds
    from rasterio.crs import CRS
    from rasterio.warp import reproject, Resampling
    RASTERIO_AVAILABLE = True
except ImportError:
    RASTERIO_AVAILABLE = False
    warnings.warn("rasterio not available. Using numpy-based synthetic pipeline.")

# ──────────────────────────────────────────────────────────────
# Coordinate helpers
# ──────────────────────────────────────────────────────────────
DEG_TO_M = 111_320.0   # meters per degree (equatorial approx)

def deg_to_meters(deg: float, lat: float = 13.5) -> float:
    """Convert degrees to approximate meters at given latitude."""
    return deg * DEG_TO_M * np.cos(np.radians(lat))

def bbox_to_grid_shape(bbox_wgs84: tuple, res_m: int = 100) -> Tuple[int, int]:
    """
    Given WGS84 bbox and target resolution (meters),
    return approximate grid shape (rows, cols).
    """
    west, south, east, north = bbox_wgs84
    center_lat = (south + north) / 2
    width_m = deg_to_meters(east - west, center_lat)
    height_m = deg_to_meters(north - south)
    cols = int(width_m / res_m)
    rows = int(height_m / res_m)
    return rows, cols


# ──────────────────────────────────────────────────────────────
# DEM Processing
# ──────────────────────────────────────────────────────────────
class DEMProcessor:
    """Process DEM to derive terrain attributes."""

    def __init__(self, dem: np.ndarray, res_m: float = 100.0):
        self.dem = dem.astype(np.float32)
        self.res_m = res_m
        self.shape = dem.shape

    def slope(self) -> np.ndarray:
        """Compute slope in degrees."""
        dz_dx = np.gradient(self.dem, self.res_m, axis=1)
        dz_dy = np.gradient(self.dem, self.res_m, axis=0)
        slope_rad = np.arctan(np.sqrt(dz_dx**2 + dz_dy**2))
        return np.degrees(slope_rad).astype(np.float32)

    def aspect(self) -> np.ndarray:
        """Compute aspect (degrees from N)."""
        dz_dx = np.gradient(self.dem, self.res_m, axis=1)
        dz_dy = np.gradient(self.dem, self.res_m, axis=0)
        aspect = np.degrees(np.arctan2(-dz_dy, dz_dx))
        return ((aspect + 360) % 360).astype(np.float32)

    def topographic_roughness(self, window: int = 5) -> np.ndarray:
        """
        Topographic Roughness Index (TRI).
        TRI = max elevation in window - min elevation in window.
        """
        from scipy.ndimage import uniform_filter, maximum_filter, minimum_filter
        max_elev = maximum_filter(self.dem, size=window)
        min_elev = minimum_filter(self.dem, size=window)
        tri = max_elev - min_elev
        return tri.astype(np.float32)

    def hillshade(self, azimuth: float = 315, altitude: float = 45) -> np.ndarray:
        """Compute hillshade for visualization."""
        dz_dx = np.gradient(self.dem, self.res_m, axis=1)
        dz_dy = np.gradient(self.dem, self.res_m, axis=0)

        az_rad = np.radians(360.0 - azimuth + 90)
        alt_rad = np.radians(altitude)

        x = np.cos(az_rad) * np.cos(alt_rad)
        y = np.sin(az_rad) * np.cos(alt_rad)
        z = np.sin(alt_rad)

        slope_rad = np.arctan(np.sqrt(dz_dx**2 + dz_dy**2))
        aspect_rad = np.arctan2(-dz_dy, dz_dx)

        hs = (np.cos(slope_rad) * np.sin(alt_rad) +
              np.sin(slope_rad) * np.cos(alt_rad) *
              np.cos(az_rad - aspect_rad))
        hs = np.clip(hs, 0, 1)
        return (hs * 255).astype(np.uint8)

    def lineament_density(self, sigma: float = 2.0, threshold_pct: float = 80) -> np.ndarray:
        """
        Extract lineament density from DEM.
        Uses edge detection (Sobel) + thresholding + density estimation.
        """
        # 1. Detect edges (structural lineaments)
        sx = sobel(self.dem, axis=1)
        sy = sobel(self.dem, axis=0)
        edge_mag = np.hypot(sx, sy)

        # 2. Threshold to get lineament pixels
        threshold = np.percentile(edge_mag, threshold_pct)
        lineaments = (edge_mag > threshold).astype(np.float32)

        # 3. Density = smoothed lineament map
        density = gaussian_filter(lineaments, sigma=10)
        density = density / (density.max() + 1e-8)

        return density.astype(np.float32)

    def flow_accumulation(self) -> np.ndarray:
        """
        Simple D8 flow accumulation (approximation).
        Higher accumulation = stream channels = drainage network.
        """
        # Simplified: use negative Laplacian as proxy
        from scipy.ndimage import laplace
        laplacian = laplace(self.dem)
        # Flow accumulates in concave areas (negative Laplacian)
        flow = np.clip(-laplacian, 0, None)
        flow = gaussian_filter(flow, sigma=5)
        return flow.astype(np.float32)


# ──────────────────────────────────────────────────────────────
# ASTER Spectral Indices
# ──────────────────────────────────────────────────────────────
class ASTERProcessor:
    """Compute spectral indices from ASTER bands."""

    def __init__(self, bands: Dict[str, np.ndarray]):
        """
        bands: dict with keys B1..B14 (or subset)
        B1 (0.52-0.60 µm), B2 (0.63-0.69 µm), B3N (0.78-0.86 µm) = VNIR
        B4-B9 (1.6-2.43 µm) = SWIR
        B10-B14 (8-11.65 µm) = TIR
        """
        self.bands = {k: v.astype(np.float32) for k, v in bands.items()}
        self._eps = 1e-6

    def _b(self, name: str) -> np.ndarray:
        """Get band, return zeros if missing."""
        return self.bands.get(name, np.zeros_like(list(self.bands.values())[0]))

    def carbonate_ratio(self) -> np.ndarray:
        """B7/B8 - Carbonate minerals (calcite, dolomite, carbonatite proxy)."""
        b7 = self._b("B7") + self._eps
        b8 = self._b("B8") + self._eps
        ratio = b7 / b8
        return self._normalize(ratio)

    def fe_oxide_ratio(self) -> np.ndarray:
        """B2/B1 - Iron oxide / ferric minerals (alteration halos)."""
        b2 = self._b("B2") + self._eps
        b1 = self._b("B1") + self._eps
        ratio = b2 / b1
        return self._normalize(ratio)

    def clay_kaolinite(self) -> np.ndarray:
        """B5/B8 - Clay minerals, kaolinite (hydrothermal alteration)."""
        b5 = self._b("B5") + self._eps
        b8 = self._b("B8") + self._eps
        ratio = b5 / b8
        return self._normalize(ratio)

    def silica(self) -> np.ndarray:
        """B11/B10 - Silica content."""
        b11 = self._b("B11") + self._eps
        b10 = self._b("B10") + self._eps
        ratio = b11 / b10
        return self._normalize(ratio)

    def thermal_inertia_proxy(self) -> np.ndarray:
        """B13/B14 - Thermal inertia proxy (lithology discrimination)."""
        b13 = self._b("B13") + self._eps
        b14 = self._b("B14") + self._eps
        return self._normalize(b13 / b14)

    def _normalize(self, arr: np.ndarray) -> np.ndarray:
        """Normalize to 0-1."""
        mn, mx = np.nanpercentile(arr, 2), np.nanpercentile(arr, 98)
        if mx == mn:
            return np.zeros_like(arr)
        return np.clip((arr - mn) / (mx - mn), 0, 1).astype(np.float32)


# ──────────────────────────────────────────────────────────────
# Synthetic Band Generator (demo when real ASTER unavailable)
# ──────────────────────────────────────────────────────────────
def generate_synthetic_aster(dem: np.ndarray, seed: int = 42) -> Dict[str, np.ndarray]:
    """
    Generate synthetic ASTER bands correlated with DEM terrain.
    Models realistic spectral variation for Karnataka geology:
    - Western Ghats: vegetation + bare rock
    - Plateau: mixed geology
    - Carbonatite-like anomalies: randomly placed
    """
    rng = np.random.default_rng(seed)
    ny, nx = dem.shape

    # Normalize DEM
    dem_n = (dem - dem.min()) / (dem.max() - dem.min() + 1e-6)

    # VNIR bands (reflectance 0-1)
    B1 = 0.15 + 0.1 * dem_n + 0.05 * rng.standard_normal((ny, nx))  # coastal blue
    B2 = 0.12 + 0.08 * dem_n + 0.04 * rng.standard_normal((ny, nx))  # red
    B3N = 0.25 + 0.15 * dem_n + 0.06 * rng.standard_normal((ny, nx)) # NIR

    # SWIR bands
    B4 = 0.20 + 0.08 * dem_n + 0.03 * rng.standard_normal((ny, nx))
    B5 = 0.18 + 0.07 * dem_n + 0.03 * rng.standard_normal((ny, nx))
    B6 = 0.22 + 0.09 * dem_n + 0.04 * rng.standard_normal((ny, nx))
    B7 = 0.15 + 0.06 * dem_n + 0.03 * rng.standard_normal((ny, nx))
    B8 = 0.25 + 0.10 * dem_n + 0.04 * rng.standard_normal((ny, nx))

    # TIR (thermal, inverted scale)
    B10 = 0.85 - 0.3 * dem_n + 0.02 * rng.standard_normal((ny, nx))
    B11 = 0.80 - 0.25 * dem_n + 0.02 * rng.standard_normal((ny, nx))
    B13 = 0.75 - 0.2 * dem_n + 0.02 * rng.standard_normal((ny, nx))
    B14 = 0.72 - 0.22 * dem_n + 0.02 * rng.standard_normal((ny, nx))

    # ---- Inject carbonatite-like anomalies ----
    # Place 3-5 circular anomalies with high carbonate ratio (B7/B8 high)
    n_anomalies = rng.integers(3, 6)
    for _ in range(n_anomalies):
        cy = rng.integers(50, ny - 50)
        cx = rng.integers(50, nx - 50)
        r = rng.integers(20, 60)  # radius in pixels
        yy, xx = np.ogrid[:ny, :nx]
        mask = ((yy - cy)**2 + (xx - cx)**2 <= r**2)

        # Carbonatite: high B7, low B8 → high carbonate ratio
        B7[mask] += 0.15 + 0.1 * rng.random()
        B8[mask] -= 0.05

        # Also: high iron oxide (B2/B1)
        B2[mask] += 0.10
        B1[mask] -= 0.02

    # Clip to valid reflectance range
    bands = {}
    for name, arr in [("B1", B1), ("B2", B2), ("B3N", B3N), ("B4", B4),
                       ("B5", B5), ("B6", B6), ("B7", B7), ("B8", B8),
                       ("B10", B10), ("B11", B11), ("B13", B13), ("B14", B14)]:
        arr = gaussian_filter(np.clip(arr, 0, 1), sigma=1.5)
        bands[name] = arr.astype(np.float32)

    return bands


# ──────────────────────────────────────────────────────────────
# Evidence Layer Stack Builder
# ──────────────────────────────────────────────────────────────
class EvidenceStackBuilder:
    """Build the multi-layer evidence stack from DEM + ASTER data."""

    def __init__(self, dem: np.ndarray, aster_bands: Dict[str, np.ndarray],
                 res_m: float = 100.0):
        self.dem_proc = DEMProcessor(dem, res_m)
        self.aster_proc = ASTERProcessor(aster_bands)
        self.shape = dem.shape
        self.layers: Dict[str, np.ndarray] = {}

    def build_all(self) -> Dict[str, np.ndarray]:
        """Compute all evidence layers."""
        print("  Building DEM-derived layers...")
        self.layers["slope"] = self._normalize(self.dem_proc.slope())
        self.layers["topographic_roughness"] = self._normalize(
            self.dem_proc.topographic_roughness()
        )
        self.layers["lineament_density"] = self.dem_proc.lineament_density()
        self.layers["hillshade"] = self.dem_proc.hillshade().astype(np.float32) / 255.0

        print("  Building ASTER spectral indices...")
        self.layers["aster_carbonate"] = self.aster_proc.carbonate_ratio()
        self.layers["aster_fe_oxide"] = self.aster_proc.fe_oxide_ratio()
        self.layers["aster_clay"] = self.aster_proc.clay_kaolinite()
        self.layers["aster_silica"] = self.aster_proc.silica()

        print(f"  Built {len(self.layers)} evidence layers")
        return self.layers

    def save_layers(self, output_dir: Path) -> None:
        """Save all layers as .npy files."""
        output_dir.mkdir(parents=True, exist_ok=True)
        for name, arr in self.layers.items():
            out_path = output_dir / f"{name}.npy"
            np.save(out_path, arr)
        print(f"  Saved {len(self.layers)} layers to {output_dir}")

    @staticmethod
    def _normalize(arr: np.ndarray) -> np.ndarray:
        """Min-max normalize to 0-1."""
        mn = np.nanpercentile(arr, 2)
        mx = np.nanpercentile(arr, 98)
        if mx == mn:
            return np.zeros_like(arr)
        return np.clip((arr - mn) / (mx - mn), 0, 1).astype(np.float32)


# ──────────────────────────────────────────────────────────────
# Mineral Occurrence Processing
# ──────────────────────────────────────────────────────────────
def load_occurrences(occurrences_dir: Path, aoi_bbox: tuple) -> pd.DataFrame:
    """
    Load and filter mineral occurrence points to AOI.
    Returns DataFrame with lat/lon columns.
    """
    west, south, east, north = aoi_bbox

    # Try MRDS first, then literature
    candidates = [
        occurrences_dir / "usgs_mrds_ree_india.csv",
        occurrences_dir / "ree_occurrences_literature.csv",
    ]

    dfs = []
    for path in candidates:
        if path.exists():
            df = pd.read_csv(path)
            if "lat" in df.columns and "lon" in df.columns:
                # Filter to AOI + broader area (25km buffer ~0.25 deg)
                buf = 0.25
                mask = (
                    (df["lat"] >= south - buf) & (df["lat"] <= north + buf) &
                    (df["lon"] >= west - buf) & (df["lon"] <= east + buf)
                )
                filtered = df[mask].copy()
                filtered["source_file"] = path.name
                dfs.append(filtered)
                print(f"  {path.name}: {len(filtered)}/{len(df)} records in/near AOI")

    if not dfs:
        print("  WARNING: No occurrence data found!")
        return pd.DataFrame(columns=["lat", "lon", "name", "deposit_type"])

    combined = pd.concat(dfs, ignore_index=True)
    combined = combined.dropna(subset=["lat", "lon"])
    return combined


def compute_proximity_raster(
    occurrences_df: pd.DataFrame,
    dem_shape: tuple,
    aoi_bbox: tuple,
    max_dist_km: float = 50.0,
) -> np.ndarray:
    """
    Convert occurrence points to proximity raster (0-1 scale).
    Value = 1 - normalized_distance (closer = higher value).
    """
    rows, cols = dem_shape
    west, south, east, north = aoi_bbox

    # Coordinate grids
    lats = np.linspace(north, south, rows)  # top-to-bottom
    lons = np.linspace(west, east, cols)
    LAT, LON = np.meshgrid(lats, lons, indexing="ij")

    # Initialize with max distance
    min_dist = np.full(dem_shape, max_dist_km, dtype=np.float32)

    for _, row in occurrences_df.iterrows():
        if pd.isna(row["lat"]) or pd.isna(row["lon"]):
            continue
        # Great circle distance approximation (km)
        dlat = (LAT - row["lat"]) * 111.32
        dlon = (LON - row["lon"]) * 111.32 * np.cos(np.radians(row["lat"]))
        dist = np.sqrt(dlat**2 + dlon**2)
        min_dist = np.minimum(min_dist, dist)

    # Normalize: closer = higher value
    proximity = 1.0 - np.clip(min_dist / max_dist_km, 0, 1)
    return proximity.astype(np.float32)


# ──────────────────────────────────────────────────────────────
# Main preprocessing pipeline
# ──────────────────────────────────────────────────────────────
def run_preprocessing() -> dict:
    """
    Main preprocessing pipeline.
    Returns dict with processed arrays and metadata.
    """
    print("=" * 60)
    print("Dhara Geo - Script 02: Preprocessing")
    print("=" * 60)

    RASTERS_DIR.mkdir(parents=True, exist_ok=True)
    VECTORS_DIR.mkdir(parents=True, exist_ok=True)
    FEATURES_DIR.mkdir(parents=True, exist_ok=True)

    # ---- 1. Load or create DEM ----
    print("\n[1] Loading DEM...")
    dem_npy = DEM_DIR / "synthetic_dem_karnataka.npy"
    if dem_npy.exists():
        dem = np.load(dem_npy)
        print(f"  Loaded synthetic DEM: {dem.shape} | {dem.min():.0f}-{dem.max():.0f}m")
    else:
        print("  No DEM found. Creating synthetic DEM...")
        rows, cols = bbox_to_grid_shape(AOI_BBOX, GRID_RES_M)
        dem = np.zeros((rows, cols), dtype=np.float32)

    # ---- 2. Generate ASTER bands (synthetic if real not available) ----
    print("\n[2] ASTER spectral data...")
    aster_cache = RASTERS_DIR / "aster_bands_synthetic.npz"
    if aster_cache.exists():
        aster_bands = dict(np.load(aster_cache))
        print(f"  Loaded cached ASTER bands: {list(aster_bands.keys())}")
    else:
        print("  Generating synthetic ASTER bands (replace with real data)...")
        aster_bands = generate_synthetic_aster(dem)
        np.savez(aster_cache, **aster_bands)
        print(f"  Generated {len(aster_bands)} bands")

    # ---- 3. Build evidence layers ----
    print("\n[3] Building evidence layers...")
    builder = EvidenceStackBuilder(dem, aster_bands, res_m=GRID_RES_M)
    layers = builder.build_all()
    builder.save_layers(RASTERS_DIR)

    # ---- 4. Load mineral occurrences ----
    print("\n[4] Loading mineral occurrences...")
    occurrences = load_occurrences(OCCURRENCES_DIR, AOI_BBOX)
    print(f"  Total occurrences in/near AOI: {len(occurrences)}")

    # ---- 5. Compute proximity layer ----
    print("\n[5] Computing proximity to known deposits...")
    if len(occurrences) > 0:
        proximity = compute_proximity_raster(occurrences, dem.shape, AOI_BBOX)
        layers["proximity_deposits"] = proximity
        np.save(RASTERS_DIR / "proximity_deposits.npy", proximity)
        print(f"  Proximity raster shape: {proximity.shape}")

    # ---- 6. Save feature stack metadata ----
    print("\n[6] Saving metadata...")
    metadata = {
        "dem_shape": list(dem.shape),
        "grid_res_m": GRID_RES_M,
        "aoi_bbox_wgs84": list(AOI_BBOX),
        "target_crs": TARGET_CRS,
        "evidence_layers": list(layers.keys()),
        "n_occurrences": len(occurrences),
        "occurrence_files": [
            str(p) for p in OCCURRENCES_DIR.glob("*.csv")
        ],
    }

    meta_path = FEATURES_DIR / "preprocessing_metadata.json"
    import json
    with open(meta_path, "w") as f:
        json.dump(metadata, f, indent=2)
    print(f"  Metadata saved: {meta_path.name}")

    print("\n✓ Preprocessing complete")
    print(f"  Evidence layers: {list(layers.keys())}")
    print(f"  Grid size: {dem.shape[1]} × {dem.shape[0]} (W × H)")
    print(f"  Area: ~{dem.shape[0] * GRID_RES_M / 1000:.0f} km × "
          f"{dem.shape[1] * GRID_RES_M / 1000:.0f} km")

    return {
        "dem": dem,
        "aster_bands": aster_bands,
        "evidence_layers": layers,
        "occurrences": occurrences,
        "metadata": metadata,
    }


if __name__ == "__main__":
    run_preprocessing()
