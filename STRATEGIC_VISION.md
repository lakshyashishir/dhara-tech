# Dhara Geo - Strategic Vision

**What we're building:** Autonomous exploration intelligence agents for Indian critical minerals

**What the Karnataka demo is:** The training curriculum for our first agent

---

## The Big Picture

### We're Not Building a Consulting Service

**Traditional narrative (weak):**  
"We use AI and ML to make prospectivity maps for mining companies"

**Dhara narrative (strong):**  
"We're building autonomous geologist agents that screen 100x faster than humans and compound learning with every block analyzed"

### Why This Matters to Investors

**Market size:**
- India needs 10,000+ blocks screened by 2030 for critical mineral self-reliance
- Current pace: ~50 blocks/year (mostly by GSI, with 6-12 month timelines)
- At current pace: Would take 200 years to screen all blocks
- **Our pace (2027):** 1000 blocks/year with 3-person team

**Competitive moat:**
- Not the data (commoditized)
- Not the models (anyone can run Random Forest)
- **The workflows** - decision-making agents that handle Indian geology + data landscape + regulatory context
- Every block analyzed makes agents smarter (compound learning)

**Defensibility:**
- KoBold, TerraAI work globally → don't have India-specific workflows (MCDR, Bhukosh, state portals, local geology)
- Traditional consultants can't scale (human bottleneck)
- Future Indian competitors start at zero while we have 100 validated workflows

---

## What the Karnataka Demo Actually Is

### Surface Level (What You Tell Prospects)
"Proof-of-concept: REE prospectivity map for Karnataka belt using public data + AI/ML"

### Real Purpose (What You Tell Investors)
"Building the training curriculum for `/explore-ree-carbonatite` agent skill - documenting every decision a geologist makes so the agent can replicate it autonomously"

### The Deliverables (Dual Use)

**For prospects (POC sales):**
1. 25-40 page Block Intelligence Report
2. Prospectivity heat map
3. Top 5 target zones with coordinates
4. Recommended field program + budget

**For the platform (Agent training):**
1. Agent Skill v1.0: `/explore-ree-carbonatite`
2. Decision log: 30-50 documented choices
3. Validation dataset: Known REE deposits in Karnataka
4. Error catalog: What doesn't work, what to avoid

**Both deliverables from the same 9 weeks of work.**

---

## The Three Agents (2027 Vision)

### 1. Data Scout Agent

**Role:** "Find me all available data for Block XYZ"

**Current state (2026):** You manually search Bhukosh, Bhuvan, USGS, Copernicus  
**Future state (2027):** Agent does it in 10 minutes

**Skills it needs:**
- `/scout-india-data-sources` - knows every portal, every quirk
- `/assess-data-quality` - checks vintage, resolution, coverage gaps
- `/identify-data-gaps` - "You're missing radiometric data, here's where to buy it"
- `/download-datasets` - automates USGS/Copernicus downloads

**What Karnataka demo teaches it:**
- AIKosh is unreliable → always have USGS fallback
- Bhuvan requires registration → automate with API
- GSI maps often only available as PDFs → OCR + georeferencing workflow

### 2. Geologist Agent

**Role:** "Turn this data into a prospectivity map"

**Current state (2026):** You manually preprocess, select evidence layers, run MCE/ML, validate  
**Future state (2027):** Agent executes full workflow, produces draft report

**Skills it needs:**
- `/preprocess-geospatial-data` - reproject, clip, normalize, stack
- `/select-evidence-layers` - knows which layers matter for which mineral system
- `/choose-methodology` - MCE vs. ML vs. ensemble based on data
- `/validate-model` - spatial CV, interpret feature importance
- `/identify-target-zones` - filter false positives

**What Karnataka demo teaches it:**
- If <50 training points → use MCE-only
- ASTER carbonate ratio (B7/B8) is strong proxy for carbonatite
- Lineaments from DEM are useful even without geophysics
- Iron ore deposits create false positives (low magnetics) → filter them out

### 3. Strategist Agent

**Role:** "Should we drill this block? What's the next step?"

**Current state (2026):** You write recommendations section of report manually  
**Future state (2027):** Agent provides go/no-go decision + field program + budget

**Skills it needs:**
- `/rank-blocks` - compare prospectivity across portfolio
- `/recommend-next-steps` - soil sampling vs. geophysics vs. drilling
- `/estimate-costs` - ₹8L for soil grid, ₹40L for scout drilling
- `/generate-decision-memo` - 1-page exec summary for sponsor
- `/mcdr-compliance-check` - meets G4→G3 requirements?

**What Karnataka demo teaches it:**
- Prospectivity >0.85 + confidence >0.8 → recommend drilling
- 0.70-0.85 → soil sampling + ground geophysics first
- <0.70 → desktop study only
- Check road access (no access → budget +30% for helicopter)

---

## How the Agents Learn (Compound Intelligence)

