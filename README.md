# Originar — Academic Similarity & Integrity Studio

**Tagline:** *Origin. Observe. Outcome.*  
**Core Principle:** Evidence before conclusions. Verification before reporting.

Originar is a modular, open-source academic similarity and source-verification web application designed for students, researchers, academicians, and institutions. It checks documents against accessible scholarly literature and public web sources using deterministic similarity algorithms and a strict evidence gate.

> **Disclaimer:** Originar is not a Turnitin replacement and does not claim equivalent database coverage. Similarity is not equivalent to plagiarism, and final academic judgement requires human examination.

## Project Setup (Local)

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

## Running Tests

```bash
pytest -v
```

## Deploying to Streamlit Community Cloud

1. Push `originar/` to a GitHub repository.
2. In [share.streamlit.io](https://share.streamlit.io), create a new app pointing to `app.py` (Python `3.12` via `.python-version`).
3. Add optional secrets (`OPENALEX_API_KEY`, `OPENALEX_MAILTO`, `SEMANTIC_SCHOLAR_API_KEY`, `BRAVE_SEARCH_API_KEY`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`) in **App Settings → Secrets**.
4. Note that Streamlit Community Cloud local filesystem storage is ephemeral; use **Guest Mode** for stateless sessions or configure a persistent external database (`DATABASE_URL`) for **Authorized Users**.
