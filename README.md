# RepairMate AI - Streamlit

ML inference app: photo + description -> Gemini Vision diagnosis and safe repair steps.

    pip install -r requirements.txt
    streamlit run app.py

Gemini key: paste in the sidebar, or set GEMINI_API_KEY (env var or .streamlit/secrets.toml).
No key = offline guide (description only). Gas, electrical and structural keywords always trigger a "call a professional" warning.
Deploy free on Streamlit Community Cloud: push to GitHub, choose app.py, add GEMINI_API_KEY under Secrets.
