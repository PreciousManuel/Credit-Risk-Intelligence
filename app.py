
import streamlit as st
import pandas as pd
import joblib
import sqlite3
import requests
from pathlib import Path

from chatbot.ui import render_chatbot

st.set_page_config(
    page_title="Credit Risk Intelligence",
    page_icon="📊",
    layout="wide"
)

# Paths
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "processed" / "credit_risk_processed.db"


def ensure_database():
    """Download the private processed database from Hugging Face when needed."""
    if DB_PATH.exists() and DB_PATH.stat().st_size > 0:
        return

    token = st.secrets.get("HF_TOKEN")
    if not token:
        st.error("HF_TOKEN is missing. Add it in the app's Streamlit Secrets.")
        st.stop()

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    url = (
        "https://huggingface.co/datasets/"
        "PRECIOUSTRF/credit-risk-intelligence-data/resolve/main/"
        "credit_risk_processed.db"
    )
    temp_path = DB_PATH.with_suffix(".db.download")

    try:
        with requests.get(
            url,
            headers={"Authorization": f"Bearer {token}"},
            stream=True,
            timeout=(30, 300),
        ) as response:
            response.raise_for_status()
            with open(temp_path, "wb") as database_file:
                for chunk in response.iter_content(chunk_size=8 * 1024 * 1024):
                    if chunk:
                        database_file.write(chunk)

        if temp_path.stat().st_size == 0:
            raise RuntimeError("The downloaded database file is empty.")
        temp_path.replace(DB_PATH)

    except Exception as error:
        if temp_path.exists():
            temp_path.unlink()
        st.error(f"Could not download the loan database from Hugging Face: {error}")
        st.stop()


ensure_database()

# Load model
model = joblib.load(BASE_DIR / "credit_risk_model.pkl")
config = joblib.load(BASE_DIR / "model_config.pkl")

THRESHOLD = config["threshold"]


# Load existing loan records once and cache them
@st.cache_data
def load_loan_lookup():
    if not DB_PATH.exists():
        return pd.DataFrame()

    query = """
        SELECT
            loan_id,
            merchant_id,

            CASE WHEN COUNT(principal_amount) = COUNT(*)
                      AND COUNT(DISTINCT principal_amount) = 1
                 THEN MAX(principal_amount) END AS principal_amount,

            CASE WHEN COUNT(tenor_days) = COUNT(*)
                      AND COUNT(DISTINCT tenor_days) = 1
                 THEN MAX(tenor_days) END AS tenor_days,

            CASE WHEN COUNT(interest_rate) = COUNT(*)
                      AND COUNT(DISTINCT interest_rate) = 1
                 THEN MAX(interest_rate) END AS interest_rate,

            CASE WHEN COUNT(merchant_city) = COUNT(*)
                      AND COUNT(DISTINCT merchant_city) = 1
                 THEN MAX(merchant_city) END AS merchant_city,

            CASE WHEN COUNT(merchant_region) = COUNT(*)
                      AND COUNT(DISTINCT merchant_region) = 1
                 THEN MAX(merchant_region) END AS merchant_region,

            CASE WHEN COUNT(business_sector) = COUNT(*)
                      AND COUNT(DISTINCT business_sector) = 1
                 THEN MAX(business_sector) END AS business_sector,

            CASE WHEN COUNT(kyc_tier) = COUNT(*)
                      AND COUNT(DISTINCT kyc_tier) = 1
                 THEN MAX(kyc_tier) END AS kyc_tier,

            CASE WHEN COUNT(baseline_monthly_pos_usd) = COUNT(*)
                      AND COUNT(DISTINCT baseline_monthly_pos_usd) = 1
                 THEN MAX(baseline_monthly_pos_usd) END AS baseline_monthly_pos_usd

        FROM ledger_clean
        WHERE loan_id IS NOT NULL
          AND merchant_id IS NOT NULL
        GROUP BY loan_id, merchant_id
        ORDER BY merchant_id, loan_id
    """

    with sqlite3.connect(DB_PATH) as connection:
        return pd.read_sql_query(query, connection)


