"""
Skylark Drones - Monday.com Business Intelligence Agent
Streamlit Web Application
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import os
import sys

# Ensure local imports work reliably
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data_resilience import load_and_clean_all_data
from monday_client import MondayAPIClient
from bi_agent import SkylarkBIAgent, format_inr
from executive_brief import generate_full_executive_brief

# -------------------------------------------------------------
# Streamlit Page Configuration & Custom CSS
# -------------------------------------------------------------
st.set_page_config(
    page_title="Skylark Drones BI Agent | Monday.com",
    page_icon="🚁",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom High-End Styling
st.markdown("""
<style>
    /* Dark glassmorphic styling */
    .stApp {
        background-color: #080d1a;
        color: #f1f5f9;
        font-family: 'Inter', system-ui, -apple-system, sans-serif;
    }
    
    /* Metrics card container */
    div[data-testid="metric-container"] {
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.7) 0%, rgba(15, 23, 42, 0.8) 100%);
        border: 1px solid rgba(56, 189, 248, 0.2);
        border-radius: 12px;
        padding: 16px 20px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    div[data-testid="metric-container"]:hover {
        transform: translateY(-2px);
        border-color: rgba(56, 189, 248, 0.5);
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #0b1329;
        padding: 8px;
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.08);
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 10px 20px;
        color: #94a3b8;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #0284c7 0%, #0369a1 100%) !important;
        color: #ffffff !important;
    }
    
    /* Chat message styling */
    .chat-bubble {
        padding: 14px 18px;
        border-radius: 12px;
        margin-bottom: 12px;
        font-size: 0.95rem;
        line-height: 1.6;
    }
    .chat-user {
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
        border: 1px solid #334155;
        color: #f8fafc;
        border-left: 4px solid #00f2fe;
    }
    .chat-assistant {
        background: linear-gradient(135deg, #0f172a 0%, #080d1a 100%);
        border: 1px solid #1e293b;
        color: #e2e8f0;
        border-left: 4px solid #38bdf8;
    }
    
    /* Data caveat badge */
    .caveat-badge {
        background-color: rgba(245, 158, 11, 0.12);
        border: 1px solid rgba(245, 158, 11, 0.4);
        border-radius: 8px;
        padding: 10px 14px;
        margin: 8px 0;
        font-size: 0.88rem;
        color: #fde68a;
    }
    
    /* Reasoning step pill */
    .reasoning-box {
        background-color: rgba(56, 189, 248, 0.08);
        border: 1px solid rgba(56, 189, 248, 0.25);
        border-radius: 8px;
        padding: 10px 14px;
        margin-bottom: 12px;
        font-size: 0.88rem;
        color: #bae6fd;
    }
    
    /* Status tags */
    .badge-live {
        background-color: #10b981;
        color: #ffffff;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 700;
    }
    .badge-sandbox {
        background-color: #0284c7;
        color: #ffffff;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 700;
    }
</style>
""", unsafe_allow_html=True)

# -------------------------------------------------------------
# Session State Initialization
# -------------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "👋 Hello! I am your **Skylark Business Intelligence Agent** connected to Monday.com.\n\nI dynamically monitor and synthesize data from your **Deals Funnel** and **Work Order Tracker** boards to answer executive questions on revenue, sales pipeline health, operational delivery, and cross-board discrepancies.\n\nTry clicking any quick prompt below or type your question!",
            "reasoning_steps": ["Initialized Skylark BI Agent connected to Monday.com pipeline & work orders."],
            "caveats": ["Data resilience engine is active: Normalized inconsistent dates, currency fields, and resolved cross-board links."],
            "suggested_prompts": [
                "How's our pipeline looking for energy sector this quarter?",
                "What is our total revenue, billed amount, and uncollected AR?",
                "Which won deals are missing work orders?",
                "Prepare a complete leadership update for the board"
            ]
        }
    ]

if "api_token" not in st.session_state:
    st.session_state.api_token = os.getenv("MONDAY_API_TOKEN", "")
if "deals_board_id" not in st.session_state:
    st.session_state.deals_board_id = os.getenv("MONDAY_DEALS_BOARD_ID", "")
if "wo_board_id" not in st.session_state:
    st.session_state.wo_board_id = os.getenv("MONDAY_WO_BOARD_ID", "")
if "use_live_api" not in st.session_state:
    st.session_state.use_live_api = False

# -------------------------------------------------------------
# Data Loader (Cached)
# -------------------------------------------------------------
@st.cache_data(ttl=300)
def get_cached_data(api_token: str, deals_board_id: str, wo_board_id: str, use_live: bool):
    client = MondayAPIClient(api_token, deals_board_id, wo_board_id)
    return client.load_data()

deals_df, wo_df, reconc_df, health_report, is_live_mode = get_cached_data(
    st.session_state.api_token,
    st.session_state.deals_board_id,
    st.session_state.wo_board_id,
    st.session_state.use_live_api
)

agent = SkylarkBIAgent(deals_df, wo_df, reconc_df, health_report)
exec_brief = generate_full_executive_brief(deals_df, wo_df, reconc_df, health_report)

# -------------------------------------------------------------
# Top Navigation & KPI Header
# -------------------------------------------------------------
col_title, col_status = st.columns([3, 1])
with col_title:
    st.markdown("## 🚁 Skylark Drones — Executive BI Agent")
    st.markdown("*Founder-level intelligence across Monday.com Deals & Work Orders*")

with col_status:
    if is_live_mode:
        st.markdown("<div style='text-align: right;'><span class='badge-live'>🟢 Live Monday.com API</span></div>", unsafe_allow_html=True)
    else:
        st.markdown("<div style='text-align: right;'><span class='badge-sandbox'>⚡ Dynamic Data Engine</span></div>", unsafe_allow_html=True)
    st.markdown(f"<div style='text-align: right; color: #94a3b8; font-size: 0.8rem; margin-top: 4px;'>Data Health: <b>{health_report['confidence_score']}%</b> Confidence</div>", unsafe_allow_html=True)

# Executive Top Metric Banner
m1, m2, m3, m4, m5 = st.columns(5)
with m1:
    open_pipeline = deals_df[deals_df['deal_status'] == 'Open']['masked_deal_value'].sum()
    st.metric(
        label="Active Pipeline (Deals)",
        value=format_inr(open_pipeline),
        help="Total value of unclosed deals across sales pipeline"
    )
with m2:
    st.metric(
        label="Contracted POs (Excl)",
        value=format_inr(health_report['wo_total_po_excl']),
        help="Total signed Purchase Orders in Work Orders Tracker"
    )
with m3:
    billed_val = health_report['wo_total_billed_excl']
    billing_pct = (billed_val / max(1, health_report['wo_total_po_excl'])) * 100
    st.metric(
        label="Billed Revenue (Excl)",
        value=format_inr(billed_val),
        delta=f"{billing_pct:.1f}% Billed",
        help="Total invoiced revenue to date"
    )
with m4:
    collected_val = health_report['wo_total_collected_incl']
    st.metric(
        label="Cash Collected (Incl)",
        value=format_inr(collected_val),
        help="Total cash collections realized"
    )
with m5:
    ar_val = health_report['wo_total_ar']
    st.metric(
        label="Outstanding AR",
        value=format_inr(ar_val),
        delta=f"-{format_inr(ar_val)}",
        delta_color="inverse",
        help="Accounts receivable pending collection"
    )

st.markdown("<hr style='border-color: rgba(255,255,255,0.08); margin: 16px 0;'>", unsafe_allow_html=True)

# -------------------------------------------------------------
# Main Application Tabs
# -------------------------------------------------------------
tab_chat, tab_dashboard, tab_brief, tab_health = st.tabs([
    "💬 AI Agent Chat",
    "📊 Executive BI Dashboard",
    "📑 Leadership Updates",
    "🛡️ Data Resilience & Monday Sync"
])

# -------------------------------------------------------------
# TAB 1: AI AGENT CHAT
# -------------------------------------------------------------
with tab_chat:
    # Render chat history
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.markdown(f"<div class='chat-bubble chat-user'><b>👤 Founder / Executive:</b><br>{msg['content']}</div>", unsafe_allow_html=True)
        else:
            with st.container():
                st.markdown(f"<div class='chat-bubble chat-assistant'><b>🤖 Skylark BI Agent:</b><br>{msg['content']}</div>", unsafe_allow_html=True)
                
                # Show reasoning steps if present
                if "reasoning_steps" in msg and msg["reasoning_steps"]:
                    with st.expander("🧠 Agent Step-by-Step Reasoning & Data Provenance", expanded=False):
                        for step in msg["reasoning_steps"]:
                            st.markdown(f"- {step}")
                            
                # Show data caveats if present
                if "caveats" in msg and msg["caveats"]:
                    for c in msg["caveats"]:
                        st.markdown(f"<div class='caveat-badge'>⚠️ <b>Data Quality Caveat:</b> {c}</div>", unsafe_allow_html=True)
                        
                # Show Plotly chart if present
                if "plotly_fig" in msg and msg["plotly_fig"] is not None:
                    st.plotly_chart(msg["plotly_fig"], use_container_width=True)
                    
                # Show drilldown dataframe if present
                if "drilldown_df" in msg and msg["drilldown_df"] is not None and not msg["drilldown_df"].empty:
                    with st.expander("📋 Scrutinize Relevant Monday.com Records", expanded=False):
                        st.dataframe(msg["drilldown_df"], use_container_width=True, hide_index=True)
                        csv_data = msg["drilldown_df"].to_csv(index=False)
                        st.download_button(
                            label="📥 Export Filtered Records (CSV)",
                            data=csv_data,
                            file_name="skylark_records_export.csv",
                            mime="text/csv"
                        )

    # Prompt suggestions container
    st.markdown("##### ⚡ Quick Founder Questions")
    last_msg = st.session_state.messages[-1]
    suggested = last_msg.get("suggested_prompts", [
        "How's our pipeline looking for energy sector this quarter?",
        "What is our total revenue, billed amount, and uncollected AR?",
        "Which won deals are missing work orders?",
        "Prepare a complete leadership update for the board"
    ])
    
    col_p1, col_p2 = st.columns(2)
    col_p3, col_p4 = st.columns(2)
    
    clicked_prompt = None
    if len(suggested) > 0 and col_p1.button(suggested[0], key="btn_p1", use_container_width=True):
        clicked_prompt = suggested[0]
    if len(suggested) > 1 and col_p2.button(suggested[1], key="btn_p2", use_container_width=True):
        clicked_prompt = suggested[1]
    if len(suggested) > 2 and col_p3.button(suggested[2], key="btn_p3", use_container_width=True):
        clicked_prompt = suggested[2]
    if len(suggested) > 3 and col_p4.button(suggested[3], key="btn_p4", use_container_width=True):
        clicked_prompt = suggested[3]

    # Chat Input Box
    user_input = st.chat_input("Ask any founder-level business question across Monday.com boards...")
    prompt_to_run = clicked_prompt or user_input

    if prompt_to_run:
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt_to_run})
        
        # Execute query via agent
        with st.spinner("Analyzing Monday.com Deals & Work Orders..."):
            res = agent.ask(prompt_to_run)
            st.session_state.messages.append({
                "role": "assistant",
                "content": res["answer"],
                "reasoning_steps": res["reasoning_steps"],
                "caveats": res["caveats"],
                "clarifying_question": res["clarifying_question"],
                "suggested_prompts": res["suggested_prompts"],
                "plotly_fig": res["plotly_fig"],
                "drilldown_df": res["drilldown_df"]
            })
        st.rerun()

# -------------------------------------------------------------
# TAB 2: EXECUTIVE BI DASHBOARD
# -------------------------------------------------------------
with tab_dashboard:
    st.markdown("### 📊 Interactive Executive Business Intelligence")
    
    # Filter controls
    f_col1, f_col2, f_col3 = st.columns(3)
    with f_col1:
        sectors = ["All Sectors"] + sorted(deals_df['normalized_sector'].unique().tolist())
        selected_sector = st.selectbox("Filter by Sector", sectors, index=0)
    with f_col2:
        owners = ["All Owners"] + sorted(deals_df['owner_code'].unique().tolist())
        selected_owner = st.selectbox("Filter by Sales / BD Owner", owners, index=0)
    with f_col3:
        exec_statuses = ["All Statuses"] + sorted(wo_df['execution_status'].unique().tolist())
        selected_status = st.selectbox("Filter by Execution Status", exec_statuses, index=0)

    # Filter dataframes
    f_deals = deals_df.copy()
    f_wo = wo_df.copy()
    
    if selected_sector != "All Sectors":
        f_deals = f_deals[f_deals['normalized_sector'] == selected_sector]
        f_wo = f_wo[f_wo['normalized_sector'] == selected_sector]
    if selected_owner != "All Owners":
        f_deals = f_deals[f_deals['owner_code'] == selected_owner]
        f_wo = f_wo[f_wo['bd_kam_code'] == selected_owner]
    if selected_status != "All Statuses":
        f_wo = f_wo[f_wo['execution_status'] == selected_status]

    c_chart1, c_chart2 = st.columns(2)
    with c_chart1:
        # Pipeline by Stage
        stage_df = f_deals.groupby('deal_stage').agg(
            deals_count=('deal_name', 'count'),
            total_val=('masked_deal_value', 'sum')
        ).reset_index().sort_values(by='deal_stage')
        stage_df['stage_clean'] = stage_df['deal_stage'].str.replace(r'^[A-Z]\.\s*', '', regex=True)
        stage_df['val_lakhs'] = stage_df['total_val'] / 100000

        fig_funnel = px.bar(
            stage_df,
            x='stage_clean',
            y='val_lakhs',
            text='deals_count',
            title="Sales Pipeline Distribution by Stage (₹ Lakhs)",
            labels={'stage_clean': 'Stage', 'val_lakhs': 'Pipeline Value (₹ Lakhs)'},
            color='val_lakhs',
            color_continuous_scale='Blues'
        )
        fig_funnel.update_traces(texttemplate='%{text} Deals<br>₹%{y:.1f}L', textposition='outside')
        fig_funnel.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='#e2e8f0'), height=360)
        st.plotly_chart(fig_funnel, use_container_width=True)

    with c_chart2:
        # Operations Execution Status
        exec_pie = f_wo.groupby('execution_status').agg(count=('deal_name', 'count')).reset_index()
        fig_ops = px.pie(
            exec_pie,
            names='execution_status',
            values='count',
            title=f"Operations Execution Breakdown ({len(f_wo)} Work Orders)",
            color_discrete_sequence=['#10b981', '#38bdf8', '#f59e0b', '#f43f5e', '#7928ca'],
            hole=0.45
        )
        fig_ops.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='#e2e8f0'), height=360)
        st.plotly_chart(fig_ops, use_container_width=True)

    c_chart3, c_chart4 = st.columns(2)
    with c_chart3:
        # Sector comparison PO vs Billed
        sec_comp = f_wo.groupby('normalized_sector').agg(
            po_lakhs=('amount_excl_gst', lambda x: x.sum() / 100000),
            billed_lakhs=('billed_value_excl_gst', lambda x: x.sum() / 100000)
        ).reset_index()

        fig_sec = go.Figure(data=[
            go.Bar(name='Contracted PO (Excl)', x=sec_comp['normalized_sector'], y=sec_comp['po_lakhs'], marker_color='#0284c7'),
            go.Bar(name='Billed Revenue (Excl)', x=sec_comp['normalized_sector'], y=sec_comp['billed_lakhs'], marker_color='#10b981')
        ])
        fig_sec.update_layout(
            title="Sector Performance: Contracted PO vs Billed Revenue (₹ Lakhs)",
            barmode='group',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#e2e8f0'),
            height=360
        )
        st.plotly_chart(fig_sec, use_container_width=True)

    with c_chart4:
        # Top Accounts by Receivable (AR)
        ar_comp = f_wo[f_wo['amount_receivable'] > 0].groupby('customer_code').agg(
            ar_lakhs=('amount_receivable', lambda x: x.sum() / 100000)
        ).reset_index().sort_values(by='ar_lakhs', ascending=False).head(8)

        fig_ar = px.bar(
            ar_comp,
            x='customer_code',
            y='ar_lakhs',
            title="Top Accounts by Outstanding AR (₹ Lakhs)",
            labels={'customer_code': 'Customer', 'ar_lakhs': 'AR (₹ Lakhs)'},
            color='ar_lakhs',
            color_continuous_scale='Reds'
        )
        fig_ar.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='#e2e8f0'), height=360)
        st.plotly_chart(fig_ar, use_container_width=True)

    st.markdown("#### 📋 Filtered Records Explorer")
    st.dataframe(f_wo[['deal_name', 'customer_code', 'normalized_sector', 'execution_status', 'amount_excl_gst', 'billed_value_excl_gst', 'amount_receivable', 'software_platform']].rename(columns={
        'deal_name': 'Project Name',
        'customer_code': 'Customer',
        'normalized_sector': 'Sector',
        'execution_status': 'Status',
        'amount_excl_gst': 'PO Excl GST (₹)',
        'billed_value_excl_gst': 'Billed Excl GST (₹)',
        'amount_receivable': 'AR (₹)',
        'software_platform': 'Software Platform'
    }), use_container_width=True, hide_index=True)

# -------------------------------------------------------------
# TAB 3: LEADERSHIP UPDATES
# -------------------------------------------------------------
with tab_brief:
    st.markdown("### 📑 1-Click Executive Leadership Update Generator")
    st.markdown("*Structured board briefing package with revenue reconciliation, delivery backlog, and risk radar.*")

    b_col1, b_col2 = st.columns([3, 1])
    with b_col2:
        st.download_button(
            label="📥 Download Leadership Brief (.md)",
            data=exec_brief["markdown_report"],
            file_name="skylark_leadership_update.md",
            mime="text/markdown",
            use_container_width=True
        )

    # Display 6 Pillars
    p1, p2, p3 = st.columns(3)
    with p1:
        st.markdown(f"""
        <div class='reasoning-box'>
            <b>1. Commercial Pipeline</b><br>
            Active Pipeline: <b>{format_inr(exec_brief['kpis']['total_open_val'])}</b><br>
            Weighted Forecast: <b>{format_inr(exec_brief['kpis']['weighted_open_val'])}</b><br>
            Win Rate: <b>{exec_brief['kpis']['win_rate_count']:.1f}%</b>
        </div>
        """, unsafe_allow_html=True)
    with p2:
        st.markdown(f"""
        <div class='reasoning-box'>
            <b>2. Financial Execution</b><br>
            Contracted POs: <b>{format_inr(exec_brief['kpis']['total_po_excl'])}</b><br>
            Billed Revenue: <b>{format_inr(exec_brief['kpis']['total_billed_excl'])}</b> ({exec_brief['kpis']['billing_eff']:.1f}%)<br>
            Cash Collected: <b>{format_inr(exec_brief['kpis']['total_collected_incl'])}</b>
        </div>
        """, unsafe_allow_html=True)
    with p3:
        st.markdown(f"""
        <div class='reasoning-box'>
            <b>3. Operations & SaaS</b><br>
            Delivered Projects: <b>{exec_brief['kpis']['completed_wo_count']}</b><br>
            Unbilled Backlog: <b>{format_inr(exec_brief['kpis']['total_unbilled_excl'])}</b><br>
            Spectra Software Attach: <b>{exec_brief['kpis']['software_rate']:.1f}%</b>
        </div>
        """, unsafe_allow_html=True)

    # Render formatted markdown
    st.markdown(exec_brief["markdown_report"])

# -------------------------------------------------------------
# TAB 4: DATA RESILIENCE & MONDAY SYNC
# -------------------------------------------------------------
with tab_health:
    st.markdown("### 🛡️ Data Resilience, Cleanliness Audit & Monday.com Sync")
    st.markdown("*Audit real-world messy data patterns, duplicate header removal, date normalizations, and live Monday.com connection.*")

    # Connection settings
    with st.expander("⚙️ Monday.com API Connection Configuration", expanded=False):
        c_tok, c_d_id, c_w_id = st.columns(3)
        with c_tok:
            new_token = st.text_input("Monday.com API v2 Token", value=st.session_state.api_token, type="password")
        with c_d_id:
            new_deals_id = st.text_input("Deals Board ID", value=st.session_state.deals_board_id)
        with c_w_id:
            new_wo_id = st.text_input("Work Orders Board ID", value=st.session_state.wo_board_id)

        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("🔌 Test Monday.com API Connection", use_container_width=True):
                client = MondayAPIClient(new_token, new_deals_id, new_wo_id)
                success, msg, boards = client.test_connection()
                if success:
                    st.success(msg)
                    if boards:
                        st.json(boards)
                else:
                    st.error(msg)
        with col_btn2:
            if st.button("💾 Save Credentials & Re-Sync", use_container_width=True):
                st.session_state.api_token = new_token
                st.session_state.deals_board_id = new_deals_id
                st.session_state.wo_board_id = new_wo_id
                st.session_state.use_live_api = bool(new_token.strip())
                st.cache_data.clear()
                st.rerun()

    # Scorecard
    st.markdown("#### 📈 Data Cleanliness & Health Audit Scorecard")
    sc1, sc2, sc3, sc4 = st.columns(4)
    with sc1:
        deals_valid_count = health_report.get('deals_valid', len(deals_df))
        deals_spurious = health_report.get('deals_spurious_removed', 0)
        st.metric("Deals Processed", f"{deals_valid_count} Valid", delta=f"{deals_spurious} Bad Headers Cleaned")
    with sc2:
        wo_valid_count = health_report.get('wo_valid', len(wo_df))
        wo_spurious = health_report.get('wo_spurious_removed', 0)
        st.metric("Work Orders Processed", f"{wo_valid_count} Valid", delta=f"{wo_spurious} Bad Headers Cleaned")
    with sc3:
        missing_val = health_report.get('deals_missing_value', 0)
        missing_pct = health_report.get('deals_missing_val_pct', 0)
        st.metric("Deals Missing ₹ Values", f"{missing_val} deals", delta=f"{missing_pct}% of Pipeline", delta_color="inverse")
    with sc4:
        matches = health_report.get('cross_board_matches', 0)
        st.metric("Cross-Board Entity Match", f"{matches} deals matched", delta="100% Normalized Keys")

    st.markdown("#### ⚠️ Active Data Quality Caveats")
    for c in health_report["caveats"]:
        st.markdown(f"- **Caveat:** {c}")

    st.markdown("#### 🔍 Cross-Board Discrepancies & Reconciliation Register")
    discrepant_table = reconc_df[reconc_df['has_discrepancy']][['deal_name', 'client_code', 'sector', 'deal_status', 'sales_deal_value', 'po_value_excl_gst', 'execution_status', 'primary_discrepancy']].rename(columns={
        'deal_name': 'Deal Name',
        'client_code': 'Client',
        'sector': 'Sector',
        'deal_status': 'Sales Status',
        'sales_deal_value': 'Sales Value (₹)',
        'po_value_excl_gst': 'PO Value (₹)',
        'execution_status': 'Execution Status',
        'primary_discrepancy': 'Discrepancy Issue'
    })
    st.dataframe(discrepant_table, use_container_width=True, hide_index=True)
