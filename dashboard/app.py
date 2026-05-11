"""
DASHBOARD - The visual interface

This is what users see in their browser:
- Real-time metrics (CPU, memory, cost, carbon)
- List of optimizations done
- Graphs and charts
- Buttons to run optimization

Like a car dashboard showing speed, fuel, and engine health!
"""

import streamlit as st  # Framework for creating web dashboards
import requests  # For calling the API
import pandas as pd  # For data tables
import plotly.graph_objects as go  # For graphs
import plotly.express as px
from plotly.subplots import make_subplots
import time  # For delays
from datetime import datetime
import json

# Configuration - where is the API server?
API_BASE_URL = "http://localhost:8000"

# Configure the page appearance
st.set_page_config(
    page_title="Agentic Green Cloud Optimizer",
    page_icon="☁️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom styling - make it look nice
st.markdown(
    """
    <style>
    .reportview-container .main .block-container {padding-top: 1rem; background: #0b1220;}
    .stApp {background: linear-gradient(135deg, #0b1220 0%, #1f2a48 100%); color: #e2e8f0;}
    .big-title {font-size: 2.4rem; font-weight: 900; color: #7dd3fc; margin-bottom: 0.2rem;}
    .sub-title {font-size: 1rem; color: #cbd5e1; margin-top: 0; margin-bottom: 1.0rem;}
    .section-title {font-size: 1.1rem; font-weight: 700; color: #bae6fd; margin-bottom: 0.25rem;}
    .card {background: rgba(15, 23, 42, 0.85); border-radius: 14px; border: 1px solid rgba(156, 163, 175, 0.35); padding: 14px; margin-bottom: 12px;}
    .metric-box {background: #1e293b; border-radius: 12px; padding: 12px; margin-bottom: 12px;}
    .stButton>button {color: #0f172a; background-color: #38bdf8; border: none; font-weight: 700;}
    .stButton>button:hover {background-color: #22d3ee;}
    .stButton>button:focus {outline: none; box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.35);}
    .stSlider>div>div>div>div {background: #334155;}
    .stMultiSelect>div>div>div>div {background: #1e293b;}
    .stDataFrame-stTable{background-color: #0f172a;}
    </style>
    """,
    unsafe_allow_html=True,
)

# Display the page title
st.markdown('<div class="big-title">Cloud Optimizer Dashboard</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Real-time metrics and optimization results.</div>', unsafe_allow_html=True)

# Sidebar - controls for the user
st.sidebar.header("Dashboard Controls")
# Checkbox - should we auto-refresh?
auto_refresh = st.sidebar.checkbox("Auto-refresh", value=True)
# Slider - how often?
refresh_interval = st.sidebar.slider("Refresh interval (seconds)", 1, 10, 3)

st.sidebar.markdown("---")
# Button - run optimization now
run_cycle_now = st.sidebar.button("Run Optimization Cycle Now", key="sidebar_cycle_button")

st.sidebar.info("Dashboard auto-updates with live data from the API.")

# Session state - remember data between page refreshes
if 'metrics_data' not in st.session_state:
    st.session_state.metrics_data = []
if 'actions_data' not in st.session_state:
    st.session_state.actions_data = []
if 'logs_data' not in st.session_state:
    st.session_state.logs_data = []
if 'summary' not in st.session_state:
    st.session_state.summary = {}
if 'last_fetch' not in st.session_state:
    st.session_state.last_fetch = 0.0

def fetch_data():
    """Fetch data from API backend"""
    now = time.time()
    # Avoid repeated requests between auto-refresh reruns if called more than once quickly
    if now - st.session_state.last_fetch < refresh_interval and st.session_state.summary:
        return st.session_state.summary

    try:
        response = requests.get(f"{API_BASE_URL}/dashboard/data", timeout=12)
        if response.status_code == 200:
            data = response.json()
            st.session_state.metrics_data = data.get('metrics', [])
            st.session_state.actions_data = data.get('actions', [])
            st.session_state.logs_data = data.get('logs', [])
            st.session_state.summary = data.get('summary', {})
            st.session_state.last_fetch = now
            return st.session_state.summary
    except Exception as e:
        st.error(f"Failed to connect to API: {e}")
        return {}

def create_metrics_charts():
    """Create real-time metrics visualization."""
    if not st.session_state.metrics_data:
        st.info("No metrics data available yet. Run an optimization cycle first.")
        return

    df = pd.DataFrame(st.session_state.metrics_data)
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    # Create subplots
    fig = make_subplots(
        rows=3, cols=2,
        subplot_titles=('CPU & GPU Utilization', 'Memory & Network I/O',
                       'Cost per Hour', 'Energy Consumption',
                       'Carbon Emissions', 'Performance Overview'),
        specs=[[{"secondary_y": True}, {}],
               [{}, {}],
               [{"colspan": 2}, None]]
    )

    # CPU & GPU
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['cpu_utilization'],
                            name='CPU %', line=dict(color='blue')), row=1, col=1)
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['gpu_utilization'],
                            name='GPU %', line=dict(color='red')), row=1, col=1, secondary_y=False)

    # Memory & Network
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['memory_usage'],
                            name='Memory %', line=dict(color='green')), row=1, col=2)
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['network_io'],
                            name='Network I/O', line=dict(color='orange')), row=1, col=2)

    # Cost
    fig.add_trace(go.Bar(x=df['timestamp'], y=df['cost_per_hour'],
                        name='Cost/Hour ($)', marker_color='purple'), row=2, col=1)

    # Energy
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['energy_consumption'],
                            name='Energy (kWh)', line=dict(color='brown')), row=2, col=2)

    # Carbon
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['carbon_emissions'],
                            name='CO2 (kg)', line=dict(color='darkgreen')), row=3, col=1)

    # Performance overview (CPU vs Cost)
    fig.add_trace(go.Scatter(x=df['cpu_utilization'], y=df['cost_per_hour'],
                            mode='markers', name='CPU vs Cost',
                            marker=dict(size=8, color='red', opacity=0.6)), row=3, col=1)

    fig.update_layout(height=800, showlegend=True)
    fig.update_xaxes(title_text="Time")
    fig.update_yaxes(title_text="Percentage", row=1, col=1)
    fig.update_yaxes(title_text="Usage", row=1, col=2)
    fig.update_yaxes(title_text="Cost ($)", row=2, col=1)
    fig.update_yaxes(title_text="Energy (kWh)", row=2, col=2)
    fig.update_yaxes(title_text="CO2 (kg)", row=3, col=1)

    st.plotly_chart(fig, width='stretch')

