# Karnataka REE Prospectivity Demo

**Dhara Geo** | First working demonstration of AI-assisted mineral prospectivity mapping for Karnataka's critical mineral belt

---

## Project Overview

This project builds a complete mineral prospectivity analysis system for Rare Earth Element (REE) deposits in the Karnataka-Andhra Pradesh critical mineral belt using publicly available geoscience data.

**Goal:** Produce one Block Intelligence Report (25-40 pages) + interactive prospectivity map that serves as the sales asset for POC conversations.

**Target mineral system:** Carbonatite-hosted REE deposits (highest strategic value for India)

**Area of Interest:** Karnataka REE belt (~10,000-15,000 sq km)

---

## Repository Structure

```
dhara-karnataka-demo/
├── data/
│   ├── raw/              # Downloaded datasets (never edit)
│   ├── processed/        # Cleaned, reprojected, clipped
│   └── outputs/          # Final maps and results
├── notebooks/
│   ├── 01_data_acquisition.ipynb
│   ├── 02_preprocessing.ipynb
│   ├── 03_feature_engineering.ipynb
│   ├── 04_prospectivity_mce.ipynb
│   ├── 05_ml_modeling.ipynb
│   └── 06_report_generation.ipynb
├── scripts/              # Production Python scripts
├── reports/              # Final Block Intelligence Reports (PDF)
├── research/             # Technical research and findings
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

---

## Tech Stack

**Python:** 3.14.0  
**GIS Processing:** QGIS 3.34 LTS + Python geospatial stack  
**ML Framework:** scikit-learn (Random Forest) + ensemble methods  
**Visualization:** matplotlib, plotly, folium  
**Report Generation:** Quarto / make-pdf

See `requirements.txt` for complete dependency list.

---

## Setup Instructions

### 1. Clone and Environment Setup

```bash
cd /Users/lakshya/Developer/dhara-karnataka-demo

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Install GDAL (macOS with Homebrew)
brew install gdal

# Verify installation
python -c "import geopandas; import rasterio; print('Geospatial stack OK')"
```

### 2. Jupyter Setup

```bash
# Launch JupyterLab
jupyter lab

# Notebooks will open at http://localhost:8888
```

### 3. QGIS Installation (Optional)

Download from: https://qgis.org/en/site/forusers/download.html  
Version: 3.34 LTS (Long Term Release)

---

## Data Sources

### Primary Sources
1. **GSI (Geological Survey of India):** https://gsi.gov.in
   - Geological maps (1:50,000 scale)
   - Mineral occurrence database
   - Published bulletins and reports

2. **Bhuvan (ISRO):** https://bhuvan.nrsc.gov.in
   - DEM (Digital Elevation Model)
   - Land use/land cover
   - Satellite imagery

3. **USGS EarthExplorer:** https://earthexplorer.usgs.gov
   - ASTER multispectral imagery (alteration mapping)
   - SRTM DEM (30m resolution)
   - Landsat archive

4. **Copernicus Open Access Hub:** https://scihub.copernicus.eu
   - Sentinel-2 imagery (10m resolution)
   - Cloud-free composites

### Data Acquisition Status
See `research/00_research_findings.md` for detailed validation of data availability.

**Note:** AIKosh (IBM Geoportal) was planned as primary source but accessibility is being validated. Alternative sources documented above.

---

## Methodology

### Phase 1: Multi-Criteria Evaluation (MCE)
Evidence layers combined using expert weights:
- Radiometric Th/U anomalies (REE proxy)
- Aeromagnetic low anomalies (carbonatite signature)
- Gravity highs (dense intrusives)
- Structural controls (lineaments, faults)
- Lithological favorability (alkaline complexes)
- ASTER alteration indices (carbonate, clay)
- Stream sediment geochemistry
- Proximity to known occurrences

### Phase 2: Machine Learning
Random Forest classifier trained on:
- Positive samples: Known REE mineral occurrences
- Negative samples: Background geology
- Features: All MCE evidence layers
- Validation: Spatial cross-validation, ROC-AUC >0.80 target

### Phase 3: Ensemble
Final prospectivity score = weighted average of MCE + ML predictions

---

## Output Deliverables

1. **Prospectivity Map:** Heat map showing REE probability (0-1 scale) for entire AOI
2. **Evidence Layer Gallery:** Visualization of all input datasets
3. **Target Zone Report:** Top 5 priority areas with coordinates and justification
4. **Block Intelligence Report:** 25-40 page technical document (PDF)
5. **Interactive Web Viewer:** Folium-based map for exploration (stretch goal)

---

## Timeline

**Estimated:** 6-9 weeks (39-63 days)

| Phase | Duration | Status |
|-------|----------|--------|
| Research & Setup | 5-7 days | IN PROGRESS |
| Data Acquisition | 7-14 days | Not started |
| Preprocessing | 7-10 days | Not started |
| Feature Engineering | 5-7 days | Not started |
| ML Modeling | 5-10 days | Not started |
| Output Generation | 7-10 days | Not started |
| Demo Packaging | 3-5 days | Not started |

**Critical path:** Data acquisition access and quality

---

## Current Status

**Last Updated:** May 16, 2026

- [x] Directory structure created
- [x] Requirements file defined
- [x] Virtual environment set up
- [x] Research findings documented
- [ ] Data sources validated
- [ ] Dependencies installed
- [ ] Notebook templates created
- [ ] Data acquisition started

---

## Contributing

This is a private demo project for Dhara Geo pre-seed validation.

**Contact:** founder@yourdomain.com (placeholder)

---

## References

- Original build plan: `/Users/lakshya/Developer/dhara/docs/25_karnataka_demo_build_plan.md`
- Research findings: `research/00_research_findings.md`
- Dhara Geo strategy: `/Users/lakshya/Developer/dhara/docs/00_overview.md`

---

## License

Proprietary - Dhara Geo © 2026
