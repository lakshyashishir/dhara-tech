# Agent Decision Log - Karnataka REE Demo

**Purpose:** Document every decision made during the Karnataka demo to train future autonomous agents.

**How to use:** After each significant decision, add an entry below. This becomes the training data for `/explore-ree-carbonatite` agent skill.

---

## Decision Entry Template

```markdown
### [DATE] - [DECISION_ID]: [Short description]

**Context:**
- What was the situation?
- What data was available?
- What constraints existed?

**Options Considered:**
1. Option A: [description] → Pros: X, Cons: Y
2. Option B: [description] → Pros: X, Cons: Y
3. Option C: [description] → Pros: X, Cons: Y

**Decision Made:**
[What you chose]

**Reasoning:**
[Why you chose it - geological, technical, practical]

**Outcome:**
[To be filled after seeing results]
- Success? Failure? Partial?
- What would you do differently?
- Confidence in decision (0-1):

**Agent Rule:**
```pseudocode
IF [context_pattern]:
    THEN [action]
    BECAUSE [reasoning]
```
```

---

## Decisions Log

### 2026-05-16 - D001: Data Source Selection - AIKosh Unavailable

**Context:**
- Original plan assumed AIKosh (IBM geoportal) would provide 11 core datasets
- AIKosh URL unreachable during testing
- Need alternative sources for geophysical data

**Options Considered:**
1. Wait for AIKosh access (contact GSI/IBM) → Pros: Might get all data. Cons: Indefinite delay, may never get access
2. Fall back to USGS + Copernicus only → Pros: Always available. Cons: Missing geophysical data
3. Hybrid: Public remote sensing + literature-mined geophysics → Pros: Pragmatic. Cons: Incomplete coverage

**Decision Made:**
Hybrid approach - rely on USGS/Copernicus for primary data, extract geophysical data from published GSI reports/papers

**Reasoning:**
- AIKosh has been unreliable/restricted in past (per research)
- ASTER + SRTM are sufficient to build evidence layers (carbonate ratio, lineaments)
- Published GSI bulletins contain point measurements we can interpolate
- Demonstrates agent's ability to adapt to data scarcity

**Outcome:**
[TBD after data acquisition phase]

**Agent Rule:**
```pseudocode
IF primary_data_source unavailable:
    IDENTIFY alternative_sources (USGS, Copernicus, literature)
    IF sufficient_alternatives exist:
        PROCEED with alternative_sources
        FLAG data_quality_limitation in report
    ELSE:
        RECOMMEND acquiring proprietary data
        PROVIDE cost_estimate
```

---

### 2026-05-16 - D002: Grid Resolution Selection

**Context:**
- Source data at different resolutions: SRTM (30m), ASTER SWIR (30m), ASTER VNIR (15m), potential geophysics (100-500m)
- Need common grid for MCE overlay
- Tradeoff: finer = more detail, coarser = faster processing

**Options Considered:**
1. 30m grid (matches ASTER/SRTM) → Pros: Maximum detail. Cons: Large file sizes, slow processing
2. 100m grid → Pros: Balanced detail/speed, matches geophysical survey spacing. Cons: Some ASTER detail lost
3. 250m grid → Pros: Very fast. Cons: Too coarse for 1:50,000 scale output

**Decision Made:**
100m grid resolution

**Reasoning:**
- Geophysical surveys (if available) are typically 100-500m spacing → 100m preserves this
- 1:50,000 scale maps (GSI standard) → 100m pixels appropriate
- AOI is ~10,000-15,000 sq km → 100m grid = manageable file sizes
- Can always aggregate from 30m → 100m, but can't upsample 100m → 30m
- Academic literature (Carranza, Sun) uses 50-150m for regional prospectivity

**Outcome:**
[TBD after preprocessing]

**Agent Rule:**
```pseudocode
IF analyzing regional_scale (>1000 sq km):
    IF geophysical_data available:
        grid_resolution = geophysical_spacing (typically 100-200m)
    ELSE:
        grid_resolution = 100m (balance detail/performance)
ELSE IF analyzing local_scale (<100 sq km):
    grid_resolution = 30m (preserve ASTER detail)

RATIONALE: Match resolution to coarsest critical input data
```

---

### 2026-05-16 - D003: Coordinate Reference System

**Context:**
- Source data in mixed CRS: WGS84 (EPSG:4326), various UTM zones
- Karnataka spans UTM zones 43N and 44N
- Need consistent CRS for spatial analysis

