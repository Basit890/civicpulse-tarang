
# ============================================================
# CIVICPULSE - TARANG BROADBAND
# Customer Complaint Analytics Dashboard
# Development Version 8.0
# ============================================================

import streamlit as st
import duckdb
import pandas as pd
import altair as alt
from metrics import measures

from pathlib import Path


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="CivicPulse | Tarang Broadband",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# 2. DASHBOARD STYLING
# ============================================================

st.html("""
<style>

.stApp {
    background-color: var(--background-color);
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1600px;
}

[data-testid="stSidebar"] {
    background-color: var(--secondary-background-color);
}

[data-testid="stSidebar"] label {
    color: var(--text-color);
    font-weight: 600;
}

.dashboard-header {
    background: linear-gradient(
        120deg,
        #142D49,
        #24577D
    );
    padding: 30px;
    border-radius: 12px;
    margin-bottom: 20px;
}

.dashboard-title {
    color: white;
    font-size: 32px;
    font-weight: 700;
    margin-bottom: 8px;
}

.dashboard-subtitle {
    color: #D6E5F2;
    font-size: 17px;
    margin-bottom: 10px;
}

.dashboard-period {
    color: #A8C7DF;
    font-size: 13px;
}

.section-title {
    color: var(--text-color);
    font-size: 23px;
    font-weight: 700;
    margin-top: 25px;
    margin-bottom: 15px;
}

.kpi-card {
    background-color: var(--secondary-background-color);
    padding: 22px;
    border-radius: 12px;
    border-left: 5px solid #247BA0;
    box-shadow: 0 3px 10px rgba(0,0,0,0.06);
    min-height: 180px;
}

.kpi-icon {
    font-size: 24px;
    margin-bottom: 8px;
}

.kpi-label {
    color: var(--text-color);
    font-size: 14px;
    font-weight: 600;
}

.kpi-value {
    color: var(--text-color);
    font-size: 34px;
    font-weight: 700;
    margin-top: 8px;
    margin-bottom: 8px;
}

.kpi-description {
    color: var(--text-color);
    font-size: 12px;
}

.dashboard-footer {
    color: var(--text-color);
    font-size: 12px;
    text-align: center;
    padding: 25px;
}


[data-testid="stCaptionContainer"] p {
    color: var(--text-color) !important;
    opacity: 1 !important;
    font-size: 14px !important;
}

.kpi-card {
    border-top: 1px solid rgba(128,128,128,0.25);
    border-right: 1px solid rgba(128,128,128,0.25);
    border-bottom: 1px solid rgba(128,128,128,0.25);
}


[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p,
[data-testid="stCaptionContainer"] span {
    color: var(--text-color, inherit) !important;
    opacity: 1 !important;
}

</style>
""")


# ============================================================
# 3. DATABASE CONNECTION
# ============================================================

_ROOT = Path(__file__).resolve().parent
_FULL_DB = _ROOT / "data" / "warehouse.duckdb"
_DEMO_DB = _ROOT / "demo" / "demo.duckdb"

# Laptop: full warehouse. Public deployment: stripped demo database.
DB_PATH = _FULL_DB if _FULL_DB.exists() else _DEMO_DB


@st.cache_data(ttl=300, max_entries=128, show_spinner=False)

def run_query(query, params=None):
    """
    Execute a query using the current database version.
    """

    db_version = DB_PATH.stat().st_mtime_ns

    return cached_query(
        query,
        params,
        db_version
    )


@st.cache_data(ttl=300, max_entries=128, show_spinner=False)
def cached_query(query, params, db_version):
    """
    Cache query results based on SQL, parameters
    and the database modification timestamp.
    """

    with duckdb.connect(
        str(DB_PATH),
        read_only=True
    ) as con:

        return con.execute(
            query,
            params or []
        ).df()



if not DB_PATH.exists():

    st.error(
        "The warehouse database was not found. "
        "Please build the warehouse before running "
        "the dashboard."
    )

    st.code("python pipeline/load.py all")
    st.code("python pipeline/build_warehouse.py")

    st.stop()


# ============================================================
# 4. SIDEBAR FILTERS
# ============================================================

st.sidebar.title("Dashboard Filters")

st.sidebar.caption(
    "Select a reporting period, service area "
    "and complaint category."
)


# ------------------------------------------------------------
# 4.1. Available reporting dates
# ------------------------------------------------------------

