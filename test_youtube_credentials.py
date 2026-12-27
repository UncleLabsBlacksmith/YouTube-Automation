"""Check the YouTube API key and Desktop OAuth client next to this script."""

import argparse
import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


FOLDER = Path(__file__).resolve().parent
CHANNELS_URL = "https://youtube.googleapis.com/youtube/v3/channels"
READONLY_SCOPE = "https://www.googleapis.com/auth/youtube.readonly"

API_ERROR_HINTS = {
    "API_KEY_INVALID": "Google rejected the API key.",
    "API_KEY_SERVICE_BLOCKED": "The API key does not allow YouTube Data API v3.",
    "API_KEY_HTTP_REFERRER_BLOCKED": "The API key requires an allowed web referrer.",
    "API_KEY_IP_ADDRESS_BLOCKED": "The API key does not allow this IP address.",
    "SERVICE_DISABLED": "Enable YouTube Data API v3 in the Google Cloud project.",
    "accessNotConfigured": "Enable YouTube Data API v3 in the Google Cloud project.",
    "quotaExceeded": "The project has exhausted its YouTube API quota.",
    "youtubeSignupRequired": "The selected Google account needs a YouTube channel.",
    "channelNotFound": "YouTube could not find the requested channel.",
}


class CheckError(Exception):
    """A failure message that can be displayed without exposing credentials."""


def list_channels(auth_header, auth_value, **filters):
    query = urlencode({"part": "id", **filters})
    request = Request(f"{CHANNELS_URL}?{query}")
    request.add_unredirected_header(auth_header, auth_value)

    try:
        with urlopen(request, timeout=20) as response:
            return json.load(response).get("items", [])
    except HTTPError as error:
        message = f"YouTube Data API returned HTTP {error.code}."
        with error:
            try:
                details = json.load(error).get("error", {})
            except ValueError:
                details = {}
        reasons = details.get("details", []) + details.get("errors", [])
        for entry in reasons:
            hint = API_ERROR_HINTS.get(entry.get("reason"))
            if hint:
                message = f"{message} {hint}"
                break
        raise CheckError(message) from None
    except OSError:
        raise CheckError("Could not connect to YouTube Data API over HTTPS.") from None
    except ValueError:
        raise CheckError("YouTube Data API returned an unreadable response.") from None


def check_api_key():
    try:
        key = (FOLDER / "youtube-apikey.txt").read_text(encoding="utf-8-sig").strip()
    except (OSError, UnicodeError):
        raise CheckError("Could not read youtube-apikey.txt.") from None
    if not key or not key.isascii() or any(character.isspace() for character in key):
        raise CheckError("youtube-apikey.txt must contain one API key.")

    channels = list_channels("X-Goog-Api-Key", key, forHandle="GoogleDevelopers")
    if not channels:
        raise CheckError("The API responded with no result for @GoogleDevelopers.")
    return "Fetched the public @GoogleDevelopers channel."


def check_oauth():
    files = sorted(FOLDER.glob("client_secret*.json"))
    if len(files) != 1:
        raise CheckError("Keep exactly one client_secret*.json file beside the script.")

    try:
        from google_auth_oauthlib.flow import InstalledAppFlow, WSGITimeoutError
        from oauthlib.oauth2 import OAuth2Error
    except ImportError:
        raise CheckError(
            'Install OAuth support with python -m pip install "google-auth-oauthlib>=1.5"'
        ) from None

    try:
        config = json.loads(files[0].read_text(encoding="utf-8-sig"))
        if not isinstance(config, dict) or not isinstance(config.get("installed"), dict):
            raise ValueError
        flow = InstalledAppFlow.from_client_config(
            config, scopes=[READONLY_SCOPE], autogenerate_code_verifier=True
        )
    except (OSError, KeyError, ValueError):
        raise CheckError("Could not load the Google Desktop App OAuth client JSON.") from None

    print("[OAuth] Opening Google sign-in in your browser.", flush=True)
    try:
        credentials = flow.run_local_server(
            host="127.0.0.1",
            port=0,
            access_type="online",
            prompt="select_account",
            timeout_seconds=180,
            authorization_prompt_message="If needed, open this Google sign-in URL:\n{url}",
        )
    except WSGITimeoutError:
        raise CheckError(
            "Google sign-in did not return within 3 minutes. "
            "If the browser shows org_internal, use an account from the app's organization."
        ) from None
    except OAuth2Error as error:
        if error.error == "org_internal":
            raise CheckError(
                "Google returned org_internal. Use an account from the app's organization."
            ) from None
        if error.error == "access_denied":
            raise CheckError("Google denied OAuth access. Check the account and consent screen.") from None
        raise CheckError("Google could not complete OAuth authorization. Check the consent screen.") from None
    except (OSError, ValueError, Warning):
        raise CheckError("Could not complete Google OAuth sign-in.") from None

    if not credentials.token:
        raise CheckError("Google did not return an OAuth access token.")
    channels = list_channels("Authorization", f"Bearer {credentials.token}", mine="true")
    return f"YouTube accepted the access token. Channels returned: {len(channels)}."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("all", "api-key", "oauth"), nargs="?", default="all")
    args = parser.parse_args()

    checks = {"api-key": ("API key", check_api_key), "oauth": ("OAuth", check_oauth)}
    modes = checks if args.mode == "all" else (args.mode,)
    exit_code = 0
    for mode in modes:
        name, check = checks[mode]
        try:
            print(f"[PASS] {name}: {check()}", flush=True)
        except CheckError as error:
            print(f"[FAIL] {name}: {error}", file=sys.stderr, flush=True)
            exit_code = 1
    return exit_code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nTest cancelled.", file=sys.stderr)
        sys.exit(130)
