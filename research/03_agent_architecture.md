# Dhara Geo - Agent Architecture Vision

**Date:** May 16, 2026  
**Purpose:** Design document for autonomous exploration intelligence agents

---

## Executive Summary

The Karnataka REE demo is not just a one-off analysis. It is the **training ground for autonomous geologist agents** that will eventually execute the entire exploration workflow without human intervention.

**Vision:** By 2027, a Dhara agent can evaluate any critical mineral block in India in <24 hours, producing the same quality output that takes a human geologist 3-6 months.

---

## 1. The Agent Platform (2027 Vision)

### 1.1 Three Core Agents

**Data Scout Agent**
- **Role:** Find, assess, and acquire all available geoscience data for a target area
- **Skills:**
  - `/scout-india-data-sources` - knows every Indian geoportal (Bhukosh, Bhuvan, AIKosh, state portals)
  - `/assess-data-quality` - checks resolution, coverage, vintage, formats
  - `/identify-data-gaps` - recommends what proprietary data to acquire
  - `/download-public-datasets` - automates USGS, Copernicus, GSI downloads
- **Decision-making:**
  - "Radiometric data is 1995 vintage → flag as low priority"
  - "This block has no geological map → recommend hiring local surveyor"
  - "Sentinel-2 has 80% cloud cover → try ASTER archive instead"

**Geologist Agent**
- **Role:** Execute the exploration workflow from data to prospectivity map
- **Skills:**
  - `/preprocess-geospatial-data` - reproject, clip, normalize, stack
  - `/select-evidence-layers` - knows which layers matter for which mineral system
  - `/choose-methodology` - MCE vs. ML vs. ensemble based on data availability
  - `/validate-model` - spatial cross-validation, interpret feature importance
  - `/identify-target-zones` - rank anomalies, filter false positives
- **Decision-making:**
  - "Only 23 known REE occurrences → use MCE-only, skip Random Forest"
  - "Aeromagnetic data has edge artifacts → exclude from western 30% of AOI"
  - "This Th anomaly overlaps alkaline intrusion → high confidence REE target"
  - "This anomaly is near known iron ore deposit → likely false positive"

**Strategist Agent**
- **Role:** Make go/no-go decisions, design field programs, estimate costs
- **Skills:**
  - `/rank-blocks` - compare prospectivity across multiple blocks
  - `/recommend-next-steps` - soil sampling vs. geophysics vs. drill
  - `/estimate-g-stage-cost` - G4→G3→G2 work program budgets
  - `/generate-decision-memo` - executive summary for sponsors
  - `/mcdr-compliance-check` - ensure recommendations meet regulatory requirements
- **Decision-making:**
  - "Block A has 3 Tier-1 targets → recommend scout drilling (₹40L budget)"
  - "Block B has weak signals → recommend soil sampling first (₹8L budget)"
  - "Block C is low prospectivity → recommend dropping"

### 1.2 How They Work Together

```
User: "Evaluate Block XYZ for REE potential"
  ↓
Data Scout Agent:
  - Searches Bhukosh, Bhuvan, USGS for Block XYZ data
  - Downloads DEM, ASTER, Sentinel-2, geological map
  - Reports: "No radiometric data available. Geological map is 1975 vintage."
  ↓
Geologist Agent:
  - Receives data inventory from Scout
  - Decides: "Use ASTER-derived evidence layers + DEM lineaments"
  - Builds MCE model (skips ML due to <30 training points)
  - Generates prospectivity map
  - Reports: "2 high-priority targets identified (score >0.75)"
  ↓
Strategist Agent:
  - Reviews prospectivity map
  - Checks target accessibility (roads, settlements)
  - Recommends: "Target 1: soil sampling grid (₹6L). Target 2: ground magnetics (₹12L)."
  - Generates 15-page decision memo
  ↓
Output: PDF report + interactive map delivered in 6 hours
```

---

## 2. The Workflow Skills (The Moat)

### 2.1 Mineral System Skills

Each mineral system gets its own specialized workflow:

**`/explore-ree-carbonatite`** (Karnataka demo builds this)
- Evidence layers: Th/U radiometrics, low magnetics, alkaline lithology, carbonate alteration
- Weights: Th=0.25, Lithology=0.20, Magnetics=0.15, etc.
- Validation: Check for proximity to known carbonatite complexes
- False positive filters: Iron ore deposits (also low mag), granite plutons (also high Th)

