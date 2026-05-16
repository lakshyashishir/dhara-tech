# Revised Technical Approach - Karnataka REE Prospectivity Demo

**Version:** 1.0  
**Date:** May 16, 2026  
**Author:** Dhara Geo  
**Status:** Research-validated approach

---

## Executive Summary

This document outlines the validated technical approach for building Dhara Geo's first mineral prospectivity demonstration. The approach balances **academic rigor** (suitable for dissertation), **commercial value** (POC sales asset), and **pragmatic execution** (achievable with public data in 6-9 weeks).

**Key Revisions from Original Plan:**
1. **Data-agnostic architecture:** Design works with minimal data (DEM + ASTER) or full geophysical suite
2. **Modern ML stack:** Spatial cross-validation, ensemble methods, interpretability focus
3. **Defensive methodology:** Every assumption documented, every limitation acknowledged
4. **Dual output:** Both a static PDF report AND interactive web viewer

---

## 1. Core Methodology

### 1.1 Hybrid Approach: Knowledge-Driven + Data-Driven

We use a **two-track ensemble** that combines geological expertise with machine learning:

**Track 1: Multi-Criteria Evaluation (MCE)**
- Expert-weighted overlay of evidence layers
- Analytical Hierarchy Process (AHP) for weight derivation
- Transparent, interpretable, defensible
- Works even with zero ML training data

**Track 2: Random Forest Classifier**
- Data-driven probability model
- Trained on known REE occurrences
- Handles non-linear relationships
- Provides feature importance (explains what matters)

**Final Output:** Ensemble average of MCE + RF predictions (or MCE-only if <50 training points available)

### 1.2 Why This Approach?

| Criterion | MCE Alone | ML Alone | Hybrid (Our Choice) |
|-----------|-----------|----------|---------------------|
| Works with limited data | ✓ | ✗ | ✓ |
| Captures complex patterns | Partial | ✓ | ✓ |
| Interpretable | ✓ | Partial | ✓ |
| Handles imbalanced data | ✓ | Requires tuning | ✓ |
| Defensible to geologists | ✓ | ✗ | ✓ |
| Publishable in academic journals | ✓ | ✓ | ✓✓ |

**Academic precedent:** This hybrid approach is standard in recent mineral prospectivity literature (Carranza 2008, Rodriguez-Galiano 2015, Sun 2020).

---

## 2. Evidence Layers (Features)

### 2.1 Critical Layers (Must Have)

These are derivable from free satellite data even if government datasets unavailable:

| Layer | Source | Geological Rationale | Weight (AHP) |
|-------|--------|---------------------|--------------|
| **Topographic roughness** | SRTM DEM | Carbonatites resist erosion → topographic highs | 0.05 |
| **Lineament density** | DEM-derived | Structural conduits for REE-bearing fluids | 0.15 |
| **ASTER Fe oxide ratio** | ASTER B2/B1 | Alteration halo around intrusions | 0.10 |
| **ASTER carbonate ratio** | ASTER B7/B8 | Direct detection of carbonatite | 0.20 |
| **ASTER clay/kaolinite** | ASTER B5/B8 | Hydrothermal alteration indicator | 0.10 |
| **Slope** | DEM | Carbonatites often associated with slopes | 0.05 |

**Total weight (minimal scenario):** 0.65

### 2.2 High-Value Layers (If Accessible)

| Layer | Source | Weight (AHP) |
|-------|--------|--------------|
| **Radiometric Th anomaly** | Airborne gamma-ray | 0.25 (REE proxy) |
| **Radiometric U anomaly** | Airborne gamma-ray | 0.15 |
| **Magnetic low anomaly** | Aeromagnetic survey | 0.20 (carbonatite signature) |
| **Gravity high** | Gravity survey | 0.15 (dense intrusion) |
| **Lithology (alkaline rocks)** | Geological map | 0.30 |
| **Stream sediment REE** | Geochemistry surveys | 0.20 |
| **Proximity to known deposits** | GSI mineral occurrence DB | 0.10 |

### 2.3 Adaptive Weighting Strategy

If high-value layers unavailable, **renormalize** minimal scenario weights to sum = 1.0:

```
Normalized weight_i = (original weight_i) / (sum of available weights)
```

Example: If only minimal layers available (sum = 0.65):
- ASTER carbonate: 0.20 / 0.65 = 0.308
- Lineaments: 0.15 / 0.65 = 0.231
- Etc.

**This makes the demo viable even with worst-case data access.**

---

## 3. Machine Learning Architecture

### 3.1 Training Data Strategy

**Positive Samples:**
- Known REE occurrences from GSI literature
- Target: 50-200 points (realistic for Karnataka)
- If <50 available → skip ML, use MCE-only

