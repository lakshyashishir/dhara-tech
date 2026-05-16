# Data Acquisition Guide - Karnataka REE Demo

**Purpose:** Step-by-step guide to download all required geoscience datasets for the Karnataka prospectivity demo.

**Last Updated:** May 16, 2026

---

## Overview

We need 11 types of geoscience data for the Karnataka-AP REE belt:

| # | Dataset | Priority | Source | Status |
|---|---------|----------|--------|--------|
| 1 | Geological Map | CRITICAL | GSI | To verify |
| 2 | Digital Elevation Model (DEM) | CRITICAL | Bhuvan/USGS | Available |
| 3 | ASTER Imagery | HIGH | USGS EarthExplorer | Free with account |
| 4 | Sentinel-2 Imagery | HIGH | Copernicus | Free with account |
| 5 | Radiometric Survey Data | HIGH | GSI/AIKosh | To verify |
| 6 | Aeromagnetic Survey Data | HIGH | GSI/AIKosh | To verify |
| 7 | Mineral Occurrence Database | HIGH | GSI | To verify |
| 8 | Stream Sediment Geochemistry | MEDIUM | GSI publications | To verify |
| 9 | Gravity Survey Data | MEDIUM | GSI/AIKosh | To verify |
| 10 | Lineament Map | MEDIUM | Derive from DEM | Can generate |
| 11 | Borehole Data | LOW | GSI reports | PDF mining |

---

## 1. USGS EarthExplorer (ASTER + SRTM)

**URL:** https://earthexplorer.usgs.gov

### 1.1 Account Setup
1. Create free account at https://ers.cr.usgs.gov/register/
2. Verify email
3. Login to EarthExplorer

### 1.2 Download ASTER Imagery

**Search Criteria:**
- **Location:** Karnataka, India
  - Use polygon tool to define Karnataka-AP belt
  - Approximate coordinates: 
    - NW: 14.5°N, 75.5°E
    - SE: 13.0°N, 78.0°E
- **Date Range:** 2020-2024 (prefer recent, cloud-free)
- **Datasets:** ASTER L1T (Terrain Corrected)

**Bands to download:**
- VNIR: Bands 1-3 (15m resolution)
- SWIR: Bands 4-9 (30m resolution)
- TIR: Bands 10-14 (90m resolution, optional)

**Purpose:**
- Iron oxide ratio: Band 2/1
- Clay/kaolinite: Band 5/8
- Carbonate (for carbonatite): Band 7/8
- Silica: Band 11/10

**Processing notes:**
- Download 3-5 scenes to create cloud-free mosaic
- Look for dry season imagery (December-March) for best surface visibility

### 1.3 Download SRTM DEM

**Search Criteria:**
- **Location:** Same as ASTER
- **Datasets:** SRTM 1 Arc-Second Global (30m resolution)

**Purpose:**
- Topographic analysis
- Lineament extraction
- Drainage network derivation
- Slope and aspect calculation

**Alternative:** ALOS PALSAR DEM (12.5m resolution) if available

---

## 2. Copernicus Open Access Hub (Sentinel-2)

**URL:** https://scihub.copernicus.eu/dhus/#/home

### 2.1 Account Setup
1. Register at https://scihub.copernicus.eu/dhus/#/self-registration
2. Accept terms and conditions
3. Login

### 2.2 Download Sentinel-2 L2A

**Search Criteria:**
- **Location:** Karnataka belt polygon
- **Sensing Period:** 2023-2024
- **Product Type:** S2MSI2A (Level-2A, atmospherically corrected)
- **Cloud Cover:** <10% preferred

**Tiles covering Karnataka:**
- 43PFL, 43PFM, 43PGM, 43PHM (verify actual tiles)

**Bands to download:**
- B2 (Blue, 10m)
- B3 (Green, 10m)
- B4 (Red, 10m)
- B8 (NIR, 10m)
- B11 (SWIR-1, 20m)
- B12 (SWIR-2, 20m)

**Purpose:**
- Base imagery for maps
- NDVI calculation (vegetation masking)
- Additional alteration indices

