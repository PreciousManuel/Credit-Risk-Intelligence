Industry Case Study: Digital Merchant Credit Risk & Early Delinquency
Industry Track: Fintech
Stakeholder Audience: Credit Committee & Executive Leadership

1. Executive Context & Problem Statement
Following a rapid merchant acquisition push across our digital payments and short-term working-capital lending platform, total loan disbursements doubled over two quarters. However, 30-day loan delinquency and default rates climbed from 6.5% to 17.8%, threatening portfolio sustainability.

The Credit Committee suspects that static underwriting thresholds are failing to capture sudden shifts in merchant cash flow velocity, seasonal volatility, and over-leveraging. Leadership is tasking your team with uncovering what differentiates resilient merchants from early defaulters and building a practical risk intelligence solution to guide underwriting and portfolio monitoring.

2. Available Data Landscape
Merchant and lending data currently sit across disconnected operational layers:

Core Lending & Wallet Store: Multi-table relational database covering merchant profiles, loan disbursements, and repayment histories (fintech_core.db).
POS & Settlement Extracts: Legacy batch settlement and merchant activity flat files across commercial tiers (CSV archives).
Collections & Repayment Event Logs: Unstructured payment gateway webhook and delinquency alert logs (payment_events.jsonl).
External Context: Teams are expected to identify, source, and integrate relevant external public datasets (such as inflation/macroeconomic trends, sector seasonality, or regional commercial indicators) to enrich internal risk signals.
Access links to the internal data stores will be shared with your Team Lead upon repository setup.

3. Expected Deliverables
Your team owns the end-to-end framing, architecture, product naming, and technical execution. Your team must deliver:

Public GitHub Repository: Clean, reproducible codebase with a clear README.md and setup instructions.
Engineering & Analytical Decision Log (DECISION_LOG.md): Documentation of data reconciliation assumptions, metric definitions, trade-offs, and limitations.
Accessible Working Solution: A live, interactive product (such as a deployed risk-scoring application, portfolio health dashboard, or underwriting simulator) that stakeholders can use directly without running local code.
Executive Walkthrough (3 to 5 Minutes): A recorded video demonstrating the business insights uncovered, the live solution in action, and concrete recommendations for leadership.