**Negative Samples:**
- Random background points in non-prospective areas
- Ratio: 5:1 negative:positive (standard for imbalanced data)
- Spatial constraint: >5 km from any known occurrence

### 3.2 Model Selection

**Primary:** Random Forest Classifier
- n_estimators=200
- max_depth=20
- min_samples_split=10
- class_weight='balanced' (handles imbalance)

**Why Random Forest?**
- Robust to overfitting with small training sets
- Provides feature importance (critical for interpretation)
- No assumption of linear relationships
- Industry standard in mineral prospectivity

**Alternatives considered:**
- SVM: Good with small data but less interpretable
- Neural networks: Need >1000 samples to be reliable
- Gradient boosting: Similar to RF but more prone to overfitting

### 3.3 Validation Strategy (CRITICAL)

**Problem:** Spatial autocorrelation violates standard cross-validation assumptions.

**Solution:** Spatial K-Fold Cross-Validation
- Divide study area into geographic blocks (e.g., 10km x 10km)
- Each fold uses different geographic regions for train/test
- Prevents information leakage from nearby points

```python
from sklearn.model_selection import KFold
from scipy.spatial import distance_matrix

def spatial_kfold(X, coords, n_splits=5, buffer_km=10):
    # Implementation ensures train/test points are >10km apart
    # Returns cross-validated metrics
    pass
```

**Metrics:**
- ROC-AUC (target: >0.75)
- Precision-Recall curve (better for imbalanced data)
- Feature importance plot
- Confusion matrix at 0.5 threshold

### 3.4 Handling Data Imbalance

**Techniques:**
1. Class weights: `class_weight='balanced'` in RF
2. SMOTE (Synthetic Minority Oversampling): Generate synthetic positive examples
3. Ensemble voting: Combine multiple models trained on different negative sample sets

---

## 4. Spatial Processing Pipeline

### 4.1 Coordinate Reference System

**Primary CRS:** EPSG:32643 (WGS 84 / UTM Zone 43N)
- Standard for Karnataka
- Preserves distances and areas for spatial analysis
- All vector and raster data reprojected to this

**Secondary CRS:** EPSG:4326 (WGS 84 lat/lon)
- For web mapping output (Leaflet/Folium)
- Final deliverable converts to this for visualization

### 4.2 Resolution Strategy

**Analysis Resolution:** 100m x 100m grid cells
- Balances detail vs. processing speed
- Matches typical 1:50,000 geological map scale
- ~10,000 cells per 100 sq km

**Why 100m?**
- ASTER SWIR is 30m → resample to 100m (consistent)
- DEM is 30m → aggregate to 100m (reduce noise)
- Geophysical surveys are typically 100-500m spacing → 100m is appropriate

**Output Resolution:**
- Prospectivity maps: 100m for analysis, 30m for pretty visuals
- PDF maps: 300 DPI export
- Web tiles: Zoom levels 10-14

### 4.3 Data Processing Workflow

```
Raw Data
  ↓
Reproject to EPSG:32643
  ↓
Clip to AOI (study area extent)
  ↓
Resample to 100m grid
  ↓
Fill NoData (IDW interpolation for continuous, nearest-neighbor for categorical)
  ↓
Normalize to 0-1 range (min-max scaling)
  ↓
Stack into multi-band raster (one band per evidence layer)
  ↓
Convert to numpy array for ML
  ↓
Apply MCE weights
  ↓
Train Random Forest (if training data available)
  ↓
Ensemble prediction
  ↓
Export as GeoTIFF + web tiles
```

---

## 5. Output Specifications

### 5.1 Prospectivity Map

**Format:** GeoTIFF + PNG + Web Tiles

**Specifications:**
- Value range: 0.0 (no potential) to 1.0 (high potential)
- Color scheme: Viridis (yellow-green-blue) or custom (white-orange-red)
- Overlay: Known REE occurrences (red stars)
- Base layer: Hillshade DEM or Sentinel-2 true color
- Grid: UTM coordinates
- Scale bar + north arrow
- Legend with interpretation guide

**Classification:**
- Low: 0.0-0.3 (green)
- Moderate: 0.3-0.6 (yellow)
- High: 0.6-0.8 (orange)
- Very High: 0.8-1.0 (red)

### 5.2 Block Intelligence Report Structure

**25-40 pages, structured as:**

1. **Cover Page** (1 page)
   - Dhara Geo branding
   - Block name: "Karnataka REE Belt Prospectivity Study"
   - Date, version, classification (CONFIDENTIAL)

2. **Executive Summary** (1 page)
   - 3 bullet findings
   - Prospectivity verdict (GO/NO-GO recommendation)
   - Top target zone summary

