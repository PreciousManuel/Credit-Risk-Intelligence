
import streamlit as st
import pandas as pd
import joblib

# Page configuration
st.set_page_config(
    page_title="Credit Risk Intelligence",
    page_icon="📊",
    layout="wide"
)

# Load saved model and configuration
model = joblib.load("credit_risk_model.pkl")
config = joblib.load("model_config.pkl")

THRESHOLD = config["threshold"]
FEATURES = config["features"]

# Dashboard header
st.title("Credit Risk Intelligence")
st.caption("Predicting loan delinquency and supporting early risk intervention.")

st.divider()

# Portfolio overview
st.subheader("Portfolio Overview")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Model Threshold", f"{THRESHOLD:.2%}")

with col2:
    st.metric("Risk Recall", "70%")

with col3:
    st.metric("Risk Precision", "39%")

st.info(
    "Use this dashboard to assess loan risk, "
    "identify potentially delinquent loans and support monitoring decisions."
)
