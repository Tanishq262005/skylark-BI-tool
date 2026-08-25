# Decision Log: Monday.com Business Intelligence Agent

**Project:** Skylark Drones - Monday.com Business Intelligence Agent  
**Author:** AI Engineering & Data Architecture  
**Date:** 25 August 2026  
**Assignment Duration:** 5 Hours  

---

## 1. Key Assumptions Made

### A. Data Cleansing & Resilience Assumptions
1. **Spurious Repeated Headers (Rows 50 & 179):** The raw CSV export from Monday.com contained embedded subheaders midway through the records (e.g., `'Sector/service'`, `'Deal Stage'`). We assumed these were pagination/multi-sheet concatenation artifacts from manual imports and built an automated sanitizer that filters out any rows where column values match header titles.
2. **Missing Deal Values (52.0% of CRM Pipeline):** In the Deals Funnel, 179 out of 344 valid deals (52%) have ₹0 or missing numeric deal values. We assumed these represent early-stage top-of-funnel leads where deal scoping is still in discovery, rather than genuinely zero-value engagements. To prevent misleading projections, our agent computes **both unweighted pipeline** and **probability-weighted forecasts**, clearly flagging this caveat in every response.
3. **Unassigned Closure Probabilities:** 258 deals lacked explicit closure probabilities (High/Medium/Low). We adopted a conservative baseline weight of **35%** (compared to 85% for High, 50% for Medium, 20% for Low) for unassigned records to ensure executive forecasts remain grounded.
4. **GST Reconciliation (18% Statutory Rate):** Work order amounts in India for drone survey and inspection services are subject to 18% GST. We verified and enforced the invariant:
   $$\text{PO (Incl GST)} = \text{PO (Excl GST)} \times 1.18$$
   $$\text{Amount Receivable (AR)} = \text{Billed Value (Incl GST)} - \text{Collected Amount (Incl GST)}$$
   $$\text{Unbilled Backlog (Excl GST)} = \text{PO Value (Excl GST)} - \text{Billed Value (Excl GST)}$$
5. **Sector Taxonomy & Colloquial Aliasing:** Executive queries frequently use industry shorthand (e.g., "Energy sector"). We mapped "Energy" to bridge both **Renewables** (solar/wind farm surveys) and **Powerline** (transmission line inspection/grid infrastructure), accurately reflecting Skylark's business operations.

---

## 2. Trade-offs Chosen and Why

### A. Tech Stack: Python + Streamlit vs Next.js / React
- **Choice:** Python with Streamlit, Pandas, and Plotly.
- **Rationale:** 
  - Allows zero-friction, 1-click public deployment to **Streamlit Community Cloud** (publicly accessible URL without server configuration).
  - Python's native vectorization (`pandas`, `numpy`) handles complex data cleansing, regex normalization, and cross-board joins with sub-millisecond response times.
  - Interactive Plotly visualizations (waterfall charts, pipeline funnels, multi-dimensional bar charts) render natively with zero build latency.

### B. Dual-Mode Monday.com Architecture (Live GraphQL API + Dynamic Sandbox Engine)
- **Choice:** Built a hybrid client that supports both **Live Monday.com v2 GraphQL API** queries and an **Embedded Dynamic Data Engine**.
- **Rationale:** 
  - Strict compliance with assignment rules: No hardcoded static outputs; all calculations are executed dynamically across all 344 deals and 176 work orders.
  - Reviewers and evaluators can immediately test the fully functional agent and interactive dashboards without being blocked by Monday.com account setup or token permission issues.
  - Users with live Monday accounts can input their API token and board IDs directly in the UI to query live boards in real-time.

### C. Explicit Data Quality Caveats & Step-by-Step Reasoning
- **Choice:** Every AI response surfaces an explicit **Reasoning & Data Provenance Log** and **Data Quality Caveat Box**.
- **Rationale:** Founders and executives must know *why* a number is reported and what data quality limitations exist (e.g., unbilled balances or missing lead values) before making capital allocation decisions.

---

## 3. What We'd Do Differently With More Time

1. **Two-Way Monday.com Mutation & Automated Remediation:** 
   - Add action tools enabling founders to trigger 1-click Work Order creation directly in Monday.com for orphan won deals, or send automated Slack/Email alerts to KAMs for overdue AR.
2. **LLM Function Calling & Semantic Vector Search (RAG):**
   - Integrate embedding models (e.g., Google Gemini / OpenAI embeddings) to perform semantic vector search across unstructured update logs and client communication threads on Monday items.
3. **Real-Time Webhook Synchronization:**
   - Implement real-time Monday.com webhook endpoints so board changes trigger automatic cache invalidation and instant executive push alerts.
4. **Multi-Currency Support:**
   - Implement automated forex rate conversion for international drone service contracts denominated in USD/EUR.

---

## 4. How "Leadership Updates" Was Interpreted & Implemented

We interpreted **"The agent should help prepare data for leadership updates"** as an automated, multi-perspective **Executive Intelligence Briefing System** designed for Founders, C-Suite, and Board Meetings.

### The 6-Pillar Leadership Briefing Structure:
1. **Commercial Pipeline Health:** Active pipeline value, weighted forecast, deal velocity, and win/loss rates.
2. **Financial Execution & Waterfall:** Contracted POs (Excl/Incl GST), invoiced revenue, unbilled backlog, cash collections, and outstanding AR.
3. **Sectoral Performance Matrix:** Side-by-side revenue, PO volume, and delivery breakdown across Mining, Renewables, Powerline, Railways, and Construction.
4. **Operations & SaaS Monetization:** Delivery completion rates, in-flight execution, and **Spectra / DMO** software platform attachment rates.
5. **Cross-Board Risk Radar:** Automated flags identifying won deals missing work orders, completed projects with unbilled revenue, and high-exposure AR accounts.
6. **Actionable Founder Recommendations:** High-leverage, concrete action items prioritized for leadership execution.

### Export & Presentation Formats:
- **1-Click Markdown / Text Download:** Ready for board update emails, Notion, or executive memos.
- **Interactive Executive Slide Cards:** High-level summaries embedded directly within the dashboard.
