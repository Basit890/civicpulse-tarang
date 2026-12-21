
# CivicPulse – Tarang Broadband

Service analytics platform developed by LogicVeda Team 3.

## 1. Project Overview

CivicPulse is a customer experience and service analytics platform
designed to analyze broadband complaints, service performance,
repeat complaints and operational backlog.

The platform transforms raw complaint records into analytical
datasets and interactive business intelligence reports.

## 2. Project Objectives

- Analyze customer complaint volumes and trends.
- Identify service areas with operational problems.
- Monitor complaint resolution performance.
- Analyze open complaint backlog.
- Identify repeat complaints and First Time Resolution.
- Estimate potential reductions in technician visits.
- Support evidence-based operational decisions.

## 3. System Requirements

- Python 3.11 or later
- Git
- Python packages listed in requirements.txt
- Client-provided source CSV files

## 4. Installation

### Linux and macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
make run
```

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## 5. Data Preparation

Place the client-provided CSV files in:

```text
data/raw/
```

Load and validate the source data:

```bash
python pipeline/load.py all
```

Build the analytical warehouse:

```bash
python pipeline/build_warehouse.py
```

The warehouse database is located at:

```text
data/warehouse.duckdb
```

The dashboard connects to this database in read-only mode.

## 6. Data Architecture

The analytical workflow consists of:

1. Raw complaint data ingestion
2. Data validation and rejected record management
3. Validated complaint records
4. Fact and dimension tables
5. Daily complaint and backlog aggregation
6. Business measures
7. Interactive dashboard and reporting

### Warehouse Tables

| Table | Description |
|---|---|
| raw_tickets | Original ingested complaint records |
| loaded | Validated and accepted complaint records |
| rejects | Rejected records and rejection reasons |
| run_log | Data loading and reconciliation results |
| fact_tickets | Detailed analytical complaint records |
| dim_area | Service area dimension |
| dim_issue | Complaint category and service target dimension |
| dim_calendar | Reporting calendar |
| daily_tickets | Daily opened and closed fault complaints |
| daily_backlog | End-of-day backlog by area and fault category |

## 7. Data Validation and Reconciliation

The data validation pipeline performs checks for:

- Missing ticket identifiers
- Missing creation dates
- Invalid date formats
- Invalid ticket chronology
- Invalid ticket status
- Unknown complaint categories
- Duplicate records
- Test records
- Missing service areas

Rejected records are retained separately with rejection reasons
and source record information.

### Development Reconciliation Results

| Metric | Records |
|---|---:|
| Raw records | 34,760 |
| Accepted records | 34,014 |
| Rejected records | 746 |
| Analytical fact records | 34,014 |
| Fault complaint records | 30,493 |
| Non-fault records | 3,521 |

All raw records are accounted for through accepted and
rejected record reconciliation.

These figures are provisional until the remaining business
rules are implemented.

## 8. Run the Dashboard

After building the warehouse, execute:

```bash
python -m streamlit run dashboard.py
```

Open the local dashboard URL in your browser:

```text
http://localhost:8501
```

Current dashboard development version: 7.1.

## 9. Dashboard Features

### Interactive Filters

- Start date
- End date
- Service area
- Complaint category
- Daily, weekly and monthly reporting frequency

### Implemented Key Performance Indicators

- Opened complaints during the selected period
- Closed complaints during the selected period
- Open backlog at the selected end date

### Pending Central Business Measures

- Median time to close
- 90th percentile time to close
- Share closed within the allowed time
- Repeat complaint rate
- First Time Resolution (FTR)
- Estimated technician visits saved

### Interactive Visualizations

- Opened and closed complaint trends
- End-of-period backlog trends
- Complaint distribution by category
- Top 10 service areas by complaint volume
- Ranked service area performance table

The implemented KPIs, charts and tables respond to the
applicable dashboard filters.

Reporting frequency changes the trend aggregation without
changing the selected reporting period.

### Backlog Calculation

Backlog represents the number of fault complaints still open
at the end of a selected reporting date.

Weekly and monthly backlog charts use the final available
daily snapshot within each selected reporting period.

Daily backlog values are not summed across reporting dates.

### Service Area Ranking

The current service area ranking includes:

- Rank
- Service area
- Opened complaints
- Closed complaints
- Open backlog

The current ranking is based on opened complaint volume,
not repeat complaint rate.

## 10. Performance Optimization

The dashboard uses Streamlit data caching to reduce repeated
database queries.

Cached results are identified using:

- SQL query
- Query parameters
- Database modification timestamp

The cache expires after 300 seconds and is limited to
128 entries.

The database modification timestamp is included in the cache
key so that subsequent queries use a new cache entry when
the persisted database file timestamp changes.

### Performance Benchmark

Run the dashboard interaction benchmark:

```bash
python benchmark_dashboard.py
```

The benchmark uses Streamlit AppTest to measure server-side
application execution and simulated filter interactions.

Development benchmark results recorded on 10 December 2026
using Dashboard Version 7.1:

| Interaction | Execution Time | Result |
|---|---:|---|
| Initial execution | 2.878 seconds | Above target |
| Service area filter | 0.368 seconds | Pass |
| Combined area and category filters | 0.491 seconds | Pass |
| Weekly reporting | 0.106 seconds | Pass |
| Monthly reporting | 0.085 seconds | Pass |
| Reset filters | 0.103 seconds | Pass |
| Repeated service area filter | 0.117 seconds | Pass |

Performance summary:

- Filter interaction tests passed: 6/6
- Average filter interaction time: 0.212 seconds
- Application exceptions: 0
- Regression tests passed: 18/18

All six tested filter interactions completed within two seconds.

Initial execution exceeded the two-second target.

These measurements represent local server-side execution,
not complete browser rendering or network response time.

Date-filter performance and cache invalidation after a
warehouse rebuild require separate verification.

## 11. Automated Testing

Run the existing regression tests:

```bash
python -m pytest tests -v
```

The regression test suite covers:

- Data validation
- Missing required values
- Invalid dates and chronology
- Invalid complaint status
- Complaint category mapping
- Duplicate record detection
- Test record exclusion
- Missing area handling
- Rejected record management
- Row reconciliation
- Repeat loading and database consistency

Latest regression test results:

| Metric | Result |
|---|---:|
| Total tests | 18 |
| Passed | 18 |
| Failed | 0 |
| Execution time | 2.09 seconds |

The existing regression tests primarily cover the data
loading and validation pipeline.

Dashboard interactions are evaluated separately using
the Streamlit AppTest benchmark.

Python syntax can be verified using:

```bash
python -m py_compile dashboard.py benchmark_dashboard.py
```

## 12. Business Rules

The dashboard follows the currently implemented warehouse rules:

- Installation and billing complaints are excluded from
  fault complaint measures.
- Rejected records are excluded from analytical fact records.
- Missing service areas are retained as Unallocated.
- Unknown customer plans remain classified as UNKNOWN.
- Backlog is calculated as an end-of-day snapshot.
- Complaint opening and closing volumes are counted using
  their respective event dates.

## 13. Known Limitations and Pending Work

The dashboard is currently under development.

The following items remain outstanding:

- Cross-channel duplicate complaint handling within one hour.
- Client confirmation of the resolution endpoint.
- Client confirmation of service targets for missing plans.
- Integration of centrally defined business measures.
- Repeat complaint identification and repeat complaint chains.
- First Time Resolution analysis.
- Estimated technician visits saved.
- Initial dashboard loading performance optimization.
- Browser-level performance verification.
- Date-filter performance benchmarking.
- Verification of cache invalidation after a warehouse rebuild.

Dashboard figures remain provisional until the outstanding
business rules and measures are finalized.

## 14. Data Privacy

- Raw client files must not be committed to GitHub.
- Local warehouse database files must not be committed.
- Customer identifiers are hashed during data ingestion.
- Customer-level identifiers are not displayed in the dashboard.
- Client data must not be published without authorization.

## 15. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application development and data processing |
| DuckDB | Analytical database and SQL queries |
| Pandas | Data transformation and aggregation |
| Streamlit | Interactive dashboard |
| Altair | Data visualization |
| Pytest | Automated regression testing |
| Git and GitHub | Version control and team collaboration |

## 16. Project Team

LogicVeda – Team 3

CivicPulse – Tarang Broadband Service Analytics Platform

## 17. Dashboard Version 8.0 - Week 3 Integration

Updated: 13 December 2026.

### Implementation

- Integrated the five centralized business measures.
- Retained the closed complaints indicator.
- Added Light and Dark theme compatibility.
- Improved chart labels, headings and captions.
- Integrated standardized service area names.
- Preserved dynamic filters and query caching.
- Documented provisional business measure definitions.
- Independently verified three dashboard figures using SQL.

### Automated Testing

All 25 automated tests passed:

- 18 existing regression tests.
- 1 area standardization test.
- 6 centralized business measure tests.

### Performance Benchmark

| Interaction | Execution Time | Status |
|---|---:|---|
| Initial execution | 2.239 seconds | Above target |
| Service area filter | 0.377 seconds | PASS |
| Combined area and issue filters | 0.369 seconds | PASS |
| Weekly reporting | 0.103 seconds | PASS |
| Monthly reporting | 0.121 seconds | PASS |
| Reset filters | 0.097 seconds | PASS |
| Repeated service area filter | 0.121 seconds | PASS |

Performance summary:

- Average measured interaction: 0.198 seconds.
- Interaction tests passed: 6/6.
- Application exceptions: 0.
- Automated regression tests passed: 25/25.

All six measured interactions completed within two seconds.
Initial application execution remains above two seconds.

These results represent local server-side execution.
Full browser response time and date-filter performance
require separate verification.

### Business Validation

Three internally selected dashboard figures were independently
reproduced using stored SQL queries.

The supporting documentation is maintained locally pending
authorization to publish confidential client information.

### Outstanding Dependencies

- Final merge of the area standardization and measures modules.
- Written client confirmation of measure definitions.
- Confirmation of outstanding business assumptions.
- Implementation of cross-channel deduplication.
- Formal client acceptance.

## 18. Week 4 - Findings and Operational Reporting

Updated: 17 December 2026.

### Implementation Status

The provisional baseline reporting implementation includes:

- Customer complaint findings report.
- Repeat complaint analysis by area, issue and month.
- First Time Resolution (FTR) analysis.
- Avoidable repeat complaint estimation.
- Conditional technician visit savings scenarios.
- Six analytical figures and three recommendations.
- Weekly Ticket Position report.
- Monthly Service Report.
- Fourteen stored SQL reporting queries.
- Automated report generation.
- Automated reporting acceptance tests.

### Reporting Architecture

| Component | Location |
|---|---|
| Reporting SQL queries | report/queries/ |
| Chart generator | report/generate_charts.py |
| Operational report generator | report/generate_operational_reports.py |
| Reporting acceptance tests | tests/test_reporting.py |
| Findings report | report/findings.md |
| Generated charts | report/charts/ |
| Local evidence | report/evidence/ |
| Local operational reports | report/operational/ |

### Reproduction Instructions

Prerequisites:

- An activated Python virtual environment.
- Installed project dependencies.
- Authorized client datasets.
- A successfully built warehouse at data/warehouse.duckdb.

Install dependencies:

    python -m pip install -r requirements.txt

Generate analytical charts and evidence:

    python report/generate_charts.py

Generate operational reports:

    python report/generate_operational_reports.py

Generate reports for a specified period:

    python report/generate_operational_reports.py --week-ending 2026-10-25 --month 2026-10

Run reporting acceptance tests:

    python -m pytest tests/test_reporting.py -v

Run the complete project test suite:

    python -m pytest -q

The findings narrative must be reviewed and updated after
regenerating the underlying analytical results.

Generated operational HTML reports support A4 portrait printing.

### Automated Verification

The provisional baseline passed 51 automated tests:

- 25 existing project tests.
- 26 reporting acceptance tests.

Reporting verification covers:

- Canonical ticket uniqueness.
- Duplicate record selection.
- Repeat complaint eligibility and seven-day boundaries.
- FTR eligibility and observation boundaries.
- Weekly backlog reconciliation.
- Monthly percentage calculations.
- Cross-report numerical consistency.
- Savings scenario calculations.
- Historical stability simulation.
- Operational report regeneration.
- Warehouse immutability during report generation.
- Report structure and chart availability.

Historical stability simulation does not replace formal
ingestion-based historical stability acceptance testing.

Warehouse-dependent reporting tests require the local
warehouse. Skipped tests must not be treated as passed tests.

### Business Rule Status

All reporting results remain provisional.

Outstanding decisions include:

- Centralized canonical ticket handling.
- One-hour cross-channel deduplication.
- Monthly SLA and FTR reporting cohorts.
- Outage-inclusive and outage-exclusive reporting.
- Technician visit estimation assumptions.
- Centralized repeat complaint and FTR calculations.
- Written client confirmation.

The area standardization and original five centralized
business measures have already been merged into main.

The reporting implementation currently uses a temporary
canonical fault ticket view without modifying the permanent
warehouse.

Dashboard and report reconciliation must be completed
following agreement on the shared business rules.

### Data Protection

Raw datasets, warehouse databases, customer-level records,
local evidence and confidential operational reports must
not be committed to the repository.

Aggregate findings and generated charts also require
publication authorization.

Report generation uses a read-only warehouse connection.

No client approval or final release acceptance is assumed.

## 19. Week 4 - Privacy and Reproducible Pipeline Verification

### One-command warehouse rebuild

After installing the project dependencies and placing all 12 monthly source files and the required targets file in their documented locations, run:

```bash
python -m pipeline.run
```

Alternatively, where GNU Make is available:

```bash
make run
```

The pipeline automatically performs:

1. Monthly source-file validation and ingestion.
2. Warehouse construction.
3. Record reconciliation and structural verification.
4. Database privacy schema verification.
5. Personal identifier value auditing.

The warehouse is constructed in a temporary database and replaces the destination database only after successful verification. Raw source files are not modified.

Close the dashboard and other warehouse connections before rebuilding.

An alternative output database can be specified:

```bash
python -m pipeline.run --db data/rebuild_test.duckdb
```

### Privacy controls

The pipeline implements the following controls:

- Customer names and phone numbers are excluded from the warehouse.
- Original customer identifiers are replaced with SHA-256 hashes.
- Raw files and generated databases are excluded from Git.
- Database diagnostics display aggregate information rather than individual records.
- Dashboard reporting uses aggregated operational information.
- Repository text is audited for potential embedded personal identifiers.

Hashed customer identifiers are pseudonymous and must not be treated as fully anonymous data.

### Privacy verification commands

```bash
python -m pipeline.privacy
python -m pipeline.privacy_values
python -m pipeline.privacy_repository
python -m pipeline.privacy_content
```

Alternatively:

```bash
make privacy
```

### Independent rebuild consistency

Generate two independent warehouse databases:

```bash
python -m pipeline.run --db data/rebuild_test.duckdb
python -m pipeline.run --db data/rebuild_test_second.duckdb
```

Compare their schemas and contents:

```bash
python -m pipeline.verify_rebuild
```

Execution timestamps in `run_log` are excluded from the comparison because they naturally differ between runs.

### Historical FTR stability

```bash
python -m pipeline.verify_historical_ftr
```

This verification loads the first 11 monthly files, calculates March's first-time resolution results, loads October's file and recalculates March's results.

The verification uses an isolated temporary database and does not modify the working warehouse.

### Acceptance verification results

Verification date: 20 December 2026.

| Acceptance criterion | Verified result |
|---|---|
| Monthly source files processed | 12 |
| Raw records | 34,760 |
| Accepted records | 34,014 |
| Rejected records | 746 |
| Record reconciliation | Passed |
| Independent warehouse tables compared | 11 |
| Independent rebuild consistency | Passed |
| Database columns inspected | 72 |
| Database text columns audited | 49 |
| Forbidden personal identifier columns | 0 |
| Detected original personal identifier values | 0 |
| Repository content privacy audit | Passed |
| March FTR eligible resolutions | 1,817 |
| March FTR successful resolutions | 1,693 |
| March FTR unsuccessful resolutions | 124 |
| Historical March FTR before October | 93.18% |
| Historical March FTR after October | 93.18% |
| Historical service areas compared | 16 |
| Changed service areas | 0 |
| Automated regression and acceptance tests | 56 passed |

### Automated tests

```bash
python -m pytest tests -q
```

The test suite includes:

- 25 existing regression tests.
- 19 privacy acceptance tests.
- 12 rebuild consistency and destination protection tests.

### Verification limitations

Privacy verification covers the supported database fields, repository text formats and identifier matching rules. It does not guarantee detection of every transformed or embedded personal identifier.

Historical FTR verification uses the current provisional reporting methodology, including canonical ticket selection, closure timestamps as resolution proxies and a seven-day follow-up window.

The one-command rebuild has been verified in the existing development environment. Verification on a completely clean machine remains outstanding.

Acceptance checks must be repeated following changes to warehouse deduplication, reporting definitions or source data.

### Load-order independence verification

Run:

    python -m pipeline.verify_load_order

The verification builds two independent temporary databases
using chronological and reverse chronological monthly ingestion.

Verified results:

| Indicator | Forward | Reverse |
|---|---:|---:|
| Raw records | 34760 | 34760 |
| Loaded records | 34014 | 34014 |
| Rejected records | 746 | 746 |
| Fact records | 34014 | 34014 |
| Repeat-eligible tickets | 29608 | 29608 |
| Repeat complaints | 1566 | 1566 |
| Repeat rate | 5.29% | 5.29% |

All ten non-log warehouse tables contain identical records.
Repeat breakdowns by area and issue type are identical.
Both ingestion run logs reconcile successfully.

Run-log contents are excluded from direct comparison because
they describe individual ingestion events.

Result: PASSED (2026-12-21).

These results represent the baseline before central warehouse
deduplication. Repeat the verification after integration.

The verification does not modify the existing warehouse
or original source files.

## 20. Week 4 - Integrated Acceptance Results

Verification date: 21 December 2026.

The findings report and privacy/rebuild contributions were
successfully integrated on the local integration/week4-final branch.

| Acceptance criterion | Result |
|---|---|
| Existing regression tests | 25 passed |
| Reporting acceptance tests | 26 passed |
| Privacy acceptance tests | 19 passed |
| Rebuild acceptance tests | 12 passed |
| Total automated tests | 82 passed |
| Monthly files processed | 12 |
| Raw records | 34,760 |
| Accepted records | 34,014 |
| Rejected records | 746 |
| Record reconciliation | Passed |
| Warehouse tables inspected | 11 |
| Database columns inspected | 72 |
| Database text columns audited | 49 |
| Git-tracked files inspected | 63 |
| Repository text files inspected | 57 |
| Original personal identifier matches | 0 |
| One-command pipeline rebuild | Passed |
| Database privacy verification | Passed |
| Repository privacy verification | Passed |

These results represent the integrated provisional baseline
before central warehouse deduplication.

Privacy verification is limited to the supported audit scope.
Clean-machine verification and final client acceptance remain
outstanding.

Acceptance checks must be repeated after central deduplication.
