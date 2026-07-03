# NBA RM Workspace — Complete Flow

## 1. Problem Statement

**Context:** Retail banks segment customers (Mass, Mass Affluent, Affluent, Premium) each with 5-15 banking products. Relationship Managers (RMs) manage 200-400 customers each.

**Pain points:**
- RMs lack a unified view of customer financial behavior, product holdings, and risk profile
- RMs spend 30-40% of time manually gathering data across 4+ systems before each interaction
- Product recommendations are generic and rule-based, not personalized by ML
- RM conversations lack structured guidance (opening scripts, objection handling)
- No closed-loop tracking of whether recommendations convert to actual sales
- No AI-powered executive summary to quickly orient RMs before customer calls

**Solution:** NBA (Next Best Action) RM Workspace — a single-pane-of-glass web app that: (1) generates ML-based product propensity scores, (2) builds a full customer intelligence profile, (3) provides AI-generated conversation guides, and (4) tracks outcomes for continuous improvement.

---

## 2. Architecture Overview

```
┌──────────────────────────────────────────────────────────────┐
│                    Frontend (React + Vite + Tailwind)         │
│  ┌──────────┐  ┌──────────┐  ┌─────────────┐  ┌───────────┐ │
│  │Dashboard │  │Customers │  │ RMWorkspace  │  │Workspace  │ │
│  │  /       │  │  /custom │  │ /workspace/  │  │Analysis   │ │
│  │dashboard │  │  -ers    │  │   :customer  │  │ /:cid/    │ │
│  │          │  │          │  │              │  │ analysis  │ │
│  └────┬─────┘  └────┬─────┘  └──────┬──────┘  └─────┬─────┘ │
│       └──────────────┴──────────────┴───────────────┘        │
│                          │  fetch() / POST                   │
└──────────────────────────┼───────────────────────────────────┘
                           │
┌──────────────────────────┼───────────────────────────────────┐
│               FastAPI Backend (uvicorn, port 8000)            │
│  ┌────────────┐  ┌──────┴───────┐  ┌────────────────────┐   │
│  │ CSV Loader  │  │WorkspaceSvc │  │ AgentAnalysisSvc    │   │
│  │(8 enriched  │  │ → scoring   │  │ → Langflow API call │   │
│  │  CSVs)      │  │ → features  │  │   (3-agent pipeline)│   │
│  └────────────┘  │ → summary    │  └────────────────────┘   │
│                  │ → reason     │                            │
│  ┌────────────┐  │   codes      │  ┌────────────────────┐   │
│  │ScoringSvc  │  └──────────────┘  │ ActionLog/Outcome  │   │
│  │(7 XGBoost  │                    │ (CSV-based logging)│   │
│  │  models)   │                    └────────────────────┘   │
│  └────────────┘                                              │
│  ┌────────────┐  ┌────────────┐  ┌────────────────────┐   │
│  │FeatureSvc  │  │ModelReg    │  │ PostgreSQL (opt.)  │   │
│  │(67-col     │  │(7 .pkl)    │  │ persistence layer  │   │
│  │  features) │  │            │  │ (fails silently)   │   │
│  └────────────┘  └────────────┘  └────────────────────┘   │
└────────────────────────────────────────────────────────────┘
```

### Data Pipeline

```
dataset/enriched/
├── customers_enriched.csv        ← 1000 customers
├── customers.csv                 ← Customer demographics
├── customer_features.csv         ← Derived features
├── transactions.csv              ← Transaction history
├── behavioral_events.csv         ← Digital engagement
├── product_holdings.csv          ← Current product ownership
├── offer_catalogue.csv           ← Product catalog
└── offer_log.csv                 ← Historical campaign log
```

All 8 CSVs are loaded at startup by `csv_loader.py`. The `enriched/` folder has highest priority. Root `dataset/` CSVs are skipped when `enriched/` exists.

### ML Models (7 XGBoost Classifiers)

