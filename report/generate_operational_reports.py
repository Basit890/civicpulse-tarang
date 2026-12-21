"""Generate Tarang Broadband operational reports.

Uses stored SQL queries and a read-only DuckDB connection.
All outputs are provisional and include outage-associated tickets.
"""

import argparse
from datetime import date, timedelta
from html import escape
from pathlib import Path

import duckdb
import pandas as pd


REPORT_DIR = Path(__file__).resolve().parent
ROOT_DIR = REPORT_DIR.parent

QUERY_DIR = REPORT_DIR / "queries"
EVIDENCE_DIR = REPORT_DIR / "evidence"
OUTPUT_DIR = REPORT_DIR / "operational"

DATABASE = ROOT_DIR / "data" / "warehouse.duckdb"


def read_sql(filename):
    return (QUERY_DIR / filename).read_text(
        encoding="utf-8-sig"
    )


def percentage(numerator, denominator):
    if denominator == 0:
        return None
    return 100.0 * numerator / denominator


def format_count(value):
    return f"{int(value):,}"


def format_pct(value):
    if pd.isna(value):
        return "N/A"
    return f"{float(value):.1f}%"


def display_area(value):
    if pd.isna(value):
        return "Unallocated"
    return str(value).title()


def prepare_views(con):
    for filename in [
        "00_canonical_faults.sql",
        "00_repeat_base.sql",
        "06_ftr_base.sql"
    ]:
        con.execute(read_sql(filename))


def render_table(headers, rows, totals):
    header_html = "".join(
        f"<th>{escape(str(h))}</th>"
        for h in headers
    )

    body_html = ""

    for row in rows:
        cells = "".join(
            f"<td>{escape(str(value))}</td>"
            for value in row
        )
        body_html += f"<tr>{cells}</tr>\n"

    total_html = "".join(
        f"<td>{escape(str(value))}</td>"
        for value in totals
    )

    return f"""
    <table>
        <thead>
            <tr>{header_html}</tr>
        </thead>
        <tbody>
            {body_html}
        </tbody>
        <tfoot>
            <tr>{total_html}</tr>
        </tfoot>
    </table>
    """


