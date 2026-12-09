
import streamlit as st
import duckdb
import pandas as pd
from pathlib import Path


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Tarang Broadband Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================================================
# 2. CUSTOM CSS STYLING
# ==================================================

st.html("""
<style>

.stApp {
    background-color: #F4F7FB;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1600px;
}

[data-testid="stSidebar"] {
    background-color: #E8EFF7;
}

[data-testid="stSidebar"] label,
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2 {
    color: #142D49;
}

.dashboard-header {
    background: linear-gradient(
        120deg, #142D49, #24577D
    );
    padding: 30px;
    border-radius: 12px;
    margin-bottom: 20px;
}

.dashboard-title {
    color: #FFFFFF;
    font-size: 32px;
    font-weight: 700;
    margin: 0;
}

.dashboard-subtitle {
    color: #D6E5F2;
    font-size: 17px;
    margin-top: 8px;
}

.dashboard-period {
    color: #A8C7DF;
    font-size: 13px;
    margin-top: 12px;
}

.section-title {
    color: #142D49;
    font-size: 23px;
    font-weight: 700;
    margin-top: 20px;
    margin-bottom: 15px;
}

.kpi-card {
    background-color: #FFFFFF;
    border-radius: 12px;
    padding: 22px;
    border-left: 5px solid #247BA0;
    box-shadow: 0 3px 12px rgba(0,0,0,0.06);
    margin-bottom: 12px;
    min-height: 180px;
}

.kpi-icon {
    font-size: 24px;
    margin-bottom: 8px;
}

.kpi-label {
    color: #64748B;
    font-size: 14px;
    font-weight: 500;
}

.kpi-value {
    color: #142D49;
    font-size: 34px;
    font-weight: 700;
    margin-top: 5px;
}

.kpi-description {
    color: #64748B;
    font-size: 12px;
    margin-top: 5px;
}

.footer {
    color: #64748B;
    text-align: center;
    font-size: 12px;
    padding: 20px;
}

</style>
""")


# ==================================================
# 3. DATABASE CONNECTION
# ==================================================

DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "warehouse-review"
    / "data"
    / "warehouse.duckdb"
)


def run_query(query, params=None):
    with duckdb.connect(
        str(DB_PATH),
        read_only=True
    ) as con:
        return con.execute(
            query,
            params or []
        ).df()


if not DB_PATH.exists():
    st.error("Warehouse database not found.")
    st.stop()


# ==================================================
# 4. SIDEBAR FILTERS
# ==================================================

st.sidebar.title("Dashboard Filters")

st.sidebar.markdown(
    "Select a reporting period, service area "
    "and fault category."
)


calendar = run_query("""
    SELECT
        MIN(day) AS min_date,
        MAX(day) AS max_date
    FROM dim_calendar
""")


min_date = pd.Timestamp(
    calendar["min_date"].iloc[0]
).date()

max_date = pd.Timestamp(
    calendar["max_date"].iloc[0]
).date()


start_date = st.sidebar.date_input(
    "Start Date",
    value=min_date,
    min_value=min_date,
    max_value=max_date
)


end_date = st.sidebar.date_input(
    "End Date",
    value=max_date,
    min_value=min_date,
    max_value=max_date
)


if start_date > end_date:
    st.error("Start date cannot be after end date.")
    st.stop()


# Retrieve service areas

areas = run_query("""
    SELECT DISTINCT area_name
    FROM dim_area
    ORDER BY area_name
""")


area_options = (
    ["All Areas"]
    + areas["area_name"].dropna().tolist()
)


area = st.sidebar.selectbox(
    "Service Area",
    area_options
)


# Retrieve fault categories

issues = run_query("""
    SELECT DISTINCT issue_standard
    FROM dim_issue
    WHERE is_fault = TRUE
    ORDER BY issue_standard
""")


issue_options = (
    ["All Issues"]
    + issues["issue_standard"].dropna().tolist()
)


issue = st.sidebar.selectbox(
    "Issue Category",
    issue_options
)


st.sidebar.divider()

st.sidebar.info(
    "Data source: Review warehouse\n\n"
    "Development version"
)

st.sidebar.caption(
    "Filters are available but are not yet "
    "connected to the KPI calculations."
)


# ==================================================
# 5. DASHBOARD HEADER
# ==================================================

st.html(f"""
<div class="dashboard-header">
    <div class="dashboard-title">
        TARANG BROADBAND
    </div>
    <div class="dashboard-subtitle">
        Customer Complaints &amp; Service Performance
    </div>
    <div class="dashboard-period">
        Available reporting period:
        {min_date.strftime('%d %B %Y')}
        -
        {max_date.strftime('%d %B %Y')}
    </div>
</div>
""")


st.info(
    "Development preview: KPI values represent "
    "the full review dataset. Selected filters "
    "do not yet affect these values. "
    "Cross-channel deduplication is pending."
)


# ==================================================
# 6. RETRIEVE WAREHOUSE FIGURES
# ==================================================

summary = run_query("""
    SELECT
        COUNT(*) AS total_complaints,
        COUNT(closed_at) AS closed_complaints
    FROM fact_tickets
    WHERE is_fault = TRUE
""")


total_complaints = int(
    summary["total_complaints"].iloc[0]
)


closed_complaints = int(
    summary["closed_complaints"].iloc[0]
)


backlog = run_query("""
    SELECT open_at_end_of_day
    FROM daily_backlog
    ORDER BY day DESC
    LIMIT 1
""")


open_backlog = int(
    backlog["open_at_end_of_day"].iloc[0]
)


# ==================================================
# 7. REUSABLE KPI CARD FUNCTION
# ==================================================

def kpi_card(
    icon,
    label,
    value,
    description,
    color="#247BA0"
):

    st.html(f"""
    <div class="kpi-card"
         style="border-left-color: {color};">

        <div class="kpi-icon">
            {icon}
        </div>

        <div class="kpi-label">
            {label}
        </div>

        <div class="kpi-value">
            {value}
        </div>

        <div class="kpi-description">
            {description}
        </div>

    </div>
    """)


# ==================================================
# 8. KEY PERFORMANCE INDICATORS
# ==================================================

st.html("""
<div class="section-title">
    Key Performance Indicators
</div>
""")


col1, col2, col3 = st.columns(3)


with col1:
    kpi_card(
        "📋",
        "Total Complaints",
        f"{total_complaints:,}",
        "Validated fault records",
        "#247BA0"
    )


with col2:
    kpi_card(
        "✓",
        "Closed Complaints",
        f"{closed_complaints:,}",
        "Records with closure timestamps",
        "#159A80"
    )


with col3:
    kpi_card(
        "⏳",
        "Open Backlog",
        f"{open_backlog:,}",
        "Outstanding at reporting period end",
        "#E5A34D"
    )


col4, col5, col6 = st.columns(3)


with col4:
    kpi_card(
        "🕒",
        "Median Closure Time",
        "—",
        "Awaiting measure integration",
        "#6366F1"
    )


with col5:
    kpi_card(
        "📈",
        "90th Percentile Closure Time",
        "—",
        "Awaiting measure integration",
        "#8B5CF6"
    )


with col6:
    kpi_card(
        "🎯",
        "Closed Within Time Allowed",
        "—",
        "Awaiting agreed target measure",
        "#159A80"
    )


# ==================================================
# 9. DASHBOARD FOOTER
# ==================================================

st.divider()

st.html("""
<div class="footer">
    Tarang Broadband | CivicPulse Analytics |
    Team 3 | Development Version
</div>
""")
