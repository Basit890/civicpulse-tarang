"""Generate the CivicPulse management findings charts.

All figures are derived from stored SQL queries.
The warehouse is opened in read-only mode.
Results are provisional and include outage-associated tickets.
"""

from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import PercentFormatter


REPORT_DIR = Path(__file__).resolve().parent
ROOT_DIR = REPORT_DIR.parent

QUERY_DIR = REPORT_DIR / "queries"
CHART_DIR = REPORT_DIR / "charts"
EVIDENCE_DIR = REPORT_DIR / "evidence"

DATABASE = ROOT_DIR / "data" / "warehouse.duckdb"

CHART_DIR.mkdir(parents=True, exist_ok=True)
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

NAVY = "#17365D"
TEAL = "#168A89"
ORANGE = "#C47735"
GREY = "#A8B5C2"
TEXT = "#263746"
GRID = "#E2E8F0"

PERIOD = "November 2025 - October 2026"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 15,
    "axes.titleweight": "bold",
    "axes.labelcolor": TEXT,
    "xtick.color": TEXT,
    "ytick.color": TEXT,
    "text.color": TEXT,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.spines.bottom": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white"
})


def read_sql(filename):
    return (QUERY_DIR / filename).read_text(
        encoding="utf-8-sig"
    )


def query(con, filename):
    return con.execute(
        read_sql(filename)
    ).fetchdf()


def display_name(value):
    names = {
        "WIFI ISSUE": "Wi-Fi Issue",
        "ONT FAULT": "ONT Fault"
    }
    return names.get(str(value), str(value).title())


def save_chart(fig, filename, source):
    fig.text(
        0.02, 0.045,
        f"Source: {source}",
        fontsize=8,
        color="#64748B"
    )

    fig.text(
        0.02, 0.02,
        f"Tarang Broadband | {PERIOD} | Provisional baseline",
        fontsize=8,
        color="#64748B"
    )

    fig.tight_layout(rect=[0, 0.08, 1, 1])

    output = CHART_DIR / filename

    fig.savefig(
        output,
        dpi=300,
        bbox_inches="tight",
        facecolor="white"
    )

    plt.close(fig)

    print(f"Generated: {output.name}")


def horizontal_chart(
    data,
    category,
    value,
    title,
    xlabel,
    filename,
    source,
    highlight=None,
    percentage=False,
    decimals=0,
    benchmark=None,
    figsize=(10, 7)
):
    data = data.reset_index(drop=True)

    labels = data[category].map(display_name)
    values = data[value].astype(float)

    highlight = set(highlight or [])

    colors = [
        ORANGE if name in highlight else NAVY
        for name in data[category]
    ]

    fig, ax = plt.subplots(figsize=figsize)

    bars = ax.barh(
        labels,
        values,
        color=colors,
        height=0.65
    )

    ax.invert_yaxis()
    ax.set_title(title, loc="left", pad=45 if benchmark is not None else 20)
    ax.set_xlabel(xlabel)
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", length=0)

    if percentage:
        ax.set_xlim(0, 108)
        ax.set_xticks(range(0, 101, 20))
        ax.xaxis.set_major_formatter(
            PercentFormatter(100)
        )
    else:
        ax.set_xlim(
            0, max(values.max() * 1.18, 1)
        )

    for bar, val in zip(bars, values):
        label = f"{val:,.{decimals}f}"

        if percentage:
            label += "%"

        ax.annotate(
            label,
            (
                bar.get_width(),
                bar.get_y() + bar.get_height() / 2
            ),
            xytext=(-8 if percentage else 6, 0),
            textcoords="offset points",
            va="center",
            ha="right" if percentage else "left",
            color="white" if percentage else TEXT,
            fontsize=10,
            fontweight="bold"
        )

    if benchmark is not None:
        ax.axvline(
            benchmark,
            color=TEAL,
            linestyle="--",
            linewidth=2,
            label=f"Overall FTR: {benchmark:.1f}%"
        )
        ax.legend(
            loc="lower right",
            bbox_to_anchor=(1, 1.01),
            frameon=False
        )

    save_chart(fig, filename, source)


