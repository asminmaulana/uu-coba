APLIKASI PEMBELAJARAN AAL GROUP - README

Structure:
- frontend/index.html  (single-file frontend)
- backend/server.py    (Flask backend)
- uploads/             (uploaded files will be stored here)
- backend/aalgroup.db  (SQLite DB created on first run)

Quick start (local):
1. Ensure Python 3.10+ installed.
2. Create venv, activate, install deps:
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   pip install flask flask-cors werkzeug
3. From backend folder run:
   python server.py
4. Open frontend/index.html in browser (or serve it via simple HTTP server).
5. Use Admin: admin / 123 (or click "Isi Demo DB" button after server running).

Notes:
- This is a minimal MVP. For production: hash passwords, add auth tokens, secure uploads, and validate inputs.
- To deploy: host frontend on GitHub Pages and backend on Render/Heroku/other.