def render_report(title, metadata, table, notes):
    metadata_html = "".join(
        f"<div><strong>{escape(key)}:</strong> "
        f"{escape(str(value))}</div>"
        for key, value in metadata.items()
    )

    notes_html = "".join(
        f"<li>{escape(note)}</li>"
        for note in notes
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport"
      content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>

<style>
    @page {{
        size: A4 portrait;
        margin: 12mm;
    }}

    * {{
        box-sizing: border-box;
    }}

    body {{
        font-family: Arial, sans-serif;
        font-size: 12px;
        color: #263746;
        background: #eef2f6;
        margin: 0;
        padding: 24px;
    }}

    .report {{
        max-width: 1120px;
        margin: auto;
        padding: 30px;
        background: white;
        border: 1px solid #dbe2ea;
    }}

    .letterhead {{
        text-align: center;
        border-bottom: 3px solid #17365d;
        padding-bottom: 12px;
    }}

    .letterhead h1 {{
        color: #17365d;
        font-size: 21px;
        margin: 0 0 8px;
    }}

    .letterhead p {{
        margin: 4px 0;
        font-size: 11px;
    }}

    h2 {{
        text-align: center;
        color: #17365d;
        font-size: 19px;
        margin: 16px 0;
    }}

    .metadata {{
        display: flex;
        justify-content: space-between;
        gap: 15px;
        margin: 12px 0;
    }}

    .status {{
        color: #85551d;
        background: #fff8e8;
        border: 1px solid #ead5aa;
        padding: 7px 10px;
        margin-bottom: 12px;
        font-size: 11px;
    }}

    table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 11px;
    }}

    th {{
        background: #17365d;
        color: white;
        text-align: center;
        padding: 8px 6px;
        border: 1px solid #cbd5e1;
    }}

    td {{
        border: 1px solid #dbe2ea;
        padding: 6px;
        text-align: right;
    }}

    td:first-child {{
        text-align: left;
        font-weight: 600;
    }}

    tbody tr:nth-child(even) {{
        background: #f4f7fa;
    }}

    tfoot td {{
        background: #e2eaf3;
        color: #17365d;
        font-weight: bold;
        border-top: 2px solid #17365d;
    }}

    .weekly td:last-child {{
        text-align: left;
        font-size: 10px;
    }}

    .notes {{
        font-size: 10px;
        line-height: 1.4;
        margin-top: 14px;
    }}

    .notes h3 {{
        margin: 0 0 5px;
        color: #17365d;
    }}

    .notes ul {{
        margin: 0;
        padding-left: 18px;
    }}

    .approval {{
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 40px;
        margin-top: 28px;
        break-inside: avoid;
    }}

    .signature {{
        border-top: 1px solid #64748b;
        padding-top: 6px;
    }}

    footer {{
        border-top: 1px solid #dbe2ea;
        margin-top: 18px;
        padding-top: 7px;
        color: #64748b;
        font-size: 9px;
        text-align: center;
    }}

    @media print {{
        body {{
            background: white;
            padding: 0;
            margin: 0;
            font-size: 10px;
            print-color-adjust: exact;
            -webkit-print-color-adjust: exact;
        }}

        .report {{
            width: 100%;
            max-width: none;
            border: none;
            padding: 0;
            margin: 0;
        }}

        .letterhead {{
            padding-bottom: 7px;
            border-bottom-width: 2px;
        }}

        .letterhead h1 {{
            font-size: 18px;
            margin: 0 0 5px;
        }}

        .letterhead p {{
            font-size: 10px;
            margin: 2px 0;
        }}

        h2 {{
            font-size: 16px;
            margin: 10px 0;
        }}

        .metadata {{
            margin: 8px 0;
            font-size: 10px;
        }}

        .status {{
            font-size: 9px;
            padding: 5px 7px;
            margin-bottom: 8px;
        }}

        table {{
            font-size: 10px;
            width: 100%;
        }}

        th {{
            padding: 5px 4px;
        }}

        td {{
            padding: 4px;
        }}

        .weekly td:last-child {{
            font-size: 9px;
        }}

        thead {{
            display: table-header-group;
        }}

        tr {{
            break-inside: avoid;
        }}

        .notes {{
            font-size: 9px;
            line-height: 1.3;
            margin-top: 9px;
            break-inside: avoid;
        }}

        .notes h3 {{
            font-size: 11px;
            margin: 0 0 4px;
        }}

        .notes ul {{
            padding-left: 14px;
        }}

        .approval {{
            margin-top: 18px;
            gap: 20px;
            font-size: 10px;
            break-inside: avoid;
        }}

        .signature {{
            padding-top: 4px;
        }}

        footer {{
            margin-top: 10px;
            padding-top: 5px;
            font-size: 8px;
        }}
    }}
</style>
</head>

<body>
<main class="report">

<header class="letterhead">
    <h1>TARANG BROADBAND PRIVATE LIMITED</h1>
    <p>
        Registered Office: 3rd Floor, Infopark Road,
        Kakkanad, Kochi 682030 |
        Customer care: 0484-XXXXXXX
    </p>
    <p>CIN: UXXXXXKL20XXPTCXXXXXX</p>
</header>

<h2>{escape(title)}</h2>

<div class="metadata">
    {metadata_html}
</div>

<div class="status">
    Provisional baseline - includes outage-associated
    tickets. Pending business-rule and client review.
</div>

{table}

<section class="notes">
    <h3>Reporting notes</h3>
    <ul>{notes_html}</ul>
</section>

<section class="approval">
    <div class="signature">
        <strong>Prepared by</strong><br>
        Shakera Zia
    </div>
    <div class="signature">
        <strong>Checked by</strong><br>
        Pending
    </div>
    <div class="signature">
        <strong>Approved by</strong><br>
        Pending
    </div>
</section>

<footer>
    Tarang Broadband | CivicPulse |
    Confidential - Internal operational reporting
</footer>

