"""
Dhara Geo - Karnataka REE Prospectivity Demo
Global configuration for all scripts.
"""
import os
from pathlib import Path

# ──────────────────────────────────────────────────────────────
# Paths
# ──────────────────────────────────────────────────────────────
ROOT_DIR = Path(__file__).parent.parent
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
OUTPUTS_DIR = DATA_DIR / "outputs"
REPORTS_DIR = ROOT_DIR / "reports"
NOTEBOOKS_DIR = ROOT_DIR / "notebooks"
SCRIPTS_DIR = ROOT_DIR / "scripts"

# Sub-directories
DEM_DIR = RAW_DIR / "dem"
GEOLOGY_DIR = RAW_DIR / "geology"
GEOPHYSICS_DIR = RAW_DIR / "geophysics"
GEOCHEMISTRY_DIR = RAW_DIR / "geochemistry"
ASTER_DIR = RAW_DIR / "remote_sensing" / "aster"
SENTINEL_DIR = RAW_DIR / "remote_sensing" / "sentinel2"
OCCURRENCES_DIR = RAW_DIR / "mineral_occurrences"

RASTERS_DIR = PROCESSED_DIR / "rasters"
VECTORS_DIR = PROCESSED_DIR / "vectors"
FEATURES_DIR = PROCESSED_DIR / "features"

MAPS_DIR = OUTPUTS_DIR / "maps"
WEB_DIR = OUTPUTS_DIR / "web"

# ──────────────────────────────────────────────────────────────
# Area of Interest - Karnataka REE Belt
# ──────────────────────────────────────────────────────────────
AOI = {
    "name": "Karnataka REE Belt",
    "description": "Karnataka-Andhra Pradesh critical mineral belt (carbonatite-hosted REE)",
    # WGS84 coordinates (lat/lon)
    "bbox_wgs84": {
        "west": 75.5,
        "east": 78.0,
        "south": 13.0,
        "north": 14.5,
    },
    # UTM zone
    "utm_zone": 43,
    "hemisphere": "N",
    "epsg": 32643,  # WGS 84 / UTM Zone 43N
    # Approximate area (sq km)
    "area_sqkm": 14000,
}

# Shorthand for common use
AOI_BBOX = (
    AOI["bbox_wgs84"]["west"],
    AOI["bbox_wgs84"]["south"],
    AOI["bbox_wgs84"]["east"],
    AOI["bbox_wgs84"]["north"],
)  # (west, south, east, north) in WGS84

# ──────────────────────────────────────────────────────────────
# Spatial Processing
# ──────────────────────────────────────────────────────────────
TARGET_CRS = f"EPSG:{AOI['epsg']}"  # EPSG:32643
WEB_CRS = "EPSG:4326"               # For web maps
GRID_RES_M = 100                    # 100m analysis grid
TILE_SIZE_PX = 1000                 # Processing tile size (pixels)

# ──────────────────────────────────────────────────────────────
# Evidence Layers & MCE Weights
# AHP-derived weights for REE-carbonatite system
# ──────────────────────────────────────────────────────────────
EVIDENCE_LAYERS = {
    # ---- Critical layers (always available) ----
    "aster_carbonate": {
        "file": RASTERS_DIR / "aster_carbonate_ratio.tif",
        "description": "ASTER B7/B8 carbonate ratio (carbonatite proxy)",
        "weight": 0.20,
        "polarity": "positive",   # higher = more favorable
        "source": "ASTER SWIR",
    },
    "lineament_density": {
        "file": RASTERS_DIR / "lineament_density.tif",
        "description": "DEM-derived lineament density (structural conduits)",
        "weight": 0.15,
        "polarity": "positive",
        "source": "SRTM DEM",
    },
    "aster_fe_oxide": {
        "file": RASTERS_DIR / "aster_fe_oxide.tif",
        "description": "ASTER B2/B1 iron oxide (alteration halo)",
        "weight": 0.10,
        "polarity": "positive",
        "source": "ASTER VNIR",
    },
    "aster_clay": {
        "file": RASTERS_DIR / "aster_clay.tif",
        "description": "ASTER B5/B8 clay/kaolinite (hydrothermal alteration)",
        "weight": 0.10,
        "polarity": "positive",
        "source": "ASTER SWIR",
    },
    "topographic_roughness": {
        "file": RASTERS_DIR / "topographic_roughness.tif",
        "description": "Topographic Roughness Index (carbonatites resist erosion)",
        "weight": 0.05,
        "polarity": "positive",
        "source": "SRTM DEM",
    },
    "slope": {
        "file": RASTERS_DIR / "slope.tif",
        "description": "Slope (deg) from DEM",
        "weight": 0.05,
        "polarity": "positive",
        "source": "SRTM DEM",
    },

    # ---- High-value layers (if available) ----
    "radiometric_th": {
        "file": RASTERS_DIR / "radiometric_th.tif",
        "description": "Airborne Th concentration (REE proxy)",
        "weight": 0.25,
        "polarity": "positive",
        "source": "Airborne Gamma-Ray",
    },
    "radiometric_u": {
        "file": RASTERS_DIR / "radiometric_u.tif",
        "description": "Airborne U concentration",
        "weight": 0.15,
        "polarity": "positive",
        "source": "Airborne Gamma-Ray",
    },
    "magnetic_anomaly": {
        "file": RASTERS_DIR / "magnetic_anomaly.tif",
        "description": "Aeromagnetic low anomaly (carbonatite signature)",
        "weight": 0.20,
        "polarity": "negative",  # lows are favorable
        "source": "Aeromagnetic Survey",
    },
    "gravity_anomaly": {
        "file": RASTERS_DIR / "gravity_anomaly.tif",
        "description": "Bouguer gravity anomaly (dense intrusives)",
        "weight": 0.15,
        "polarity": "positive",
        "source": "Gravity Survey",
    },
    "lithology_favorability": {
        "file": RASTERS_DIR / "lithology_favorability.tif",
        "description": "Lithological favorability (alkaline complexes)",
        "weight": 0.30,
        "polarity": "positive",
        "source": "GSI Geological Map",
    },
    "proximity_deposits": {
        "file": RASTERS_DIR / "proximity_deposits.tif",
        "description": "Proximity to known REE deposits",
        "weight": 0.10,
        "polarity": "negative",  # closer = more favorable (lower distance)
        "source": "GSI Mineral Occurrence DB",
    },
}