---

## 3. Bhuvan (ISRO Geoportal)

**URL:** https://bhuvan.nrsc.gov.in

### 3.1 Registration
1. Navigate to Bhuvan portal
2. Register for data access (if required)
3. Explore available datasets for Karnataka

### 3.2 Available Datasets (To Verify)
- **Cartosat DEM:** 10m resolution (better than SRTM if available)
- **Land Use / Land Cover (LULC):** 2023 classification
- **ResourceSat LISS-III:** Multispectral imagery
- **Geological layers:** Check if any geological maps available

**Download process:**
- TBD - needs hands-on testing of portal
- Document actual steps once access confirmed

---

## 4. GSI (Geological Survey of India)

**URL:** https://gsi.gov.in

### 4.1 Geological Maps

**What to find:**
- 1:50,000 scale geological maps for Karnataka districts:
  - Hassan (chromite belt)
  - Mysore
  - Chamarajanagar
  - Mandya
  - Chitradurga

**Access methods:**
1. **Bhukosh Portal:** https://bhukosh.gsi.gov.in
   - Digital geological maps
   - Test if downloadable or view-only
   
2. **Physical Map Purchase:**
   - GSI regional office in Bangalore
   - May require official request

3. **Published Maps in Literature:**
   - GSI Bulletins and Memoirs
   - Scan/digitize if necessary

### 4.2 Mineral Occurrence Database

**Sources:**
- GSI Mineral Statistics annual reports
- District Resource Maps (DRMs)
- GSI publications on Karnataka REE occurrences

**Known REE occurrences to locate:**
- Ambadongar-type carbonatites (north Karnataka)
- Placer deposits (coastal belt)
- Any published coordinates from GSI bulletins

**Format:** Likely PDF tables → needs manual digitization to CSV/shapefile

### 4.3 Geochemistry Data

**Stream sediment surveys:**
- Check GSI publications for Karnataka geochemical surveys
- Look for district-level reports
- Data likely in PDF tables → extract to CSV

**Rock geochemistry:**
- GSI analytical reports
- University theses on Karnataka geology
- International journals (search Google Scholar)

### 4.4 Geophysical Surveys

**Aeromagnetic data:**
- GSI conducted regional aeromagnetic surveys
- Check if data is publicly available via Bhukosh
- Alternative: Request via RTI (Right to Information Act)

**Gravity data:**
- Regional gravity surveys by GSI
- May need to contact GSI headquarters

**Radiometric data:**
- Airborne gamma-ray spectrometry surveys
- Thorium/Uranium/Potassium concentrations
- Critical for REE prospectivity

---

## 5. AIKosh (IBM Geoportal)

**URL:** https://aikosh.ibm.gov.in

**Status:** Portal was inaccessible during initial testing (May 16, 2026)

### 5.1 Troubleshooting Access
- [ ] Check if URL has changed
- [ ] Test from different network (university/institutional?)
- [ ] Contact GSI/IBM for current access method
- [ ] Check if replaced by newer portal (Bhukosh?)

### 5.2 Expected Datasets (If Accessible)
- All geophysical surveys (magnetics, gravity, radiometrics)
- Integrated mineral occurrence database
- Borehole/drill core data
- Geochemical surveys

**Action:** Treat AIKosh as unavailable until proven otherwise. Use alternative sources above.

---

## 6. Alternative / Supplementary Sources

### 6.1 Google Earth Engine

**If accessible via Python API:**
- Sentinel-2 composite generation
- SRTM/ALOS DEM processing
- Landsat archive for time-series
- Automated cloud masking

**Setup:**
```python
import ee
ee.Authenticate()
ee.Initialize()
```

**Note:** Requires Google account and approval for Earth Engine access

### 6.2 OpenTopography

**URL:** https://opentopography.org

- High-resolution DEMs globally
- May have ALOS or other coverage for India
- Free with registration

### 6.3 Academic Sources

