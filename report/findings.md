# TARANG BROADBAND PRIVATE LIMITED

Registered Office: 3rd Floor, Infopark Road, Kakkanad, Kochi 682030
Customer care: 0484-XXXXXXX
CIN: UXXXXXKL20XXPTCXXXXXX

---

# CUSTOMER COMPLAINT FINDINGS REPORT

| Report information | Details |
|---|---|
| Prepared for | Operations Management |
| Reporting period | November 2025 - October 2026 |
| Project | CivicPulse - Service Analytics Platform |
| Release | 1.0 |
| Prepared by | Shakera Zia |
| Version | 0.2 |
| Status | Provisional baseline - pending central deduplication |

## 1. Executive Summary

**Provisional reporting status:** All repeat complaint
figures, rankings and estimated savings in this report
are based on report-level deduplication. Central warehouse
deduplication is pending integration. The report and its
charts must be regenerated and reconciled with the
dashboard after that change is merged.

Cherthala, Aluva, Kayamkulam, Ollur and Fort Kochi
produce the highest numbers of repeat complaints,
accounting for 930 of the 1,566 identified repeat
complaints (59.4%). Slow Speed is the largest
contributing issue type, with 661 repeat complaints
(42.2%), followed by No Internet with 338 (21.6%).
If the five priority areas achieved the overall
weighted repeat rate of 5.3%, approximately 326
repeat complaints annually, or 27.2 per month,
could potentially be avoided. If half of these
complaints would otherwise require one technician
visit each, the estimated saving would be 13.6
visits per month. Actual technician visit savings
cannot be confirmed because dispatch records
are unavailable.

These findings include outage-associated tickets.
The outage-excluded analysis remains pending
receipt and integration of the NOC outage log.

## 2. Reporting Scope and Key Indicators

The analysis covers twelve months of fault tickets
from November 2025 to October 2026. Installation
and billing tickets are excluded.

For operational reporting, closure date is the
proposed reporting basis for SLA compliance and
resolution-time measures, pending mentor or client
confirmation. Complaint volume and repeat trends
remain based on complaint creation date.

The monthly operational report must be checked
against this convention before final acceptance.

| Indicator | Result |
|---|---:|
| Fault records before report-level deduplication | 30,493 |
| Duplicate fault records removed | 400 |
| Unique fault tickets | 30,093 |
| Tickets without usable customer identifiers | 485 |
| Repeat-eligible tickets | 29,608 |
| Repeat complaints | 1,566 |
| Overall repeat rate | 5.3% |
| Distinct customers affected by repeats | 1,447 |
| FTR-eligible resolutions | 26,126 |
| Successful first-time resolutions | 24,417 |
| Overall first-time resolution | 93.5% |

Source: 00_canonical_faults.sql,
01_repeat_summary.sql and 07_ftr_summary.sql.

## 3. Repeat Complaints by Service Area

![Figure 1. Repeat complaints by service area](charts/01_repeat_by_area.png)

**Figure 1.** Distribution of repeat complaints
across reporting areas. Orange bars identify
the five priority areas.

| Priority area | Eligible tickets | Repeat tickets | Repeat rate |
|---|---:|---:|---:|
| Cherthala | 2,457 | 231 | 9.4% |
| Aluva | 2,306 | 188 | 8.2% |
| Kayamkulam | 2,274 | 175 | 7.7% |
| Ollur | 2,230 | 170 | 7.6% |
| Fort Kochi | 2,152 | 166 | 7.7% |
| Priority areas combined | 11,419 | 930 | 8.1% |
| Overall | 29,608 | 1,566 | 5.3% |

The five priority areas represent 38.6% of
repeat-eligible tickets but generate 59.4%
of repeat complaints.

Cherthala has both the highest repeat complaint
count and the highest repeat rate.

The five areas are selected by repeat complaint
count. Unallocated tickets are retained in the
overall benchmark but excluded from the ranking
of named service areas.

Source: 02_repeat_by_area.sql.

## 4. Repeat Complaints by Issue Type

![Figure 2. Repeat complaints by issue type](charts/02_repeat_by_issue.png)

**Figure 2.** Repeat complaints by standardized
issue type.

| Issue type | Repeat tickets | Repeat rate | Share of repeats |
|---|---:|---:|---:|
| Slow Speed | 661 | 9.1% | 42.2% |
| No Internet | 338 | 3.7% | 21.6% |
| Wi-Fi Issue | 240 | 6.1% | 15.3% |
| Frequent Disconnection | 194 | 4.2% | 12.4% |
| Link Down | 68 | 3.0% | 4.3% |
| ONT Fault | 65 | 2.8% | 4.2% |
| Total | 1,566 | 5.3% | 100.0% |

Slow Speed and No Internet together generate
999 repeat complaints, representing 63.8%
of the total.