**Options Considered:**
1. Keep WGS84 lat/lon → Pros: Universal. Cons: Distances/areas distorted, can't do accurate buffering
2. UTM 43N (EPSG:32643) → Pros: Covers most of Karnataka, preserves distances. Cons: Eastern edge has distortion
3. UTM 44N (EPSG:32644) → Pros: Covers AP side of belt. Cons: Western Karnataka distorted
4. India-specific projection → Pros: Optimized for all-India. Cons: Uncommon, less tool support

**Decision Made:**
EPSG:32643 (WGS 84 / UTM Zone 43N)

**Reasoning:**
- Karnataka's center is in UTM 43N
- Most published GSI maps use UTM 43N for this region
- Distortion in UTM 44N zone is <1% for Karnataka belt (acceptable)
- Industry standard for Indian geospatial analysis
- QGIS, GeoPandas, all tools support it natively

**Outcome:**
[TBD - will validate distortion in eastern AOI]

**Agent Rule:**
```pseudocode
FUNCTION select_crs(aoi_polygon):
    center_lon = aoi_polygon.centroid.x
    
    # Calculate UTM zone
    utm_zone = int((center_lon + 180) / 6) + 1
    
    # For India (northern hemisphere)
    epsg_code = 32600 + utm_zone  # WGS84 UTM northern
    
    RETURN epsg_code

# For Karnataka: center ≈ 76.5°E → Zone 43 → EPSG:32643
```

---

### [DATE] - D004: Evidence Layer Selection Strategy

**Context:**
[To be filled during feature engineering phase]

**Options Considered:**
[TBD]

**Decision Made:**
[TBD]

**Reasoning:**
[TBD]

**Outcome:**
[TBD]

**Agent Rule:**
```pseudocode
[TBD]
```

---

### [DATE] - D005: MCE vs. ML Decision

**Context:**
[To be filled after acquiring training data]

**Options Considered:**
[TBD]

**Decision Made:**
[TBD]

**Reasoning:**
[TBD]

**Outcome:**
[TBD]

**Agent Rule:**
```pseudocode
IF num_training_points < 50:
    USE mce_only
ELIF num_training_points < 200:
    USE mce_rf_ensemble
ELSE:
    USE rf_gbm_ensemble

CONFIDENCE_THRESHOLD:
- <50 points: low confidence, flag in report
- 50-100: moderate confidence
- >100: high confidence
```

---

## Decision Categories

**Data Acquisition:** D001-D010  
**Preprocessing:** D011-D020  
**Feature Engineering:** D021-D030  
**Modeling:** D031-D040  
**Validation:** D041-D050  
**Interpretation:** D051-D060  

---

## How This Feeds Agent Development

1. **Pattern Recognition:** Look for common decision patterns across blocks
2. **Rule Extraction:** Convert reasoning → IF/THEN rules
3. **Confidence Scoring:** Track which decisions had good outcomes
4. **Error Learning:** Document mistakes ("used X, should have used Y")

**Example of learned rule after 10 blocks:**

```pseudocode
# LEARNED FROM: Karnataka (D001), Rajasthan Block 3 (D089), Odisha Block 7 (D142)
PATTERN: Government geoportals often unreliable in India

RULE:
IF primary_data_source == "government_portal":
    SET backup_sources = ["USGS", "Copernicus", "literature"]
    TRY primary_source with timeout=30sec
    IF fails:
        FALLBACK to backup_sources[0]
        LOG "Primary source unavailable, using backup"
    DOCUMENT data_provenance in report

CONFIDENCE: 0.92 (successful in 11/12 cases)
```

---

## Instructions for Karnataka Demo

**As you work through each phase:**

1. Before making a decision, pause and think: "Would an agent face this choice?"
2. Document: Context, Options, Decision, Reasoning
3. After seeing outcome, update: "What worked? What didn't?"
4. Extract: What's the generalizable rule?

**Example situations to log:**
- Choosing which ASTER scene (cloud cover vs. date)
- Deciding whether to include a noisy evidence layer
- Picking hyperparameters for Random Forest
- Setting prospectivity threshold for "high priority" targets
- Filtering false positives (known iron deposits, etc.)

**By end of Karnataka demo, this log should have 30-50 entries.**

This becomes the curriculum for training `/explore-ree-carbonatite` agent.