def create_actions_table():
    """Display recent optimization actions."""
    st.markdown('<div class="section-title">🔧 Recent Optimization Actions</div>', unsafe_allow_html=True)

    if not st.session_state.actions_data:
        st.info("No actions taken yet.")
        return

    df = pd.DataFrame(st.session_state.actions_data)
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    # summary cards
    total_actions = len(df)
    total_savings = df['expected_savings'].sum()
    risk_top = df['risk_level'].mode().iat[0] if not df['risk_level'].empty else 'N/A'

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Actions", total_actions)
    c2.metric("Total Savings", f"${total_savings:.2f}")
    c3.metric("Top Risk Level", risk_top.title())

    with st.expander("Show detailed actions table", expanded=False):
        # Rainbow highlight for risk
        def color_risk(val):
            colors = {'low': '#daf7dc', 'medium': '#fef9c3', 'high': '#fbcaca'}
            return f'background-color: {colors.get(val, "white")}'

        styled_df = df.style.applymap(color_risk, subset=['risk_level'])
        st.dataframe(styled_df, width='stretch')


def create_sustainability_impact():
    """Show sustainability impact visualization."""
    st.subheader(" Sustainability Impact")

    if not st.session_state.metrics_data:
        return

    df = pd.DataFrame(st.session_state.metrics_data)

    # Carbon emissions over time
    fig = px.line(df, x='timestamp', y='carbon_emissions',
                  title='Carbon Emissions Trend',
                  labels={'carbon_emissions': 'CO2 Emissions (kg)', 'timestamp': 'Time'})
    fig.update_traces(line_color='green')
    st.plotly_chart(fig, width='stretch')

    # Energy efficiency metrics
    col1, col2 = st.columns(2)
    with col1:
        avg_emissions = df['carbon_emissions'].mean()
        st.metric("Average CO2 Emissions", f"{avg_emissions:.1f} kg")
    with col2:
        energy_efficiency = (100 - df['cpu_utilization'].mean()) / df['energy_consumption'].mean()
        st.metric("Energy Efficiency Score", f"{energy_efficiency:.2f}")