</main>
</body>
</html>
"""


def validate_weekly(df):
    assert not df.empty, "Weekly report is empty"

    assert df["area_name"].is_unique, \
        "Duplicate reporting areas"

    columns = [
        "brought_forward",
        "created",
        "resolved",
        "pending",
        "beyond_time",
        "pending_unknown_sla"
    ]

    assert (df[columns] >= 0).all().all(), \
        "Negative weekly counts"

    expected_pending = (
        df["brought_forward"]
        + df["created"]
        - df["resolved"]
    )

    assert (
        expected_pending == df["pending"]
    ).all(), "Weekly backlog reconciliation failed"

    assert (
        df["beyond_time"]
        + df["pending_unknown_sla"]
        <= df["pending"]
    ).all(), "Invalid overdue or unknown SLA counts"

    print("Weekly validation: PASSED")


def validate_monthly(df):
    assert not df.empty, "Monthly report is empty"

    assert df["area_name"].is_unique, \
        "Duplicate reporting areas"

    relationships = [
        ("within_time", "sla_eligible"),
        ("repeat_tickets", "repeat_eligible"),
        ("successful_ftr", "ftr_eligible"),
        ("sla_eligible", "tickets"),
        ("repeat_eligible", "tickets"),
        ("ftr_eligible", "tickets")
    ]

    for numerator, denominator in relationships:
        assert (df[numerator] >= 0).all()
        assert (df[denominator] >= 0).all()

        assert (
            df[numerator] <= df[denominator]
        ).all(), f"Invalid {numerator}/{denominator}"

    rate_columns = [
        "within_time_pct",
        "repeat_rate_pct",
        "ftr_pct"
    ]

    for column in rate_columns:
        values = df[column].dropna()

        assert values.between(0, 100).all(), \
            f"Invalid percentage: {column}"

    print("Monthly validation: PASSED")


def generate_weekly(con, week_end):
    df = con.execute(
        read_sql("11_weekly_ticket_position.sql"),
        [week_end]
    ).fetchdf()

    validate_weekly(df)

    headers = [
        "Area",
        "Brought fwd",
        "Created",
        "Resolved",
        "Pending",
        "Beyond time",
        "Remarks"
    ]

    rows = []

    for r in df.itertuples(index=False):
        remarks = []

        if r.pending_unknown_sla > 0:
            remarks.append(
                f"Unknown SLA: {r.pending_unknown_sla}"
            )

        rows.append([
            display_area(r.area_name),
            format_count(r.brought_forward),
            format_count(r.created),
            format_count(r.resolved),
            format_count(r.pending),
            format_count(r.beyond_time),
            "; ".join(remarks) or "-"
        ])

    totals = [
        "Total",
        format_count(df["brought_forward"].sum()),
        format_count(df["created"].sum()),
        format_count(df["resolved"].sum()),
        format_count(df["pending"].sum()),
        format_count(df["beyond_time"].sum()),
        "Unknown SLA: "
        + format_count(df["pending_unknown_sla"].sum())
    ]

    table = render_table(headers, rows, totals)

    table = table.replace(
        "<table>", '<table class="weekly">', 1
    )

    week_start = week_end - timedelta(days=6)

    metadata = {
        "Week ending": week_end.strftime("%d %B %Y"),
        "Region": "All reporting areas"
    }

    notes = [
        "Reporting period: "
        + week_start.strftime("%d %B %Y")
        + " to "
        + week_end.strftime("%d %B %Y")
        + ".",
        "Installation and billing tickets are excluded.",
        "Pending = brought forward + created - resolved.",
        "Closure timestamps are used as a resolution proxy.",
        "Beyond time uses elapsed-hour SLA thresholds.",
        "Unknown SLA tickets remain in pending totals "
        "but are excluded from overdue assessment.",
        "Area-wide outage remarks are pending the NOC "
        "outage log. This does not indicate zero outages."
    ]

    filename = f"weekly_ticket_position_{week_end.isoformat()}"

    html_path = OUTPUT_DIR / f"{filename}.html"
    csv_path = EVIDENCE_DIR / f"{filename}.csv"

    html_path.write_text(
        render_report(
            "Weekly Ticket Position",
            metadata,
            table,
            notes
        ),
        encoding="utf-8"
    )

    df.to_csv(csv_path, index=False)

    print("\nWEEKLY TICKET POSITION")
    print("-" * 65)

    for header, value in zip(headers, totals):
        print(f"{header}: {value}")

    print(f"HTML: {html_path}")
    print(f"CSV:  {csv_path}")


def generate_monthly(con, month):
    df = con.execute(
        read_sql("12_monthly_service_report.sql"),
        [month]
    ).fetchdf()

    validate_monthly(df)

    headers = [
        "Area",
        "Tickets",
        "% within time",
        "Repeat tickets",
        "Repeat rate %",
        "FTR %"
    ]

    rows = []

    for r in df.itertuples(index=False):
        rows.append([
            display_area(r.area_name),
            format_count(r.tickets),
            format_pct(r.within_time_pct),
            format_count(r.repeat_tickets),
            format_pct(r.repeat_rate_pct),
            format_pct(r.ftr_pct)
        ])

    within_time_pct = percentage(
        df["within_time"].sum(),
        df["sla_eligible"].sum()
    )

    repeat_rate_pct = percentage(
        df["repeat_tickets"].sum(),
        df["repeat_eligible"].sum()
    )

    ftr_pct = percentage(
        df["successful_ftr"].sum(),
        df["ftr_eligible"].sum()
    )

    totals = [
        "Total",
        format_count(df["tickets"].sum()),
        format_pct(within_time_pct),
        format_count(df["repeat_tickets"].sum()),
        format_pct(repeat_rate_pct),
        format_pct(ftr_pct)
    ]

    metadata = {
        "Month": month.strftime("%B %Y"),
        "Prepared for": "Operations review"
    }

    notes = [
        "Installation and billing tickets are excluded.",
        "All reporting cohorts use ticket creation month.",
        "Overall percentages are calculated using "
        "combined numerators and denominators.",
        "SLA-eligible tickets: "
        + format_count(df["sla_eligible"].sum()) + ".",
        "Repeat-eligible tickets: "
        + format_count(df["repeat_eligible"].sum()) + ".",
        "FTR-eligible resolutions: "
        + format_count(df["ftr_eligible"].sum()) + ".",
        "Unknown SLA and missing customer identifiers "
        "are excluded from their respective denominators.",
        "FTR requires a complete seven-day "
        "post-resolution observation period.",
        "N/A indicates that no eligible denominator exists.",
        "Figures include outage-associated tickets."
    ]

    filename = (
        f"monthly_service_report_{month.strftime('%Y-%m')}"
    )

    html_path = OUTPUT_DIR / f"{filename}.html"
    csv_path = EVIDENCE_DIR / f"{filename}.csv"

    html_path.write_text(
        render_report(
            "Monthly Service Report",
            metadata,
            render_table(headers, rows, totals),
            notes
        ),
        encoding="utf-8"
    )

    df.to_csv(csv_path, index=False)

    print("\nMONTHLY SERVICE REPORT")
    print("-" * 65)

    for header, value in zip(headers, totals):
        print(f"{header}: {value}")

    print(f"HTML: {html_path}")
    print(f"CSV:  {csv_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Generate operational reports"
    )

    parser.add_argument(
        "--week-ending",
        type=date.fromisoformat,
        default=date(2026, 10, 25)
    )

    parser.add_argument(
        "--month",
        default="2026-10",
        help="Reporting month in YYYY-MM format"
    )

    args = parser.parse_args()

    month = date.fromisoformat(args.month + "-01")

    if not DATABASE.is_file():
        raise FileNotFoundError(DATABASE)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(
        str(DATABASE),
        read_only=True
    )

    try:
        prepare_views(con)
        generate_weekly(con, args.week_ending)
        generate_monthly(con, month)

    finally:
        con.close()

    print("\nALL OPERATIONAL REPORTS GENERATED.")


if __name__ == "__main__":
    main()