**`/explore-lithium-pegmatite`** (Future)
- Evidence layers: Li in stream sediments, pegmatite belts, Ta/Nb anomalies, proximity to granites
- Weights: Geochemistry=0.30, Lithology=0.25, Structure=0.20
- Validation: Check for historical mica/beryl mining

**`/explore-chromite-layered-intrusion`** (Future)
- Evidence layers: Mafic-ultramafic complexes, magnetic highs, Cr geochemistry
- Weights: Lithology=0.40, Magnetics=0.30, Geochemistry=0.20

### 2.2 Geographic Skills

**`/acquire-india-karnataka-data`**
- Knows Karnataka-specific sources (Bhoomi land records, Karnataka Geological Department)
- State portal quirks (Karnataka requires physical visit to GSI Bangalore for some maps)
- Local geological survey reports

**`/acquire-india-rajasthan-data`** (Future)
- Different data landscape (better radiometric coverage, worse DEM)

### 2.3 Methodological Skills

**`/choose-prospectivity-method`**
- Decision tree:
  ```
  IF training_points < 50:
      USE MCE with expert weights
  ELIF training_points < 200:
      USE MCE + RF ensemble
  ELSE:
      USE RF + Gradient Boosting ensemble
  
  IF geophysical_data available:
      WEIGHT geophysics higher (0.6)
  ELSE:
      WEIGHT remote sensing higher (0.6)
  ```

**`/validate-geospatial-model`**
- Always: Spatial cross-validation (not standard k-fold)
- Check: ROC-AUC, precision-recall, feature importance
- Interpret: Does feature importance match geological theory?
- Flag: If top feature is something weird (e.g., distance to roads), model is broken

### 2.4 Output Skills

**`/generate-block-intelligence-report`**
- Template: 25-40 page PDF (structure from revised technical approach)
- Adapts: If no ML used, skip ML methodology section
- Includes: Uncertainty quantification (where is model confidence low?)

**`/generate-mcdr-form`**
- Auto-fills MCDR 2017 Form B fields from prospectivity analysis
- Flags: Which G-stage requirements are met vs. outstanding

---

## 3. How Karnataka Demo Builds Agent v1.0

### 3.1 What We're Doing Manually (Week 1-9)

**Phase 1: Data Acquisition**
- Manually search USGS, Copernicus, Bhukosh
- Document every decision: "Tried AIKosh → failed. Tried Bhukosh → found XYZ."
- **Agent training data:** Decision tree for data source fallbacks

**Phase 2: Preprocessing**
- Manually reproject, clip, normalize
- Document issues: "ASTER Band 8 had NoData in NE corner → filled with IDW"
- **Agent training data:** Error handling workflows

**Phase 3: Feature Engineering**
- Manually select evidence layers
- Document reasoning: "Used Th/U ratio (not just Th) because carbonatites have Th/U > 3"
- **Agent training data:** Geological reasoning rules

**Phase 4: ML Modeling**
- Manually choose Random Forest, tune hyperparameters
- Document why: "SVM failed (non-separable), Gradient Boost overfit, RF worked"
- **Agent training data:** Model selection heuristics

**Phase 5: Validation**
- Manually interpret feature importance
- Document surprises: "Lineament density was #1 feature, expected Th to be #1"
- **Agent training data:** Interpretation rules

**Phase 6: Reporting**
- Manually write geological narrative
- Document what worked: "Explain carbonatite geology before showing results"
- **Agent training data:** Report generation templates

### 3.2 From Manual to Automated (2026-2027 Roadmap)

**Q2 2026 (Now):** Karnataka demo - fully manual, document everything  
**Q3 2026:** Codify data acquisition into `/scout-karnataka-data` skill  
**Q4 2026:** Codify full REE workflow into `/explore-ree-carbonatite` skill  
**Q1 2027:** Agent can run Karnataka workflow autonomously (human reviews output)  
**Q2 2027:** Agent trained on 10 blocks → generalizes to new blocks  
**Q3 2027:** Agent platform launch (user uploads block polygon → agent delivers report)  

