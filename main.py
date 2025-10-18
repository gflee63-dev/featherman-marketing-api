
import os
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import RedirectResponse, PlainTextResponse, JSONResponse
from google_auth_oauthlib.flow import Flow
from google.ads.googleads.client import GoogleAdsClient
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

CLIENT_ID = os.getenv("GOOGLEADS_CLIENT_ID")
CLIENT_SECRET = os.getenv("GOOGLEADS_CLIENT_SECRET")
DEVELOPER_TOKEN = os.getenv("GOOGLEADS_DEVELOPER_TOKEN")
LOGIN_CUSTOMER_ID = os.getenv("GOOGLEADS_LOGIN_CUSTOMER_ID")  # optional
REDIRECT_URI = os.getenv("GOOGLEADS_REDIRECT_URI")

OAUTH_SCOPES = ["https://www.googleapis.com/auth/adwords"]

def check_env():
    missing = []
    for k in ["GOOGLEADS_CLIENT_ID", "GOOGLEADS_CLIENT_SECRET", "GOOGLEADS_DEVELOPER_TOKEN", "GOOGLEADS_REDIRECT_URI"]:
        if not os.getenv(k):
            missing.append(k)
    return missing

def make_flow():
    if not CLIENT_ID or not CLIENT_SECRET or not REDIRECT_URI:
        raise RuntimeError("Missing OAuth env vars. Check GOOGLEADS_CLIENT_ID/SECRET and GOOGLEADS_REDIRECT_URI.")
    return Flow.from_client_config(
        {
            "web": {
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [REDIRECT_URI],
            }
        },
        scopes=OAUTH_SCOPES,
    )

@app.get("/")
def root():
    missing = check_env()
    return {"ok": True, "missing_env": missing, "next": "/auth"}

@app.get("/auth")
def auth():
    f = make_flow()
    f.redirect_uri = REDIRECT_URI
    authorization_url, state = f.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    # Note: In production, persist `state` to verify on callback.
    return RedirectResponse(authorization_url)

@app.get("/oauth2/callback")
def oauth2_callback(request: Request):
    f = make_flow()
    f.redirect_uri = REDIRECT_URI
    try:
        f.fetch_token(authorization_response=str(request.url))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"OAuth error: {e}")
    creds = f.credentials
    refresh_token = getattr(creds, "refresh_token", None)
    if not refresh_token:
        return PlainTextResponse(
            "No refresh token returned. Try again; ensure prompt=consent and access_type=offline are set.",
            status_code=400,
        )
    # In production: store securely (DB/secret manager). For demo we display it once:
    return PlainTextResponse(f"""SUCCESS ✅
Save this refresh token securely (Render Environment → GOOGLEADS_REFRESH_TOKEN):

{refresh_token}

Next: call /accounts?refresh_token=<that_token>&customer_id=<YOUR_CUSTOMER_ID> to test the API.
""")

def googleads_client(refresh_token: str):
    config = {
        "developer_token": DEVELOPER_TOKEN,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "refresh_token": refresh_token,
        "use_proto_plus": True,
    }
    if LOGIN_CUSTOMER_ID:
        config["login_customer_id"] = LOGIN_CUSTOMER_ID
    return GoogleAdsClient.load_from_dict(config)

@app.get("/accounts")
def list_accounts(refresh_token: str, customer_id: str | None = None):
    try:
        client = googleads_client(refresh_token)
        ga_service = client.get_service("GoogleAdsService")
        query = (
            "SELECT customer_client.id, customer_client.descriptive_name "
            "FROM customer_client WHERE customer_client.manager = false"
        )
        cid = customer_id or client.login_customer_id or None
        if cid is None:
            return JSONResponse(
                {"error": "Missing customer_id. Pass ?customer_id=YOUR_ID or set LOGIN_CUSTOMER_ID."},
                status_code=400,
            )
        results = ga_service.search(customer_id=cid, query=query)
        data = [{"id": r.customer_client.id, "name": r.customer_client.descriptive_name} for r in results]
        return data
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=400)