| Model | Target | Use Case |
|-------|--------|----------|
| `credit_card` | Credit Card uptake | Propensity scoring |
| `personal_loan` | Personal Loan uptake | Propensity scoring |
| `home_loan` | Home Loan uptake | Propensity scoring |
| `fixed_deposit` | Fixed Deposit uptake | Propensity scoring |
| `mutual_fund` | Mutual Fund uptake | Propensity scoring |
| `retention` | Customer retention | Attrition prevention |
| `churn` | Churn risk | Intervention trigger |

**Pre-trained artifacts** live in `backend/models/artifacts/` (7 `.pkl` files + `feature_columns.json` + `encoders.pkl`).

---

## 3. Complete UI Flow

### 3a. Dashboard (`/dashboard`)
```
┌──────────────────────────────────────────────┐
│ Dashboard Header: "Good Morning, Priya"      │
├──────────────────────────────────────────────┤
│ [KPI 1]       [KPI 2]       [KPI 3]  [KPI4] │
│ Total Cust    High Value    Top Prod  Avg %  │
├──────────────────────────────────────────────┤
│ Top Actions Table                            │
│ ┌──────┬──────┬──────┬──────┬────────┐      │
│ │Name  │Action│Prob% │Priori│ [Open]  │      │
│ ├──────┼──────┼──────┼──────┼────────┤      │
│ │ ...  │ ...  │ ...  │ ...  │ [Open]  │      │
│ └──────┴──────┴──────┴──────┴────────┘      │
└──────────────────────────────────────────────┘
```
- **KPI Cards:** Total Customers, High Value, Top Product, Avg Opportunity Score
- **Top Actions Table:** Row per customer → "Open" button navigates to `RMWorkspace`
- **Actions:** "View Customers" button → Customers page | "Refresh" button

### 3b. Customers (`/customers`)
```
┌──────────────────────────────────────────────┐
│ [Search Bar]  [Segment ▼] [Risk ▼]           │
├──────────────────────────────────────────────┤
│ ID │ Name │ Segment │ Value │ Risk │ Prods │→│
│────│──────│─────────│───────│──────│───────│→│
│ .. │ ...  │ ...     │ ...   │ ...  │ ...   │→│
│ .. │ ...  │ ...     │ ...   │ ...  │ ...   │→│
├──────────────────────────────────────────────┤
│ Rows/page: [10 ▼]  1-10 of 1000  [«][‹][›][»]│
└──────────────────────────────────────────────┘
```
- **Search:** by name, ID, or segment
- **Filters:** Segment dropdown (Mass, Mass Affluent, Affluent, Premium), Risk dropdown (Low, Medium, High)
- **Sortable columns:** ID, Name, Segment, Risk
- **Pagination:** 10/25/50/100 rows, page navigation with ellipsis
- **Navigation:** Click any row → `/workspace/{customerId}`

### 3c. RM Workspace (`/workspace/{customerId}`)

**Header section:**
```
┌──────────────────────────────────────────────┐
│ Customers > RM Workspace > {Customer Name}   │
├──────────────────────────────────────────────┤
│ [Avatar] {Name} [Premium] [Affluent]         │
│ {CUST001} · Affluent · Since 2018 (8 yrs)    │
│                                    ┌────────┐│
│ Monthly: ₹1.2L  Risk: Low  Prod:5│Ten:8yr ││
└──────────────────────────────────────────────┘
```

**Two tabs:**