Slow Speed also has the highest issue-specific
repeat rate. No Internet has a lower repeat rate
but contributes substantially because of its
large ticket volume.

The available records identify complaint
categories, not verified technical root causes.

Source: 03_repeat_by_issue.sql.

## 5. Monthly Repeat Complaint Trends

![Figure 3. Monthly repeat complaint trends](charts/03_monthly_repeat_trend.png)

**Figure 3.** Monthly repeat complaint counts
and repeat rates compared with the overall
weighted repeat rate.

July 2026 recorded the highest number of repeat
complaints (251) and the highest monthly repeat
rate (5.9%).

June, July and August together accounted for
629 repeat complaints, representing 40.2%
of all identified repeats.

The repeat rate declined to 4.4% in October 2026.
The available evidence does not establish
whether this improvement resulted from operational
changes, network conditions or other factors.

November repeat counts may be understated
because complaint history before November 2025
is unavailable.

Source: 04_repeat_by_month.sql.

## 6. First-Time Resolution

![Figure 4. First-time resolution in priority areas](charts/04_ftr_by_area.png)

**Figure 4.** First-time resolution rates in
the five priority areas compared with the
overall benchmark.

| Area | FTR |
|---|---:|
| Cherthala | 88.5% |
| Aluva | 89.0% |
| Ollur | 89.9% |
| Kayamkulam | 90.1% |
| Fort Kochi | 90.7% |
| Overall benchmark | 93.5% |

All five priority areas have first-time resolution
rates below the overall benchmark.

Slow Speed has the lowest issue-specific FTR
at 88.7%, reinforcing its importance as an
operational improvement priority.

FTR is provisionally measured using the absence
of a new same-customer, same-issue complaint
within seven days after the recorded closure.

Only resolutions with usable customer identifiers
and complete follow-up periods are included.

This closure-based definition remains subject
to client confirmation.

Source: 07_ftr_summary.sql,
08_ftr_by_area.sql and 10_ftr_by_issue.sql.

## 7. Potential Operational Savings

![Figure 5. Potential reduction in repeat complaints](charts/05_avoidable_repeats.png)

**Figure 5.** Potential monthly reduction in
repeat complaints if the five priority areas
achieve the overall weighted repeat rate.

The estimated reduction is calculated using:

Expected repeats = Eligible tickets x Overall repeat rate

Avoidable repeats = Observed repeats - Expected repeats

Monthly reduction = Annual avoidable repeats / 12

Negative reductions are treated as zero.

The calculations use the unrounded overall
weighted repeat rate.

| Priority area | Annual avoidable repeats | Monthly avoidable repeats |
|---|---:|---:|
| Cherthala | 101.1 | 8.4 |
| Aluva | 66.0 | 5.5 |
| Kayamkulam | 54.7 | 4.6 |
| Fort Kochi | 52.2 | 4.3 |
| Ollur | 52.1 | 4.3 |
| Total | 326.0 | 27.2 |

Totals are calculated before rounding.

This scenario represents a potential reduction
of 35.1% in repeat complaints within the five
priority areas, assuming unchanged ticket volumes
and achievement of the benchmark.

### 7.1 Estimated Technician Visits Saved

![Figure 6. Illustrative technician visit savings](charts/06_visit_savings_scenarios.png)

**Figure 6.** Conditional technician visit savings
under alternative visit conversion assumptions.

| Share requiring one visit | Estimated visits saved per month |
|---|---:|
| 25% | 6.8 |
| 50% | 13.6 |
| 75% | 20.4 |
| 100% | 27.2 |

The 50% scenario is illustrative and is not
an empirically established conversion rate.

The estimation rule is defined in this section
and supported by the reporting scenario calculations.
The project team must obtain confirmation from
Anoop Menon through the authorized communication
channel before adopting a conversion rate as an
agreed operational measure.

Actual technician visit records are required
before these estimates can be used as confirmed
budget savings.

The scenario assumes one avoided visit for each
avoidable repeat complaint requiring a visit.
It does not estimate multiple visits per ticket,
travel costs or technician working hours.

Source: 05_savings_scenario.sql and
evidence/visit_savings_scenarios.csv.

## 8. Recommendations

### Recommendation 1: Prioritize the five highest-repeat areas

Focus operational improvement efforts on Cherthala,
Aluva, Kayamkulam, Ollur and Fort Kochi.

These areas generate 59.4% of repeat complaints
and have FTR rates below the overall benchmark.

Proposed owner: Field Operations.

Proposed performance target: Reduce each priority
area's repeat rate towards the baseline overall
weighted rate of 5.3%, subject to outage-adjusted
analysis and client approval.

### Recommendation 2: Improve diagnosis and resolution
of Slow Speed and No Internet complaints

Conduct targeted root-cause investigations and
review diagnostic procedures for these issue types.

