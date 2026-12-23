# BHWatch technical decisions

## Confirmed

- Stack: React + Vite, Django 5.2 + DRF, PostgreSQL on Supabase, Render.
- One deployment. Session cookies + CSRF. Only Django reaches the database.
- Python 3.14 (installed: 3.14.11).
- No public registration. A system administrator creates BHW accounts.
- BHWs review activation: Pending, Approved, Rejected.
- All ages are covered. Guardians or representatives may apply for minors.
- ResidentAccess links users to residents, with relationship, consent,
  approval and revocation.
- Users see only records they are authorized and consented to see.
- Identity documents: private temporary storage, deleted after verification,
  subject to the approved privacy policy.
- Follow-up statuses: Pending, Scheduled, Visited, Resolved, Closed.
- Concerns and home-visit requests are separate, have their own statuses,
  and link to follow-ups.
- Regression: x = reading sequence; separate models for systolic, diastolic,
  height, weight, MUAC and BMI; at least 3 readings.
- Stable tolerance is configurable for each measurement.
- Priority: each criterion counts once per household and shows who
  triggered it. Trends add no points.
- Only approved thresholds run. Otherwise show
  "No applicable rule is configured". Record who approved each rule.
- CSV import (households, residents, measurements): validate, preview, save.

## Awaiting confirmation (not implemented)

| Item                                                                                           | Who confirms                   |
| ---------------------------------------------------------------------------------------------- | ------------------------------ |
| Who is the system administrator                                                                | Barangay, adviser              |
| Guardian proof, consent, minors turning 18                                                     | Adviser, health office         |
| Household representative consent                                                               | Health office                  |
| Accepted IDs, document and data retention                                                      | Adviser, health office         |
| Request statuses (proposed: Submitted, Under review, Accepted, Declined, Completed, Cancelled) | BHWs, adviser                  |
| Regression window (thesis: latest 5-10 readings within 12 months)                              | BHWs, midwife                  |
| Excluded metrics and stable tolerances                                                         | Adviser, midwife               |
| Thresholds (BP, BMI, MUAC, children, pregnancy)                                                | Midwife, health personnel      |
| Priority criteria, weights, "abnormal" and "overdue"                                           | BHWs propose, midwife approves |
