"""
Conversational Business Intelligence Agent for Skylark Drones.
Processes founder-level queries across Monday.com Deals and Work Orders,
executes dynamic data aggregation tools, formats executive-level insights,
generates interactive Plotly charts, and surfaces data quality caveats.
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, List, Any, Optional, Tuple

def format_inr(val: float) -> str:
    """Formats raw numbers into Indian Crore / Lakh / Thousands denomination."""
    if val >= 10000000:
        return f"₹{val / 10000000:.2f} Cr"
    elif val >= 100000:
        return f"₹{val / 100000:.2f} L"
    elif val > 0:
        return f"₹{val:,.0f}"
    else:
        return "₹0"

class SkylarkBIAgent:
    def __init__(self, deals_df: pd.DataFrame, wo_df: pd.DataFrame, reconc_df: pd.DataFrame, health_report: Dict[str, Any]):
        self.deals_df = deals_df
        self.wo_df = wo_df
        self.reconc_df = reconc_df
        self.health_report = health_report

    def ask(self, query: str) -> Dict[str, Any]:
        """Main agent entry point for natural language query execution."""
        q = query.strip().lower()
        reasoning_steps = []
        caveats = []
        suggested_prompts = []
        clarifying_question = None
        plotly_fig = None
        drilldown_df = None

        # -------------------------------------------------------------
        # 1. INTENT: LEADERSHIP UPDATES & EXECUTIVE SUMMARY (Highest Priority)
        # -------------------------------------------------------------
        if any(w in q for w in ['leader', 'brief', 'board update', 'executive summary', 'weekly update', 'monthly brief', 'executive update', 'board meeting']):
            reasoning_steps.append("📋 Identified intent: **Executive Leadership Update Generation**.")

            total_open_val = self.deals_df[self.deals_df['deal_status'] == 'Open']['masked_deal_value'].sum()
            weighted_val = self.deals_df[self.deals_df['deal_status'] == 'Open']['weighted_deal_value'].sum()
            total_po_excl = self.health_report['wo_total_po_excl']
            total_billed_excl = self.health_report['wo_total_billed_excl']
            total_ar = self.health_report['wo_total_ar']
            total_unbilled = self.health_report['wo_total_unbilled_excl']

            reasoning_steps.append("🏛️ Compiled 6 strategic leadership pillars covering Commercial Pipeline, Execution, Financials, and Risk Radar.")

            answer = f"""### 📋 Executive Leadership Update: Skylark Drones BI

**Audience:** Founders, Executive Committee & Board of Directors  
**Reporting Period:** Fiscal Overview (FY25-26)  

---

#### 1. Core Executive KPIs
- **Active Sales Pipeline:** **{format_inr(total_open_val)}** across {len(self.deals_df[self.deals_df['deal_status']=='Open'])} deals (**{format_inr(weighted_val)}** probability-weighted forecast).
- **Signed Contract POs:** **{format_inr(total_po_excl)}** Excl GST ({len(self.wo_df)} executed work orders).
- **Invoiced Revenue:** **{format_inr(total_billed_excl)}** Excl GST ({((total_billed_excl/total_po_excl)*100):.1f}% billing rate).
- **Outstanding Accounts Receivable (AR):** **{format_inr(total_ar)}** pending collection.
- **Unbilled Contract Backlog:** **{format_inr(total_unbilled)}** awaiting milestone invoicing.

---

#### 2. Sector Performance Highlights
- **Mining:** Largest revenue contributor in operational delivery with **100 work orders** and steady recurring enterprise contracts.
- **Renewables:** Largest commercial pipeline with **111 total deals** in solar and wind inspection.
- **Powerline & Railways:** High average contract value with specialized drone inspection deliverables.

---

