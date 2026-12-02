from pathlib import Path
import sqlite3
import pandas as pd
import json
import os

# =====================================================
# 1. CONFIGURATION
# =====================================================

ROOT = Path(__file__).resolve().parent

RAW_DB = ROOT / "finance_core.db"
EVENTS_FILE = ROOT / "payment_events.jsonl"

TIER1_FILE = ROOT / "tier1_micro_pos.csv"
TIER2_FILE = ROOT / "tier2_verified_pos.csv"
TIER3_FILE = ROOT / "tier3_corporate_pos.csv"

OUTPUT_DIR = ROOT / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_DB = OUTPUT_DIR / "credit_risk_processed.db"
TEMP_DB = OUTPUT_DIR / "credit_risk_processed.tmp.db"
REPORT_FILE = OUTPUT_DIR / "quality_report.json"

CORRUPT_LOAN_ID = "LN-0000-CORRUPT9"


# =====================================================
# 2. VALIDATE SOURCE FILES
# =====================================================

def validate_sources():

    files = [
        RAW_DB,
        EVENTS_FILE,
        TIER1_FILE,
        TIER2_FILE,
        TIER3_FILE
    ]

    for file in files:
        if not file.exists():
            raise FileNotFoundError(
                f"Required source file missing: {file.name}"
            )

    print("Source files verified.")


# =====================================================
# 3. EXTRACT AND TRANSFORM LEDGER
# =====================================================

def process_ledger(output_conn, report):

    table = "source.raw_loan_repayment_ledger"

    total_rows = output_conn.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()[0]

    corrupt_rows = output_conn.execute(
        f"SELECT COUNT(*) FROM {table} WHERE loan_id = ?", (CORRUPT_LOAN_ID,)
    ).fetchone()[0]

    # Count exact duplicate groups outside corrupt loan
    
    duplicate_stats = output_conn.execute(
        f"""
        SELECT
            COUNT(*) AS duplicate_groups,
            COALESCE(SUM(group_count - 1), 0) AS extra_rows
        FROM (
            SELECT COUNT(*) AS group_count
            FROM {table}
            WHERE loan_id != ?
            GROUP BY
                repayment_id,
                payment_timestamp,
                amount_paid,
                repayment_currency,
                debit_channel,
                repayment_status,
                loan_id,
                disbursement_timestamp,
                principal_amount,
                loan_currency,
                tenor_days,
                interest_rate,
                loan_status,
                merchant_id,
                merchant_city,
                merchant_region,
                business_sector,
                kyc_tier,
                baseline_monthly_pos_usd,
                merchant_onboarded_date
            HAVING COUNT(*) > 1
        )
        """,
     (CORRUPT_LOAN_ID,)
    ).fetchone()

    # Preserve corrupt records separately

    output_conn.execute(
        """
        CREATE TABLE ledger_quarantine AS
        SELECT *
        FROM source.raw_loan_repayment_ledger
        WHERE loan_id = ?
        """,
        (CORRUPT_LOAN_ID,)
    )

    # Remove corrupt records and exact duplicate rows
    output_conn.execute(
        """
        CREATE TABLE ledger_clean AS
        SELECT DISTINCT *
        FROM source.raw_loan_repayment_ledger
        WHERE loan_id != ?
        """,
        (CORRUPT_LOAN_ID,)
    )

    clean_rows = output_conn.execute(
        "SELECT COUNT(*) FROM ledger_clean"
    ).fetchone()[0]

    quarantine_rows = output_conn.execute(
        "SELECT COUNT(*) FROM ledger_quarantine"
    ).fetchone()[0]

    report["ledger"] = {
        "source_rows": int(total_rows),
        "quarantined_rows": int(quarantine_rows),
        "exact_duplicate_groups": int(
            duplicate_stats[0]
        ),
        "exact_duplicate_extra_rows": int(
            duplicate_stats[1]
        ),
        "clean_rows": int(clean_rows)
    }

    print("Ledger processed.")


