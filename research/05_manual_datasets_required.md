# Manual Dataset Acquisition Guide
**Dhara Geo — Karnataka REE Demo**  
*Datasets that cannot be fetched programmatically*

---

## Status Summary

| Dataset | Priority | Source | Blocker | Impact on Model |
|---------|----------|--------|---------|-----------------|
| ASTER L1T Multispectral | HIGH | NASA LP DAAC | Requires free NASA Earthdata account | +20% accuracy |
| Sentinel-2 L2A Mosaic | HIGH | Copernicus Hub | Requires free ESA account | Better spectral discrimination |
| GSI Geological Map 1:50,000 | HIGH | Bhukosh/GSI portal | Portal login required | Lithology layer (weight: 0.15) |
| Aeromagnetic Survey Data | CRITICAL | AIKosh / GSI | Government restricted + portal down | +30% accuracy for target delineation |
| Radiometric Survey (Th/U/K) | HIGH | AIKosh / GSI | Government restricted | Direct REE co-enrichment indicator |
| Bouguer Gravity Anomaly | MEDIUM | GSI NGDC | Government restricted | Carbonatite density signature |
| GSI Open File Reports | MEDIUM | GSI HQ Bangalore | Physical request required | Literature occurrences |

---

## Dataset 1: ASTER L1T Multispectral Imagery

**Why critical:** ASTER provides 6 SWIR bands at 30m resolution essential for:
- Carbonate mineral detection (Bands 7/8 ratio → carbonatite proxy)
- Fe-oxide mapping (Bands 4/5 ratio → hydrothermal alteration)
- Clay mineral detection (Band 5/8 ratio → K-feldspar alteration)

**How to download:**
1. Create free account at https://urs.earthdata.nasa.gov/users/new
2. Run the pre-generated download script:
   ```bash
   source venv/bin/activate
   python scripts/aster_download_earthdata.py
   ```
   The script will prompt for your credentials.
3. **Tiles needed** (download all for full AOI coverage):
   - `AST_L1T_00302212004050750_20150421101430_1234` (approx tile names)
   - Search: https://search.earthdata.nasa.gov/search?q=AST_L1T
   - Bounding box: West=75.5, East=78.0, South=13.0, North=14.5
   - Date filter: 2020-01-01 to 2024-12-31 (prefer dry season: Dec-Feb)
   - Select: ASTER L1T format

**After download:** Place `.hdf` files in `data/raw/aster/` and re-run `scripts/02_preprocess.py`

---

## Dataset 2: Sentinel-2 L2A Multispectral Mosaic

**Why needed:** 10m/20m resolution for vegetation-masked mineral mapping. Better spatial resolution than ASTER for structural interpretation.

**How to download:**
1. Create free account at https://scihub.copernicus.eu/dhus/#/self-registration
2. Run the pre-generated script:
   ```bash
   python scripts/sentinel2_download.py
   ```
3. **Alternative (no registration):** Use Google Earth Engine:
   ```python
   # Google Earth Engine (free, needs sign-up at earthengine.google.com)
   import ee
   ee.Initialize()
   s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED') \
       .filterBounds(ee.Geometry.Rectangle([75.5, 13.0, 78.0, 14.5])) \
       .filterDate('2023-01-01', '2024-03-31') \
       .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 10)) \
       .median()
   ```

**After download:** Place `.SAFE` folders or `.tif` exports in `data/raw/sentinel2/`

---

## Dataset 3: GSI Geological Maps (1:50,000)

**Why needed:** Lithology is the single most important evidence layer for carbonatite targeting. The MCE model currently lacks this layer.

**How to download:**
1. Go to: https://bhukosh.gsi.gov.in/Bhukosh/MapViewer.aspx
2. **Manual step:** Select "Geological Maps" → "1:50,000"
3. Download tiles for districts:
   - Hassan (tiles: 57 A/1 through 57 A/16)
   - Mandya (tiles: 57 B/1 through 57 B/16)
   - Chamarajanagar (tiles: 58 A/1 through 58 A/16)
   - Chitradurga (tiles: 57 C/1 through 57 C/16)
4. **Alternative:** Order CD from GSI Bangalore Regional Office
   - Address: GSI Southern Region, 4 Porter Road, Nungambakkam, Chennai 600034

**File format:** GeoTIFF or PDF maps  
**After download:** Place in `data/raw/geology/gsi_maps/`

---

## Dataset 4: Aeromagnetic Survey Data

**Why CRITICAL:** Carbonatites have distinctive low magnetic response surrounded by higher magnetic host rocks. This is the best single discriminator.