### Block 1 (Karnataka REE Demo)
- **Human:** Does everything manually, documents every decision
- **Agent:** Watches, learns the pattern
- **Outcome:** Agent Skill v0.1 (pseudocode)

### Block 2 (Next Karnataka block)
- **Human:** Sets up, reviews output
- **Agent:** Runs data acquisition + preprocessing autonomously
- **Outcome:** Agent does 40% of work

### Block 10 (Lithium in Rajasthan)
- **Human:** Provides mineral system expertise
- **Agent:** Adapts REE workflow to lithium (different evidence layers, same structure)
- **Outcome:** Agent does 70% of work

### Block 100 (Generic critical mineral block)
- **Human:** Spot-checks validation
- **Agent:** Full autonomous workflow, delivers report in 24 hours
- **Outcome:** Agent does 95% of work

### The Compound Effect

```
Block 1:  Human time = 320 hours, Agent time = 0 hours
Block 10: Human time = 120 hours, Agent time = 200 hours
Block 50: Human time = 40 hours,  Agent time = 280 hours
Block 100: Human time = 10 hours,  Agent time = 310 hours
```

**By Block 100:** 
- You deliver in 10 hours what took 320 hours for Block 1
- 32x productivity increase
- Pricing: Can charge ₹5L per block with 90% margin

---

## The Investor Pitch (1-Pager)

### The Problem
India needs 10,000 blocks screened by 2030. Traditional geologists take 6 months per block. Mathematically impossible.

### Existing Solutions Fail
- AI/ML companies (KoBold, TerraAI): Built for Africa/global, don't transfer to India (different geology, data, regulations)
- Traditional consultants: Can't scale (human bottleneck), expensive (₹50L+ per block)
- In-house teams (GSI, mining cos): Capacity-constrained, slow

### Dhara's Differentiation
**Autonomous exploration agents** that:
1. Adapt workflows to available data (no magnetics? use DEM-derived lineaments)
2. Make geological decisions (this anomaly is real, that one is false positive)
3. Compound learning (every block analyzed improves the agent)
4. India-specialized (MCDR compliance, Bhukosh navigation, Dharwar Craton geology)

### The Moat
Not data. Not models. **Validated workflows.**
- 100 agent skills (REE-carbonatite, lithium-pegmatite, chromite, etc.)
- Each skill = 30-50 decision rules learned from real blocks
- Competitors start at zero, we start with 100 validated workflows

### Business Model
- **2026 (Phase 1):** Agent-assisted consulting - ₹15L/block, 20 blocks = ₹3Cr revenue
- **2027 (Phase 2):** Self-service platform - ₹5L/block, 200 blocks = ₹10Cr revenue
- **2028 (Phase 3):** Agent licensing to exploration cos - ₹50L/year/company, 20 companies = ₹10Cr recurring

### Traction
- Karnataka REE demo (in progress) = Agent Skill v1.0
- 2 letters of intent from exploration companies (pending POC)
- Applied to PRISM 4.0 (₹30L grant for critical mineral tech)

### Ask
₹2Cr seed for 18 months:
- Build 5 agent skills (REE, lithium, chromite, copper, gold)
- Analyze 20 blocks (training data for agents)
- Launch platform Q2 2027
- Team: 1 geologist, 1 ML engineer, 1 agent developer

### Why Now
- India critical mineral policy (2023) → massive demand
- MCDR 2017 digitization → data becoming available
- AI agents proven in code (GitHub Copilot), now coming to geology

---

## Roadmap

### Q2 2026 (Now - Jul)
- ✅ Karnataka demo setup complete
- 🔄 Data acquisition + analysis (manual)
- 🔄 Document every decision → agent training data
- Output: Block Intelligence Report + Agent Skill v0.1 (pseudocode)

### Q3 2026 (Jul - Oct)
- Analyze 2nd Karnataka block (semi-automated)
- Codify `/explore-ree-carbonatite` skill (working code)
- Seed round raise (₹2Cr)
- Hire: 1 ML engineer, 1 agent developer

### Q4 2026 (Oct - Dec)
- Build 2nd mineral system: `/explore-lithium-pegmatite` (Rajasthan)
- Agent handles data acquisition + preprocessing autonomously
- Human reviews methodology + interprets results
- Analyze 5 total blocks (3 REE, 2 lithium)

### Q1 2027 (Jan - Mar)
- Agent platform MVP (web interface)
- User uploads block polygon → agent delivers report in 24 hours
- Beta test with 3 pilot customers
- Analyze 10 total blocks

### Q2 2027 (Apr - Jun)
- Platform launch
- 5 agent skills live (REE, lithium, chromite, copper, gold)
- Onboard first 10 paying customers
- Target: ₹50L ARR

### H2 2027 (Jul - Dec)
- Scale to 100 blocks analyzed
- Agents operating with 90% autonomy
- Enterprise contracts (mining companies, state govts)
- Series A raise (₹10Cr)

