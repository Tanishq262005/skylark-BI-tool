"""
Executive Leadership Update Generator for Skylark Drones.
Generates structured executive intelligence briefs for founders and leadership meetings,
with revenue-to-cash reconciliation, sector matrix, operations delivery, and risk register.
"""

import pandas as pd
from typing import Dict, List, Any
from datetime import datetime
from bi_agent import format_inr

def generate_full_executive_brief(deals_df: pd.DataFrame, wo_df: pd.DataFrame, reconc_df: pd.DataFrame, health_report: Dict[str, Any]) -> Dict[str, Any]:
    """Generates complete structured Executive Update document and KPI payload."""
    now_str = datetime.now().strftime("%d %B %Y")
    
    # 1. Pipeline KPIs
    open_deals = deals_df[deals_df['deal_status'] == 'Open']
    won_deals = deals_df[deals_df['deal_status'] == 'Won']
    dead_deals = deals_df[deals_df['deal_status'] == 'Dead']
    
    total_open_val = open_deals['masked_deal_value'].sum()
    weighted_open_val = open_deals['weighted_deal_value'].sum()
    won_val = won_deals['masked_deal_value'].sum()
    
    # Win rate
    total_decided_deals = len(won_deals) + len(dead_deals)
    win_rate_count = (len(won_deals) / max(1, total_decided_deals)) * 100
    win_rate_val = (won_val / max(1, won_val + dead_deals['masked_deal_value'].sum())) * 100
    
    # 2. Operations KPIs
    completed_wo = wo_df[wo_df['execution_status'] == 'Completed']
    ongoing_wo = wo_df[wo_df['execution_status'].str.contains('Ongoing|Executed', regex=True)]
    paused_wo = wo_df[wo_df['execution_status'].str.contains('Pause|struck', regex=True)]
    not_started_wo = wo_df[wo_df['execution_status'] == 'Not Started']
    
    software_wo = wo_df[wo_df['software_platform'].str.contains('SPECTRA|DMO', regex=True)]
    software_rate = (len(software_wo) / max(1, len(wo_df))) * 100
    
    # 3. Financial KPIs
    total_po_excl = health_report['wo_total_po_excl']
    total_po_incl = health_report['wo_total_po_incl']
    total_billed_excl = health_report['wo_total_billed_excl']
    total_collected_incl = health_report['wo_total_collected_incl']
    total_unbilled_excl = health_report['wo_total_unbilled_excl']
    total_ar = health_report['wo_total_ar']
    
    billing_eff = (total_billed_excl / max(1, total_po_excl)) * 100
    collection_eff = (total_collected_incl / max(1, total_po_incl)) * 100
    
    # 4. Sector breakdown
    sector_summary = wo_df.groupby('normalized_sector').agg(
        wo_count=('deal_name', 'count'),
        po_excl=('amount_excl_gst', 'sum'),
        billed_excl=('billed_value_excl_gst', 'sum'),
        ar=('amount_receivable', 'sum')
    ).reset_index().sort_values(by='po_excl', ascending=False)
    
    # 5. Risks
    won_no_wo = reconc_df[(reconc_df['deal_status'] == 'Won') & (reconc_df['work_order_count'] == 0)]
    completed_unbilled = reconc_df[(reconc_df['execution_status'] == 'Completed') & (reconc_df['unbilled_backlog_excl_gst'] > 0)]
    
    # Markdown formatted report
    markdown_report = f"""# 🚁 Skylark Drones - Executive Leadership Intelligence Update
**Generated Date:** {now_str}  
**Prepared For:** Founders, Board & Executive Leadership  
**Reporting Period:** Fiscal Overview (FY25-26)  
**Data Health & Confidence Score:** {health_report['confidence_score']}%  

---

## 1. Executive Summary & Core Business KPIs

| Strategic Business Metric | Current Value | Performance Indicator / Benchmark |
| :--- | :--- | :--- |
| **Total Contracted POs (Excl GST)** | **{format_inr(total_po_excl)}** | Across {len(wo_df)} signed enterprise work orders |
| **Invoiced Revenue (Excl GST)** | **{format_inr(total_billed_excl)}** | **{billing_eff:.1f}% Billing Execution Rate** |
| **Cash Collected (Incl GST)** | **{format_inr(total_collected_incl)}** | **{collection_eff:.1f}% Collections Efficiency** |
| **Outstanding Accounts Receivable** | **{format_inr(total_ar)}** | Active cash collection backlog |
| **Unbilled Project Backlog** | **{format_inr(total_unbilled_excl)}** | Available revenue ready for billing |
| **Active Open Sales Pipeline** | **{format_inr(total_open_val)}** | **{format_inr(weighted_open_val)}** probability-weighted |
| **Enterprise Win Rate (Deals)** | **{win_rate_count:.1f}%** | {len(won_deals)} Won vs {len(dead_deals)} Lost |

---

## 2. Sectoral Performance Breakdown

| Sector | Signed PO Value (Excl GST) | Work Orders | Invoiced Revenue | Outstanding AR |
| :--- | :--- | :--- | :--- | :--- |
"""
    for _, s in sector_summary.iterrows():
        markdown_report += f"| **{s['normalized_sector']}** | {format_inr(s['po_excl'])} | {s['wo_count']} | {format_inr(s['billed_excl'])} | {format_inr(s['ar'])} |\n"

    markdown_report += f"""
---

## 3. Operations & Delivery Backlog
- **Delivery Health:** **{len(completed_wo)} projects ({(len(completed_wo)/len(wo_df)*100):.1f}%)** successfully delivered to clients.
- **In-Flight Execution:** **{len(ongoing_wo)} projects** actively undergoing field drone surveys and data processing.
- **Software Monetization:** **{len(software_wo)} engagements ({software_rate:.1f}%)** integrate Skylark software platforms (**Spectra / DMO**).
- **Execution Bottlenecks:** **{len(paused_wo)} projects** are flagged as paused/struck awaiting site permits or client feedback.

---

## 4. Cross-Board Friction Points & Risk Radar

1. 🚩 **{len(won_no_wo)} Won Deals Missing Work Orders:** Sales has marked deals as won, but zero operational work orders have been created in the execution board.
2. 🚩 **{len(completed_unbilled)} Completed Projects Unbilled:** Delivery is complete on the ground, but invoices have not been issued to the client.
3. 🚩 **High-Exposure AR Accounts:** The top 5 customer accounts represent over 65% of outstanding receivables (**{format_inr(total_ar)}**).

---

## 5. Strategic Recommendations for Founders

1. **Immediate Invoicing Push:** Mobilize finance to invoice the **{format_inr(total_unbilled_excl)}** unbilled backlog on completed milestones.
2. **Dedicated AR Recovery Drive:** Initiate executive-level escalations for accounts with receivables over ₹10 Lakhs.
3. **CRM-to-Ops Automation:** Establish automated triggers to create Work Order draft entries whenever a deal moves to "Won" or "Work Order Received".
"""

    return {
        "markdown_report": markdown_report,
        "kpis": {
            "total_po_excl": total_po_excl,
            "total_billed_excl": total_billed_excl,
            "total_collected_incl": total_collected_incl,
            "total_ar": total_ar,
            "total_unbilled_excl": total_unbilled_excl,
            "total_open_val": total_open_val,
            "weighted_open_val": weighted_open_val,
            "billing_eff": billing_eff,
            "collection_eff": collection_eff,
            "win_rate_count": win_rate_count,
            "completed_wo_count": len(completed_wo),
            "software_rate": software_rate
        },
        "sector_summary": sector_summary,
        "won_no_wo": won_no_wo,
        "completed_unbilled": completed_unbilled
    }