# =====================================================
# 4. PROCESS KYC AUDIT LOG
# =====================================================

def process_kyc(output_conn, report):

    output_conn.execute("""
        CREATE TABLE kyc_audit_clean AS
        SELECT *
        FROM source.merchant_kyc_audit_log
    """)

    rows = output_conn.execute(
        "SELECT COUNT(*) FROM kyc_audit_clean"
    ).fetchone()[0]

    report["kyc"] = {
        "rows": int(rows),
        "treatment": "Preserved KYC audit history"
    }

    print("KYC audit log processed.")

# =====================================================
# 5. PROCESS POS FILES SEPARATELY
# =====================================================

def process_pos_files(output_conn, report):

    # Read IDs as strings to preserve identifier formats
    tier1 = pd.read_csv(
        TIER1_FILE,
        sep=";",
        dtype={"account_id": str}
    )

    tier2 = pd.read_csv(
        TIER2_FILE,
        dtype={"merch_code": str}
    )

    tier3 = pd.read_csv(
        TIER3_FILE,
        dtype={"MERCHANT_ID": str}
    )

    # Keep separate tables: their measurements differ
    tier1.to_sql(
        "tier1_pos_processed",
        output_conn,
        if_exists="replace",
        index=False
    )

    tier2.to_sql(
        "tier2_pos_processed",
        output_conn,
        if_exists="replace",
        index=False
    )

    tier3.to_sql(
        "tier3_pos_processed",
        output_conn,
        if_exists="replace",
        index=False
    )

    report["pos"] = {
        "tier1_rows": len(tier1),
        "tier2_rows": len(tier2),
        "tier3_rows": len(tier3),
        "treatment": (
            "Source-specific tables retained. "
            "Repeated merchant records preserved."
        )
    }

    print("POS datasets processed.")


# =====================================================
# 6. PROCESS PAYMENT EVENTS
# =====================================================


def process_events(output_conn, report):

    events = pd.read_json(
        EVENTS_FILE,
        lines=True
    )

    # Convert nested dictionaries and lists into JSON strings
    for column in events.columns:
        events[column] = events[column].apply(
            lambda value: json.dumps(value)
            if isinstance(value, (dict, list))
            else value
        )

    events.to_sql(
        "payment_events_processed",
        output_conn,
        if_exists="replace",
        index=False
    )

    report["payment_events"] = {
        "rows": len(events),
        "treatment": "Nested JSON values serialized as JSON strings"
    }

    print("Payment events processed.")


# =====================================================
# 7. RUN PIPELINE
# =====================================================

def run_pipeline():

    validate_sources()

    # Avoid overwriting the source database.
    if TEMP_DB.exists():
        TEMP_DB.unlink()

    report = {}

    output_conn = sqlite3.connect(TEMP_DB)

    output_conn.execute(
         "ATTACH DATABASE ? AS source",
         (str(RAW_DB),)
         )

    print("Attached databases:")
    print(output_conn.execute("PRAGMA database_list").fetchall())

    print("Tables in source:")
    print(output_conn.execute(
        "SELECT name FROM source.sqlite_master WHERE type='table'"
    ).fetchall())

    try:
        process_ledger(
            output_conn,
            report
        )

        process_kyc(
            output_conn,
            report
        )

        process_pos_files(
            output_conn,
            report
        )

        process_events(
            output_conn,
            report
        )

        output_conn.commit()

        report["pipeline_status"] = "SUCCESS"

    except Exception:
        output_conn.rollback()
        raise

    finally:
        output_conn.close()

    # Replace previous output only after successful processing
    os.replace(TEMP_DB, OUTPUT_DB)

    with open(REPORT_FILE, "w") as file:
        json.dump(report, file, indent=4)

    print("\nETL PIPELINE COMPLETED")
    print(f"Processed database: {OUTPUT_DB}")
    print(f"Quality report: {REPORT_FILE}")


if __name__ == "__main__":
    run_pipeline()
