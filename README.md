
# Featherman Marketing API (Google Ads OAuth + FastAPI)

This is a minimal FastAPI server designed to run on **Render** and connect to the **Google Ads API** using OAuth 2.0.
It will help you fetch a **refresh token** and make sample Ads API calls.

## Endpoints
- `GET /` — health check
- `GET /auth` — starts Google OAuth (prompts you to log into Google Ads account)
- `GET /oauth2/callback` — receives OAuth response, prints **Refresh Token** (copy and store it safely)
- `GET /accounts?refresh_token=...` — lists accessible customer accounts (sample Ads API call)

## Quick Start (Local)
1. Create and activate a virtualenv (optional).
2. Install dependencies: `pip install -r requirements.txt`
3. Set env variables (see `.env.example`).
4. Run: `uvicorn main:app --port 8000 --reload`
5. In Google Cloud Console, add `http://localhost:8000/oauth2/callback` as an authorized redirect URI.

## Deploy on Render
1. Push this folder to a new **GitHub** repo.
2. On Render: New → Web Service → Connect your repo.
3. **Runtime**: Python 3.x
4. **Build Command**: `pip install -r requirements.txt`
5. **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
6. Add environment variables from `.env.example` (use Render's "Environment" tab).
7. Copy your Render URL (e.g. `https://featherman-marketing.onrender.com`) and add the redirect URI
   `https://featherman-marketing.onrender.com/oauth2/callback` to your OAuth client in Google Cloud.
8. Visit `/auth` to authorize and capture the **Refresh Token**.

## Notes
- Keep your **Client Secret** and **Refresh Token** private.
- Your Google Ads **Developer Token** must be **Approved** in the Google Ads API Center.
