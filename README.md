# Fullstack Live Trends & News (React + Flask)

This package provides a real-time dashboard in **English** that shows:
- Google **Trending Searches** (by region)
- **Interest over time** for a selected trend
- **Latest news** via Google News RSS for that trend

## Structure
- `client/` — Vite + React app (React 18). Uses Recharts for charts.
- `server-python/` — Flask backend:
  - `/api/trends/top?geo=US` — top trending searches
  - `/api/trends/interest-over-time?geo=US&q=QUERY` — 7-day interest timeline
  - `/api/news?q=QUERY&geo=US` — related news (RSS, no API key required)

## Quick Start (Windows / PowerShell)

### 1) Backend (Python/Flask)
```powershell
cd server-python
python -m venv .venv
.\.venv\Scriptsctivate
pip install -r requirements.txt
copy .env.example .env
python app.py
```
Runs on `http://localhost:4000` by default.

### 2) Frontend (React/Vite)
Open a **new** terminal:
```powershell
cd client
copy .env.example .env
npm install
npm run dev
```
Open the URL printed by Vite (usually `http://localhost:5173`).

## Notes
- No paid API keys required. Trends fetched with `pytrends`, news via Google News **RSS**.
- Simple in-memory caching on the backend to avoid rate limits.
- You can change the default region (`VITE_DEFAULT_GEO`) in `client/.env`.
