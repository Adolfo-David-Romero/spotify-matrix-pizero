import json
import os
import secrets
import time
import webbrowser

from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlencode, urlparse, parse_qs

import requests
from dotenv import load_dotenv

# --------------------------------------------------
# Project configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback")

SCOPES = "user-read-currently-playing"

TOKEN_FILE = PROJECT_ROOT / ".cache" / "spotify_token.json"

AUTH_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
PLAYBACK_URL = "https://api.spotify.com/v1/me/player/currently-playing"


# --------------------------------------------------
# Playback data structure
# --------------------------------------------------


@dataclass
class PlaybackInfo:
    track_id: str
    title: str
    artists: list
    album: str
    artwork_url: str
    is_playing: bool
    progress_ms: int
    duration_ms: int


# --------------------------------------------------
# Spotify client
# --------------------------------------------------


class SpotifyClient:

    def __init__(self):

        if not CLIENT_ID or not CLIENT_SECRET:
            raise ValueError(
                "Spotify credentials are missing. " "Check your .env file."
            )

        self.client_id = CLIENT_ID
        self.client_secret = CLIENT_SECRET
        self.redirect_uri = REDIRECT_URI

        self.token_data = self._load_token()

    # ----------------------------------------------
    # Token management
    # ----------------------------------------------

    def _load_token(self):

        if not TOKEN_FILE.exists():
            return None

        try:
            with open(TOKEN_FILE, "r", encoding="utf-8") as file:
                return json.load(file)

        except (json.JSONDecodeError, OSError):
            print("Could not read Spotify token cache.")
            return None

    def _save_token(self, token_data):

        TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)

        with open(TOKEN_FILE, "w", encoding="utf-8") as file:
            json.dump(token_data, file, indent=4)

        # Restrict token-file permissions on Linux.
        if os.name != "nt":
            TOKEN_FILE.chmod(0o600)

        self.token_data = token_data

    def _token_is_valid(self):

        if not self.token_data:
            return False

        expires_at = self.token_data.get("expires_at", 0)

        # Refresh slightly before expiration.
        return time.time() < expires_at - 60

    def _get_access_token(self):

        if self._token_is_valid():
            return self.token_data["access_token"]

        if self.token_data and self.token_data.get("refresh_token"):
            print("Refreshing Spotify access token...")
            self._refresh_access_token()

        else:
            print("No valid Spotify token found. Starting authorization...")
            self._authorize()

        return self.token_data["access_token"]

    # ----------------------------------------------
    # OAuth authorization
    # ----------------------------------------------

    def _authorize(self):

        state = secrets.token_urlsafe(24)

        params = {
            "client_id": self.client_id,
            "response_type": "code",
            "redirect_uri": self.redirect_uri,
            "scope": SCOPES,
            "state": state,
        }

        authorization_url = f"{AUTH_URL}?{urlencode(params)}"

        callback_result = {}

        class CallbackHandler(BaseHTTPRequestHandler):

            def do_GET(self):

                query = parse_qs(urlparse(self.path).query)

                received_state = query.get("state", [None])[0]
                authorization_code = query.get("code", [None])[0]
                error = query.get("error", [None])[0]

                if error:
                    callback_result["error"] = error

                elif received_state != state:
                    callback_result["error"] = "OAuth state mismatch"

                elif not authorization_code:
                    callback_result["error"] = "Missing authorization code"

                else:
                    callback_result["code"] = authorization_code

                message = (
                    "Spotify authorization successful! "
                    "You can close this browser window."
                    if "code" in callback_result
                    else "Spotify authorization failed. Check your terminal."
                )

                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(
                    f"<html><body><h2>{message}</h2></body></html>".encode()
                )

            def log_message(self, format, *args):
                pass

        parsed_redirect = urlparse(self.redirect_uri)

        if parsed_redirect.hostname not in ("127.0.0.1", "localhost"):
            raise ValueError(
                "This local OAuth implementation requires a localhost redirect URI."
            )

        server = HTTPServer(
            (parsed_redirect.hostname, parsed_redirect.port or 8888), CallbackHandler
        )

        server.timeout = 1

        print("\nOpen this URL to authorize Spotify:\n")
        print(authorization_url)
        print()

        # Open a browser on Windows, if available.
        if os.name == "nt":
            webbrowser.open(authorization_url)

        print("Waiting for Spotify authorization...")

        start_time = time.monotonic()

        try:
            while not callback_result:
                if time.monotonic() - start_time > 180:
                    raise TimeoutError("Spotify authorization timed out.")

                server.handle_request()

        finally:
            server.server_close()

        if "error" in callback_result:
            raise RuntimeError(
                f"Spotify authorization failed: {callback_result['error']}"
            )

        self._exchange_code(callback_result["code"])

    # ----------------------------------------------
    # Exchange authorization code for tokens
    # ----------------------------------------------

    def _exchange_code(self, authorization_code):

        response = requests.post(
            TOKEN_URL,
            auth=(self.client_id, self.client_secret),
            data={
                "grant_type": "authorization_code",
                "code": authorization_code,
                "redirect_uri": self.redirect_uri,
            },
            timeout=15,
        )

        response.raise_for_status()

        token_data = response.json()

        token_data["expires_at"] = time.time() + token_data["expires_in"]

        self._save_token(token_data)

        print("Spotify authorization successful!")

    # ----------------------------------------------
    # Refresh access token
    # ----------------------------------------------

    def _refresh_access_token(self):

        refresh_token = self.token_data["refresh_token"]

        response = requests.post(
            TOKEN_URL,
            auth=(self.client_id, self.client_secret),
            data={"grant_type": "refresh_token", "refresh_token": refresh_token},
            timeout=15,
        )

        response.raise_for_status()

        new_token_data = response.json()

        # Spotify may not return a new refresh token.
        if "refresh_token" not in new_token_data:
            new_token_data["refresh_token"] = refresh_token

        new_token_data["expires_at"] = time.time() + new_token_data["expires_in"]

        self._save_token(new_token_data)

        print("Spotify token refreshed.")

    # ----------------------------------------------
    # Currently playing track
    # ----------------------------------------------

    def get_currently_playing(self):

        access_token = self._get_access_token()

        response = requests.get(
            PLAYBACK_URL,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=15,
        )

        if response.status_code == 204:
            return None

        # Retry once if Spotify rejects an expired token.
        if response.status_code == 401:
            self._refresh_access_token()

            response = requests.get(
                PLAYBACK_URL,
                headers={
                    "Authorization": (f"Bearer {self.token_data['access_token']}")
                },
                timeout=15,
            )

        response.raise_for_status()

        data = response.json()
        item = data.get("item")

        if not item or item.get("type") != "track":
            return None

        album_data = item.get("album", {})
        images = album_data.get("images", [])

        artwork_url = ""

        if images:
            # Choose the largest available artwork image.
            largest_image = max(
                images,
                key=lambda image: (
                    (image.get("width") or 0) * (image.get("height") or 0)
                ),
            )

            artwork_url = largest_image.get("url", "")

        artists = [artist["name"] for artist in item.get("artists", [])]

        return PlaybackInfo(
            track_id=item.get("id", ""),
            title=item.get("name", ""),
            artists=artists,
            album=album_data.get("name", ""),
            artwork_url=artwork_url,
            is_playing=data.get("is_playing", False),
            progress_ms=data.get("progress_ms") or 0,
            duration_ms=item.get("duration_ms") or 0,
        )