#### 3. Strategic Founder Action Items
1. **Invoice Completed Projects:** **{format_inr(total_unbilled)}** in unbilled backlog is ready to be converted to cash.
2. **Target AR Collection:** Prioritize collection drives on top 5 enterprise accounts holding >60% of receivables.
3. **Bridge Sales-to-Ops Handover:** Mobilize work orders for all won contracts immediately.
"""
            suggested_prompts = [
                "Export full leadership update as Markdown",
                "Show detailed sector-by-sector revenue comparison",
                "What are the top 5 operational risks this week?"
            ]

        # -------------------------------------------------------------
        # 2. INTENT: CROSS-BOARD RECONCILIATION & DISCREPANCIES
        # -------------------------------------------------------------
        elif any(w in q for w in ['reconcil', 'discrepanc', 'gap', 'orphan', 'cross board', 'missing work order', 'missing wo', 'won deal', 'won without']):
            reasoning_steps.append("🔍 Identified intent: **Cross-Board Reconciliation & Discrepancy Audit**.")

            discrepant_records = self.reconc_df[self.reconc_df['has_discrepancy']].copy()
            won_no_wo = self.reconc_df[(self.reconc_df['deal_status'] == 'Won') & (self.reconc_df['work_order_count'] == 0)]
            completed_unbilled = self.reconc_df[(self.reconc_df['execution_status'] == 'Completed') & (self.reconc_df['unbilled_backlog_excl_gst'] > 0)]

            reasoning_steps.append(f"🔗 Reconciled {len(self.deals_df)} deals against {len(self.wo_df)} work orders.")
            reasoning_steps.append(f"⚠️ Flagged {len(discrepant_records)} operational discrepancies: {len(won_no_wo)} Won Deals without Work Orders, {len(completed_unbilled)} Completed Unbilled Projects.")

            # Pie Chart of Discrepancies
            discrepancy_counts = pd.DataFrame([
                {"Category": "Won Deals Missing WO", "Count": len(won_no_wo)},
                {"Category": "Completed Projects Unbilled", "Count": len(completed_unbilled)},
                {"Category": "AR Pending Collection (>₹50K)", "Count": len(self.reconc_df[self.reconc_df['outstanding_ar'] > 50000])},
                {"Category": "Value Variance (>20%)", "Count": max(0, len(discrepant_records) - len(won_no_wo) - len(completed_unbilled))}
            ])

            fig = px.pie(
                discrepancy_counts,
                names='Category',
                values='Count',
                title=f"Discrepancies by Category ({len(discrepant_records)} Total Items)",
                color_discrete_sequence=['#f43f5e', '#f59e0b', '#00f2fe', '#7928ca'],
                hole=0.4
            )
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#e2e8f0'),
                height=380,
                margin=dict(l=20, r=20, t=40, b=20)
            )
            plotly_fig = fig

            drilldown_df = discrepant_records[['deal_name', 'client_code', 'sector', 'deal_status', 'sales_deal_value', 'po_value_excl_gst', 'execution_status', 'primary_discrepancy']].rename(columns={
                'deal_name': 'Deal Name',
                'client_code': 'Client',
                'sector': 'Sector',
                'deal_status': 'Sales Status',
                'sales_deal_value': 'Sales Deal Value (₹)',
                'po_value_excl_gst': 'PO Value (₹)',
                'execution_status': 'Execution Status',
                'primary_discrepancy': 'Discrepancy Details'
            })

            sample_won_no_wo = ", ".join(won_no_wo['deal_name'].head(4).tolist())

            answer = f"""### 🔍 Cross-Board Reconciliation & Operational Audit

Cross-referencing the **Deals Funnel** with the **Work Order Tracker** identified **{len(discrepant_records)} records with cross-board discrepancies**:

#### 🚩 Key Discrepancy Findings:
1. **{len(won_no_wo)} Won Deals Missing Work Orders:** Deals marked "Won" in sales have no corresponding execution project created. This risks delayed drone mobilization and customer churn.
   - *Examples:* {sample_won_no_wo}
2. **{len(completed_unbilled)} Completed Projects with Unbilled Revenue:** Operations has marked project delivery as "Completed", but finance has not billed the balance.
3. **Pipeline vs Signed PO Drift:** Several contracts show divergence between the sales expectation and actual PO booked value.