#### Tab 1: Customer Profile
```
┌──────────────────────────────────────────────┐
│ [ 🤖 AI RM Copilot ]  [AI Ready]             │
│ Generate AI-powered insights...               │
│                     [Refresh] [⚡Generate AI]  │
├──────────────────────────────────────────────┤
│ Customer Profile card                        │
│ - Age, Gender, City, Occupation              │
│ - Income Band, Segment assignment            │
├──────────────────────────────────────────────┤
│ Customer Intelligence card                   │
│ - Avg Monthly Income: ₹1.2L                  │
│ - Avg Monthly Spend: ₹45,000                 │
│ - Savings Balance: ₹3.5L                     │
│ - Digital Engagement Score: 85/100           │
│ - Credit Score: 760                          │
│ - Risk Score: 0.22 (Low risk)                │
│ - Product Holding Score: 4/7                 │
├──────────────────────────────────────────────┤
│ ML Model Scores [Product Propensity]          │
│ ┌──────┬──────┬──────┬──────┬──────┬──────┐ │
│ │CC    │PL    │HL    │FD    │MF    │Retn  │ │
│ │68%   │42%   │28%   │55%   │35%   │12%   │ │
│ └──────┴──────┴──────┴──────┴──────┴──────┘ │
├──────────────────────────────────────────────┤
│ Analytics Section                            │
│ - Reason Codes (why this action)             │
│ - Product comparisons                        │
│ - Conversion probability breakdown           │
└──────────────────────────────────────────────┘
```

#### Tab 2: History
```
┌──────────────────────────────────────────────┐
│ Action History        Last: Tx 2d | Action:..│
├──────────────────────────────────────────────┤
│ • Transaction  — 2d ago  12 txns in 12m      │
│ • Digital      — 5d ago  28 digital events   │
│ • Campaign     — 3 sent  1 accepted          │
│ • Service      — 2 ints  0 complaints        │
└──────────────────────────────────────────────┘
```

### 3d. AI Analysis (`/workspace/{customerId}/analysis`)

**Same header + breadcrumb:** `Customers > RM Workspace > {Name} > AI Analysis`

**Generate animation — 5-step pipeline UI:**
```
┌─ Analyzing Customer Profile ──── [Running] ─┐
│ ✓ Customer profile & demographics            │
│ › Loading customer record…                   │
│ ▓▓▓▓▓░░░░░░░░░░░░░░░░ 30%                   │
├──────────────────────────────────────────────┤
│ ─ Generating Customer Intelligence [Done]    │
│ ✓ Income, spend, saving patterns computed    │
├──────────────────────────────────────────────┤
│ ─ Building Recommendation Strategy [Done]    │
│ ✓ Top 3 products ranked by propensity        │
├──────────────────────────────────────────────┤
│ ─ Preparing RM Conversation Guide [Done]     │
│ ✓ Objection handlers & pitch scripts ready   │
├──────────────────────────────────────────────┤
│ ─ Finalizing Analysis [Queued]               │
├──────────────────────────────────────────────┤
│ Overall progress ▓▓▓▓▓▓▓░░░░ 60% · 3/5 steps│
│ Powered by Claude · {customerId}             │
```

**Three analysis tabs (active by default: Executive Intelligence):**

#### Tab A: Executive Intelligence
```
┌──────────────────────────────────────────────┐
│ Executive Intelligence                        │
├──────────────────────────────────────────────┤
│ Recommended Product: Credit Card (68%)        │
├──────────────────────────────────────────────┤
│ Executive Summary:                           │
│ "Mr. Sharma shows strong digital engagement  │
│  with a credit score of 760. He holds a      │
│  savings account and fixed deposit but not   │
│  a credit card. The premium credit card      │
│  aligns with his spending patterns..."        │
├──────────────────────────────────────────────┤
│ Reason Codes:                                │
│ • Strong Digital Engagement (0.85)            │
│ • Healthy Credit Profile (0.78)              │
│ • Existing Relationship Depth (0.72)          │
├──────────────────────────────────────────────┤
│ Customer Insights:                            │
│ • Monthly income: ₹1.2L                       │
│ • Monthly spend: ₹45,000                      │
│ • Savings balance: ₹3.5L                      │
│ • Digital engagement score: 85                │
│ • Credit score: 760                           │
│ • Risk score: 0.22 (Low)                      │
└──────────────────────────────────────────────┘
```

