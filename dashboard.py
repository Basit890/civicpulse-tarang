
import streamlit as st
import duckdb
import pandas as pd
import altair as alt
from pathlib import Path


# ==========================================================
# 1. PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="Tarang Broadband | CivicPulse",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================================
# 2. DASHBOARD STYLING
# ==========================================================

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

[data-testid="stSidebar"] label {
    color: #173B59;
    font-weight: 600;
}

.dashboard-header {
    background: linear-gradient(120deg, #142D49, #24577D);
    padding: 30px;
    border-radius: 12px;
    margin-bottom: 20px;
}

.dashboard-title {
    color: white;
    font-size: 32px;
    font-weight: 700;
}

.dashboard-subtitle {
    color: #D6E5F2;
    font-size: 17px;
    margin-top: 5px;
}

.dashboard-period {
    color: #A8C7DF;
    font-size: 13px;
    margin-top: 12px;
}

.section-title {
    color: #173B59;
    font-size: 23px;
    font-weight: 700;
    margin-top: 25px;
    margin-bottom: 15px;
}

.kpi-card {
    background: white;
    border-radius: 12px;
    padding: 22px;
    border-left: 5px solid #247BA0;
    box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    min-height: 180px;
}

.kpi-icon {
    font-size: 24px;
}

.kpi-label {
    color: #64748B;
    font-size: 14px;
    font-weight: 600;
    margin-top: 8px;
}

.kpi-value {
    color: #173B59;
    font-size: 34px;
    font-weight: 700;
    margin-top: 5px;
}

.kpi-description {
    color: #64748B;
    font-size: 12px;
    margin-top: 8px;
}

.footer {
    color: #64748B;
    text-align: center;
    font-size: 12px;
    padding: 15px;
}

</style>
""")


# ==========================================================
# 3. DATABASE CONNECTION
# ==========================================================

DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "warehouse-review"
    / "data"
    / "warehouse.duckdb"
)


def run_query(query, params=None):
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        return con.execute(query, params or []).df()


if not DB_PATH.exists():
    st.error("Warehouse database was not found.")
    st.stop()


# ==========================================================
# 4. SIDEBAR FILTERS
# ==========================================================

st.sidebar.title("Dashboard Filters")

date_limits = run_query("""
    SELECT
        MIN(day) AS min_date,
        MAX(day) AS max_date
    FROM dim_calendar
""")

min_date = date_limits["min_date"].iloc[0].date()
max_date = date_limits["max_date"].iloc[0].date()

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


area_data = run_query("""
    SELECT DISTINCT area_name
    FROM dim_area
    ORDER BY area_name
""")

area_options = (
    ["All Areas"]
    + area_data["area_name"].dropna().tolist()
)

selected_area = st.sidebar.selectbox(
    "Service Area",
    area_options
)


issue_data = run_query("""
    SELECT DISTINCT issue_standard
    FROM dim_issue
    WHERE is_fault = TRUE
    ORDER BY issue_standard
""")

issue_options = (
    ["All Issues"]
    + issue_data["issue_standard"].dropna().tolist()
)

selected_issue = st.sidebar.selectbox(
    "Issue Category",
    issue_options
)

trend_frequency = st.sidebar.radio(
    "Trend Frequency",
    ["Daily", "Weekly", "Monthly"]
)

st.sidebar.divider()

st.sidebar.info(
    "Development version connected to the review warehouse."
)


# ==========================================================
# 5. DASHBOARD HEADER
# ==========================================================

st.html(f"""
<div class="dashboard-header">
    <div class="dashboard-title">
        Tarang Broadband
    </div>
    <div class="dashboard-subtitle">
        Customer Experience & Service Performance Dashboard
    </div>
    <div class="dashboard-period">
        Reporting period:
        {start_date.strftime('%d %B %Y')}
        -
        {end_date.strftime('%d %B %Y')}
    </div>
</div>
""")

st.info(
    "Development version: cross-channel deduplication "
    "and final business measure definitions are pending."
)


# ==========================================================
# 6. DYNAMIC SQL FILTERS
# ==========================================================

conditions = ["day BETWEEN ? AND ?"]
params = [start_date, end_date]

backlog_conditions = ["day = ?"]
backlog_params = [end_date]

if selected_area != "All Areas":

    conditions.append("area_name = ?")
    params.append(selected_area)

    backlog_conditions.append("area_name = ?")
    backlog_params.append(selected_area)


if selected_issue != "All Issues":

    conditions.append("issue_standard = ?")
    params.append(selected_issue)

    backlog_conditions.append("issue_standard = ?")
    backlog_params.append(selected_issue)


where_clause = " AND ".join(conditions)

backlog_where_clause = " AND ".join(
    backlog_conditions
)


# ==========================================================
# 7. DAILY COMPLAINT DATA
# ==========================================================

daily_data = run_query(f"""
    SELECT
        day,
        SUM(tickets_opened) AS opened,
        SUM(tickets_closed) AS closed
    FROM daily_tickets
    WHERE {where_clause}
    GROUP BY day
    ORDER BY day
""", params)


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


# ==========================================================
# 8. DYNAMIC BACKLOG
# ==========================================================

backlog_result = run_query(f"""
    SELECT
        COALESCE(
            SUM(open_at_end_of_day), 0
        ) AS backlog
    FROM daily_backlog
    WHERE {backlog_where_clause}
""", backlog_params)

open_backlog = int(
    backlog_result["backlog"].iloc[0]
)


backlog_data = run_query(f"""
    SELECT
        day,
        SUM(open_at_end_of_day) AS backlog
    FROM daily_backlog
    WHERE {where_clause}
    GROUP BY day
    ORDER BY day
""", params)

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


# ==========================================================
# 9. KPI CALCULATIONS
# ==========================================================

total_complaints = int(
    daily_data["opened"].sum()
)

closed_complaints = int(
    daily_data["closed"].sum()
)


def kpi_card(
    icon,
    label,
    value,
    description,
    color="#247BA0"
):

    st.html(f"""
    <div class="kpi-card"
         style="border-left-color:{color}">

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
        "Opened Complaints",
        f"{total_complaints:,}",
        "Fault complaints created during selected period",
        "#247BA0"
    )

