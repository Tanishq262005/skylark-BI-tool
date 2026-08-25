# 🚁 Skylark Drones — Monday.com Business Intelligence Agent

An AI-powered Business Intelligence Agent built for founders, executives, and leadership teams to query, analyze, and synthesize messy real-world data across [Monday.com](https://monday.com) boards (**Deals Funnel** & **Work Order Tracker**).

---

## 🌟 Key Highlights & Capabilities

- **💬 Conversational Founder-Level BI**: Answers complex cross-board business questions (*"How's our pipeline looking for energy sector this quarter?"*, *"What is our revenue gap between booked deals and executed work orders?"*, *"Which clients have high receivables?"*).
- **🛡️ Data Resilience Engine**: Gracefully handles dirty real-world data (removes embedded spurious headers, normalizes mixed date formats & fiscal quarters, standardizes sector aliases like `Energy -> Renewables + Powerline`, reconciles 18% statutory GST, and handles 52% missing CRM deal values).
- **🧠 Transparent Reasoning & Data Caveats**: Every answer includes a step-by-step reasoning log, active data quality caveats, confidence scores, and interactive Plotly visualizations.
- **📑 1-Click Executive Leadership Briefing**: Generates structured 6-pillar leadership briefs for board meetings with revenue-to-cash waterfalls, operational delivery metrics, risk radar, and instant Markdown export.
- **🔌 Dual-Mode Monday.com Integration**: Supports live **Monday.com GraphQL v2 API** querying AND a **Dynamic Simulation Engine** for instant reviewer evaluation without mandatory API credentials.

---

## 🏗️ System Architecture

```
                                +-------------------------------------------+
                                |         Executive / Founder User          |
                                +-------------------------------------------+
                                                      |
                                                      v
+---------------------------------------------------------------------------------------------------+
|                                 Streamlit Interactive Web Application                             |
|                                                                                                   |
|  +--------------------+  +--------------------+  +--------------------+  +---------------------+  |
|  |   AI Agent Chat    |  |    BI Dashboard    |  | Leadership Updates |  | Data Health & Sync  |  |
|  | - NLP Query Parser |  | - Pipeline Funnel  |  | - 6-Pillar Brief   |  | - Monday Connector |  |
|  | - Reasoning Engine |  | - Revenue Waterfall|  | - Rev-to-Cash Flow |  | - Cleanliness Score |  |
|  | - Data Caveats     |  | - Sector Matrix    |  | - Risk Radar       |  | - Cross-Board Audit |  |
|  | - Plotly Visuals   |  | - AR Leaderboard   |  | - Markdown Export  |  | - Raw Record Viewer |  |
|  +--------------------+  +--------------------+  +--------------------+  +---------------------+  |
+---------------------------------------------------------------------------------------------------+
                                                      |
                                                      v
+---------------------------------------------------------------------------------------------------+
|                                  Business Intelligence & Agent Core                               |
|                                         (`bi_agent.py`)                                           |
|  - Semantic Intent Routing (Pipeline, Revenue, Reconciliation, Operations, Leadership Brief)     |
|  - Dynamic Aggregation Tools & Cross-Board Synthesis                                              |
|  - Interactive Plotly Visualizations (Bar, Funnel, Waterfall, Pie)                                |
|  - Data Caveat & Confidence Scoring (`audit_data_health`)                                         |
+---------------------------------------------------------------------------------------------------+
                                                      |
                                                      v
+---------------------------------------------------------------------------------------------------+
|                               Data Resilience & Normalization Layer                               |
|                                      (`data_resilience.py`)                                       |
|  - Spurious Header Removal (Cleans duplicate header rows 50 & 179)                                |
|  - Sector Alias Mapping (`Energy` -> `Renewables` + `Powerline`, `Mining`, `Railways`, etc.)      |
|  - Date Parsing & Indian Fiscal Quarter Extraction (FY25-26 Q1-Q4)                                |
|  - Financial Reconciliation (18% GST, Billed, Collected, Unbilled Backlog, AR = Billed - Collected)|
|  - Cross-Board Entity Linker (Fuzzy match on Deal Name & Client Code)                             |
+---------------------------------------------------------------------------------------------------+
                                                      |
                          +---------------------------+---------------------------+
                          |                                                       |
                          v                                                       v
+--------------------------------------------------+   +--------------------------------------------+
|         Live Monday.com GraphQL API Client       |   |       Dynamic Sandbox Simulation Engine     |
|              (`monday_client.py`)                |   |    (Full 344 Deals & 176 Work Orders)      |
|  - Queries `boards`, `items_page`, `columns`     |   |  - Dynamic querying & transformations      |
|  - Supports API v2 Token authentication          |   |  - Zero credential barrier for reviewers   |
+--------------------------------------------------+   +--------------------------------------------+
```

---

## 🚀 Quickstart & Local Setup

### 1. Prerequisites
- Python 3.10 or higher
- Git

### 2. Clone the Repository
```bash
git clone https://github.com/your-username/new-skylar-bi.git
cd new-skylar-bi
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the Streamlit Application
```bash
python -m streamlit run app.py
```
The application will open in your browser at `http://localhost:8501`.

---

## 🌐 Public Deployment (Streamlit Community Cloud)

This repository is optimized for **1-click deployment** to [Streamlit Community Cloud](https://share.streamlit.io):

1. Fork or push this repository to your GitHub account.
2. Sign in to [share.streamlit.io](https://share.streamlit.io).
3. Click **New app**, select your repository, set Branch to `main`, and Main file path to `app.py`.
4. (Optional) Add your Monday.com API Token and Board IDs in **App Settings -> Secrets**:
   ```toml
   MONDAY_API_TOKEN = "your_monday_v2_api_token"
   MONDAY_DEALS_BOARD_ID = "your_deals_board_id"
   MONDAY_WO_BOARD_ID = "your_work_orders_board_id"
   ```
5. Click **Deploy!** Your agent will be publicly accessible.

---

## ⚙️ Monday.com Configuration & Setup Guide

If you wish to connect your own live [Monday.com](https://monday.com) boards:

### Step 1: Generate API Token
1. In Monday.com, click your profile avatar -> **Developers** -> **Developer**.
2. Under **API**, copy your **Personal API Token** (v2).

### Step 2: Set Up Boards & Columns

#### Board A: Deals Funnel (Sales Pipeline)
| Column Title | Monday Column Type | Purpose / Description |
| :--- | :--- | :--- |
| `Deal Name` | Name (Item Name) | Name of the deal opportunity |
| `Owner code` | Text / People | Sales BD / KAM owner identifier |
| `Client Code` | Text | Unique client / company code |
| `Deal Status` | Status (`Won`, `Open`, `Dead`, `On Hold`) | Overall commercial state |
| `Deal Stage` | Status (`A. Lead Generated` ... `G. Project Won`) | Sales funnel stage |
| `Masked Deal value` | Numbers | Contracted / projected value in INR |
| `Closure Probability` | Status (`High`, `Medium`, `Low`) | Likelihood of conversion |
| `Tentative Close Date`| Date | Estimated deal close date |
| `Sector/service` | Dropdown (`Renewables`, `Mining`, `Powerline`, etc.) | Target industry sector |
| `Product deal` | Dropdown (`Pure Service`, `Service + Spectra`, etc.) | Service vs Software package |

#### Board B: Work Order Tracker (Operations Execution)
| Column Title | Monday Column Type | Purpose / Description |
| :--- | :--- | :--- |
| `Deal name masked` | Name (Item Name) | Project name (links to Deals Funnel) |
| `Customer Name Code` | Text | Client code |
| `Serial #` | Text | Unique Work Order serial identifier |
| `Execution Status` | Status (`Completed`, `Ongoing`, `Not Started`, `Paused`) | Operational deployment state |
| `Sector` | Dropdown | Industry sector |
| `Amount in Rupees (Excl of GST)` | Numbers | Contract PO Value excluding GST |
| `Amount in Rupees (Incl of GST)` | Numbers | Gross PO Value including 18% GST |
| `Billed Value in Rupees (Excl of GST.)` | Numbers | Invoiced revenue to date |
| `Collected Amount in Rupees (Incl of GST.)` | Numbers | Cash collections realized |
| `Amount Receivable (Masked)` | Numbers | Accounts Receivable (Billed - Collected) |
| `Amount to be billed in Rs. (Exl. of GST)` | Numbers | Unbilled contract backlog |
| `Is any Skylark software platform part of client deliverables?` | Dropdown (`SPECTRA`, `DMO`, `NONE`) | SaaS platform attachment |

### Step 3: Connect in the App UI
Navigate to the **🛡️ Data Resilience & Monday Sync** tab in the web app, enter your **API Token** and **Board IDs**, and click **Save Credentials & Re-Sync**.

---

## 📊 Business Intelligence & Formula Invariants

The resilience engine strictly computes and reconciles all financial and operational metrics:

1. **Probability-Weighted Pipeline**:
   $$\text{Forecast} = \sum (\text{Deal Value} \times \text{Weight})$$
   *(Weights: High = 85%, Medium = 50%, Low = 20%, Unassigned = 35%)*
2. **Billing Execution Rate**:
   $$\text{Billing Rate} = \frac{\text{Total Billed Value (Excl GST)}}{\text{Total PO Amount (Excl GST)}} \times 100$$
3. **Cash Collection Efficiency**:
   $$\text{Collection Rate} = \frac{\text{Cash Collected (Incl GST)}}{\text{Billed Value (Incl GST)}} \times 100$$
4. **Accounts Receivable (AR)**:
   $$\text{AR} = \text{Billed Value (Incl GST)} - \text{Cash Collected (Incl GST)}$$
5. **Unbilled Revenue Backlog**:
   $$\text{Unbilled Backlog} = \text{PO Amount (Excl GST)} - \text{Billed Value (Excl GST)}$$

---

## 📁 Repository Structure

```
new-skylar-bi/
├── app.py                  # Main Streamlit Web Application (Chat, Dashboard, Briefs, Sync)
├── bi_agent.py             # Conversational BI Agent Engine & Plotly Visualizations
├── data_resilience.py      # Cleansing, Normalization, Cross-Board Reconciliation, Audit
├── monday_client.py        # Monday.com GraphQL API Client & Simulation Fallback
├── executive_brief.py      # 1-Click Executive Leadership Briefing Generator
├── deal_funnel.csv         # Raw Deals Funnel Dataset (346 rows)
├── work_orders.csv         # Raw Work Order Tracker Dataset (176 rows)
├── requirements.txt        # Python Dependencies for Streamlit Cloud
├── DECISION_LOG.md         # 2-Page Architectural Decision Log
└── README.md               # Architecture, Setup & Configuration Documentation
```

---

## 📝 Deliverables Checklist

- [x] **Hosted Prototype:** Ready for 1-click Streamlit Community Cloud deployment.
- [x] **Decision Log:** Comprehensive 2-page document (`DECISION_LOG.md`) covering assumptions, trade-offs, roadmap, and leadership updates interpretation.
- [x] **Source Code & Documentation:** Clean, modular repository with setup and Monday.com configuration guide.
- [x] **Dynamic Monday Integration:** GraphQL queries with fallback resilience engine.
- [x] **Data Quality Resilience:** Handles spurious headers, missing values, date formats, and surfaces caveats.
