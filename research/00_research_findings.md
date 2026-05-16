# Karnataka Demo - Research Findings & Technical Validation

**Date:** May 16, 2026  
**Purpose:** Validate technical approach, data sources, and tech stack before implementation

---

## 1. DATA SOURCE REALITY CHECK

### 1.1 AIKosh (IBM Geoportal)
**Status:** Portal inaccessible during testing (aikosh.ibm.gov.in connection failed)

**Questions to resolve:**
- Is AIKosh still operational in 2026?
- What is the actual data download process? (Account required? Approval process?)
- Data format and quality reality vs. documentation
- Update frequency and coverage for Karnataka belt

**Alternatives if AIKosh unavailable:**
- GSI published maps and reports (gsi.gov.in)
- Bhuvan ISRO portal (bhuvan.nrsc.gov.in)
- USGS EarthExplorer (ASTER, SRTM)
- Copernicus Open Access Hub (Sentinel-2)
- OpenStreetMap for base layers

### 1.2 Critical Data Gaps to Address
From the original plan, these 11 datasets were assumed available:
1. GSI Geological Map (1:50,000)
2. Aeromagnetic Survey Data
3. Radiometric Survey Data
4. Borehole / Drill Core Data
5. Stream Sediment Geochemistry
6. Rock Geochemistry
7. Gravity Survey Data
8. Lineament Map
9. Mineral Occurrence Database
10. Remote Sensing / Land Use
11. Topographic Data (DEM)

**Reality check needed:**
- Which of these are actually downloadable without special permissions?
- What is the actual resolution and coverage?
- Are there more recent surveys than what's in the original plan?

---

## 2. TECH STACK EVALUATION

### 2.1 Original Plan Stack
- QGIS 3.34 LTS
- Python 3.11+ (we have 3.14 ✓)
- numpy, pandas, geopandas
- rasterio, shapely, fiona
- scikit-learn (Random Forest)
- matplotlib, seaborn
- reportlab/fpdf2

### 2.2 Modern Alternatives to Consider (2024-2026)

**Geospatial ML:**
- PyTorch Geometric / TensorFlow for spatial deep learning vs. sklearn
- GDAL 3.x latest features
- Google Earth Engine Python API (for cloud processing of Sentinel/ASTER)
- Rasterio vs. xarray for raster handling
- DuckDB with spatial extension for large geospatial queries

**Prospectivity Modeling:**
- Traditional: Fuzzy logic, Weights of Evidence, Random Forest (as planned)
- Modern: Deep learning (CNNs for spatial patterns), ensemble methods
- Hybrid: Physics-informed neural networks for geological constraints

**Visualization:**
- Plotly/Dash for interactive maps vs. static matplotlib
- Kepler.gl for browser-based exploration
- deck.gl for 3D visualization

**Report Generation:**
- Quarto (modern successor to R Markdown, supports Python)
- Typst (modern LaTeX alternative)
- Pandoc with custom templates
- make-pdf skill (available in gstack)

### 2.3 Recommended Stack (Post-Research)
**TBD after validation**

---

## 3. MINERAL PROSPECTIVITY METHODOLOGY

### 3.1 Traditional Approaches
- **Multi-Criteria Evaluation (MCE):** Weight-based overlay of evidence layers
- **Weights of Evidence (WofE):** Bayesian probability approach
- **Fuzzy Logic:** Handle uncertainty in geological data
- **AHP (Analytical Hierarchy Process):** Pairwise comparison for weights

### 3.2 Machine Learning Approaches
- **Random Forest:** Good interpretability, handles non-linear relationships
- **Support Vector Machines:** Works with limited training data
- **Neural Networks:** Capture complex spatial patterns but less interpretable
- **Ensemble methods:** Combine multiple models for robustness

### 3.3 Current Best Practice (Literature Review Needed)
**Questions:**
- What are leading exploration companies using in 2024-2026?
- Published papers on Indian REE prospectivity?
- Benchmark against TerraStrata, KoBold, TerraAI approaches (mentioned in root memos)

### 3.4 Validation Metrics
- ROC-AUC score (target >0.80 per original plan)
- Precision-Recall curves (better for imbalanced data)
- Spatial cross-validation (critical - avoid spatial autocorrelation bias)
- Feature importance interpretation

---

## 4. REE EXPLORATION SPECIFICS

