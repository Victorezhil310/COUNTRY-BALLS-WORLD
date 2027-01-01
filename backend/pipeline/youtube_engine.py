"""Official YouTube Data API v3 & OAuth 2.0 Integration Engine."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from backend.config import (
    YOUTUBE_TOKEN_FILE,
    get_youtube_client_secrets_path,
    get_youtube_redirect_uri,
)

YOUTUBE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def _load_credentials() -> Optional[Credentials]:
    if not YOUTUBE_TOKEN_FILE.exists():
        return None
    try:
        creds = Credentials.from_authorized_user_file(str(YOUTUBE_TOKEN_FILE), YOUTUBE_SCOPES)
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            YOUTUBE_TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
        return creds if creds and creds.valid else None
    except Exception:
        return None


def get_youtube_status() -> Dict[str, Any]:
    secrets_path = get_youtube_client_secrets_path()
    creds = _load_credentials()
    channel_info = None
    if creds:
        try:
            yt = build("youtube", "v3", credentials=creds)
            resp = yt.channels().list(part="snippet,statistics", mine=True).execute()
            items = resp.get("items") or []
            if items:
                sn = items[0].get("snippet", {})
                channel_info = {
                    "id": items[0].get("id"),
                    "title": sn.get("title"),
                    "thumbnail": (sn.get("thumbnails", {}).get("default") or {}).get("url"),
                }
        except Exception as exc:
            return {
                "client_secrets_configured": secrets_path.exists(),
                "connected": False,
                "error": f"Token present but failed to query channel: {exc}",
            }

    return {
        "client_secrets_configured": secrets_path.exists(),
        "connected": bool(creds),
        "channel": channel_info,
        "redirect_uri": get_youtube_redirect_uri(),
    }


def start_oauth_flow() -> tuple[str, str]:
    secrets_path = get_youtube_client_secrets_path()
    if not secrets_path.exists():
        raise RuntimeError(
            "YouTube OAuth client_secrets.json is not configured. Upload your Google Cloud OAuth 2.0 Web Client JSON in Settings."
        )
    flow = Flow.from_client_secrets_file(
        str(secrets_path),
        scopes=YOUTUBE_SCOPES,
        redirect_uri=get_youtube_redirect_uri(),
    )
    auth_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    return auth_url, state


def complete_oauth_flow(code: str, state: Optional[str] = None) -> Dict[str, Any]:
    secrets_path = get_youtube_client_secrets_path()
    if not secrets_path.exists():
        raise RuntimeError("Missing YouTube OAuth client secrets file.")
    flow = Flow.from_client_secrets_file(
        str(secrets_path),
        scopes=YOUTUBE_SCOPES,
        state=state,
        redirect_uri=get_youtube_redirect_uri(),
    )
    flow.fetch_token(code=code)
    creds = flow.credentials
    YOUTUBE_TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    return get_youtube_status()


def disconnect_youtube() -> None:
    YOUTUBE_TOKEN_FILE.unlink(missing_ok=True)


def upload_video_to_youtube(
    *,
    video_path: Path,
    thumbnail_path: Optional[Path],
    title: str,
    description: str,
    tags: List[str],
    category_id: str = "27",
    visibility: str = "private",
) -> Dict[str, Any]:
    """Upload rendered MP4 to connected YouTube channel via official YouTube Data API v3."""
    creds = _load_credentials()
    if not creds:
        raise RuntimeError(
            "YouTube account is not connected. Authorize your YouTube channel via OAuth 2.0 in Settings first."
        )

    safe_visibility = visibility if visibility in ("private", "unlisted", "public") else "private"
    yt = build("youtube", "v3", credentials=creds)

    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags[:25],
            "categoryId": category_id or "27",
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
        },
        "status": {
            "privacyStatus": safe_visibility,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(str(video_path), mimetype="video/mp4", chunksize=4 * 1024 * 1024, resumable=True)
    request = yt.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        _, response = request.next_chunk()

    video_id = response["id"]
    video_url = f"https://www.youtube.com/watch?v={video_id}"

    thumbnail_warning = None
    if thumbnail_path and thumbnail_path.exists():
        try:
            yt.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(thumbnail_path), mimetype="image/png"),
            ).execute()
        except Exception as exc:
            # Unverified channels may not support custom thumbnails on Shorts/standard uploads
            thumbnail_warning = f"Video uploaded, but custom thumbnail could not be set: {exc}"

    return {
        "video_id": video_id,
        "url": video_url,
        "visibility": safe_visibility,
        "thumbnail_warning": thumbnail_warning,
    }