# Minimum viable evidence layers (guaranteed sources)
CRITICAL_LAYERS = [
    "aster_carbonate",
    "lineament_density",
    "aster_fe_oxide",
    "aster_clay",
    "topographic_roughness",
    "slope",
]

# ──────────────────────────────────────────────────────────────
# Machine Learning
# ──────────────────────────────────────────────────────────────
RF_PARAMS = {
    "n_estimators": 200,
    "max_depth": 20,
    "min_samples_split": 10,
    "min_samples_leaf": 5,
    "class_weight": "balanced",
    "random_state": 42,
    "n_jobs": -1,
    "oob_score": True,
}

SPATIAL_CV_FOLDS = 5
SPATIAL_CV_BUFFER_KM = 10  # min distance between train/test points
MIN_TRAINING_POINTS = 50   # use MCE-only if fewer

# Prospectivity thresholds
THRESHOLDS = {
    "very_high": 0.80,   # drill-ready
    "high": 0.60,        # soil sampling + geophysics
    "moderate": 0.40,    # reconnaissance mapping
    "low": 0.00,         # desktop study only
}

# ──────────────────────────────────────────────────────────────
# Report
# ──────────────────────────────────────────────────────────────
REPORT = {
    "title": "Karnataka REE Belt Prospectivity Study",
    "subtitle": "Block Intelligence Report | Carbonatite-Hosted REE",
    "client": "Confidential",
    "version": "1.0",
    "classification": "CONFIDENTIAL",
    "branding": "Dhara Geo",
    "target_pages": (25, 40),
}

# ──────────────────────────────────────────────────────────────
# Data Sources
# ──────────────────────────────────────────────────────────────
DATA_SOURCES = {
    "srtm": {
        "name": "SRTM 1-Arc Second DEM",
        "url": "https://earthexplorer.usgs.gov",
        "resolution_m": 30,
        "requires_account": False,
        "auto_downloadable": True,
    },
    "aster": {
        "name": "ASTER L1T",
        "url": "https://earthexplorer.usgs.gov",
        "resolution_m": 15,  # VNIR; 30m SWIR
        "requires_account": True,
        "auto_downloadable": True,  # via NASA Earthdata
    },
    "sentinel2": {
        "name": "Sentinel-2 L2A",
        "url": "https://scihub.copernicus.eu",
        "resolution_m": 10,
        "requires_account": True,
        "auto_downloadable": True,  # via Copernicus API
    },
    "usgs_mrds": {
        "name": "USGS Mineral Resources Data System (MRDS)",
        "url": "https://mrdata.usgs.gov/mrds/",
        "description": "Global mineral deposit database including India REE",
        "requires_account": False,
        "auto_downloadable": True,
    },
    "gsi_bhukosh": {
        "name": "GSI Bhukosh - Geological Maps",
        "url": "https://bhukosh.gsi.gov.in",
        "description": "India geological maps 1:50,000",
        "requires_account": True,
        "auto_downloadable": False,  # requires manual download
    },
    "aikosh": {
        "name": "AIKosh (IBM Geoportal)",
        "url": "https://aikosh.ibm.gov.in",
        "description": "Geophysical survey data (magnetics, radiometrics, gravity)",
        "requires_account": True,
        "auto_downloadable": False,
        "status": "INACCESSIBLE - treat as unavailable",
    },
    "bhuvan": {
        "name": "Bhuvan (ISRO)",
        "url": "https://bhuvan.nrsc.gov.in",
        "description": "Cartosat DEM 10m, LULC, ResourceSat imagery",
        "requires_account": True,
        "auto_downloadable": False,
    },
}
