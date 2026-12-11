# Live paper book (Streamlit)

A small public app that shows the paper book's end-of-day summary. It reads the summary file the trading server
uploads each weekday at 17:35 New York; nothing here connects to the server.

Files: app.py (the app), requirements.txt (packages), .streamlit/config.toml (colours).
The summary link is set in app.py (LIVE_URL); it can also be set as a secret named LIVE_URL in the app's settings.