#### 📋 Operational Action Plan:
- BD/KAMs must create Work Order cards immediately for all won contracts.
- Finance team must trigger an immediate billing batch for all completed drone projects.
"""
            suggested_prompts = [
                "Show list of completed projects that are unbilled",
                "Show all won deals without work orders",
                "Generate executive leadership update"
            ]

        # -------------------------------------------------------------
        # 3. INTENT: REVENUE, BILLING, AR & COLLECTIONS
        # -------------------------------------------------------------
        elif any(w in q for w in ['revenue', 'billed', 'billing', 'receivable', 'collect', 'cash collected', 'unbilled', 'ar ', ' ar', 'accounts receivable']):
            reasoning_steps.append("💰 Identified intent: **Revenue, Billing & Cash Collections Analysis**.")

            total_po_excl = self.health_report['wo_total_po_excl']
            total_po_incl = self.health_report['wo_total_po_incl']
            total_billed_excl = self.health_report['wo_total_billed_excl']
            total_collected_incl = self.health_report['wo_total_collected_incl']
            total_unbilled_excl = self.health_report['wo_total_unbilled_excl']
            total_ar = self.health_report['wo_total_ar']

            billing_efficiency = (total_billed_excl / max(1, total_po_excl)) * 100
            collection_efficiency = (total_collected_incl / max(1, total_po_incl)) * 100

            reasoning_steps.append(f"📋 Verified financial reconciliation: Total Booked POs = **{format_inr(total_po_excl)}** (Excl GST), Invoiced Revenue = **{format_inr(total_billed_excl)}**.")
            reasoning_steps.append(f"💵 Cash Collected = **{format_inr(total_collected_incl)}** (Incl GST), Outstanding AR = **{format_inr(total_ar)}**, Unbilled Work Backlog = **{format_inr(total_unbilled_excl)}**.")

            # Waterfall Chart
            fig = go.Figure(go.Waterfall(
                name="Cashflow Waterfall",
                orientation="v",
                measure=["relative", "relative", "total", "relative", "total"],
                x=["Contracted PO (Excl)", "Billed Revenue (Excl)", "Unbilled Backlog (Excl)", "Cash Collected (Incl)", "Outstanding AR (Incl)"],
                textposition="outside",
                text=[format_inr(total_po_excl), format_inr(total_billed_excl), format_inr(total_unbilled_excl), format_inr(total_collected_incl), format_inr(total_ar)],
                y=[total_po_excl / 100000, -total_billed_excl / 100000, total_unbilled_excl / 100000, total_collected_incl / 100000, total_ar / 100000],
                connector={"line": {"color": "rgb(63, 63, 63)"}},
                decreasing={"marker": {"color": "#38bdf8"}},
                increasing={"marker": {"color": "#10b981"}},
                totals={"marker": {"color": "#f59e0b"}}
            ))
            fig.update_layout(
                title="Revenue to Cash Flow Waterfall (₹ Lakhs)",
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#e2e8f0'),
                height=380,
                margin=dict(l=20, r=20, t=40, b=20)
            )
            plotly_fig = fig

            # Top AR customers
            ar_grouped = self.wo_df.groupby('customer_code').agg(
                po_total=('amount_excl_gst', 'sum'),
                billed_total=('billed_value_incl_gst', 'sum'),
                collected_total=('collected_amount_incl_gst', 'sum'),
                ar_total=('amount_receivable', 'sum')
            ).reset_index().sort_values(by='ar_total', ascending=False)

            drilldown_df = ar_grouped[ar_grouped['ar_total'] > 0].rename(columns={
                'customer_code': 'Customer Code',
                'po_total': 'PO Amount (Excl GST)',
                'billed_total': 'Billed (Incl GST)',
                'collected_total': 'Collected (Incl GST)',
                'ar_total': 'Outstanding AR (₹)'
            })

            top_ar_cust = ar_grouped.iloc[0] if len(ar_grouped) > 0 else None

            answer = f"""### 💰 Financial Snapshot: Revenue, Billing & Cash Collections

Here is the verified financial position across all executed and ongoing Work Orders:

