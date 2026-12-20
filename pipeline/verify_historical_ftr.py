
"""Verify March FTR stability after incremental October ingestion."""

from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from pipeline.load import load_month
from pipeline.build_warehouse import build


INITIAL_MONTHS = (
    "2025_11",
    "2025_12",
    "2026_01",
    "2026_02",
    "2026_03",
    "2026_04",
    "2026_05",
    "2026_06",
    "2026_07",
    "2026_08",
    "2026_09",
)

ADDITIONAL_MONTH = "2026_10"

BEFORE_CUTOFF = "2026-10-01 00:00:00"
AFTER_CUTOFF = "2026-11-01 00:00:00"


CANONICAL_SQL = """
CREATE OR REPLACE TEMP VIEW canonical_fault_tickets AS

SELECT *
FROM fact_tickets
WHERE is_fault = TRUE

QUALIFY ROW_NUMBER() OVER (
    PARTITION BY ticket_id
    ORDER BY source_file, source_row
) = 1
"""


FTR_SQL = """
WITH eligible_resolutions AS (

    SELECT
        ticket_id,
        TRIM(cust_hash) AS cust_hash,
        area_name,
        issue_standard,
        created_at,
        closed_at

    FROM canonical_fault_tickets

    WHERE state IN ('CLOSED', 'RESOLVED')
      AND closed_at IS NOT NULL
      AND closed_at >= created_at
      AND cust_hash IS NOT NULL
      AND TRIM(cust_hash) <> ''

      AND closed_at + INTERVAL '7 days'
          < CAST(? AS TIMESTAMP)

      AND created_at >= TIMESTAMP '2026-03-01'
      AND created_at < TIMESTAMP '2026-04-01'
),

ftr_ticket_analysis AS (

    SELECT
        r.*,

        CASE
            WHEN EXISTS (

                SELECT 1
                FROM canonical_fault_tickets n

                WHERE TRIM(n.cust_hash) = r.cust_hash
                  AND n.issue_standard = r.issue_standard
                  AND n.ticket_id <> r.ticket_id
                  AND n.created_at > r.closed_at
                  AND n.created_at <=
                      r.closed_at + INTERVAL '7 days'
            )

            THEN 0
            ELSE 1

        END AS is_ftr

    FROM eligible_resolutions r
)

SELECT
    area_name,
    COUNT(*) AS eligible_resolutions,

    CAST(SUM(is_ftr) AS BIGINT)
        AS successful_ftr,

    CAST(COUNT(*) - SUM(is_ftr) AS BIGINT)
        AS unsuccessful_ftr,

    ROUND(
        100.0 * SUM(is_ftr)
        / NULLIF(COUNT(*), 0),
        2
    ) AS ftr_pct

FROM ftr_ticket_analysis

GROUP BY area_name

ORDER BY area_name
"""


def calculate_march_ftr(db_path, cutoff):
    """Calculate March FTR by creation cohort and service area."""

    with duckdb.connect(
        str(db_path),
        read_only=True,
    ) as con:

        con.execute(CANONICAL_SQL)

        records = con.execute(
            FTR_SQL,
            [cutoff],
        ).fetchall()

    if not records:
        raise ValueError(
            "No eligible March resolutions found."
        )

    return {
        row[0]: {
            "eligible": row[1],
            "successful": row[2],
            "unsuccessful": row[3],
            "ftr_pct": row[4],
        }
        for row in records
    }


def summarize(results):
    """Calculate weighted overall FTR."""

    eligible = sum(
        row["eligible"]
        for row in results.values()
    )

    successful = sum(
        row["successful"]
        for row in results.values()
    )

    unsuccessful = eligible - successful

    return {
        "eligible": eligible,
        "successful": successful,
        "unsuccessful": unsuccessful,
        "ftr_pct": round(
            100.0 * successful / eligible,
            2,
        ),
    }


def print_summary(label, summary):

    print(f"\n{label}")

    print(
        f"Eligible resolutions: "
        f"{summary['eligible']:,}"
    )

    print(
        f"Successful FTR: "
        f"{summary['successful']:,}"
    )

    print(
        f"Unsuccessful FTR: "
        f"{summary['unsuccessful']:,}"
    )

    print(
        f"FTR percentage: "
        f"{summary['ftr_pct']:.2f}%"
    )


def verify_historical_ftr():
    """Verify March FTR before and after loading October."""

    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)

    with TemporaryDirectory(
        prefix="historical_ftr_",
        dir=data_dir,
    ) as temp_dir:

        database = (
            Path(temp_dir) / "historical.duckdb"
        )

        print("\n[1/4] Loading first 11 months")

        for month in INITIAL_MONTHS:

            load_month(
                month,
                db_path=database,
            )

        print("\n[2/4] Building September warehouse")

        build(db_path=database)

        before = calculate_march_ftr(
            database,
            BEFORE_CUTOFF,
        )

        before_summary = summarize(before)

        print_summary(
            "March FTR before October",
            before_summary,
        )

        print("\n[3/4] Loading October")

        load_month(
            ADDITIONAL_MONTH,
            db_path=database,
        )

        print("\n[4/4] Rebuilding warehouse")

        build(db_path=database)

        after = calculate_march_ftr(
            database,
            AFTER_CUTOFF,
        )

        after_summary = summarize(after)

        print_summary(
            "March FTR after October",
            after_summary,
        )

        areas = sorted(
            set(before) | set(after)
        )

        failures = []

        print("\nService-area stability:")

        for area in areas:

            if before.get(area) == after.get(area):

                print(f"PASS: {area}")

            else:

                failures.append(area)

                print(f"FAIL: {area}")

        print(f"\nService areas compared: {len(areas)}")
        print(f"Changed service areas: {len(failures)}")

        if failures or before_summary != after_summary:

            raise ValueError(
                "Historical March FTR stability failed."
            )

    print("\nHISTORICAL MARCH FTR STABILITY: PASSED")

    return {
        "areas_compared": len(areas),
        "changed_areas": 0,
        "march_ftr": after_summary,
    }


if __name__ == "__main__":
    verify_historical_ftr()