# Styling
st.markdown("""
<style>
.stApp {
    background-color: #F4F7FA;
}
[data-testid="stMetric"] {
    background: white;
    padding: 15px;
    border-radius: 12px;
    border: 1px solid #E1E8ED;
}
div.stButton > button {
    background-color: #147D64;
    color: white;
    border-radius: 8px;
}
</style>
""", unsafe_allow_html=True)


# Sidebar
with st.sidebar:
    st.title("📊 Credit Risk")
    st.markdown("### Instructions")
    st.write("1. Select an existing loan or start a new application.")
    st.write("2. Review merchant and loan details.")
    st.write("3. Submit to calculate risk.")
    st.divider()
    st.caption("Credit Risk Intelligence | DaAI Build Lab")


# Header
st.title("📊 Credit Risk Intelligence")
st.write("Loan assessment and early delinquency prediction.")
st.divider()


# Existing or new application
st.subheader("📋 Application Selection")

application_type = st.radio(
    "Choose an assessment type",
    ["Existing Loan", "New Loan Application"],
    horizontal=True
)

loan_lookup = load_loan_lookup()

if application_type == "Existing Loan":

    if loan_lookup.empty:
        st.error(
            "The loan database could not be loaded. "
            "Check that processed/credit_risk_processed.db exists."
        )
        st.stop()

    merchant_options = sorted(
        loan_lookup["merchant_id"].dropna().unique().tolist()
    )

    selected_merchant = st.selectbox(
        "Select Merchant ID",
        merchant_options,
        key="existing_merchant"
    )

    merchant_loans = loan_lookup[
        loan_lookup["merchant_id"] == selected_merchant
    ].copy()

    loan_options = sorted(
        merchant_loans["loan_id"].dropna().unique().tolist()
    )

    selected_loan = st.selectbox(
        "Select Loan ID",
        loan_options,
        key="existing_loan"
    )

    selected_record = merchant_loans[
        merchant_loans["loan_id"] == selected_loan
    ].iloc[0]

    merchant_id = selected_merchant
    loan_id = selected_loan

    # Use a unique widget key per selected loan so values refresh
    # when the user selects another loan.
    field_key = str(selected_loan)

    merchant_city_default = selected_record["merchant_city"]
    merchant_region_default = selected_record["merchant_region"]
    business_sector_default = selected_record["business_sector"]
    kyc_tier_default = selected_record["kyc_tier"]

    principal_default = selected_record["principal_amount"]
    tenor_default = selected_record["tenor_days"]
    interest_default = selected_record["interest_rate"]
    pos_default = selected_record["baseline_monthly_pos_usd"]

else:
    merchant_id = ""
    loan_id = ""

    merchant_city_default = None
    merchant_region_default = None
    business_sector_default = None
    kyc_tier_default = None

    principal_default = None
    tenor_default = None
    interest_default = None
    pos_default = None

    field_key = "new_application"


# Convert missing database values into usable widget defaults
def text_default(value):
    return "" if pd.isna(value) else str(value)


def number_default(value, fallback):
    return fallback if pd.isna(value) else float(value)


def dropdown_options(series, selected_value=None):
    """Build dropdown choices from values already present in the loan data."""
    options = sorted(series.dropna().astype(str).unique().tolist())
    selected = text_default(selected_value)

    # Keep an existing loan's selected value available even if it is unusual.
    if selected and selected not in options:
        options.append(selected)
        options.sort()

    return ["Select...", *options]