Together, they account for 63.8% of repeat complaints.
Slow Speed also has the lowest issue-specific FTR.

Proposed owner: NOC and Technical Operations.

Proposed monitoring indicators: Repeat complaint
counts, repeat rates and first-time resolution
for the two issue types.

### Recommendation 3: Strengthen outage and technician
visit tracking

Integrate NOC outage records and technician
dispatch records with complaint reporting.

This will help distinguish outage-associated
complaints from other complaints and establish
whether reductions in repeat complaints translate
into fewer technician visits.

Proposed owner: NOC, Field Operations and
Information Management.

Proposed monitoring indicators: Outage-associated
repeat complaints, repeat rates excluding outages,
and verified technician visits linked to repeats.

## 9. Data Limitations and Assumptions

| Limitation | Implication |
|---|---|
| Duplicate ticket records | A provisional report-level canonical view removes 400 additional fault records sharing ticket IDs. Central warehouse deduplication is pending integration. All affected figures must be regenerated and reconciled after merging. |
| Missing customer identifiers | 485 unique fault tickets cannot be reliably linked to earlier complaints and are excluded from repeat classification. |
| Historical coverage | Complaint history before November 2025 is unavailable. |
| Issue-group mapping | Standardized issue categories are used as provisional issue groups. |
| FTR definition | Recorded closure is used as a resolution proxy. The post-closure follow-up definition requires client confirmation. |
| Incomplete follow-up | 541 otherwise eligible resolutions lack a complete seven-day observation period and are excluded from FTR. |
| Missing identifiers in resolutions | 442 resolved tickets are excluded from FTR because usable customer identifiers are unavailable. |
| Technician visit records | Actual visit savings cannot be measured directly. |
| Outage records | The baseline includes outage-associated tickets. Outage-adjusted measures remain pending receipt and integration of the NOC outage log. |
| Customer waiting time | Status history is unavailable, preventing separate measurement of waiting duration. |
| Automatic closure | Automatic and manually confirmed resolutions cannot be reliably distinguished. |
| Dashboard consistency | Dashboard measures and report-level deduplication require reconciliation. |
| Reporting month | Closure-date attribution for SLA and resolution-time measures is provisional and requires mentor or client confirmation. Monthly report implementation must be reconciled with the approved convention. |

## 10. Outage Impact Analysis

Status: Pending.

The baseline findings include all eligible fault
tickets, including those potentially associated
with area-wide outages.

Once the NOC outage log is available, the report
will compare results with and without tickets
associated with recorded outages.

Association with an outage does not independently
establish that the outage caused the complaint.

The priority area ranking, repeat benchmark,
FTR results and estimated savings must be
reassessed following integration.

## 11. Evidence and Reproducibility

All analytical results are derived from the
DuckDB warehouse through stored SQL queries.

| Evidence | Query or supporting file |
|---|---|
| Canonical fault records | queries/00_canonical_faults.sql |
| Repeat classification | queries/00_repeat_base.sql |
| Overall repeat statistics | queries/01_repeat_summary.sql |
| Repeat complaints by area | queries/02_repeat_by_area.sql |
| Repeat complaints by issue | queries/03_repeat_by_issue.sql |
| Monthly repeat trends | queries/04_repeat_by_month.sql |
| Avoidable repeat estimates | queries/05_savings_scenario.sql |
| FTR classification | queries/06_ftr_base.sql |
| Overall FTR | queries/07_ftr_summary.sql |
| Area-level FTR | queries/08_ftr_by_area.sql |
| Monthly FTR | queries/09_ftr_by_month.sql |
| Issue-level FTR | queries/10_ftr_by_issue.sql |
| Weekly Ticket Position | queries/11_weekly_ticket_position.sql |
| Monthly Service Report | queries/12_monthly_service_report.sql |
| Chart generation | generate_charts.py |
| Aggregate chart evidence | evidence/ |
| Technician visit scenarios | evidence/visit_savings_scenarios.csv |

To regenerate the charts and aggregate evidence:

    python report/generate_charts.py

The chart generation script opens the warehouse
in read-only mode.

Repeat and FTR breakdowns have been reconciled
with their respective overall totals.

The March 2026 historical stability simulation
produced identical FTR results before and after
including October complaint records.

A formal ingestion-based historical stability
test remains outstanding.

## 12. Operational Reporting

The following operational reports accompany
this management findings report:

- Weekly Ticket Position: week ending 25 October 2026.
- Monthly Service Report: October 2026.

Both will follow the original client reporting
layouts and approval fields.

## 13. Review and Approval

| Prepared by | Checked by | Approved by |
|---|---|---|
| Shakera Zia | Pending | Pending |
| Date: __________ | Date: __________ | Date: __________ |

---

Confidential - Tarang Broadband Private Limited

CivicPulse | Release 1.0 | Provisional baseline