---

## 4. The Investor Pitch (Agent-First Framing)

### 4.1 The Problem (Size the Market)

**India needs to screen 10,000+ blocks for critical minerals by 2030.**

Traditional approach:
- 1 geologist analyzes 1 block in 6 months
- 10,000 blocks ÷ 2 geologists/year = 5,000 years
- **Mathematically impossible.**

### 4.2 Why Existing "AI for Mining" Fails

**Traditional ML approach:**
- Build a model on one block
- Model doesn't generalize (different geology, different data)
- Need to retrain for every block
- Still requires expert geologist in the loop

**Examples:**
- KoBold: Works in Africa, doesn't transfer to India (different geology, data landscape)
- TerraAI: Requires high-quality geophysical data (India has gaps)

### 4.3 Dhara's Differentiation: Autonomous Agents

**We're not building models. We're building geologist agents.**

**What makes an agent different from a model?**

| Traditional ML | Dhara Agents |
|----------------|--------------|
| Fixed pipeline | Adaptive workflow |
| Needs uniform data | Handles missing data |
| Outputs numbers | Outputs decisions + reasoning |
| Requires expert to interpret | Explains its own reasoning |
| Trained once | Learns from every block |

**Example:**
- Traditional: "Prospectivity score = 0.73" (what does that mean?)
- Dhara Agent: "High prospectivity (0.73) driven by Th anomaly + alkaline lithology. Recommend soil sampling grid 500m × 500m. Budget: ₹8L. Timeline: 6 weeks. Risk: No road access, will need helicopter."

### 4.4 The Moat: Workflow Skills, Not Data

**Why this is defensible:**

1. **Compound learning:** Every block analyzed improves the agent
   - Block 1: Agent needs 80% human guidance
   - Block 10: Agent needs 20% human guidance
   - Block 100: Agent is fully autonomous

