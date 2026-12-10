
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


# Retrieve actual service areas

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


# Retrieve actual fault categories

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
        Selected reporting period:
        {start_date.strftime('%d %B %Y')}
        -
        {end_date.strftime('%d %B %Y')}
    </div>

</div>
""")


st.info(
    "Development preview: complaint figures are "
    "provisional until cross-channel deduplication "
    "and final measure definitions are completed."
)


# ==================================================
# 6. BUILD DYNAMIC SQL FILTERS
# ==================================================

conditions = [
    "day BETWEEN ? AND ?"
]

params = [
    start_date,
    end_date
]


if area != "All Areas":

    conditions.append("area_name = ?")
    params.append(area)


if issue != "All Issues":

    conditions.append("issue_standard = ?")
    params.append(issue)


where_clause = " AND ".join(conditions)


# ==================================================
# 7. RETRIEVE DAILY COMPLAINT DATA
# ==================================================

daily_data = run_query(
    f"""
    SELECT
        day,
        SUM(tickets_opened) AS opened,
        SUM(tickets_closed) AS closed
    FROM daily_tickets
    WHERE {where_clause}
    GROUP BY day
    ORDER BY day
    """,
    params
)


# Create a complete date range

all_days = pd.DataFrame({
    "day": pd.date_range(
        start=start_date,
        end=end_date
    )
})


daily_data["day"] = pd.to_datetime(
    daily_data["day"]
)


daily_data = all_days.merge(
    daily_data,
    on="day",
    how="left"
)


daily_data[["opened", "closed"]] = (
    daily_data[["opened", "closed"]]
    .fillna(0)
    .astype(int)
)


# ==================================================
# 8. CALCULATE PROVISIONAL KPI VALUES
# ==================================================

total_complaints = int(
    daily_data["opened"].sum()
)


closed_complaints = int(
    daily_data["closed"].sum()
)


# Overall backlog on the selected end date.
# Area/category backlog is awaiting warehouse changes.

backlog = run_query(
    """
    SELECT open_at_end_of_day
    FROM daily_backlog
    WHERE day = ?
    """,
    [end_date]
)


if (
    area == "All Areas"
    and issue == "All Issues"
    and not backlog.empty
):

    backlog_value = (
        f"{int(backlog['open_at_end_of_day'].iloc[0]):,}"
    )

    backlog_description = (
        "Outstanding at selected end date"
    )

else:

    backlog_value = "—"

    backlog_description = (
        "Filtered backlog awaiting warehouse update"
    )


# ==================================================
# 9. REUSABLE KPI CARD FUNCTION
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
# 10. KEY PERFORMANCE INDICATORS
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
        "Fault records opened in selected period",
        "#247BA0"
    )


with col2:

    kpi_card(
        "✓",
        "Closed Complaints",
        f"{closed_complaints:,}",
        "Fault records closed in selected period",
        "#159A80"
    )


with col3:

    kpi_card(
        "⏳",
        "Open Backlog",
        backlog_value,
        backlog_description,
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
# 11. DAILY COMPLAINT TRENDS
# ==================================================

st.html("""
<div class="section-title">
    Daily Complaint Trends
</div>
""")


with st.container(border=True):

    st.subheader("Opened and Closed Complaints")

    st.caption(
        "Daily complaint activity within "
        "the selected reporting period."
    )

    chart_data = daily_data.rename(
        columns={
            "opened": "Opened Complaints",
            "closed": "Closed Complaints"
        }
    )

    st.line_chart(
        chart_data,
        x="day",
        y=[
            "Opened Complaints",
            "Closed Complaints"
        ],
        color=[
            "#247BA0",
            "#159A80"
        ],
        height=350
    )


# ==================================================
# 12. OPEN BACKLOG TREND
# ==================================================

st.html("""
<div class="section-title">
    Open Backlog Trend
</div>
""")


with st.container(border=True):

    if (
        area == "All Areas"
        and issue == "All Issues"
    ):

        backlog_data = run_query(
            """
            SELECT
                day,
                open_at_end_of_day
            FROM daily_backlog
            WHERE day BETWEEN ? AND ?
            ORDER BY day
            """,
            [start_date, end_date]
        )

        backlog_data = backlog_data.rename(
            columns={
                "open_at_end_of_day":
                "Outstanding Complaints"
            }
        )

        st.line_chart(
            backlog_data,
            x="day",
            y="Outstanding Complaints",
            color="#E5A34D",
            height=300
        )

        st.caption(
            "Outstanding fault tickets "
            "at the end of each day."
        )

    else:

        st.info(
            "Filtered backlog trends will be "
            "available after the warehouse "
            "supports area and issue granularity."
        )


# ==================================================
# 13. COMPLAINT DISTRIBUTION
# ==================================================

st.html("""
<div class="section-title">
    Complaint Distribution
</div>
""")


left, right = st.columns(2)


# Complaint distribution by issue

with left:

    with st.container(border=True):

        st.subheader("Complaints by Issue Category")

        issue_data = run_query(
            f"""
            SELECT
                issue_standard,
                SUM(tickets_opened) AS complaints
            FROM daily_tickets
            WHERE {where_clause}
            GROUP BY issue_standard
            HAVING SUM(tickets_opened) > 0
            ORDER BY complaints DESC
            """,
            params
        )

        if issue_data.empty:

            st.info(
                "No complaints match the filters."
            )

        else:

            st.bar_chart(
                issue_data,
                x="issue_standard",
                y="complaints",
                color="#247BA0",
                horizontal=True,
                height=350
            )


# Complaint distribution by area

with right:

    with st.container(border=True):

        st.subheader("Top 10 Areas by Complaint Volume")

        area_data = run_query(
            f"""
            SELECT
                area_name,
                SUM(tickets_opened) AS complaints
            FROM daily_tickets
            WHERE {where_clause}
            GROUP BY area_name
            HAVING SUM(tickets_opened) > 0
            ORDER BY complaints DESC
            LIMIT 10
            """,
            params
        )

        if area_data.empty:

            st.info(
                "No complaints match the filters."
            )

        else:

            st.bar_chart(
                area_data,
                x="area_name",
                y="complaints",
                color="#159A80",
                horizontal=True,
                height=350
            )


# ==================================================
# 14. AREA COMPLAINT VOLUME RANKING
# ==================================================

st.html("""
<div class="section-title">
    Area Complaint Volume Ranking
</div>
""")


ranking = run_query(
    f"""
    SELECT
        area_name AS area,
        SUM(tickets_opened) AS opened,
        SUM(tickets_closed) AS closed
    FROM daily_tickets
    WHERE {where_clause}
    GROUP BY area_name
    ORDER BY opened DESC, area_name
    """,
    params
)


ranking.insert(
    0,
    "Rank",
    range(1, len(ranking) + 1)
)


ranking = ranking.rename(
    columns={
        "area": "Service Area",
        "opened": "Opened Complaints",
        "closed": "Closed Complaints"
    }
)


st.dataframe(
    ranking,
    hide_index=True,
    width="stretch"
)


st.caption(
    "Ranking by complaint volume only. "
    "The final repeat complaint ranking "
    "will be integrated separately."
)


# ==================================================
# 15. DASHBOARD FOOTER
# ==================================================

st.divider()


st.html("""
<div class="footer">
    Tarang Broadband | CivicPulse Analytics |
    Team 3 | Development Version
</div>
""")
