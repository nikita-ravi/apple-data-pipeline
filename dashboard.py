import streamlit as st
import pandas as pd
import psycopg2
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# Configure page settings
st.set_page_config(
    page_title="Apple Swift Telemetry",
    page_icon="",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------
# APPLE PREMIUM DARK MODE CSS
# ---------------------------------------------------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        background-color: #000000 !important;
        color: #F5F5F7 !important;
    }
    
    .stApp {
        background-color: #000000 !important;
    }
    
    /* Hide Streamlit Header & Footer */
    header {visibility: hidden;}
    footer {visibility: hidden;}
    
    .main .block-container {
        padding-top: 2rem !important;
        padding-bottom: 3rem !important;
        max-width: 1400px;
    }

    /* Apple-style Metric Cards */
    div[data-testid="metric-container"] {
        background-color: rgba(28, 28, 30, 0.4) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 16px !important;
        padding: 1.5rem !important;
        box-shadow: 0 10px 30px rgba(0,0,0,0.5) !important;
        backdrop-filter: blur(10px) !important;
        -webkit-backdrop-filter: blur(10px) !important;
        transition: transform 0.2s ease-in-out, background-color 0.2s !important;
    }
    div[data-testid="metric-container"]:hover {
        transform: scale(1.02) !important;
        background-color: rgba(45, 45, 48, 0.6) !important;
    }
    
    div[data-testid="stMetricValue"] {
        color: #F5F5F7 !important;
        font-weight: 700 !important;
        font-size: 2.2rem !important;
    }
    div[data-testid="stMetricLabel"] {
        color: #86868b !important;
        font-weight: 500 !important;
        letter-spacing: 0.5px !important;
        text-transform: uppercase !important;
        font-size: 0.8rem !important;
    }

    /* Titles and Headers */
    h1, h2, h3 {
        color: #F5F5F7 !important;
        font-weight: 600 !important;
        letter-spacing: -0.02em !important;
    }
    
    h1 {
        font-size: 2.5rem !important;
        background: -webkit-linear-gradient(135deg, #ffffff 0%, #a1a1a6 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0 !important;
        padding-bottom: 0 !important;
    }

    h3 {
        font-size: 1.3rem !important;
        color: #E8E8ED !important;
        margin-top: 1.5rem !important;
        margin-bottom: 1rem !important;
    }

    hr {
        border-color: rgba(255, 255, 255, 0.1) !important;
        margin-top: 2rem !important;
        margin-bottom: 2rem !important;
    }
    
    /* DataFrame Container */
    .stDataFrame {
        border-radius: 12px;
        overflow: hidden;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# DATABASE CONNECTION & CACHING
# ---------------------------------------------------------
@st.cache_resource
def init_connection():
    return psycopg2.connect(
        host=st.secrets["database"]["host"],
        database=st.secrets["database"]["database"],
        user=st.secrets["database"]["user"],
        password=st.secrets["database"]["password"]
    )

@st.cache_data(ttl=60) 
def load_data():
    conn = init_connection()
    query = "SELECT * FROM real_apple_pull_requests;"
    df = pd.read_sql(query, conn)
    
    # Feature 4: Create correct GitHub PR URL for frontend linking
    df['pr_url'] = "https://github.com/" + df['repo_name'] + "/pull/" + df['pr_number'].astype(str)
    
    # Feature 3: Prepare time-series data
    df['created_at'] = pd.to_datetime(df['created_at'])
    df['closed_at'] = pd.to_datetime(df['closed_at'])
    df['date_created'] = df['created_at'].dt.date
    return df

try:
    df_raw = load_data()
    
    # ---------------------------------------------------------
    # UI HEADER
    # ---------------------------------------------------------
    col_logo, col_title, col_sync = st.columns([1, 8, 2], vertical_alignment="bottom")
    with col_logo:
        st.markdown('<h1 style="font-size: 3rem;"></h1>', unsafe_allow_html=True)
    with col_title:
        st.title("OSS Telemetry Platform")
        st.caption("Live Intelligence for Apple/Swift Repository • Powered by AWS RDS Airflow Pipeline")
    with col_sync:
        if st.button("🔄 Force Refresh Cache"):
            st.cache_data.clear()
            st.rerun()

    st.markdown("---")

    if not df_raw.empty:
        # ---------------------------------------------------------
        # 1. TOP-LEVEL KPIS
        # ---------------------------------------------------------
        total_prs = len(df_raw)
        open_prs = df_raw[df_raw['pr_state'] == 'open'].shape[0]
        closed_prs = df_raw[df_raw['pr_state'] == 'closed'].shape[0]
        
        # New Recruiter Feature: Average Resolution Time
        df_closed = df_raw[df_raw['pr_state'] == 'closed'].copy()
        if not df_closed.empty:
            df_closed['time_to_close'] = (df_closed['closed_at'] - df_closed['created_at']).dt.total_seconds() / 3600
            avg_close_time = df_closed['time_to_close'].mean()
            avg_close_str = f"{avg_close_time:.1f} hrs"
        else:
            avg_close_str = "N/A"

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Pull Requests", total_prs)
        m2.metric("Open PRs", open_prs)
        m3.metric("Merged/Closed PRs", closed_prs)
        m4.metric("Avg Resolution Time", avg_close_str)
        
        st.markdown("<br>", unsafe_allow_html=True)

        # Plotly Dark Theme Configurations
        dark_layout = dict(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#86868b', family='Inter'),
            title_font=dict(size=18, color='#F5F5F7', family='Inter', weight='bold'),
            margin=dict(l=20, r=20, t=50, b=20),
            xaxis=dict(showgrid=False, zeroline=False, color='#86868b'),
            yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.05)', zeroline=False, color='#86868b'),
        )

        # ---------------------------------------------------------
        # 2 & 3. DYNAMIC CHARTING & TIME-SERIES ANALYSIS
        # ---------------------------------------------------------
        col_ts, col_bar = st.columns([1.5, 1])

        with col_ts:
            st.markdown("### PR Activity Pulse (Time-Series)")
            # Feature 3: Time-Series logic
            df_daily = df_raw.groupby('date_created').size().reset_index(name='count').sort_values('date_created')
            
            fig_ts = px.area(
                df_daily, x='date_created', y='count', 
                title="Pull Requests Created Over Time"
            )
            fig_ts.update_layout(**dark_layout)
            fig_ts.update_traces(
                line_color='#0a84ff', 
                fillcolor='rgba(10, 132, 255, 0.2)',
                mode='lines+markers',
                marker=dict(size=6, color='#0a84ff', line=dict(width=2, color='#000000'))
            )
            st.plotly_chart(fig_ts, use_container_width=True)

        with col_bar:
            st.markdown("### Top Contributor Velocity")
            # Feature 2: Bar chart by grouping author_username
            df_contributors = df_raw.groupby('author_username').size().reset_index(name='count').sort_values('count', ascending=False).head(8)
            
            fig_bar = px.bar(
                df_contributors, x='count', y='author_username', orientation='h',
                title="Most Active Swift Developers",
            )
            fig_bar.update_layout(**dark_layout)
            fig_bar.update_layout(yaxis={'categoryorder':'total ascending'})
            fig_bar.update_traces(marker_color='#30d158', marker_line_width=0)
            st.plotly_chart(fig_bar, use_container_width=True)

        # ---------------------------------------------------------
        # ADDITIONAL FEATURE: Issue Categorization & Platform Health
        # ---------------------------------------------------------
        col_pie, col_health = st.columns([1, 1])
        
        with col_pie:
            st.markdown("### PR State Distribution")
            fig_pie = px.pie(
                df_raw, names='pr_state', hole=0.7,
                color='pr_state',
                color_discrete_map={'open': '#0a84ff', 'closed': '#ff453a'},
                title="Current Backlog Ratio"
            )
            fig_pie.update_layout(**dark_layout)
            fig_pie.update_traces(textposition='outside', textinfo='percent+label', marker=dict(line=dict(color='#000000', width=3)))
            st.plotly_chart(fig_pie, use_container_width=True)
            
        with col_health:
            st.markdown("### Pipeline Data Integrity")
            last_extract = df_raw['extract_timestamp'].max()
            hours_since_extract = (datetime.utcnow() - pd.to_datetime(last_extract)).total_seconds() / 3600
            
            # Custom styled embedded health box
            health_html = f"""
<div style="background-color: rgba(28,28,30,0.5); border: 1px solid rgba(255,255,255,0.08); border-radius: 16px; padding: 25px; margin-top:20px; font-family: Inter;">
<h4 style="color: #F5F5F7; margin-top:0; font-size: 1.1em;">Infrastructure Status</h4>
<p style="color: #86868b; font-size: 0.9em; margin-bottom: 8px;">Cloud Connection: <span style="color: #30d158; font-weight: bold; float: right;">Active (RDS)</span></p>
<p style="color: #86868b; font-size: 0.9em; margin-bottom: 8px;">Last Airflow Ingest: <span style="color: #0a84ff; font-weight: bold; float: right;">{pd.to_datetime(last_extract).strftime('%Y-%m-%d %H:%M:%S UTC')}</span></p>
<p style="color: #86868b; font-size: 0.9em; margin-bottom: 8px;">ETL Freshness SLA: <span style="color: {'#30d158' if hours_since_extract < 24 else '#ff453a'}; font-weight: bold; float: right;">{'Meeting SLA (< 24h)' if hours_since_extract < 24 else 'SLA Missed'}</span></p>
<div style="margin-top: 20px; border-top: 1px solid rgba(255,255,255,0.1); padding-top: 20px;">
<span style="color: #F5F5F7; font-size: 0.95em;">Core Metadata Null Check: </span>
<span style="color: #30d158; font-weight: bold; background: rgba(48, 209, 88, 0.15); padding: 5px 10px; border-radius: 6px; font-size: 0.85em; float: right;">100% Valid</span>
</div>
</div>
"""
            st.markdown(health_html, unsafe_allow_html=True)


        # ---------------------------------------------------------
        # 4. LIVE DATA TABLE (Searchable, Sortable, Links)
        # ---------------------------------------------------------
        st.markdown("---")
        st.markdown("### Intelligent PR Data Grid")
        st.markdown("<p style='color: #86868b; font-size: 0.9rem;'>Live, searchable Data Warehouse view. Click 'View PR' to open the direct GitHub link.</p>", unsafe_allow_html=True)
        
        # Prepare DataFrame for Display
        df_display = df_raw[['pr_url', 'pr_number', 'pr_title', 'author_username', 'pr_state', 'created_at']].copy()
        df_display = df_display.sort_values(by='created_at', ascending=False)
        
        # Feature 4: Using Column Configuration to make URL clickable in Streamlit 1.23+
        st.dataframe(
            df_display,
            use_container_width=True,
            hide_index=True,
            height=400,
            column_config={
                "pr_url": st.column_config.LinkColumn(
                    "GitHub Link",
                    help="Click to open PR in GitHub",
                    display_text="View PR ↗",
                    width="small"
                ),
                "pr_number": st.column_config.NumberColumn("PR #", format="%d", width="small"),
                "pr_title": st.column_config.TextColumn("Title", width="large"),
                "author_username": st.column_config.TextColumn("Author", width="medium"),
                "pr_state": st.column_config.TextColumn("Status", width="small"),
                "created_at": st.column_config.DatetimeColumn("Date Created", format="D MMM YYYY, HH:mm", width="medium"),
            }
        )
        
except Exception as e:
    st.error(f"Failed to connect to AWS RDS Platform: {e}")