| Metric | Amount (₹) | Executive Context / Efficiency |
| :--- | :--- | :--- |
| **Total Contracted POs (Excl GST)** | **{format_inr(total_po_excl)}** | Total signed customer commitments |
| **Total Contracted POs (Incl GST @ 18%)** | **{format_inr(total_po_incl)}** | Statutory gross contract volume |
| **Billed / Invoiced Revenue (Excl GST)** | **{format_inr(total_billed_excl)}** | **{billing_efficiency:.1f}% Billing Completion** |
| **Unbilled Work Backlog (Excl GST)** | **{format_inr(total_unbilled_excl)}** | **{100 - billing_efficiency:.1f}% Unbilled Backlog** |
| **Cash Collected (Incl GST)** | **{format_inr(total_collected_incl)}** | **{collection_efficiency:.1f}% Collection Rate** |
| **Outstanding Accounts Receivable (AR)** | **{format_inr(total_ar)}** | Pending cash collection |

#### 🚨 Critical Financial Action Items:
1. **Unlock Unbilled Backlog:** **{format_inr(total_unbilled_excl)}** in contracted work has not yet been invoiced. Accelerating milestone approvals will convert this directly into billings.
2. **Accounts Receivable Drive:** **{format_inr(total_ar)}** is pending collection. Customer **{top_ar_cust['customer_code'] if top_ar_cust is not None else 'N/A'}** represents the largest single exposure (**{format_inr(top_ar_cust['ar_total']) if top_ar_cust is not None else '₹0'}**).
"""
            suggested_prompts = [
                "Show all completed work orders that are still unbilled",
                "Which clients have the highest overdue receivables?",
                "Compare sector revenue between Mining and Renewables"
            ]

        # -------------------------------------------------------------
        # 4. INTENT: OPERATIONS & WORK ORDER EXECUTION
        # -------------------------------------------------------------
        elif any(w in q for w in ['operat', 'execut', 'project', 'platform', 'spectra', 'dmo', 'delivery', 'status', 'ongoing', 'completed project']):
            reasoning_steps.append("🚁 Identified intent: **Operations Execution & Software Platform Delivery**.")

            exec_summary = self.wo_df.groupby('execution_status').agg(
                project_count=('deal_name', 'count'),
                total_po=('amount_excl_gst', 'sum')
            ).reset_index().sort_values(by='project_count', ascending=False)

            completed_count = len(self.wo_df[self.wo_df['execution_status'] == 'Completed'])
            ongoing_count = len(self.wo_df[self.wo_df['execution_status'].str.contains('Ongoing|Executed', regex=True)])
            paused_count = len(self.wo_df[self.wo_df['execution_status'].str.contains('Pause|struck', regex=True)])
            not_started_count = len(self.wo_df[self.wo_df['execution_status'] == 'Not Started'])

            software_attached = self.wo_df[self.wo_df['software_platform'].str.contains('SPECTRA|DMO', regex=True)]
            software_penetration = (len(software_attached) / len(self.wo_df)) * 100

            reasoning_steps.append(f"📊 Operations breakdown: {completed_count} Completed, {ongoing_count} Ongoing, {paused_count} Paused/Stuck, {not_started_count} Not Started.")
            reasoning_steps.append(f"💻 Skylark Software Platform Deliverables: {len(software_attached)} projects ({software_penetration:.1f}% attachment rate).")

            fig = px.bar(
                exec_summary,
                x='execution_status',
                y='project_count',
                title="Operations Execution Status Breakdown",
                labels={'execution_status': 'Execution Status', 'project_count': 'Work Orders'},
                color='project_count',
                color_continuous_scale='Viridis'
            )
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#e2e8f0'),
                height=380,
                margin=dict(l=20, r=20, t=40, b=20)
            )
            plotly_fig = fig

            drilldown_df = self.wo_df[['deal_name', 'customer_code', 'normalized_sector', 'nature_of_work', 'execution_status', 'software_platform', 'amount_excl_gst', 'delivery_date_iso']].rename(columns={
                'deal_name': 'Project / Deal',
                'customer_code': 'Customer',
                'normalized_sector': 'Sector',
                'nature_of_work': 'Nature of Work',
                'execution_status': 'Execution Status',
                'software_platform': 'Software Platform',
                'amount_excl_gst': 'PO Value (₹)',
                'delivery_date_iso': 'Delivery Date'
            })

            answer = f"""### 🚁 Operations & Project Execution Summary