with col2:
    kpi_card(
        "✓",
        "Closed Complaints",
        f"{closed_complaints:,}",
        "Fault complaints closed during selected period",
        "#159A80"
    )

with col3:
    kpi_card(
        "⏳",
        "Open Backlog",
        f"{open_backlog:,}",
        "Outstanding complaints at selected end date",
        "#E5A34D"
    )


st.write("")

col4, col5, col6 = st.columns(3)

with col4:
    kpi_card(
        "🕒",
        "Median Closure Time",
        "—",
        "Awaiting central measure module",
        "#6366F1"
    )

with col5:
    kpi_card(
        "📈",
        "90th Percentile Closure Time",
        "—",
        "Awaiting central measure module",
        "#8B5CF6"
    )

with col6:
    kpi_card(
        "🎯",
        "Closed Within Time Allowed",
        "—",
        "Awaiting agreed SLA measure",
        "#159A80"
    )


# ==========================================================
# 10. TREND FREQUENCY
# ==========================================================

trend_data = daily_data.copy()

backlog_trend = backlog_data.copy()


def add_period(data, frequency):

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


trend_data = add_period(
    trend_data,
    trend_frequency
)

backlog_trend = add_period(
    backlog_trend,
    trend_frequency
)


trend_data = (
    trend_data
    .groupby("period", as_index=False)
    [["opened", "closed"]]
    .sum()
)


# Backlog is a snapshot, not a cumulative sum.
# Use the final available day of each period.

backlog_trend = (
    backlog_trend
    .sort_values("day")
    .groupby("period", as_index=False)
    .tail(1)
    .sort_values("period")
)


# ==========================================================
# 11. COMPLAINT TREND CHART
# ==========================================================

st.html("""
<div class="section-title">
    Complaint Trends
</div>
""")


with st.container(border=True):

    st.subheader(
        f"{trend_frequency} Opened and Closed Complaints"
    )

    st.caption(
        "Complaint activity during the selected reporting period."
    )

    chart_data = trend_data.rename(columns={
        "opened": "Opened Complaints",
        "closed": "Closed Complaints"
    })

    chart_data = chart_data.melt(
        id_vars="period",
        var_name="Measure",
        value_name="Complaints"
    )

    complaint_chart = (
        alt.Chart(chart_data)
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
                    title=None,
                    orient="top"
                )
            ),
            tooltip=[
                alt.Tooltip(
                    "period:T",
                    title="Period Start",
                    format="%d %b %Y"
                ),
                alt.Tooltip("Measure:N"),
                alt.Tooltip(
                    "Complaints:Q",
                    format=",d"
                )
            ]
        )
        .properties(height=350)
    )

    st.altair_chart(
        complaint_chart,
        width="stretch"
    )


# ==========================================================
# 12. DYNAMIC BACKLOG TREND
# ==========================================================

