
Dailyafftools - Streamlit (Gemini) Demo
-------------------------------------

Files:
- app.py       : Streamlit app (Gemini integration placeholders)
- requirements.txt

Quick start (local):
1. python3 -m venv venv && source venv/bin/activate
2. pip install -r requirements.txt
3. export GEMINI_API_KEY="your_gemini_api_key_here"
4. streamlit run app.py

Deploy to Streamlit Cloud:
1. Push repo with these files to GitHub.
2. Create a new app on share.streamlit.io and link the repo.
3. In the Streamlit app settings, add a secret: GEMINI_API_KEY = your_gemini_api_key
4. Deploy.

Notes:
- This app uses the google-genai SDK. Depending on your GenAI access, model names may differ (gemini-2.5-flash-image-preview used as example).
- The code includes fallback local overlay if Gemini call fails. Replace model names as needed.