### 4.1 Target Mineral Systems in Karnataka
From original plan:
1. **Carbonatite-hosted REE** (Ambadongar-type in north Karnataka)
2. **Placer REE deposits** (monazite-bearing beach sands, coastal belt)
3. **Pegmatite-hosted lithium** (Nellore Schist Belt, AP side)
4. **Chromite + PGE** (Nuggihalli Schist Belt, Hassan district)

**Recommendation:** Focus on carbonatite-hosted REE as highest strategic value

### 4.2 Geological Indicators for Carbonatite-Hosted REE
**Primary evidence:**
- Alkaline intrusive complexes (syenites, carbonatites)
- Thorium anomalies in radiometrics (Th co-occurs with REE)
- Low magnetic signature (carbonatites are typically non-magnetic)
- Gravity highs (dense intrusive bodies)
- Structural controls (deep-reaching faults, lineaments)

**Secondary evidence:**
- ASTER carbonate ratio (Band 7/8)
- Clay alteration halos (Band 5/8)
- Stream sediment REE geochemistry anomalies
- Proximity to known occurrences

### 4.3 Karnataka-Specific Geology (Needs Deep Dive)
**Literature to review:**
- GSI bulletins on Karnataka REE occurrences
- Academic papers on Dharwar Craton metallogenesis
- Comparison to global carbonatite REE deposits (Bayan Obo, Mountain Pass)

---

## 5. DEMO OUTPUT REQUIREMENTS

### 5.1 Minimum Viable Demo
1. **One prospectivity map** - heat map showing REE probability for selected AOI
2. **Evidence layers visual** - show what data went into the model
3. **Top 5 target zones** - coordinates, scores, justification
4. **Validation metrics** - prove the model isn't garbage

### 5.2 Full Block Intelligence Report (25-40 pages)
Structure from original plan:
- Executive Summary
- Geological Setting
- Data Sources
- Methodology (MCE + ML)
- Results (maps, charts)
- Target Zones
- MCDR Compliance Summary
- Limitations
- Recommendations

### 5.3 Interactive Demo (Stretch Goal)
- Folium/Leaflet.js web viewer
- Allow clicking on blocks to see prospectivity
- Not needed for first POC but powerful for demos

---

## 6. REVISED TIMELINE ESTIMATE

Original plan: 45 days (6 phases)

**Realistic estimate after research:**
- **Phase 0 - Research & Setup:** 5-7 days (we're here)
- **Phase 1 - Data Acquisition:** 7-14 days (depends on access barriers)
- **Phase 2 - Preprocessing:** 7-10 days
- **Phase 3 - Feature Engineering:** 5-7 days
- **Phase 4 - ML Modeling:** 5-10 days
- **Phase 5 - Output Generation:** 7-10 days
- **Phase 6 - Demo Packaging:** 3-5 days

**Total:** 39-63 days (roughly 6-9 weeks)

**Critical path:** Data acquisition access/quality

---

## 7. IMMEDIATE NEXT STEPS

1. **Validate data access:**
   - Test GSI portal downloads
   - Try Bhuvan registration and data download
   - Set up USGS EarthExplorer account
   - Document actual download process

2. **Literature review:**
   - Find 3-5 recent papers on REE prospectivity mapping
   - Review TerraStrata/KoBold methodology (from root memos)
   - Understand Karnataka geology better

3. **Tech stack decision:**
   - Test installation of core packages
   - Decide on QGIS vs. pure Python workflow
   - Choose report generation tool

4. **Create revised build plan:**
   - Update phases based on data reality
   - Set realistic milestones
   - Document assumptions and risks

---

## 8. RISK REGISTER (UPDATED)

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| AIKosh data unavailable | HIGH | HIGH | Pre-identify alternative sources (USGS, Bhuvan, GSI reports) |
| Insufficient training data for ML | MEDIUM | MEDIUM | Fall back to MCE-only approach |
| Data quality too poor | MEDIUM | HIGH | Use data quality as a finding in the report (demonstrates value-add) |
| Takes >60 days | MEDIUM | MEDIUM | Define MVP scope - prospectivity map alone is sufficient |
| No real REE occurrences in public data | LOW | HIGH | Synthetic demo using known global analogs |

---

## 9. OPEN QUESTIONS

1. Should we build this as a general framework (reusable for any mineral system) or Karnataka-REE-specific?
2. What level of code quality? (Quick prototype vs. production-ready vs. dissertation-grade)
3. Do we need version control from day 1? (GitHub private repo recommended in original plan)
4. Who is the primary audience for the first demo? (Influences output format)

---

**Next document:** `01_revised_technical_approach.md` (after research validation)