def main():

    with duckdb.connect(
        str(DATABASE),
        read_only=True
    ) as con:

        for filename in [
            "00_canonical_faults.sql",
            "00_repeat_base.sql",
            "06_ftr_base.sql"
        ]:
            con.execute(read_sql(filename))

        summary = query(
            con, "01_repeat_summary.sql"
        )

        areas = query(
            con, "02_repeat_by_area.sql"
        )

        issues = query(
            con, "03_repeat_by_issue.sql"
        )

        months = query(
            con, "04_repeat_by_month.sql"
        )

        savings = query(
            con, "05_savings_scenario.sql"
        )

        ftr_summary = query(
            con, "07_ftr_summary.sql"
        )

        ftr_areas = query(
            con, "08_ftr_by_area.sql"
        )

    total_repeats = int(
        areas["repeat_tickets"].sum()
    )

    total_eligible = int(
        areas["eligible_tickets"].sum()
    )

    benchmark_repeat = (
        total_repeats / total_eligible
    )

    benchmark_ftr = (
        100
        * ftr_summary["successful_ftr"].iloc[0]
        / ftr_summary["eligible_resolutions"].iloc[0]
    )

    priority_areas = savings["area_name"].tolist()

    # Validate the chart datasets.
    assert len(areas) == 16
    assert len(issues) == 6
    assert len(months) == 12
    assert len(priority_areas) == 5

    assert issues["repeat_tickets"].sum() == total_repeats
    assert months["repeat_tickets"].sum() == total_repeats

    assert issues["eligible_tickets"].sum() == total_eligible
    assert months["eligible_tickets"].sum() == total_eligible

    assert (
        ftr_areas["eligible_resolutions"].sum()
        == ftr_summary["eligible_resolutions"].iloc[0]
    )

    assert (
        ftr_areas["successful_ftr"].sum()
        == ftr_summary["successful_ftr"].iloc[0]
    )

    # Calculate unrounded savings for chart scenarios.
    savings["annual_avoidable_exact"] = (
        savings["repeat_tickets"]
        - savings["eligible_tickets"] * benchmark_repeat
    ).clip(lower=0)

    savings["monthly_avoidable_exact"] = (
        savings["annual_avoidable_exact"] / 12
    )

    monthly_avoidable = float(
        savings["monthly_avoidable_exact"].sum()
    )

    # Save aggregate evidence.
    evidence = {
        "repeat_summary": summary,
        "repeat_by_area": areas,
        "repeat_by_issue": issues,
        "repeat_by_month": months,
        "savings_scenario": savings,
        "ftr_summary": ftr_summary,
        "ftr_by_area": ftr_areas
    }

    for name, frame in evidence.items():
        frame.to_csv(
            EVIDENCE_DIR / f"{name}.csv",
            index=False
        )

    # CHART 1: Repeat complaints by area.
    horizontal_chart(
        data=areas.sort_values(
            "repeat_tickets", ascending=False
        ),
        category="area_name",
        value="repeat_tickets",
        title="Repeat complaints by service area",
        xlabel="Number of repeat complaints",
        filename="01_repeat_by_area.png",
        source="02_repeat_by_area.sql",
        highlight=priority_areas,
        figsize=(10, 9)
    )

    # CHART 2: Repeat complaints by issue.
    horizontal_chart(
        data=issues.sort_values(
            "repeat_tickets", ascending=False
        ),
        category="issue_standard",
        value="repeat_tickets",
        title="Repeat complaints by issue type",
        xlabel="Number of repeat complaints",
        filename="02_repeat_by_issue.png",
        source="03_repeat_by_issue.sql",
        highlight=["SLOW SPEED"],
        figsize=(10, 5)
    )

    # CHART 3: Monthly volume and repeat rate.
    months = months.sort_values("reporting_month")

    labels = pd.to_datetime(
        months["reporting_month"]
    ).dt.strftime("%b %y")

    fig, (ax1, ax2) = plt.subplots(
        2, 1,
        figsize=(11, 8),
        sharex=True
    )

    ax1.bar(
        labels,
        months["repeat_tickets"],
        color=NAVY,
        width=0.65
    )

    ax1.set_title(
        "Monthly repeat complaint trends",
        loc="left",
        pad=15
    )

    ax1.set_ylabel("Repeat complaints")
    ax1.grid(axis="y", color=GRID)
    ax1.set_axisbelow(True)

    for i, value in enumerate(
        months["repeat_tickets"]
    ):
        ax1.text(
            i, value + 4,
            str(value),
            ha="center",
            fontsize=9
        )

    ax1.set_ylim(
        0, months["repeat_tickets"].max() * 1.2
    )

    ax2.plot(
        labels,
        months["repeat_rate_pct"],
        color=TEAL,
        marker="o",
        linewidth=2.5
    )

    ax2.axhline(
        benchmark_repeat * 100,
        color=ORANGE,
        linestyle="--",
        label=f"Overall: {benchmark_repeat * 100:.1f}%"
    )

    ax2.set_ylabel("Repeat rate")
    ax2.set_ylim(
        0,
        max(8, months["repeat_rate_pct"].max() * 1.25)
    )
    ax2.yaxis.set_major_formatter(
        PercentFormatter(100)
    )

    ax2.grid(axis="y", color=GRID)
    ax2.legend(frameon=False)

    for i, value in enumerate(
        months["repeat_rate_pct"]
    ):
        ax2.text(
            i, value + 0.2,
            f"{value:.1f}%",
            ha="center",
            fontsize=8
        )

    plt.setp(
        ax2.get_xticklabels(),
        rotation=35,
        ha="right"
    )

    save_chart(
        fig,
        "03_monthly_repeat_trend.png",
        "04_repeat_by_month.sql"
    )

    # CHART 4: FTR by priority area.
    priority_ftr = ftr_areas[
        ftr_areas["area_name"].isin(priority_areas)
    ].sort_values("ftr_pct")

    horizontal_chart(
        data=priority_ftr,
        category="area_name",
        value="ftr_pct",
        title="First-time resolution in priority areas",
        xlabel="First-time resolution rate",
        filename="04_ftr_by_area.png",
        source="08_ftr_by_area.sql; 07_ftr_summary.sql",
        highlight=priority_areas,
        percentage=True,
        decimals=1,
        benchmark=benchmark_ftr,
        figsize=(10, 5)
    )

    # CHART 5: Potential monthly reduction.
    horizontal_chart(
        data=savings.sort_values(
            "monthly_avoidable_exact",
            ascending=False
        ),
        category="area_name",
        value="monthly_avoidable_exact",
        title="Potential reduction in repeat complaints",
        xlabel="Potentially avoidable repeats per month",
        filename="05_avoidable_repeats.png",
        source="05_savings_scenario.sql",
        highlight=priority_areas,
        decimals=1,
        figsize=(10, 5)
    )

    # CHART 6: Conditional technician visit savings.
    scenarios = pd.DataFrame({
        "visit_conversion_pct": [25, 50, 75, 100]
    })

    scenarios["estimated_visits_saved_month"] = (
        monthly_avoidable
        * scenarios["visit_conversion_pct"] / 100
    )

    scenarios.to_csv(
        EVIDENCE_DIR / "visit_savings_scenarios.csv",
        index=False
    )

    fig, ax = plt.subplots(figsize=(10, 6))

    labels = [
        f"{v}%"
        for v in scenarios["visit_conversion_pct"]
    ]

    values = scenarios["estimated_visits_saved_month"]

    bars = ax.bar(
        labels,
        values,
        color=TEAL,
        width=0.6
    )

    ax.set_title(
        "Illustrative technician visit savings",
        loc="left",
        pad=20
    )

    ax.set_xlabel(
        "Share of avoidable repeats requiring one visit"
    )

    ax.set_ylabel("Estimated visits saved per month")
    ax.set_ylim(0, values.max() * 1.3)
    ax.grid(axis="y", color=GRID)
    ax.set_axisbelow(True)

    for bar, value in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + 0.5,
            f"{value:.1f}",
            ha="center",
            fontweight="bold"
        )

    ax.text(
        0.02, 0.96,
        "Conditional estimates, not observed visit counts.",
        transform=ax.transAxes,
        fontsize=10,
        va="top",
        color=ORANGE
    )

    save_chart(
        fig,
        "06_visit_savings_scenarios.png",
        "05_savings_scenario.sql; scenario assumptions"
    )

    print("\nCHART GENERATION SUMMARY")
    print("=" * 65)

    print(f"Repeat-eligible tickets: {total_eligible:,}")
    print(f"Repeat complaints: {total_repeats:,}")
    print(f"Overall repeat rate: {benchmark_repeat:.1%}")
    print(f"Overall FTR: {benchmark_ftr:.2f}%")

    print(
        "Annual avoidable repeats: "
        f"{monthly_avoidable * 12:.2f}"
    )

    print(
        "Monthly avoidable repeats: "
        f"{monthly_avoidable:.2f}"
    )

    print("\nAll chart data validation checks PASSED.")
    print("Six charts generated successfully.")


if __name__ == "__main__":
    main()