#### Tab B: Recommended Action
```
┌──────────────────────────────────────────────┐
│ Recommended Action                            │
├──────────────────────────────────────────────┤
│ 🏆 Credit Card - Premium Rewards Card        │
│ "Personalized recommendation based on..."    │
├──────────────────────────────────────────────┤
│ Channel Strategy:                             │
│ • Channel: RM Call                            │
│ • Timing: Within 48 hours, weekday morning    │
│ • Reason: High-value customers show higher   │
│   conversion with direct RM engagement        │
├──────────────────────────────────────────────┤
│ [📞 Log Call]  [✉️ Log Email]  [📱 WhatsApp]  │
│ Action buttons → POST /actions → actions_log  │
└──────────────────────────────────────────────┘
```

#### Tab C: RM Copilot
```
┌──────────────────────────────────────────────┐
│ RM Copilot — Conversation Guide               │
├──────────────────────────────────────────────┤
│ 📞 Opening Script:                           │
│ "Hello Mr. Sharma, this is Priya from        │
│  Premier Banking. I'm reaching out because   │
│  I've reviewed your profile and found an     │
│  excellent opportunity that aligns with your │
│  financial behaviour..."                      │
├──────────────────────────────────────────────┤
│ 💬 Talking Points:                            │
│ • Strong digital engagement with our platform│
│ • Credit score of 760 — excellent credit     │
│ • You don't currently have a credit card     │
├──────────────────────────────────────────────┤
│ ⚡ Objection Handling:                        │
│ "I'm not interested" → "I understand...      │
│  May I share how this benefits your goals?"  │
│ "I need to think" → "Let me share the key    │
│  benefits and you can take your time."       │
├──────────────────────────────────────────────┤
│ 📋 Follow-up:                                 │
│ Action: Schedule follow-up call               │
│ Channel: Phone Call                           │
│ Timing: Within 48 hours, weekday morning      │
│ CRM Note: Customer profile reviewed.          │
└──────────────────────────────────────────────┘
```

---

## 4. Backend Data Flow (per customer workspace load)

```
GET /nba/workspace/{customer_id}
  │
  ├── CSV Loader loads all 8 CSVs (if not already)
  ├── Customer ID normalization & validation
  │
  ├── Feature Service → build_features_dataframe(customer_id)
  │   → 67-column features vector (demographics + txns + behaviour)
  │
  ├── Scoring Service → 7 XGBoost models score each product
  │   → Probability array: [credit_card:0.68, personal_loan:0.42, ...]
  │   → Applied ownership discount (0.3x if already owned)
  │
  ├── Filter top-3 not-yet-owned products
  │
  ├── Reason Code Generator → top drivers for top action
  │
  ├── Executive Summary Generator → natural language summary
  │
  ├── Customer Intelligence Builder → structured financial profile
  │
  ├── Recommended Channel → RM Call/Email/SMS based on value
  │
  ├── Action History → from features (txns, campaigns, interactions)
  │
  └── WorkspaceResponse → assembled JSON to frontend
```

## 5. AI Analysis Flow (3-Agent Pipeline)

```
POST /agent-analysis/{customer_id}?regenerate=false
  │
  ├── Check 24h PostgreSQL cache (if available → return cached)
  │
  ├── WorkspaceService.get_workspace(customer_id)
  │
  ├── Agent 1: Executive Intelligence (built server-side)
  │   → product score, executive summary, reason codes, insights
  │
  ├── Agent 2: Recommended Action (built server-side)
  │   → offer headline, recommendation story, channel strategy
  │
  ├── Agent 3: RM Copilot (Langflow API call)
  │   → Sends full workspace data to Langflow
  │   → Receives: opening_script, talking_points, objection_pairs, follow_up
  │   → Fallback: hardcoded default if API fails
  │
  └── Returns { agent1, agent2, agent3, execution_time }
```

---

## 6. Outcome Tracking & Closed Loop