---

## What Makes This Credible

### Technical Credibility
- Methodology follows peer-reviewed best practices (Carranza, Sun, Rodriguez-Galiano)
- Not "black box AI" → hybrid MCE + ML with geological reasoning
- Spatial cross-validation (rigorous, not toy model)
- Every assumption documented, every limitation acknowledged

### Domain Credibility
- Founder: [Your background - geology/mining/AI]
- Advisors: [Senior GSI geologists, mining industry veterans]
- Academic partnership: [University for dissertation validation]

### Market Credibility
- India policy: Critical Mineral Mission 2023
- Demand: KABIL, Vedanta, Adani all exploring critical minerals
- Timing: MCDR 2017 making data digitally accessible
- Comp validation: KoBold raised $200M, TerraAI raised $10M for similar (global)

---

## Risk Mitigation

### Technical Risks

**"Agents won't work / AI overpromise"**
- Mitigation: Phase 1 is human-in-loop (proven consulting model)
- Agents add efficiency, not a requirement for revenue
- Karnataka demo proves methodology works without full autonomy

**"Data access blocked"**
- Mitigation: Built for public data (USGS, Copernicus always available)
- Proprietary data is upside, not dependency
- Karnataka demo assumes worst-case (no AIKosh, no GSI geophysics)

**"Models don't generalize"**
- Mitigation: Not relying on single model
- Agent workflows adapt to each block (different data → different approach)
- MCE fallback if ML fails

### Market Risks

**"Customers don't adopt"**
- Mitigation: Starting with consulting (proven demand)
- Platform is future upside, not current revenue dependency
- Letters of intent from 2 exploration companies

**"KoBold/TerraAI enter India"**
- Mitigation: India-specific workflows are moat
- MCDR compliance, local data sources, regulatory navigation
- First-mover advantage (100 blocks analyzed before they start)

### Execution Risks

**"Takes longer than 18 months"**
- Mitigation: MVP is agent-assisted consulting (achievable in 6 months)
- Platform is incremental feature, not binary outcome
- Revenue from consulting funds development

---

## The Narrative (How to Talk About This)

### To Prospects (Exploration Companies)
"We provide AI-assisted prospectivity mapping for Indian critical minerals. Our Karnataka REE demo shows we can identify high-priority targets from public data. We deliver Block Intelligence Reports in 6 weeks that traditionally take 6 months."

### To Investors
"We're building autonomous exploration agents that compound learning with every block analyzed. The Karnataka demo is our training curriculum for the first agent. By 2027, we'll screen blocks 100x faster than traditional methods with a self-service platform."

### To Advisors/VCs (Deep Dive)
"Think GitHub Copilot for mineral exploration. The agent watches expert geologists, learns decision patterns, automates workflows. The moat isn't data or models—it's 100 validated workflows for Indian mineral systems + regulatory context. First-mover in India while KoBold focuses on Africa."

### To Technical Audience
"Hybrid MCE + ML with spatial cross-validation. Agent architecture uses decision trees + memory database. Each block analyzed adds to training corpus. India-specific: MCDR compliance, Bhukosh navigation, Dharwar Craton geology built into agent skills."

---

## Success Metrics (18 Month Targets)

### Product
- ✅ 5 agent skills deployed (REE, lithium, chromite, copper, gold)
- ✅ Platform MVP live (block upload → report delivery)
- ✅ Agents operating at 70% autonomy (human reviews 30% of decisions)

### Revenue
- ✅ ₹3Cr revenue (20 blocks @ ₹15L avg)
- ✅ 10 paying customers
- ✅ 3 enterprise contracts (mining cos or state govts)

### Validation
- ✅ 100 blocks analyzed (training data for agents)
- ✅ 1 academic paper published (validates methodology)
- ✅ 1 field program recommendation validated (predicted target → drill hit)

### Team
- ✅ 5-person team (founder + geologist + ML engineer + agent dev + ops)
- ✅ 3 advisors (senior geologist, mining exec, AI researcher)

---

## Why This Wins

**Speed:** 24 hours vs. 6 months  
**Cost:** ₹5L vs. ₹50L per block  
**Scale:** 1000 blocks/year vs. 2 blocks/year  
**Quality:** Compound learning (gets better with every block)  
**Moat:** Validated workflows, not just data or models  
**Timing:** India critical mineral push + AI agent maturity  

**This is not a consulting business. It's an agent platform that starts with consulting.**

---

## Next Steps (This Week)

1. **Continue Karnataka demo** (technical work proceeds as planned)
2. **Log decisions** in `research/04_agent_decision_log.md` as you work
3. **Draft investor deck** using agent-first narrative above
4. **Reach out to 3 potential customers** with POC offer (validate demand)
5. **Apply to PRISM 4.0** (₹30L grant for critical mineral tech)

**The work doesn't change. The story you tell about it does.**

You're not building a map. You're training an agent.