# Assessment form
with st.form("loan_assessment"):

    st.subheader("🏪 Merchant Details")

    col1, col2 = st.columns(2)

    with col1:
        if application_type == "New Loan Application":
            merchant_id = st.text_input("Merchant ID")

        city_choices = dropdown_options(
            loan_lookup["merchant_city"], merchant_city_default
        )
        city_default = text_default(merchant_city_default)
        merchant_city = st.selectbox(
            "Merchant City",
            city_choices,
            index=city_choices.index(city_default) if city_default in city_choices else 0,
            key=f"city_{field_key}"
        )

    with col2:
        region_choices = dropdown_options(
            loan_lookup["merchant_region"], merchant_region_default
        )
        region_default = text_default(merchant_region_default)
        merchant_region = st.selectbox(
            "Merchant Region",
            region_choices,
            index=region_choices.index(region_default) if region_default in region_choices else 0,
            key=f"region_{field_key}"
        )

        sector_choices = dropdown_options(
            loan_lookup["business_sector"], business_sector_default
        )
        sector_default = text_default(business_sector_default)
        business_sector = st.selectbox(
            "Business Sector",
            sector_choices,
            index=sector_choices.index(sector_default) if sector_default in sector_choices else 0,
            key=f"sector_{field_key}"
        )

    st.divider()

    st.subheader("💼 Loan Details")

    col1, col2 = st.columns(2)

    with col1:
        if application_type == "New Loan Application":
            loan_id = st.text_input("Loan ID")

        principal_amount = st.number_input(
            "Principal Amount",
            min_value=0.0,
            value=number_default(principal_default, 1000.0),
            key=f"principal_{field_key}"
        )

    with col2:
        tenor_days = st.number_input(
            "Loan Tenor (Days)",
            min_value=1,
            value=max(1, int(number_default(tenor_default, 30))),
            key=f"tenor_{field_key}"
        )

        interest_rate = st.number_input(
            "Interest Rate",
            min_value=0.0,
            value=number_default(interest_default, 0.1),
            format="%.4f",
            key=f"interest_{field_key}"
        )

    st.divider()

    st.subheader("📈 Merchant Financial Profile")

    col1, col2 = st.columns(2)

    with col1:
        kyc_choices = dropdown_options(
            loan_lookup["kyc_tier"], kyc_tier_default
        )
        kyc_default = text_default(kyc_tier_default)
        kyc_tier = st.selectbox(
            "KYC Tier",
            kyc_choices,
            index=kyc_choices.index(kyc_default) if kyc_default in kyc_choices else 0,
            key=f"kyc_{field_key}"
        )

    with col2:
        baseline_monthly_pos_usd = st.number_input(
            "Baseline Monthly POS (USD)",
            min_value=0.0,
            value=number_default(pos_default, 1000.0),
            key=f"pos_{field_key}"
        )

    submitted = st.form_submit_button(
        "Assess Loan Risk",
        use_container_width=True
    )


# Risk assessment
if submitted:

    if not all([
        merchant_id,
        loan_id,
        merchant_city,
        merchant_region,
        business_sector,
        kyc_tier != "Select..."
    ]) or any(value == "Select..." for value in [merchant_city, merchant_region, business_sector]):
        st.warning("Please complete all merchant and loan details.")

    else:
        input_data = pd.DataFrame([{
            "principal_amount": principal_amount,
            "tenor_days": tenor_days,
            "interest_rate": interest_rate,
            "merchant_city": merchant_city,
            "merchant_region": merchant_region,
            "business_sector": business_sector,
            "kyc_tier": kyc_tier,
            "baseline_monthly_pos_usd": baseline_monthly_pos_usd
        }])

        probability = model.predict_proba(input_data)[0][1]

        if probability < 0.35:
            risk = "Low"
        elif probability < THRESHOLD:
            risk = "Medium"
        else:
            risk = "High"

        st.divider()
        st.subheader("Loan Risk Assessment")

        st.write(f"**Merchant ID:** {merchant_id}")
        st.write(f"**Loan ID:** {loan_id}")

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Predicted Risk Probability",
                f"{probability:.1%}"
            )

        with col2:
            st.metric("Risk Classification", risk)

        st.progress(float(probability))

        st.info(
            "This prediction supports risk monitoring. "
            "It should not be used as the sole basis for lending decisions."
        )

        st.session_state["cri_latest_assessment"] = {
            "predicted_risk_probability": round(float(probability), 4),
            "risk_classification": risk,
            "low_risk_upper_bound": 0.35,
            "medium_risk_upper_bound": float(THRESHOLD),
            "model_type": "Logistic Regression pipeline",
            "note": "This is the latest assessment in the current browser session"
        }


# AI Assistant
render_chatbot(
    model_context={
        "model_type": "Logistic Regression pipeline",
        "configured_threshold": float(THRESHOLD),
        "risk_bands": config.get("risk_bands", {}),
        "model_features": config.get("features", []),
        "latest_assessment": st.session_state.get("cri_latest_assessment")
    }
)