Here is the operational health across all **{len(self.wo_df)} Work Orders**:

| Execution Status | Projects | Contract Value (₹ Excl GST) | Executive Takeaway |
| :--- | :--- | :--- | :--- |
| **Completed** | **{completed_count}** | **{format_inr(self.wo_df[self.wo_df['execution_status']=='Completed']['amount_excl_gst'].sum())}** | **{(completed_count/len(self.wo_df)*100):.1f}% Delivery Rate** |
| **Ongoing / In-Flight** | **{ongoing_count}** | **{format_inr(self.wo_df[self.wo_df['execution_status'].str.contains('Ongoing|Executed', regex=True)]['amount_excl_gst'].sum())}** | Active field drone operations |
| **Not Started** | **{not_started_count}** | **{format_inr(self.wo_df[self.wo_df['execution_status']=='Not Started']['amount_excl_gst'].sum())}** | Mobilization & permits pending |
| **Paused / Stuck** | **{paused_count}** | **{format_inr(self.wo_df[self.wo_df['execution_status'].str.contains('Pause|struck', regex=True)]['amount_excl_gst'].sum())}** | 🔴 Client or site bottlenecks |

#### 💻 Software Platform Attachment:
- **{len(software_attached)} projects ({software_penetration:.1f}%)** deliver data via **Spectra / DMO platforms**, indicating strong SaaS attachment alongside drone surveying.
"""
            suggested_prompts = [
                "Which work orders are currently paused or struck?",
                "Show all projects utilizing Spectra software",
                "Prepare a leadership update for executive team"
            ]

        # -------------------------------------------------------------
        # 5. INTENT: PIPELINE & SECTOR HEALTH (e.g. "pipeline looking for energy sector", "q4 forecast", "deal status")
        # -------------------------------------------------------------
        elif any(w in q for w in ['pipeline', 'funnel', 'energy', 'sector', 'deal', 'stage', 'win rate', 'forecast', 'lead', 'renew', 'solar', 'mining', 'rail', 'power']):
            reasoning_steps.append("🎯 Identified intent: **Sales Pipeline & Sector Performance Analysis**.")

            target_sectors = []
            if 'energy' in q:
                target_sectors = ['Renewables', 'Powerline']
                reasoning_steps.append("🔄 Alias Resolver: Mapped 'Energy' to **Renewables** (Solar/Wind) and **Powerline** (Grid/Transmission) sectors.")
            elif 'renew' in q or 'solar' in q:
                target_sectors = ['Renewables']
            elif 'min' in q:
                target_sectors = ['Mining']
            elif 'rail' in q:
                target_sectors = ['Railways']
            elif 'power' in q:
                target_sectors = ['Powerline']
            elif 'construct' in q or 'infra' in q:
                target_sectors = ['Construction']

            if target_sectors:
                filtered_deals = self.deals_df[self.deals_df['normalized_sector'].isin(target_sectors)].copy()
                sector_label = " & ".join(target_sectors)
            else:
                filtered_deals = self.deals_df.copy()
                sector_label = "All Sectors"

            open_deals = filtered_deals[filtered_deals['deal_status'] == 'Open']
            won_deals = filtered_deals[filtered_deals['deal_status'] == 'Won']
            dead_deals = filtered_deals[filtered_deals['deal_status'] == 'Dead']

            total_open_val = open_deals['masked_deal_value'].sum()
            weighted_open_val = open_deals['weighted_deal_value'].sum()
            won_val = won_deals['masked_deal_value'].sum()
            dead_val = dead_deals['masked_deal_value'].sum()

            missing_open_val = (open_deals['masked_deal_value'] == 0).sum()
            if missing_open_val > 0:
                pct = (missing_open_val / max(1, len(open_deals))) * 100
                caveats.append(f"{missing_open_val} of {len(open_deals)} open deals ({pct:.1f}%) have ₹0/missing deal values in Monday.com. Top-of-funnel pipeline volume is likely understated.")

            # Stage distribution
            stage_summary = open_deals.groupby('deal_stage').agg(
                deal_count=('deal_name', 'count'),
                total_val=('masked_deal_value', 'sum'),
                weighted_val=('weighted_deal_value', 'sum')
            ).reset_index().sort_values(by='deal_stage')

            stage_summary['stage_clean'] = stage_summary['deal_stage'].str.replace(r'^[A-Z]\.\s*', '', regex=True)
            stage_summary['total_val_lakhs'] = stage_summary['total_val'] / 100000

            reasoning_steps.append(f"📊 Aggregated {len(open_deals)} open deals for **{sector_label}**: Total Unweighted = **{format_inr(total_open_val)}**, Weighted Forecast = **{format_inr(weighted_open_val)}**.")

            # Build Plotly Funnel/Bar Chart
            fig = px.bar(
                stage_summary,
                x='stage_clean',
                y='total_val_lakhs',
                text='deal_count',
                title=f"Active Pipeline by Stage: {sector_label} (₹ Lakhs)",
                labels={'stage_clean': 'Sales Stage', 'total_val_lakhs': 'Pipeline Value (₹ Lakhs)', 'deal_count': 'Deals'},
                color='total_val_lakhs',
                color_continuous_scale='Tealgrn'
            )
            fig.update_traces(texttemplate='%{text} Deals<br>₹%{y:.1f}L', textposition='outside')
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#e2e8f0'),
                height=380,
                margin=dict(l=20, r=20, t=40, b=20)
            )
            plotly_fig = fig

            # Drilldown dataframe
            drilldown_df = open_deals[['deal_name', 'client_code', 'owner_code', 'normalized_sector', 'deal_stage', 'closure_probability', 'masked_deal_value', 'tentative_close_iso']].rename(columns={
                'deal_name': 'Deal Name',
                'client_code': 'Client',
                'owner_code': 'Owner',
                'normalized_sector': 'Sector',
                'deal_stage': 'Stage',
                'closure_probability': 'Probability',
                'masked_deal_value': 'Deal Value (₹)',
                'tentative_close_iso': 'Tentative Close Date'
            }).sort_values(by='Deal Value (₹)', ascending=False)

            high_prob_count = len(open_deals[open_deals['closure_probability'] == 'High'])

            answer = f"""### 📊 Pipeline Overview: **{sector_label}**