3. **Introduction** (2 pages)
   - Study objective
   - Area of interest map
   - MCDR G-stage context (G4 → G3 transition)
   - Report structure overview

4. **Geological Setting** (3-4 pages)
   - Regional tectonic setting (Dharwar Craton)
   - Karnataka belt summary
   - Target mineral system: Carbonatite-hosted REE
   - Global analogs (Bayan Obo, Mountain Pass)

5. **Data Sources & Quality** (2-3 pages)
   - Table of datasets (source, resolution, date, limitations)
   - Data coverage map
   - Quality assessment (what's missing, what assumptions were made)

6. **Methodology** (4-5 pages)
   - MCE approach (AHP weight table)
   - Random Forest model description
   - Validation metrics (ROC curve, confusion matrix)
   - Spatial cross-validation explanation

7. **Evidence Layer Analysis** (6-8 pages)
   - One map per evidence layer (8-12 total)
   - 2x2 or 3x3 small multiples layout
   - Brief interpretation of each layer

8. **Prospectivity Results** (4-5 pages)
   - Full-page prospectivity map
   - Feature importance chart (what drove the model?)
   - Uncertainty map (where is model confidence low?)
   - Comparison: MCE-only vs. RF vs. Ensemble

9. **Target Zones** (3-4 pages)
   - Table: Top 5 target zones with:
     - Zone ID, centroid coordinates (lat/lon + UTM)
     - Prospectivity score
     - Area (sq km)
     - Evidence summary (which layers are anomalous?)
     - Access notes (roads, towns nearby)
     - Recommended follow-up (soil sampling, geophysics, drilling)
   - Zoom-in maps of each target zone

10. **MCDR Compliance** (2 pages)
    - How this study maps to MCDR 2017 Form B requirements
    - G4 → G3 data checklist (what's met, what's outstanding)
    - Cost estimate to advance to G3 (next work program)

11. **Limitations & Uncertainties** (1-2 pages)
    - Data gaps (what we didn't have)
    - Model assumptions (where could we be wrong?)
    - What field verification would resolve
    - Confidence intervals on predictions

12. **Recommendations** (1 page)
    - Priority 1 target (drill-ready if more data acquired)
    - Priority 2-3 targets (need ground validation)
    - Suggested next work program:
      - Detailed geological mapping (1:10,000)
      - Soil geochemistry survey
      - Ground magnetic/radiometric survey
      - Scout drilling (3-5 holes)
    - Budget estimate: ₹X lakhs for next phase

13. **References** (1 page)
    - All data sources cited
    - Academic papers on Karnataka geology
    - Methodology references (Carranza, etc.)

14. **Appendices**
    - A: Raw Data Inventory (CSV export)
    - B: Processing Parameters (Python script summary)
    - C: AHP Pairwise Comparison Matrix
    - D: Full Training Data Coordinates

### 5.3 Interactive Web Viewer (Stretch Goal)

**Tech Stack:**
- Folium (Python) or Leaflet.js (JavaScript)
- Hosted on GitHub Pages or Vercel (free)
- Base layer: OpenStreetMap or Mapbox

**Features:**
- Pan/zoom map of Karnataka belt
- Toggle layers on/off (DEM, geology, prospectivity, etc.)
- Click on a point → show evidence layer values
- Hover over target zones → popup with details
- Download button for PDF report

**Why this matters:**
- Demonstrates technical capability beyond static reports
- Allows prospects to explore their own blocks interactively
- Easy to share (just a URL)
- Low cost to deploy (<1 day work)

---

## 6. Software Stack (Final Decision)

### 6.1 Core Analysis

| Task | Tool | Rationale |
|------|------|-----------|
| Geospatial processing | GeoPandas + Rasterio | Industry standard, well-documented |
| Raster calculations | NumPy + Xarray | Fast array operations |
| ML modeling | scikit-learn | Proven, interpretable, sufficient for this scale |
| Visualization | Matplotlib + Plotly | Static reports + interactive |
| Web mapping | Folium | Easy Python integration |

### 6.2 Optional Tools

| Tool | Use Case | Decision |
|------|----------|----------|
| QGIS | Manual QC, cartographic polish | Use for final map layouts |
| Google Earth Engine | Cloud processing of Sentinel/ASTER | Use if large area (>50,000 sq km) |
| PyTorch/TensorFlow | Deep learning | Overkill for this demo, future work |

### 6.3 Report Generation

**Primary:** Quarto (modern, supports Python notebooks)

**Workflow:**
```bash
# Convert notebook to markdown
jupyter nbconvert --to markdown 06_report_generation.ipynb

# Render to PDF with Quarto
quarto render report.qmd --to pdf
```

**Fallback:** Use gstack `/make-pdf` skill

---

## 7. Risk Mitigation Strategy

### 7.1 Data Access Failure Modes

| Scenario | Probability | Mitigation |
|----------|-------------|-----------|
| AIKosh unavailable | HIGH | Already assumed unavailable |
| GSI maps not downloadable | MEDIUM | Use scanned maps from literature |
| No geophysical data | HIGH | Rely on ASTER-derived layers only |
| <50 known REE occurrences | MEDIUM | Use MCE-only approach, document limitation |
| All government data blocked | LOW | Use global datasets (OneGeology, USGS) |

**Minimum Viable Dataset:**
- SRTM DEM (30m) ✓ Always available
- ASTER imagery ✓ Always available
- Literature-derived mineral occurrences ✓ Can extract from papers

**With just these 3, we can build a demo.** Quality will be lower, but it proves methodology.

### 7.2 Technical Risk Mitigation

| Risk | Mitigation |
|------|-----------|
| RF model overfits | Spatial cross-validation, max_depth limit |
| Insufficient training data | Fall back to MCE-only |
| CRS mismatches | Validate CRS at every processing step |
| NoData handling errors | Explicit NoData masking before calculations |
| Code crashes on large rasters | Process in tiles if >5GB raster |

### 7.3 Timeline Risk Mitigation

**If running behind:**
1. Cut scope to MCE-only (skip ML)
2. Reduce AOI size to 5,000 sq km
3. Skip interactive web viewer (PDF report only)
4. Use pre-written notebook templates (already created)

**Minimum viable demo:** Prospectivity map + 10-page summary report (can be done in 2 weeks if desperate)

---

## 8. Success Criteria

### 8.1 Technical Success

- [ ] Prospectivity map generated with scores 0.0-1.0
- [ ] At least 5 evidence layers integrated
- [ ] Model validation metrics documented (ROC-AUC if ML used)
- [ ] Top 5 target zones identified with coordinates
- [ ] Report: 25+ pages, professional formatting

### 8.2 Commercial Success (POC Sales Asset)

- [ ] Map is visually compelling (can show in first 30 seconds of pitch)
- [ ] Methodology is defensible to geologists
- [ ] Demonstrates differentiated capability vs. traditional consulting
- [ ] Shows clear value-add of proprietary data (by highlighting what's missing in public data)
- [ ] Can be adapted to any block in Karnataka in <2 weeks

### 8.3 Academic Success (Dissertation Foundation)

- [ ] Methodology follows peer-reviewed best practices
- [ ] All assumptions documented
- [ ] Reproducible (scripts + data sources listed)
- [ ] Novel contribution: First published prospectivity map for Karnataka REE?
- [ ] Suitable for journal submission (e.g., Ore Geology Reviews, Natural Resources Research)

---

## 9. Timeline (Revised)

| Week | Milestone | Deliverable |
|------|-----------|-------------|
| 1 | Setup + Data acquisition start | Environment ready, ASTER/SRTM downloaded |
| 2 | Data acquisition complete | All available data inventoried |
| 3 | Preprocessing complete | All layers in EPSG:32643, 100m grid |
| 4 | Feature engineering + MCE | MCE prospectivity map v1 |
| 5 | ML modeling | RF model trained, validated |
| 6 | Ensemble + target zones | Final prospectivity map |
| 7 | Report writing | Draft report complete |
| 8 | Polish + review | Final PDF + web viewer |
| 9 | Buffer week | Contingency for delays |

**Total: 9 weeks (63 days) pessimistic, 6 weeks (42 days) optimistic**

---

## 10. Next Immediate Actions

**This Week (May 16-23):**
1. Install Python dependencies (`pip install -r requirements.txt`)
2. Register USGS EarthExplorer + Copernicus accounts
3. Download SRTM DEM for Karnataka AOI
4. Download 3-5 cloud-free ASTER scenes
5. Test Bhukosh/GSI portal access
6. Extract 20-30 known REE occurrence coordinates from literature (Google Scholar)

**Next Week:**
1. Begin preprocessing notebook (02)
2. Reproject all data to EPSG:32643
3. Create AOI shapefile
4. Clip all datasets to AOI

---

## 11. Open Questions / Decisions Needed

1. **Primary audience:** Is first demo for private explorers, state government, or VCs? (Affects tone of report)
2. **Branding:** Should report use "Dhara Geo" branding or be generic/white-label?
3. **Code quality:** Quick prototype or production-grade with tests? (Affects timeline)
4. **Public vs. private:** Can we publish the methodology/code, or is it proprietary? (Affects dissertation)
5. **Next mineral system:** After REE demo, do we build lithium, chromite, or gold next?

---

**Status:** Ready to begin implementation.  
**Next document:** `research/03_ree_geology_primer.md` (Karnataka-specific geological background)
