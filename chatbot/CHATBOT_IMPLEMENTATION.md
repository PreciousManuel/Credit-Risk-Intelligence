# Credit Risk Intelligence chatbot integration

This update keeps the chatbot inside the existing Streamlit application and adds local retrieval over the project's Markdown, Python, Jupyter notebook and PDF files.

## What it does
- Uses the existing OpenRouter API configuration.
- Builds a TF-IDF search index locally from project files; no hosted vector database or separate service is required.
- Retrieves relevant excerpts for each question and includes source filenames in the model context.
- Uses one unified assistant rather than separate Merchant, Lender and Project modes.
- Passes the current session's latest risk probability and risk band to the chatbot when an assessment has been run. Merchant ID and Loan ID are deliberately excluded.
- Removes the second LLM scope-classification request that previously rejected relevant technical questions such as RAG.

## Deployment
1. Replace the existing project files with the files in this archive (or copy the changed files into the existing repository).
2. Install dependencies with `pip install -r requirements.txt`.
3. Configure `OPENROUTER_API_KEY` and optionally `OPENROUTER_MODEL` in Streamlit Community Cloud secrets.
4. Commit and push the changes to the repository connected to Streamlit.
5. Reboot/redeploy the Streamlit app.

Example `.streamlit/secrets.toml` for local development:

```toml
OPENROUTER_API_KEY = "your_openrouter_api_key"
OPENROUTER_MODEL = "openrouter/free"
```

## Important limitations
- Retrieval is local TF-IDF lexical retrieval, not semantic embeddings. It is a simple first implementation with no vector database.
- The chatbot receives only the latest assessment summary in the current session; it does not query historical users, a database, credit bureau or live banking data.
- The model output is a risk indicator and must not be used as the sole basis for a lending decision.
- The dashboard currently labels `baseline_monthly_pos_usd` in USD. This chatbot does not convert it to NGN.
- PDF extraction depends on text being embedded in the PDF. Scanned PDFs may need OCR before their content can be retrieved.