2. **India-specific workflows:** 
   - MCDR compliance (global competitors don't know this)
   - Data source navigation (Bhukosh, Bhoomi, state portals)
   - Geological context (Dharwar Craton, Aravalli, etc.)

3. **Mineral system expertise:**
   - REE in carbonatites (Karnataka)
   - Lithium in pegmatites (Rajasthan)
   - Chromite in layered intrusions (Odisha)
   - Each system = specialized agent skill

4. **Regulatory integration:**
   - Auto-generate MCDR forms
   - G-stage progression logic built-in
   - State-specific compliance (Karnataka vs. Rajasthan rules differ)

**Competitors can copy our models. They can't copy 100 validated workflows.**

### 4.5 Business Model (Platform, Not Consulting)

**Phase 1 (2026):** Consulting with agent assistance
- We run the agents, deliver reports
- Pricing: ₹15-30L per block (traditional: ₹50L+)
- Margin: High (agent does 80% of work)

**Phase 2 (2027):** Self-service platform
- Customer uploads block polygon
- Agent delivers report in 24 hours
- Pricing: ₹5-10L per block (90% margin)
- Scalability: 1000 blocks/year with 3-person team

**Phase 3 (2028):** Data network effects
- Agents learn from every analysis
- Proprietary dataset builds (learned patterns)
- Licensing to exploration companies (recurring revenue)

### 4.6 Karnataka Demo = Agent Training Curriculum

**What we're actually building:**

NOT: "A prospectivity map for Karnataka REE"  
YES: "The training curriculum for the REE-carbonatite exploration agent"

**The demo deliverables become:**
1. **Agent Skill v1.0:** `/explore-ree-carbonatite`
2. **Decision tree:** Documented reasoning at every step
3. **Validation dataset:** Karnataka becomes the benchmark
4. **Error handling:** Every bug we hit = agent learns to avoid it

**Investor narrative:**
- "We're spending 9 weeks on Karnataka not because it takes 9 weeks"
- "But because we're documenting every decision a geologist makes"
- "So the agent can replicate it autonomously on Block #2, #3, #100"

---

## 5. Agent Architecture (Technical)

### 5.1 Skills Framework

Using gstack-style skill architecture:

```python
# /explore-ree-carbonatite/SKILL.md

DESCRIPTION:
Autonomous REE-carbonatite prospectivity analysis for Indian blocks.
Given a block polygon, executes full workflow from data acquisition 
to target ranking to field program recommendation.

INPUTS:
- block_polygon (GeoJSON)
- mineral_system (default: "REE-carbonatite")
- data_budget (default: "public-only" | "include-proprietary")

WORKFLOW:
1. Call /scout-india-data-sources (block_polygon)
2. Download available datasets
3. Run /preprocess-geospatial-data
4. Select evidence layers for REE-carbonatite
5. Call /choose-prospectivity-method (data_inventory)
6. Execute chosen method (MCE, RF, or ensemble)
7. Call /validate-geospatial-model
8. Identify target zones
9. Call /generate-block-intelligence-report
10. Return PDF + GeoPackage + decision memo

DECISION POINTS:
- If radiometric_data available: weight_Th = 0.25
- If radiometric_data missing: weight_ASTER_carbonate = 0.30
- If training_points < 50: use MCE-only
- If training_points >= 50: use ensemble

OUTPUTS:
- prospectivity_map.tif (GeoTIFF, 0-1 scale)
- target_zones.gpkg (GeoPackage, top 5 zones)
- block_intelligence_report.pdf (25-40 pages)
- decision_memo.md (1-page executive summary)
- confidence_map.tif (uncertainty quantification)
```

### 5.2 Agent Memory (Learnings Database)

**Structure:**
```sql
CREATE TABLE agent_learnings (
  id SERIAL PRIMARY KEY,
  block_id VARCHAR(100),
  mineral_system VARCHAR(50),
  decision_point VARCHAR(200),
  context TEXT,
  action_taken TEXT,
  outcome TEXT, -- "success" | "failure" | "uncertain"
  confidence FLOAT,
  created_at TIMESTAMP
);

-- Example entry
INSERT INTO agent_learnings VALUES (
  1,
  'karnataka_block_07',
  'REE-carbonatite',
  'choose_prospectivity_method',
  'training_points=23, geophysical_data=none, area=12000sqkm',
  'used MCE-only with ASTER-derived layers',
  'success (identified 2 known deposits in validation)',
  0.85,
  '2026-07-15'
);
```

**How agents learn:**
- Every decision is logged
- Outcomes tracked (did we find mineralization? did field program confirm prediction?)
- Future decisions query this database: "In similar situations, what worked?"

### 5.3 Agent Decision Tree (Simplified)

```
AGENT: /explore-ree-carbonatite

STEP 1: Assess data availability
  ├─ Has radiometric? → weight_geophysics = 0.6
  └─ No radiometric? → weight_remote_sensing = 0.6

STEP 2: Count training points
  ├─ <50 points → MCE-only
  ├─ 50-200 points → MCE + RF ensemble
  └─ >200 points → RF + GradientBoosting

STEP 3: Build evidence layers
  FOR EACH layer in [Th, U, magnetics, lithology, ASTER, lineaments]:
    IF layer available:
      preprocess()
      add_to_stack()
    ELSE:
      log_missing()
      use_proxy_layer()  # e.g., ASTER carbonate proxy for missing lithology

STEP 4: Validate model
  RUN spatial_cross_validation()
  IF roc_auc < 0.70:
    FLAG "Low confidence model"
    SUGGEST "Acquire more training data"
  ELSE:
    PROCEED

STEP 5: Interpret results
  CHECK feature_importance:
    IF top_feature in ["Th", "lithology", "ASTER_carbonate"]:
      GOOD (geologically sensible)
    ELSE:
      WARN "Model may be capturing spurious correlations"

STEP 6: Identify targets
  FIND zones where prospectivity > 0.75
  FILTER zones < 1 sq km (too small)
  RANK by prospectivity × confidence
  RETURN top 5

STEP 7: Recommend next steps
  FOR EACH target:
    IF confidence > 0.8 AND prospectivity > 0.85:
      RECOMMEND "Scout drilling"
    ELIF prospectivity > 0.70:
      RECOMMEND "Soil sampling + ground geophysics"
    ELSE:
      RECOMMEND "Desktop study + reconnaissance mapping"
```

---

## 6. Roadmap: Manual → Semi-Automated → Autonomous

### Phase 1: Manual (Q2 2026) - Karnataka Demo
**Human does:** Everything  
**Agent does:** Nothing (yet)  
**Output:** Workflow documentation + Agent Skill v0.1 (pseudocode)

### Phase 2: Semi-Automated (Q3 2026)
**Human does:** Data interpretation, methodology choice, report writing  
**Agent does:** Data acquisition, preprocessing, model execution  
**Output:** Agent can run technical workflows, human reviews/approves

### Phase 3: Agent-Assisted (Q4 2026)
**Human does:** Final review, strategic decisions  
**Agent does:** Full workflow, proposes recommendations  
**Output:** Agent delivers draft report, human edits and approves

### Phase 4: Autonomous (Q1 2027)
**Human does:** Spot-check validation (10% of blocks)  
**Agent does:** End-to-end workflow without intervention  
**Output:** Agent operates independently, human reviews exceptions only

### Phase 5: Platform (Q2 2027)
**Human does:** Customer success, agent training on new mineral systems  
**Agent does:** Customer-facing analysis (user uploads block → agent delivers)  
**Output:** Self-service platform, 100+ blocks/month capacity

---

## 7. Why This Wins

### 7.1 vs. Traditional Consulting
- **Speed:** Agent delivers in hours, not months
- **Cost:** ₹8L vs. ₹50L per block (traditional)
- **Scalability:** 1000 blocks/year with 3-person team

### 7.2 vs. KoBold/TerraAI (Global Players)
- **India specialization:** MCDR compliance, Indian data sources, local geology
- **Workflow moat:** They have models, we have decision-making agents
- **Regulatory edge:** Built-in G-stage logic, state-specific compliance

### 7.3 vs. Future Dhara Competitors
- **Compound learning:** Every block analyzed improves the agent
- **Network effects:** More blocks → better agent → more customers
- **First-mover:** Karnataka demo establishes benchmark ("validated against known deposits")

---

## 8. Karnataka Demo Checklist (Agent-Readiness)

For EVERY decision you make during the demo, document:

- [ ] **What decision?** (e.g., "Choose evidence layers")
- [ ] **What context?** (e.g., "No radiometric data available")
- [ ] **What options?** (e.g., "Use DEM-derived lineaments OR skip structural evidence")
- [ ] **What did you choose?** (e.g., "Used DEM lineaments")
- [ ] **Why?** (e.g., "Lineaments are structural conduits for REE fluids")
- [ ] **What was the outcome?** (e.g., "Lineaments ranked #2 in feature importance → good decision")

**Store in:** `research/04_agent_decision_log.md`

This decision log becomes the training data for the agent.

---

## 9. Investor Pitch Deck (Agent-First)

**Slide 1: Title**
Dhara Geo | Autonomous Exploration Intelligence for Indian Critical Minerals

**Slide 2: The Problem**
India needs 10,000 blocks screened by 2030. Traditional methods = 5,000 years.

**Slide 3: Why AI Alone Fails**
Models don't generalize. Every block is different data + geology. Needs human expert in loop.

**Slide 4: Dhara's Solution**
Autonomous geologist agents that adapt workflows to available data and make strategic decisions.

**Slide 5: How It Works (Architecture Diagram)**
Data Scout → Geologist Agent → Strategist Agent → Report delivered in 24 hours

**Slide 6: The Moat**
Workflow skills compound with every block. 100 validated workflows > 1 trained model.

**Slide 7: Karnataka Demo = Agent v1.0**
9 weeks building REE-carbonatite workflow. Agent can replicate on any Karnataka block.

**Slide 8: Roadmap**
Q2 2026: Manual | Q4 2026: Semi-auto | Q2 2027: Platform launch

**Slide 9: Business Model**
Phase 1: ₹15L/block | Phase 2: ₹5L/block self-service | Phase 3: Licensing

**Slide 10: Ask**
₹2Cr seed for 18 months runway → deliver platform + 20 validated blocks

---

## Next Steps

1. **Continue Karnataka demo as planned** (technical work unchanged)
2. **Add decision logging:** Document every choice in `research/04_agent_decision_log.md`
3. **Draft `/explore-ree-carbonatite` skill spec** as you work (pseudocode is fine)
4. **Prepare investor deck** using agent-first framing

**The work doesn't change. The narrative does.**

You're not building a map. You're building an agent.