| Action | Endpoint | Effect |
|--------|----------|--------|
| RM clicks "Log Call" | POST `/actions` | Appends to `dataset/actions_log.csv` |
| RM updates outcome status | PUT `/outcomes/{id}` | Updates `recommendation_outcomes.csv` |
| Conversion metrics | GET `/outcomes/metrics` | Conversion rate, revenue stats |

---

## 7. Manager Demo Script

### Setup
```
cd C:\Hyper-next-best-action-app\backend
python -m uvicorn app.main:app --port 8000

# Separate terminal:
cd C:\Hyper-next-best-action-app\frontend
npm run dev      # → http://localhost:5173
```

### Demo Walkthrough (7 minutes)

#### Slide 1: Problem Statement (30s)
> "Our RMs manage 200-400 customers each. They spend 30% of their time switching between 4 systems to gather data before a single call. Recommendations are generic — same product pitched to everyone. There's no structured conversation guide, and we don't track whether pitches convert. The NBA RM Workspace solves this end-to-end."

#### Slide 2: Dashboard — `/dashboard` (1 min)
> "Start at the dashboard. Priya (our RM) sees 4 KPIs: 1000 customers, 342 high-value, Credit Card as top product, 35% avg opportunity score."
>
> Scroll down to Top Actions — "Here are the highest-propensity customers ranked by ML score. Each has an Open button."
>
> Click "Open" on a customer → navigates to RM Workspace.

#### Slide 3: RM Workspace — Profile tab (2 min)
> "This is the single-pane glass. Top strip: customer identity, risk grade, monthly income, products held."
>
> "Under Profile tab: Customer Intelligence card — income, spend patterns, digital engagement, credit score — all computed from transactional data without manual data gathering."
>
> "ML Model Scores section: 7 XGBoost models score every product. Credit Card at 68%, Fixed Deposit at 55%. The top 3 not-yet-owned products are highlighted."
>
> "Analytics section shows reason codes explaining WHY this recommendation — digital engagement, credit profile, etc."

#### Slide 4: RM Workspace — History tab (30s)
> "The History tab shows transaction recency, digital activity, campaign history, and service interactions. The RM knows instantly when the customer was last contacted."

#### Slide 5: AI Analysis — Generation (1 min)
> "Click 'Generate AI Analysis'. The copilot shows a 5-step animated pipeline: analyzing profile, generating intelligence, building strategy, preparing guide, finalizing."
>
> "Behind the scenes, this calls a 3-agent AI system — the first 2 agents are built server-side, the third calls a Langflow-hosted Claude API."

#### Slide 6: AI Analysis — 3 Tabs (2 min)
> **Executive Intelligence tab:** "One-page executive summary — recommended product, key reason codes, customer insights. The RM can read this in 10 seconds before calling."
>
> **Recommended Action tab:** "Structured recommendation with channel strategy — 'RM Call within 48 hours, weekday morning.' Action buttons log to the system."
>
> **RM Copilot tab:** "The full conversation guide — opening script, talking points, objection handling pairs, follow-up actions. This makes every RM call consistent and high-quality."

#### Slide 7: Business Value (30s)
> "**3x faster** customer pre-call preparation (5 min → 90 seconds using executive summary)"
>
> "**70% effort reduction** in switching between systems (single pane of glass)"
>
> "**ML-driven** recommendations vs rule-based (7 XGBoost models vs static rules)"
>
> "**Closed-loop tracking** — every action and outcome is logged for continuous improvement"
>
> "**Additive PostgreSQL layer** — works in CSV-only mode, DB integration is optional"

---

## 8. Files That Matter

### Active (do not touch)
| File | Role |
|------|------|
| `dataset/enriched/*.csv` (8 files) | All source data |
| `dataset/actions_log.csv` | Runtime action log |
| `dataset/recommendation_outcomes.csv` | Runtime outcome log |
| `backend/nba_system/` | All backend services, models, features |
| `frontend/src/` | All frontend React code |
| `backend/models/artifacts/*.pkl` | 7 pre-trained XGBoost models |

### Archived to `unused/`
All files safely moved to `unused/` — no feature impact.