date_limits = run_query("""
    SELECT
        MIN(day) AS min_date,
        MAX(day) AS max_date
    FROM dim_calendar
""")

min_date = pd.to_datetime(
    date_limits.loc[0, "min_date"]
).date()

max_date = pd.to_datetime(
    date_limits.loc[0, "max_date"]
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

    st.error(
        "The start date cannot be later "
        "than the end date."
    )

    st.stop()


# ------------------------------------------------------------
# 4.2. Service area filter
# ------------------------------------------------------------

area_data = run_query("""
    SELECT DISTINCT area_name
    FROM dim_area
    WHERE area_name IS NOT NULL
    ORDER BY area_name
""")

area_options = (
    ["All Areas"]
    + area_data["area_name"].tolist()
)

selected_area = st.sidebar.selectbox(
    "Service Area",
    area_options
)


# ------------------------------------------------------------
# 4.3. Complaint category filter
# ------------------------------------------------------------

issue_data = run_query("""
    SELECT DISTINCT issue_standard
    FROM dim_issue
    WHERE is_fault = TRUE
    ORDER BY issue_standard
""")

issue_options = (
    ["All Issues"]
    + issue_data["issue_standard"].tolist()
)

selected_issue = st.sidebar.selectbox(
    "Complaint Category",
    issue_options
)


# ------------------------------------------------------------
# 4.4. Trend frequency
# ------------------------------------------------------------

trend_frequency = st.sidebar.radio(
    "Trend Frequency",
    ["Daily", "Weekly", "Monthly"],
    index=0
)

st.sidebar.divider()

st.sidebar.info(
    "Connected to the local CivicPulse "
    "data warehouse."
)

st.sidebar.caption(
    "CivicPulse | Team 3"
)

st.sidebar.caption(
    "Development Version 8.0"
)


# ============================================================
# 5. DASHBOARD HEADER
# ============================================================

st.html(f"""
<div class="dashboard-header">

    <div class="dashboard-title">
        CivicPulse | Tarang Broadband
    </div>

    <div class="dashboard-subtitle">
        Customer Complaint Analytics Dashboard
    </div>

    <div class="dashboard-period">
        Reporting Period:
        {start_date.strftime("%d %B %Y")}
        —
        {end_date.strftime("%d %B %Y")}
    </div>

</div>
""")


st.info(
    "Development dashboard: complaint figures are "
    "based on the current validated warehouse. "
    "Cross-channel deduplication and final business "
    "measure definitions are pending."
)


# ============================================================
# 6. DYNAMIC SQL FILTER CONDITIONS
# ============================================================

conditions = [
    "day BETWEEN ? AND ?"
]

params = [
    start_date,
    end_date
]


backlog_conditions = [
    "day = ?"
]

backlog_params = [
    end_date
]


# Apply service area filter

if selected_area != "All Areas":

    conditions.append(
        "area_name = ?"
    )

    params.append(
        selected_area
    )

    backlog_conditions.append(
        "area_name = ?"
    )

    backlog_params.append(
        selected_area
    )


# Apply complaint category filter

if selected_issue != "All Issues":

    conditions.append(
        "issue_standard = ?"
    )

    params.append(
        selected_issue
    )

    backlog_conditions.append(
        "issue_standard = ?"
    )

    backlog_params.append(
        selected_issue
    )


where_clause = " AND ".join(
    conditions
)

backlog_where_clause = " AND ".join(
    backlog_conditions
)


# ============================================================
# 7. DAILY COMPLAINT DATA
# ============================================================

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


# Create a complete reporting calendar

all_days = pd.DataFrame({
    "day": pd.date_range(
        start=start_date,
        end=end_date,
        freq="D"
    )
})


daily_data["day"] = pd.to_datetime(
    daily_data["day"]
)


# Include dates with zero complaints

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


# ============================================================
# 8. BACKLOG DATA
# ============================================================

# ------------------------------------------------------------
# 8.1. Backlog at the end of the reporting period
# ------------------------------------------------------------




# ------------------------------------------------------------
# 8.2. Daily backlog trend
# ------------------------------------------------------------

backlog_data = run_query(
    f"""
    SELECT
        day,
        SUM(open_at_end_of_day) AS backlog

    FROM daily_backlog

    WHERE {where_clause}

    GROUP BY day

    ORDER BY day
    """,
    params
)


backlog_data["day"] = pd.to_datetime(
    backlog_data["day"]
)


backlog_data = all_days.merge(
    backlog_data,
    on="day",
    how="left"
)


backlog_data["backlog"] = (
    backlog_data["backlog"]
    .fillna(0)
    .astype(int)
)


# ============================================================
# 9. KEY PERFORMANCE INDICATORS
# ============================================================

@st.cache_data(ttl=300, max_entries=128, show_spinner=False)
def calculate_measures(start, end, area, issue, db_version):
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        return {
            "volume": measures.volume(con, start, end, area, issue),
            "median": measures.median_hours_to_close(con, start, end, area, issue),
            "p90": measures.p90_hours_to_close(con, start, end, area, issue),
            "backlog": measures.open_backlog(con, end, area, issue),
            "sla": measures.share_closed_within_allowed(con, start, end, area, issue)
        }


measure_results = calculate_measures(
    start_date,
    end_date,
    None if selected_area == "All Areas" else selected_area,
    None if selected_issue == "All Issues" else selected_issue,
    DB_PATH.stat().st_mtime_ns
)

total_complaints = measure_results["volume"]
open_backlog = measure_results["backlog"]
median_hours = measure_results["median"]
p90_hours = measure_results["p90"]
sla_share = measure_results["sla"]



closed_complaints = int(
    daily_data["closed"].sum()
)


def kpi_card(icon, label, value, description):
    """
    Display a reusable KPI card.
    """

    st.html(f"""
    <div class="kpi-card">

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
        "Complaints opened during the selected period"
    )


with col2:

    kpi_card(
        "✅",
        "Closed Complaints",
        f"{closed_complaints:,}",
        "Complaints closed within the selected period, by closing date"
    )


with col3:

    kpi_card(
        "⏳",
        "Open Backlog",
        f"{open_backlog:,}",
        "Outstanding complaints at the end of the period"
    )


st.write("")


col4, col5, col6 = st.columns(3)


with col4:

    kpi_card(
        "⏱️",
        "Median Time to Close",
        f"{median_hours:.2f} h" if median_hours is not None else "N/A",
        "Median elapsed hours for complaints closed in the selected period"
    )


with col5:

    kpi_card(
        "📈",
        "90th Percentile Time to Close",
        f"{p90_hours:.2f} h" if p90_hours is not None else "N/A",
        "90th percentile of elapsed closure time"
    )


with col6:

    kpi_card(
        "🎯",
        "Closed Within Allowed Time",
        f"{sla_share:.1%}" if sla_share is not None else "N/A",
        "Provisional SLA result; unknown plans excluded"
    )


# ============================================================
# 10. REPORTING PERIOD AGGREGATION
# ============================================================

def add_period(data, frequency):
    """
    Assign each date to a daily, weekly
    or monthly reporting period.
    """

    data = data.copy()

    if frequency == "Weekly":

        data["period"] = (
            data["day"]
            .dt.to_period("W-SUN")
            .dt.start_time
        )

    elif frequency == "Monthly":

        data["period"] = (
            data["day"]
            .dt.to_period("M")
            .dt.start_time
        )

    else:

        data["period"] = data["day"]

    return data


# Aggregate opened and closed complaints

trend_data = add_period(
    daily_data,
    trend_frequency
)


trend_data = (
    trend_data
    .groupby(
        "period",
        as_index=False
    )[["opened", "closed"]]
    .sum()
)


# Aggregate backlog using the last available
# snapshot of each reporting period.

backlog_trend = add_period(
    backlog_data,
    trend_frequency
)


backlog_trend = (
    backlog_trend
    .sort_values("day")
    .groupby("period")
    .tail(1)
    .sort_values("period")
)


# ============================================================
# 11. COMPLAINT TREND CHART
# ============================================================

st.html("""
<div class="section-title">
    Complaint Trends
</div>
""")


complaint_chart_data = trend_data.rename(
    columns={
        "opened": "Opened Complaints",
        "closed": "Closed Complaints"
    }
)


complaint_chart_data = (
    complaint_chart_data.melt(
        id_vars=["period"],
        value_vars=[
            "Opened Complaints",
            "Closed Complaints"
        ],
        var_name="Measure",
        value_name="Complaints"
    )
)


complaint_chart = (
    alt.Chart(complaint_chart_data)

    .mark_line(
        point=True,
        strokeWidth=2.5
    )

    .encode(

        x=alt.X(
            "period:T",
            title="Reporting Period"
        ),

        y=alt.Y(
            "Complaints:Q",
            title="Number of Complaints",
            scale=alt.Scale(zero=True),
            axis=alt.Axis(format=",d")
        ),

        color=alt.Color(
            "Measure:N",
            scale=alt.Scale(
                domain=[
                    "Opened Complaints",
                    "Closed Complaints"
                ],
                range=[
                    "#247BA0",
                    "#159A80"
                ]
            ),
            legend=alt.Legend(
                orient="top",
                title=None
            )
        ),

        tooltip=[

            alt.Tooltip(
                "period:T",
                title="Reporting Period",
                format="%d %b %Y"
            ),

            alt.Tooltip(
                "Measure:N"
            ),

            alt.Tooltip(
                "Complaints:Q",
                format=",d"
            )

        ]

    )

    .properties(
        height=350
    )

)


with st.container(border=True):

    st.subheader(
        f"{trend_frequency} Opened and Closed Complaints"
    )

    st.altair_chart(
        complaint_chart,
        width="stretch"
    )


# ============================================================
# 12. BACKLOG TREND CHART
# ============================================================

st.html("""
<div class="section-title">
    Open Complaint Backlog
</div>
""")


backlog_chart = (
    alt.Chart(backlog_trend)

    .mark_area(
        color="#E5A34D",
        opacity=0.20,
        line={
            "color": "#D97706",
            "strokeWidth": 2.5
        },
        point=True
    )

    .encode(

        x=alt.X(
            "day:T",
            title="Reporting Date"
        ),

        y=alt.Y(
            "backlog:Q",
            title="Outstanding Complaints",
            scale=alt.Scale(zero=True),
            axis=alt.Axis(format=",d")
        ),

        tooltip=[

            alt.Tooltip(
                "day:T",
                title="Snapshot Date",
                format="%d %b %Y"
            ),

            alt.Tooltip(
                "backlog:Q",
                title="Open Backlog",
                format=",d"
            )

        ]

    )

    .properties(
        height=300
    )

)


with st.container(border=True):

    st.subheader(
        f"{trend_frequency} End-of-Period Backlog"
    )

    st.altair_chart(
        backlog_chart,
        width="stretch"
    )

    st.caption(
        "Backlog represents outstanding complaints "
        "at the end of each reporting period. "
        "Backlog snapshots are not added together."
    )


# ============================================================
# 13. COMPLAINT DISTRIBUTION
# ============================================================

st.html("""
<div class="section-title">
    Complaint Distribution
</div>
""")


# ------------------------------------------------------------
# 13.1. Complaints by issue category
# ------------------------------------------------------------

issue_distribution = run_query(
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


# ------------------------------------------------------------
# 13.2. Complaints by service area
# ------------------------------------------------------------

area_distribution = run_query(
    f"""
    SELECT
        area_name,
        SUM(tickets_opened) AS complaints

    FROM daily_tickets

    WHERE {where_clause}

    GROUP BY area_name

    HAVING SUM(tickets_opened) > 0

    ORDER BY complaints DESC, area_name

    LIMIT 10
    """,
    params
)


# ------------------------------------------------------------
# 13.3. Reusable horizontal bar chart
# ------------------------------------------------------------

def horizontal_bar_chart(
    data,
    category,
    category_title,
    color
):
    """
    Create a horizontal bar chart with
    complaint counts and data labels.
    """

    if data.empty:

        st.info(
            "No complaints found for "
            "the selected filters."
        )

        return


    bars = (
        alt.Chart(data)

        .mark_bar(
            color=color,
            cornerRadiusEnd=4,
            size=22
        )

        .encode(

            y=alt.Y(
                f"{category}:N",
                title=category_title,
                sort="-x",
                axis=alt.Axis(
                    labelLimit=300
                )
            ),

            x=alt.X(
                "complaints:Q",
                title="Opened Complaints",
                scale=alt.Scale(zero=True),
                axis=alt.Axis(
                    format=",d"
                )
            ),

            tooltip=[

                alt.Tooltip(
                    f"{category}:N",
                    title=category_title
                ),

                alt.Tooltip(
                    "complaints:Q",
                    title="Complaints",
                    format=",d"
                )

            ]

        )

    )


    labels = (
        bars.mark_text(
            align="left",
            dx=5,
            color="#777777",
            fontSize=12,
            fontWeight="bold"
        )

        .encode(
            text=alt.Text(
                "complaints:Q",
                format=",d"
            )
        )

    )


    chart = (
        bars + labels
    ).properties(
        height=max(
            100,
            len(data) * 34
        )
    )


    st.altair_chart(
        chart,
        width="stretch"
    )


# ------------------------------------------------------------
# 13.4. Display distribution charts
# ------------------------------------------------------------

chart_col1, chart_col2 = st.columns(2)


with chart_col1:

    with st.container(border=True):

        st.subheader(
            "Complaints by Category"
        )

        horizontal_bar_chart(
            issue_distribution,
            "issue_standard",
            "Complaint Category",
            "#247BA0"
        )


with chart_col2:

    with st.container(border=True):

        st.subheader(
            "Top 10 Service Areas"
        )

        horizontal_bar_chart(
            area_distribution,
            "area_name",
            "Service Area",
            "#159A80"
        )


# ============================================================
# 14. RANKED SERVICE AREA TABLE
# ============================================================

st.html("""
<div class="section-title">
    Service Area Performance
</div>
""")


# ------------------------------------------------------------
# 14.1. Opened and closed complaints by area
# ------------------------------------------------------------

area_ranking = run_query(
    f"""
    SELECT
        area_name,
        SUM(tickets_opened) AS opened,
        SUM(tickets_closed) AS closed

    FROM daily_tickets

    WHERE {where_clause}

    GROUP BY area_name

    ORDER BY opened DESC
    """,
    params
)


# ------------------------------------------------------------
# 14.2. End-of-period backlog by area
# ------------------------------------------------------------

area_backlog = run_query(
    f"""
    SELECT
        area_name,
        SUM(open_at_end_of_day) AS backlog

    FROM daily_backlog

    WHERE {backlog_where_clause}

    GROUP BY area_name
    """,
    backlog_params
)


# ------------------------------------------------------------
# 14.3. Combine complaint activity and backlog
# ------------------------------------------------------------

ranking = area_ranking.merge(
    area_backlog,
    on="area_name",
    how="outer"
)


ranking[[
    "opened",
    "closed",
    "backlog"
]] = (
    ranking[[
        "opened",
        "closed",
        "backlog"
    ]]
    .fillna(0)
    .astype(int)
)


# Sort by opened complaints

ranking = (
    ranking.sort_values(
        by=[
            "opened",
            "area_name"
        ],
        ascending=[
            False,
            True
        ]
    )
    .reset_index(drop=True)
)


# Add ranking numbers

ranking.insert(
    0,
    "Rank",
    range(
        1,
        len(ranking) + 1
    )
)


# Rename columns for dashboard presentation

ranking = ranking.rename(
    columns={
        "area_name": "Service Area",
        "opened": "Opened Complaints",
        "closed": "Closed Complaints",
        "backlog": "Open Backlog"
    }
)


# ------------------------------------------------------------
# 14.4. Display ranked table
# ------------------------------------------------------------

with st.container(border=True):

    st.subheader(
        "Service Area Ranking by Complaint Volume"
    )

    st.dataframe(
        ranking,
        hide_index=True,
        width="stretch",

        column_config={

            "Rank": st.column_config.NumberColumn(
                "Rank",
                format="%d"
            ),

            "Opened Complaints":
                st.column_config.NumberColumn(
                    "Opened Complaints",
                    format="localized"
                ),

            "Closed Complaints":
                st.column_config.NumberColumn(
                    "Closed Complaints",
                    format="localized"
                ),

            "Open Backlog":
                st.column_config.NumberColumn(
                    "Open Backlog",
                    format="localized"
                )

        }

    )

    st.caption(
        "Service areas are currently ranked by "
        "opened complaint volume, not repeat "
        "complaint rate. Repeat complaint ranking "
        "will be added after the central business "
        "measures are implemented."
    )


# ============================================================
# 15. DASHBOARD FOOTER
# ============================================================

st.divider()


st.html("""
<div class="dashboard-footer">

    CivicPulse | Tarang Broadband<br>

    Customer Complaint Analytics Dashboard<br>

    Team 3 | Development Version 8.0

</div>
""")