def create_audit_logs():
    """Display audit logs."""
    st.markdown('<div class="section-title">📋 Audit Logs</div>', unsafe_allow_html=True)

    if not st.session_state.logs_data:
        st.info("No logs available.")
        return

    df = pd.DataFrame(st.session_state.logs_data)
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    # Filter options
    with st.expander("Filter logs", expanded=False):
        col1, col2 = st.columns(2)
        with col1:
            log_levels = st.multiselect("Filter by level", ['INFO', 'WARNING', 'ERROR'],
                                       default=['INFO', 'WARNING', 'ERROR'])
        with col2:
            show_latest = st.slider("Show latest N entries", 5, 100, 25)

    filtered_df = df[df['level'].isin(log_levels)].tail(show_latest)
    st.dataframe(filtered_df[['timestamp', 'level', 'message']], width='stretch')


def trigger_cycle():
    """Manually trigger an optimization cycle."""
    with st.spinner("Running optimization cycle..."):
        try:
            response = requests.post(f"{API_BASE_URL}/cycle", timeout=30)
            if response.status_code == 200:
                st.success("Optimization cycle completed!")
                # Force refetch in the next rerun
                st.session_state.last_fetch = 0
                time.sleep(1)  # Brief pause
                st.rerun()
            else:
                st.error(f"Failed to run cycle: {response.status_code}")
        except Exception as e:
            st.error(f"Error: {e}")

if run_cycle_now or st.button("Run Optimization Cycle", key="main_cycle_button"):
    trigger_cycle()

# Main layout
summary = fetch_data()

st.markdown('<div class="card">', unsafe_allow_html=True)
col1, col2, col3, col4 = st.columns(4)
col1.metric("Optimization Cycles", summary.get('total_cycles', 0))
col2.metric("Actions Taken", summary.get('total_actions', 0))
col3.metric("Total Savings", f"${summary.get('total_savings', 0):.2f}")
col4.metric("Avg CPU", f"{summary.get('avg_cpu', 0):.1f}%")
st.markdown('</div>', unsafe_allow_html=True)

col1, col2 = st.columns([3, 1])

with col1:
    st.markdown('<div class="section-title">📈 Real-time Metrics</div>', unsafe_allow_html=True)
    create_metrics_charts()

with col2:
    st.markdown('<div class="section-title">🎛️ Quick Controls</div>', unsafe_allow_html=True)
    st.markdown('<div class="card">', unsafe_allow_html=True)
    with st.expander('Manual cycle log', expanded=True):
        st.write('Use the sidebar button to force a new optimization cycle instantly.')
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="section-title">⚡ Cycle Summary</div>', unsafe_allow_html=True)
    with st.container():
        st.metric("Cycle Count", summary.get('total_cycles', 0))
        st.metric("Avg CPU", f"{summary.get('avg_cpu', 0):.1f}%")

create_actions_table()
create_sustainability_impact()
create_audit_logs()

# Auto-refresh
if auto_refresh:
    time.sleep(refresh_interval)
    st.rerun()

# Footer
st.markdown("---")
st.markdown("*Dashboard updates every few seconds. Connect to FastAPI backend running on localhost:8000*")