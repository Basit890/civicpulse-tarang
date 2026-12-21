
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
