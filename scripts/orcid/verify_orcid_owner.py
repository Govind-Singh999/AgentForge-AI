"""One-time ORCID owner authentication. No credentials or tokens are logged."""
import datetime
import json
import os
import re
import sys
import urllib.parse
import urllib.request

CLIENT_ID = "APP-51RDKJUG9REP98DI"
REDIRECT = "https://govind-singh999.github.io/AgentForge-AI/network/personal/"
EXPECTED = "0009-0000-5675-7959"
ENDPOINT = "https://orcid.org/oauth/token"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def verify_response(data):
    if not isinstance(data, dict) or data.get("orcid") != EXPECTED:
        raise ValueError("Unexpected researcher identifier")
    if data.get("scope") != "/authenticate":
        raise ValueError("Unexpected scope")
    if str(data.get("token_type", "")).lower() != "bearer":
        raise ValueError("Unexpected token type")
    if not isinstance(data.get("access_token"), str) or not data["access_token"]:
        raise ValueError("Missing access token")
    return EXPECTED

def authenticate(secret, code, opener=None):
    if not secret or not re.fullmatch(r"[A-Za-z0-9_-]{6,256}", code or ""):
        raise ValueError("Missing credential or invalid code")
    request = urllib.request.Request(
        ENDPOINT, data=urllib.parse.urlencode({
            "client_id": CLIENT_ID, "client_secret": secret,
            "grant_type": "authorization_code", "code": code,
            "redirect_uri": REDIRECT,
        }).encode(), headers={"Accept": "application/json",
                               "Content-Type": "application/x-www-form-urlencoded"},
        method="POST")
    opener = opener or urllib.request.build_opener(NoRedirect())
    with opener.open(request, timeout=20) as response:
        payload = response.read(65537)
    if len(payload) > 65536:
        raise ValueError("Response too large")
    return verify_response(json.loads(payload))

def main():
    try:
        identity = authenticate(os.environ.get("ORCID_CLIENT_SECRET"),
                                os.environ.get("ORCID_AUTH_CODE"))
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        summary = os.environ["GITHUB_STEP_SUMMARY"]
        with open(summary, "a", encoding="utf-8") as file:
            file.write("## ORCID owner authentication succeeded\n\n"
                       f"- Researcher iD: {identity}\n"
                       f"- Verified UTC: {now}\n"
                       f"- Workflow run: {os.environ['GITHUB_RUN_ID']}\n"
                       "- Scope: authenticate only; no write permissions.\n"
                       "- This result establishes ORCID account control, not scientific accreditation.\n")
        print("Expected ORCID iD authenticated. Review the run summary.")
        return 0
    except Exception:
        print("ORCID verification failed; no authenticated status may be published. Check code expiry, redirect, credentials and authorization.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