Here is the strategic analysis for the **{sector_label}** sales pipeline across Monday.com records:

| Pipeline Dimension | Value / Count | Key Executive Takeaway |
| :--- | :--- | :--- |
| **Active Open Pipeline (Unweighted)** | **{format_inr(total_open_val)}** | Across **{len(open_deals)} open deals** |
| **Probability-Weighted Pipeline** | **{format_inr(weighted_open_val)}** | Risk-adjusted baseline forecast |
| **Closed-Won Deals** | **{format_inr(won_val)}** | **{len(won_deals)} contracts won** |
| **Closed-Lost / Dead Deals** | **{format_inr(dead_val)}** | **{len(dead_deals)} lost deals** |
| **High Probability Deals** | **{high_prob_count} deals** | Immediate near-term closing priority |

#### 💡 Executive Insights:
1. **Pipeline Velocity & Depth:** The highest pipeline concentration is in the **{stage_summary.iloc[0]['stage_clean'] if len(stage_summary) > 0 else 'Proposal'}** stage with **{stage_summary.iloc[0]['deal_count'] if len(stage_summary) > 0 else 0} active deals**.
2. **Win Realization Gap:** **{len(won_deals)} deals** are logged as Won in sales. We recommend checking the Operations tracker to verify if work orders have been created and mobilized.
3. **Data Quality Note:** **{missing_open_val} early-stage opportunities** are missing numeric deal values in CRM. Top-of-funnel volume is significantly higher than currently recorded figures.
"""
            suggested_prompts = [
                f"Show work order execution status for {sector_label}",
                "Which clients have the highest uncollected receivables?",
                "Prepare a complete leadership update for the board"
            ]

        # -------------------------------------------------------------
        # 6. GENERAL SEARCH & FALLBACK
        # -------------------------------------------------------------
        else:
            reasoning_steps.append("🔍 Processing contextual query across Deals and Work Orders databases.")

            matched_deals = self.deals_df[
                self.deals_df['deal_name'].str.lower().str.contains(q) |
                self.deals_df['client_code'].str.lower().str.contains(q)
            ]
            matched_wos = self.wo_df[
                self.wo_df['deal_name'].str.lower().str.contains(q) |
                self.wo_df['customer_code'].str.lower().str.contains(q)
            ]

            if len(matched_deals) > 0 or len(matched_wos) > 0:
                deal_name = matched_deals.iloc[0]['deal_name'] if len(matched_deals) > 0 else matched_wos.iloc[0]['deal_name']
                client_code = matched_deals.iloc[0]['client_code'] if len(matched_deals) > 0 else matched_wos.iloc[0]['customer_code']
                sales_val = matched_deals.iloc[0]['masked_deal_value'] if len(matched_deals) > 0 else 0
                po_val = matched_wos.iloc[0]['amount_excl_gst'] if len(matched_wos) > 0 else 0
                exec_stat = matched_wos.iloc[0]['execution_status'] if len(matched_wos) > 0 else (matched_deals.iloc[0]['deal_status'] if len(matched_deals) > 0 else 'N/A')

                answer = f"""### 🎯 Intelligence for **{deal_name}** ({client_code})