with st.container(border=True):

    st.subheader(
        f"{trend_frequency} Outstanding Backlog"
    )

    st.caption(
        "Outstanding complaints on the final selected "
        "day of each reporting period."
    )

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
        .properties(height=300)
    )

    st.altair_chart(
        backlog_chart,
        width="stretch"
    )


# ==========================================================
# 13. REUSABLE HORIZONTAL BAR CHART
# ==========================================================

def horizontal_bar_chart(
    data,
    category,
    category_title,
    color
):

    if data.empty:

        st.info(
            "No complaints found for the selected filters."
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
                sort="-x",
                title=None,
                axis=alt.Axis(
                    labelLimit=300
                )
            ),
            x=alt.X(
                "complaints:Q",
                title="Opened Complaints",
                axis=alt.Axis(format=",d"),
                scale=alt.Scale(zero=True)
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

    labels = bars.mark_text(
        align="left",
        dx=5,
        color="#173B59"
    ).encode(
        text=alt.Text(
            "complaints:Q",
            format=",d"
        )
    )

    chart = (
        bars + labels
    ).properties(
        height=max(100, len(data) * 34)
    )

    st.altair_chart(
        chart,
        width="stretch"
    )


# ==========================================================
# 14. COMPLAINT DISTRIBUTION
# ==========================================================

st.html("""
<div class="section-title">
    Complaint Distribution
</div>
""")


issue_distribution = run_query(f"""
    SELECT
        issue_standard,
        SUM(tickets_opened) AS complaints
    FROM daily_tickets
    WHERE {where_clause}
    GROUP BY issue_standard
    HAVING SUM(tickets_opened) > 0
    ORDER BY complaints DESC
""", params)


area_distribution = run_query(f"""
    SELECT
        area_name,
        SUM(tickets_opened) AS complaints
    FROM daily_tickets
    WHERE {where_clause}
    GROUP BY area_name
    HAVING SUM(tickets_opened) > 0
    ORDER BY complaints DESC
    LIMIT 10
""", params)


left, right = st.columns(2)

with left:

    with st.container(border=True):

        st.subheader("Complaints by Issue")

        horizontal_bar_chart(
            issue_distribution,
            "issue_standard",
            "Issue Category",
            "#247BA0"
        )


with right:

    with st.container(border=True):

        st.subheader("Top 10 Service Areas")

        horizontal_bar_chart(
            area_distribution,
            "area_name",
            "Service Area",
            "#159A80"
        )


# ==========================================================
# 15. RANKED SERVICE AREA TABLE
# ==========================================================

st.html("""
<div class="section-title">
    Service Area Ranking
</div>
""")


ranking = run_query(f"""
    SELECT
        area_name AS area,
        SUM(tickets_opened) AS opened,
        SUM(tickets_closed) AS closed
    FROM daily_tickets
    WHERE {where_clause}
    GROUP BY area_name
    ORDER BY opened DESC, area_name
""", params)


area_backlog = run_query(f"""
    SELECT
        area_name AS area,
        SUM(open_at_end_of_day) AS backlog
    FROM daily_backlog
    WHERE {backlog_where_clause}
    GROUP BY area_name
""", backlog_params)


ranking = ranking.merge(
    area_backlog,
    on="area",
    how="outer"
)

ranking[["opened", "closed", "backlog"]] = (
    ranking[["opened", "closed", "backlog"]]
    .fillna(0)
    .astype(int)
)

ranking = ranking.sort_values(
    ["opened", "area"],
    ascending=[False, True]
).reset_index(drop=True)

ranking.insert(
    0,
    "Rank",
    range(1, len(ranking) + 1)
)

ranking = ranking.rename(columns={
    "area": "Service Area",
    "opened": "Opened Complaints",
    "closed": "Closed Complaints",
    "backlog": "Open Backlog"
})


with st.container(border=True):

    st.subheader("Service Areas by Complaint Volume")

    st.caption(
        "Ranked by opened complaint volume. "
        "Repeat complaint ranking will be integrated "
        "after the repeat measure is available."
    )

    st.dataframe(
        ranking,
        hide_index=True,
        width="stretch",
        column_config={
            "Rank": st.column_config.NumberColumn(
                format="%d"
            ),
            "Opened Complaints":
                st.column_config.NumberColumn(
                    format="localized"
                ),
            "Closed Complaints":
                st.column_config.NumberColumn(
                    format="localized"
                ),
            "Open Backlog":
                st.column_config.NumberColumn(
                    format="localized"
                )
        }
    )


# ==========================================================
# 16. FOOTER
# ==========================================================

st.divider()

st.html("""
<div class="footer">
    CivicPulse Analytics Project |
    Tarang Broadband |
    Team 3 |
    Development Version 6.0
</div>
""")