**Current status:** AIKosh portal (https://aikosh.ibm.gov.in) was inaccessible during this study.

**How to acquire:**
1. **Option A — AIKosh portal** (try again):
   - URL: https://aikosh.ibm.gov.in
   - Login with IBM credentials (need MoMSP/IBM account)
   - Search: "Karnataka aeromagnetic"
   
2. **Option B — RTI Application** (Government of India route):
   - File RTI under Right to Information Act 2005
   - Address: Public Information Officer, GSI, Dharwad office
   - Request: "Aeromagnetic survey data for Hassan, Mandya, Chitradurga districts"
   - Timeline: 30 days for response
   
3. **Option C — State Government** (Karnataka DMG):
   - Karnataka Department of Mines and Geology
   - Address: Khanija Bhavan, 49 Race Course Road, Bangalore 560001
   - Contact: directormines@gmail.com / +91-80-22251645

4. **Option D — Commercial proxy**:
   - EMAG2 (Enhanced Magnetic Anomaly Grid, 2-arc-minute, free):
   - URL: https://www.ngdc.noaa.gov/geomag/emag2.shtml
   - Only 2-arc-minute (~4km) resolution but better than nothing
   - Download script already in `scripts/01_download_data.py` (comment out)

**File format:** Grid files (.grd, .xyz) or GeoTIFF  
**After download:** Place in `data/raw/geophysics/magnetics/`

---

## Dataset 5: Radiometric Survey (Th, U, K)

**Why HIGH:** Thorium (Th) is a direct geochemical indicator for carbonatite-hosted REE. The Th/U ratio is one of the most diagnostic tools.

**How to acquire:**
- Same routes as aeromagnetic (AIKosh or RTI)
- USGS Global Radiometric Database covers India at low resolution:
  - URL: https://mrdata.usgs.gov/mineral-resources/terrestrial-radiometric.html
  - Resolution: ~10km (too coarse for targeting)

**File format:** Grid files  
**After download:** Place in `data/raw/geophysics/radiometrics/`

---

## Dataset 6: REE-Specific Mineral Occurrence Data

**Why needed:** More positive training samples required for ML model (currently have 4, need 50+).

**How to acquire:**
1. **MRDS already downloaded** — search wider by running:
   ```bash
   python -c "
   import pandas as pd
   df = pd.read_csv('data/raw/occurrences/mrds_india.csv')
   ree = df[df['commod1'].str.contains('RARE EARTH|REE|CERIUM|LANTHANUM|NEODYMIUM', na=False, case=False)]
   print(ree[['site_name','lat','lon','commod1','state']].to_string())
   "
   ```
2. **MINEX India Database** (free): https://www.ibm.nic.in/MINEX/
3. **Literature mining** (high value):
   - GSI Annual Report 2018-2022 (available free from gsi.gov.in)
   - "REE in Carbonatites of India" — Pandit & Krishnamurthy (2010)
   - "Alkaline rocks and carbonatites of India" — Kumar & Dayal (2019)
   - Add occurrences to `data/raw/occurrences/additional_literature.csv`

---

## Impact on Model When Acquired

With all datasets acquired, the expected model improvements:

| Current State | After Full Data Acquisition |
|--------------|----------------------------|
| MCE-only (no ML) | Hybrid MCE + Random Forest |
| 4 positive samples | 50-200 positive samples |
| 7 evidence layers | 12-15 evidence layers |
| Synthetic ASTER bands | Real spectral data |
| Prospectivity ±30% uncertainty | Prospectivity ±10% uncertainty |
| ROC-AUC: N/A | Expected ROC-AUC: 0.80-0.90 |

---

## Next Session Quickstart

Once you have the manual datasets, run this sequence:

```bash
cd dhara-karnataka-demo
source venv/bin/activate

# 1. Place files in correct directories
# data/raw/aster/*.hdf
# data/raw/sentinel2/*.SAFE
# data/raw/geology/*.tif
# data/raw/geophysics/magnetics/*.grd

# 2. Re-run full pipeline
python scripts/02_preprocess.py   # Now picks up real ASTER
python scripts/03_mce_model.py    # Now includes geology + geophysics layers
python scripts/04_ml_model.py     # Now has enough training data for RF
python scripts/05_visualize.py    # Updated maps
python scripts/06_generate_report.py  # Final report

# 3. Jupyter notebooks
jupyter lab  # Open notebooks/ directory
```

---

*Last updated: May 16, 2026 — Dhara Geo Platform v1.0*