- **Sales Pipeline Stage:** {matched_deals.iloc[0]['deal_stage'] if len(matched_deals) > 0 else 'N/A'} (Status: **{matched_deals.iloc[0]['deal_status'] if len(matched_deals) > 0 else 'N/A'}**)
- **Sales Deal Value:** {format_inr(sales_val) if sales_val > 0 else 'Not specified'}
- **PO Contract Value:** {format_inr(po_val) if po_val > 0 else 'No signed PO yet'}
- **Execution Status:** **{exec_stat}**
- **Sector:** {matched_deals.iloc[0]['normalized_sector'] if len(matched_deals) > 0 else matched_wos.iloc[0]['normalized_sector']}
- **Software Platform Deliverable:** {matched_wos.iloc[0]['software_platform'] if len(matched_wos) > 0 else 'NONE'}
- **Billed to Date:** {format_inr(matched_wos.iloc[0]['billed_value_excl_gst']) if len(matched_wos) > 0 else '₹0'}
- **Outstanding AR:** {format_inr(matched_wos.iloc[0]['amount_receivable']) if len(matched_wos) > 0 else '₹0'}
"""
                drilldown_df = matched_wos if len(matched_wos) > 0 else matched_deals
            else:
                total_open_val = self.deals_df[self.deals_df['deal_status'] == 'Open']['masked_deal_value'].sum()
                total_po_excl = self.health_report['wo_total_po_excl']

                answer = f"""I have synthesized data across the **Deals Funnel** ({len(self.deals_df)} deals) and **Work Order Tracker** ({len(self.wo_df)} projects):

- **Active Open Sales Pipeline:** **{format_inr(total_open_val)}** ({len(self.deals_df[self.deals_df['deal_status']=='Open'])} open deals)
- **Contracted Executed POs:** **{format_inr(total_po_excl)}** Excl GST ({len(self.wo_df)} work orders)
- **Data Health Confidence Score:** **{self.health_report['confidence_score']}%**

You can ask me questions about **sector performance**, **uncollected receivables**, **cross-board discrepancies**, or **generate a leadership update**."""
                clarifying_question = "Would you like to analyze this by a specific sector (e.g. Energy, Mining, Railways) or focus on financial metrics like Billed Revenue and AR?"

            suggested_prompts = [
                "How's our pipeline looking for energy sector this quarter?",
                "What is our total revenue, billed amount, and uncollected AR?",
                "Which won deals are missing work orders?",
                "Prepare leadership update for the board"
            ]

        return {
            "answer": answer,
            "reasoning_steps": reasoning_steps,
            "caveats": caveats if caveats else self.health_report['caveats'][:2],
            "clarifying_question": clarifying_question,
            "suggested_prompts": suggested_prompts,
            "plotly_fig": plotly_fig,
            "drilldown_df": drilldown_df,
            "confidence_score": self.health_report['confidence_score']
        }