**Google Scholar search terms:**
- "Karnataka REE geochemistry"
- "Dharwar Craton carbonatite"
- "India critical minerals prospectivity"
- "Karnataka aeromagnetic survey"

**University repositories:**
- IIT theses
- Bangalore University geology dept
- Mysore University

**Download data tables from papers:**
- Geochemical analyses
- Mineral occurrence coordinates
- Structural data

### 6.4 Global Datasets (Fallback)

If India-specific data unavailable:

**OneGeology:**
- Global geological map portal
- May have India coverage

**USGS Mineral Resources:**
- Global REE deposits database
- Indian occurrences documented

**BGS (British Geological Survey):**
- Historical survey data for India (pre-independence)

---

## 7. Data Organization

### 7.1 Directory Structure

```
data/raw/
├── dem/
│   ├── srtm_30m_karnataka.tif
│   └── metadata.txt
├── geology/
│   ├── gsi_map_hassan.shp
│   └── lithology_units.csv
├── geophysics/
│   ├── aeromagnetic_grid.tif
│   ├── gravity_points.csv
│   └── radiometric_th_u_k.tif
├── geochemistry/
│   ├── stream_sediment_REE.csv
│   └── rock_samples.csv
├── remote_sensing/
│   ├── aster/
│   │   ├── scene1_vnir.tif
│   │   └── scene1_swir.tif
│   └── sentinel2/
│       └── S2_20240115_composite.tif
├── mineral_occurrences/
│   ├── gsi_ree_deposits.csv
│   └── mineral_db.geojson
└── README.txt (download log with dates and sources)
```

### 7.2 Metadata Template

For each dataset, create a metadata file:

```yaml
dataset_name: "SRTM 30m DEM - Karnataka"
source: "USGS EarthExplorer"
download_date: "2026-05-17"
spatial_extent: "13.0-14.5°N, 75.5-78.0°E"
crs: "EPSG:4326 (WGS84)"
resolution: "30m"
format: "GeoTIFF"
bands: 1
data_type: "Float32"
nodata_value: -9999
url: "https://earthexplorer.usgs.gov"
notes: "Tiles merged: N13E075, N13E076, N14E075, N14E076"
```

---

## 8. Data Acquisition Checklist

### Week 1 (Days 1-7)
- [ ] Register for USGS EarthExplorer account
- [ ] Register for Copernicus Hub account
- [ ] Download SRTM DEM for Karnataka AOI
- [ ] Download 3-5 ASTER scenes (cloud-free)
- [ ] Download Sentinel-2 composite
- [ ] Test Bhuvan portal access

### Week 2 (Days 8-14)
- [ ] Access GSI Bhukosh for geological maps
- [ ] Download/scan Karnataka geological map (1:50,000)
- [ ] Extract mineral occurrence data from GSI publications
- [ ] Search Google Scholar for Karnataka geochemistry papers
- [ ] Create mineral occurrence CSV from literature
- [ ] Investigate AIKosh/geophysical data access

### Contingency
If critical data unavailable by Day 14:
- Proceed with DEM + ASTER + Sentinel-2 + literature-derived mineral occurrences
- Generate lineaments from DEM
- Use MCE-only approach (skip ML if <50 training points)
- Document data gaps as a finding (proves value of proprietary data)

---

## 9. Data Quality Checklist

For each downloaded dataset:

- [ ] CRS/projection documented
- [ ] Spatial extent verified (covers Karnataka AOI)
- [ ] Resolution/scale acceptable for 1:50,000 final map
- [ ] Format readable by QGIS and Python
- [ ] Metadata complete
- [ ] No corruption (test load in QGIS)
- [ ] Backup copy created

---

## 10. Next Steps

After data acquisition complete:
1. Document actual data sources in `research/02_data_inventory.md`
2. Begin Phase 2: Preprocessing (notebook 02)
3. Update timeline based on data quality reality

---

**Critical Success Factor:** We can build a viable demo with just DEM + ASTER + literature-derived occurrences if government data is blocked. The prospectivity map quality will be lower, but it proves the methodology and demonstrates the value of proprietary data access.
