import streamlit as st
import pandas as pd
import joblib

from chatbot.ui import render_chatbot

st.set_page_config(
    page_title="Credit Risk Intelligence",
    page_icon="📊",
    layout="wide"
)

# Load model
model = joblib.load("credit_risk_model.pkl")
config = joblib.load("model_config.pkl")

THRESHOLD = config["threshold"]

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
    st.write("1. Enter merchant details.")
    st.write("2. Enter loan information.")
    st.write("3. Submit to calculate risk.")
    st.divider()
    st.caption("Credit Risk Intelligence | DaAI Build Lab")

# Header
st.title("📊 Credit Risk Intelligence")
st.write("Loan assessment and early delinquency prediction.")
st.divider()

with st.form("loan_assessment"):

    st.subheader("🏪 Merchant Details")

    col1, col2 = st.columns(2)

    with col1:
        merchant_id = st.text_input("Merchant ID")

        merchant_city = st.text_input("Merchant City")

    with col2:
        merchant_region = st.text_input("Merchant Region")

        business_sector = st.text_input("Business Sector")

    st.divider()

    st.subheader("💼 Loan Details")

    col1, col2 = st.columns(2)

    with col1:
        loan_id = st.text_input("Loan ID")

        principal_amount = st.number_input(
            "Principal Amount",
            min_value=0.0,
            value=1000.0
        )

    with col2:
        tenor_days = st.number_input(
            "Loan Tenor (Days)",
            min_value=1,
            value=30
        )

        interest_rate = st.number_input(
            "Interest Rate",
            min_value=0.0,
            value=0.1,
            format="%.4f"
        )

    st.divider()

    st.subheader("📈 Merchant Financial Profile")

    col1, col2 = st.columns(2)

    with col1:
        kyc_tier = st.text_input("KYC Tier")

    with col2:
        baseline_monthly_pos_usd = st.number_input(
            "Baseline Monthly POS (USD)",
            min_value=0.0,
            value=1000.0
        )

    submitted = st.form_submit_button(
        "Assess Loan Risk",
        use_container_width=True
    )

if submitted:

    if not all([
        merchant_id,
        loan_id,
        merchant_city,
        merchant_region,
        business_sector,
        kyc_tier
    ]):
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
            st.metric("Predicted Risk Probability",
                      f"{probability:.1%}")

        with col2:
            st.metric("Risk Classification", risk)

        st.progress(float(probability))

        st.info(
            "This prediction supports risk monitoring. "
            "It should not be used as the sole basis for lending decisions."
        )
       # Keep only the latest result in this user's streamlit session.
       # merchant and loan identifiers are deliberately not sent to the chatbot.

        st.session_state["cri_latest_assessment"] = {
            "predicted_risk_probability": round(float(probability), 4),
            "risk_classification": risk,
            "low_risk_upper_bound": 0.35,
            "medium_risk_upper_bound": float(THRESHOLD),
            "model_type": "Logistic Regression pipeline",
            "note": "This is the latest assessment in the current browser session"
        }

# Floating AI assistant launcher from bottom right corner
render_chatbot(
    model_context={
        "model_type": "Logistic Regression pipeline",
        "configured_threshold": float(THRESHOLD),
        "risk_bands": config.get("risk_bands", {}),
        "model_features": config.get("features", []),
        "latest_assessment": st.session_state.get("cri_latest_assessment")

    }
)