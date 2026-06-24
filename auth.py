import os
import json
import sys
# pyrefly: ignore [missing-import]
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

SCOPES = [
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/gmail.compose"
]

def get_creds():
    creds = None
    
    # 1. Load from Environment Variable (for Render / Railway / etc.)
    env_token = os.environ.get("GOOGLE_TOKEN_JSON")
    if env_token:
        try:
            creds = Credentials.from_authorized_user_info(json.loads(env_token), SCOPES)
        except Exception:
            pass

    is_deployed = bool(
        os.environ.get("RENDER")
        or os.environ.get("RAILWAY_ENVIRONMENT")
        or os.environ.get("IS_DEPLOYED")
    )

    # 2. Local check: if not deployed and no token.json exists, we MUST run the OAuth flow
    if not is_deployed and not os.path.exists("token.json"):
        if not os.path.exists("credentials.json"):
            raise FileNotFoundError(
                "credentials.json is missing. Please download your Google OAuth 2.0 Client ID "
                "credentials (credentials.json) and place it in the root directory."
            )
        
        # Always call InstalledAppFlow and run the flow
        flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
        creds = flow.run_local_server(port=0)
        
        # Save the resulting credentials to token.json
        with open("token.json", "w") as token:
            token.write(creds.to_json())
        print("token.json generated successfully")
        return creds

    # 3. Fallback to loading from token.json if it exists and we haven't run the flow
    if not creds and os.path.exists("token.json"):
        try:
            creds = Credentials.from_authorized_user_file("token.json", SCOPES)
        except Exception:
            pass

    # 4. Refresh or Fail logic
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                if not is_deployed:
                    with open("token.json", "w") as token:
                        token.write(creds.to_json())
            except Exception as e:
                if is_deployed:
                    raise Exception(f"Failed to refresh token: {e}")
                creds = None

        # If still invalid after refresh attempt
        if not creds or not creds.valid:
            if is_deployed:
                raise Exception("Missing GOOGLE_TOKEN_JSON env var or token is totally invalid.")
            
            # Local fallback (if token.json was invalid/corrupt and we need to regenerate)
            if not os.path.exists("credentials.json"):
                raise FileNotFoundError(
                    "credentials.json is missing. Please download your Google OAuth 2.0 Client ID "
                    "credentials (credentials.json) and place it in the root directory."
                )
            
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
            
            with open("token.json", "w") as token:
                token.write(creds.to_json())
            print("token.json generated successfully")

    return creds

if __name__ == "__main__":
    if not os.path.exists("credentials.json"):
        print("Error: credentials.json is missing. Please download your OAuth 2.0 Client ID credentials from the Google Cloud Console and place them in the root directory as 'credentials.json'.", file=sys.stderr)
        sys.exit(1)
        
    # If token.json already exists, let the user know we are regenerating it
    if os.path.exists("token.json"):
        print("token.json already exists. Regenerating token...")
        
    try:
        # Run the flow using InstalledAppFlow
        flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
        creds = flow.run_local_server(port=0)
        
        # Save token.json
        with open("token.json", "w") as token_file:
            token_file.write(creds.to_json())
            
        print("token.json generated successfully")
    except Exception as e:
        print(f"Error during OAuth flow: {e}", file=sys.stderr)
        sys.exit(1)