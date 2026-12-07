# Data Cleaning & Decision Log

## Project
Credit Risk & Early Delinquency Analysis

## Purpose
This document records material data quality issues identified during the audit and cleaning process, the decisions made to address them, the reasoning behind those decisions, and any limitations remaining. The aim is to maintain transparency and ensure the credit-risk analysis is reproducible and defensible.

## 1. Missing Values

### Ledger — KYC Tier

Observation: The `kyc_tier` field was missing in 80,703 repayment ledger records (3.975%).

Decision: No imputation or record removal was performed at this stage.

Rationale: KYC tier could be relevant when comparing merchant risk across verification levels. Assigning tiers without reliable evidence could misclassify merchants. The KYC audit log will be assessed to determine whether missing tier information can be recovered reliably.

Limitations: Records with missing KYC tier may be excluded from tier-specific comparisons unless the information can be reliably recovered. And this could how it is being represented.

## 2. Duplicate Records

Observation: The repayment ledger contains 30,000 exact duplicate rows, and 30,000 repeated repayment ID occurrences were detected.
after rerunning the original dataset and checking the exactness of the duplicate i realised that a total of 30,000 repayment IDs appeared twice.

Investigation: Sampled records associated with repeated repayment IDs showed matching repayment amounts, statuses, loan IDs, and merchant IDs. A grouped comparison was also initiated to check whether repeated IDs were associated with conflicting values.

Decision: Duplicate records have not yet been removed. Further validation is required to confirm that the repeated records represent duplicated entries rather than legitimate repayment events. 

Finally, i removed exact duplicate records using drop_duplicates().

Rationale: Removing genuine repayment events could understate repayments, while retaining duplicated records could overstate repayment totals and distort repayment behaviour.

Limitations: The duplication issue remains unresolved. This could mean the duplicate handling may not be treated as final until it is being resolved. 

## 3. Timestamp Issues
Conversion produced 243,914 missing payment timestamps and 1,826,891 missing disbursement timestamps, even though the earlier raw missing-value audit reported none.

i went on to observe that the date columns contained mixed formats, including ISO date_time,ISO date and day/month/year formats. Out of the 2,000,000 working ledger records that had both payment and disbursement timestamps available, 1,528 records of them had payment timestamps earlier than their corresponding disbursement timestamps.

## 4. Numerical Anomalies
14,302 negative amount_paid records. No negative or zero principal, and no negative tenor values.

## 5. Date Inconsistencies
178,651 records have both dates; none of those payments precede disbursement.

## 6. Text Standardization
Outer whitespace was stripped from selected text columns, but the number of affected values wasn't measured.

## 7. Data Loading & Structural Issues
Tier 1 POS was initially loaded as one column because the delimiter was wrong, then reloaded with sep=";" into five columns.

## 8. — POS source schema standardisation

I observed that the three POS datasets contain merchant-level information but use different column names, measurement windows and available attributes.

### 9 — Loan and repayment identifier integrity

Observations:
- `LN-0000-CORRUPT9` appears in 18,434 ledger rows and is associated with 16,065 merchants, 16,215 disbursement dates, 17,426 principal values, four tenor values, five interest rates, nine loan currencies and four loan statuses.
- 271 repayment IDs under this loan ID have duplicate records. Full-row comparison confirms 271 exact duplicate groups and 271 additional rows.
- `LN-2602-ZELH6RY3` has consistent loan-level attributes, but repayment ID `RPY-GGHTXLD0VN` appears twice as an exact duplicate.

Risk:
The corrupt loan ID can combine unrelated loans and distort loan counts, repayment metrics and delinquency analysis. Duplicate repayment records can inflate repayment volumes and amounts.

Decision:
1. Exclude all rows associated with `LN-0000-CORRUPT9` from trusted loan-level analysis pending resolution.
2. Remove exact duplicate repayment rows from the cleaned dataset, retaining one copy of each record.
3. Preserve all original records in the raw dataset.
4. Retain an audit record of every excluded loan ID and removed duplicate.

### 10. ETL Pipeline Implementation

Status: Implemented — initial execution successful.

Implemented a Python ETL pipeline (run_pipeline.py) to extract, transform and load the project's source datasets into a separate SQLite database.

Reason: Establish a repeatable data preparation process and reduce reliance on manual cleaning.

## 9. Summary of Cleaning Actions

The following cleaning and preparation actions were carried out to improve data quality and prepare the repayment data for loan-level analysis and predictive modelling.

a\. Duplicate records: Approximately 30,000 exact duplicate records were identified and removed from the working dataset to prevent repeated observations from distorting the analysis. The original source data was retained.

b\. Corrupted loan identifiers: The placeholder loan ID `LN-0000-CORRUPT9` was identified across 18,163 repayment rows, involving 16,065 merchants and 16,214 disbursement timestamps. Since it could not reliably identify individual loans, these records were excluded from loan-level modelling. No replacement IDs were fabricated.

c\. Loan-level aggregation: Repayment records were consolidated into one record per loan after checking that relevant loan-level fields were consistent. This prevented repayment-level records from being incorrectly treated as separate loans.

d\. Outcome classification: Loan statuses were mapped into a binary target:

- `0`: Repaid_Closed
- `1`: Delinquent_30d or Defaulted

`Active_Current` loans were excluded because their final repayment outcomes were not yet known.

e\. Missing and inconsistent values: Missing KYC tier values and inconsistent categorical labels were identified during data preparation. Merchant onboarding dates were excluded from the final model features because of date inconsistencies.

f\. Feature selection and leakage control: Identifiers and repayment-related fields such as `loan_id`, `payment_timestamp`, `amount_paid`, `repayment_status` and `loan_status` were excluded from the predictive features. The model retained loan and merchant characteristics intended to be available at origination.

g\. Data separation: The original data was preserved while separate working datasets were used for cleaning, analysis and modelling.

## 9. Limitations Remaining

Despite the cleaning and modelling work completed, some limitations remain and should be considered.

1\. Outcome maturity and label definition: The model uses observed loan status to classify repayment outcomes. In particular, recent loans may not have had sufficient time to reach their final repayment outcome.

2\. Early-warning capability: The current model is an origination-time classification model, not yet a validated 30-day early-warning model. 

3\. Feature availability: The availability of `kyc_tier` and `baseline_monthly_pos_usd` at the time of loan disbursement has not been fully verified. If either variable was updated after disbursement, it could introduce information leakage.

4\. Model performance: The selected Logistic Regression model achieved a ROC-AUC of approximately 0.61 and PR-AUC of 0.44 in the evaluation. This indicates some ability to distinguish between loan outcomes, but its predictive power remains modest.

5\. Risk category distribution: The model assigned a large proportion of loans to the high-risk category, with very few classified as low risk. This limits the usefulness of the categories for fine-grained portfolio segmentation and suggests that further threshold calibration is needed.
