# Decision log

## Loader
- Raw files are never edited. Every row is loaded as text.
- CUST_NAME and PHONE are not loaded. CUST_ID is hashed (sha256).
- Loading a month replaces that month's earlier rows, so a repeat load changes nothing.
- No ticket ID appears in more than one month (checked across all 12 files).

## Findings (counts only)
- Nov 2025: 2,552 rows, 2,495 unique ticket IDs. 57 IDs appear twice: 15 exact copies, 42 differ only in VIA, ISSUE or CUST_NAME.
- STATE has 4 real values in 8 spellings (upper and lower case).
- ISSUE has about 17 spellings, including BILLING, INSTALLATION and TEST.
- CREATED has 4 date shapes in every month. The two-digit-year shape is day/month/year (4,365 rows prove a day first, none prove month first).

## To confirm
- Which duplicate row to keep (provisional: the first).
- Whether TEST, BILLING and INSTALLATION tickets count.
- Which ISSUE spellings are the same fault.
- That the two-digit-year dates are day first.
