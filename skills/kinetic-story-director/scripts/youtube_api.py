#!/usr/bin/env python3
"""
YouTube account connection for Omni Animate Studio (OAuth 2.0, installed-app + PKCE, loopback redirect).

Uses the user's own Google Cloud OAuth client (Desktop app type) saved in API Settings. Provides:
  - Direct upload (resumable) with title, description, tags, category, language, made-for-kids, altered-content flag,
    optional scheduled publish time, custom thumbnail, and playlist placement.
  - YouTube Analytics API reads: watch time, average view %, AVD, engagement, and the audience retention curve.

Tokens are stored locally in ~/.kinetic-studio/youtube_oauth.json. No keys are hardcoded.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import secrets
import threading
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import requests
from PIL import Image

import voice_sync

TOKEN_PATH = (Path.home() / ".kinetic-studio" / "youtube_oauth.json").resolve()
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://www.googleapis.com/youtube/v3"
UPLOAD_API = "https://www.googleapis.com/upload/youtube/v3"
ANALYTICS_API = "https://youtubeanalytics.googleapis.com/v2/reports"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]

CATEGORY_IDS = {
    "film & animation": "1", "autos & vehicles": "2", "music": "10", "pets & animals": "15", "sports": "17",
    "travel & events": "19", "gaming": "20", "people & blogs": "22", "comedy": "23", "entertainment": "24",
    "news & politics": "25", "howto & style": "26", "education": "27", "science & technology": "28",
    "nonprofits & activism": "29",
}
LANGUAGE_CODES = {"hindi": "hi", "english": "en", "hinglish": "hi"}
CHUNK = 8 * 1024 * 1024  # multiple of 256 KiB, required by resumable upload

_pending: dict[str, dict[str, Any]] = {}
_lock = threading.Lock()


# ---------------------------------------------------------------------------
# OAuth
# ---------------------------------------------------------------------------

def _client() -> tuple[str, str]:
    s = voice_sync.load_studio_settings()
    cid, secret = s.get("youtube_oauth_client_id", ""), s.get("youtube_oauth_client_secret", "")
    if not cid or not secret:
        raise ValueError(
            "Add your OAuth Client ID and Secret in API Settings first (Google Cloud Console -> APIs & Services -> "
            "Credentials -> Create OAuth client ID -> Desktop app; enable YouTube Data API v3 and YouTube Analytics API)."
        )
    return cid, secret


def _load_tokens() -> dict[str, Any]:
    if TOKEN_PATH.is_file():
        try:
            data = json.loads(TOKEN_PATH.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    return {}


def _save_tokens(data: dict[str, Any]) -> None:
    TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
    try:
        os.chmod(TOKEN_PATH, 0o600)
    except OSError:
        pass


def start_auth(redirect_uri: str) -> str:
    cid, _ = _client()
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(24)
    with _lock:
        now = time.time()
        for k in [k for k, v in _pending.items() if now - v["t"] > 900]:
            _pending.pop(k, None)
        _pending[state] = {"verifier": verifier, "redirect_uri": redirect_uri, "t": now}
    params = {
        "client_id": cid,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "include_granted_scopes": "true",
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    return f"{AUTH_URL}?{urllib.parse.urlencode(params)}"


def finish_auth(code: str, state: str) -> dict[str, Any]:
    with _lock:
        pend = _pending.pop(state, None)
    if not pend:
        raise ValueError("Sign-in link expired or was already used. Click Connect YouTube again.")
    cid, secret = _client()
    resp = requests.post(TOKEN_URL, data={
        "code": code, "client_id": cid, "client_secret": secret,
        "redirect_uri": pend["redirect_uri"], "grant_type": "authorization_code", "code_verifier": pend["verifier"],
    }, timeout=20)
    if resp.status_code != 200:
        raise ValueError(f"Google token exchange failed ({resp.status_code}): {resp.text[:240]}")
    tok = resp.json()
    data = {
        "access_token": tok["access_token"],
        "refresh_token": tok.get("refresh_token", ""),
        "expires_at": time.time() + int(tok.get("expires_in", 3600)) - 60,
        "scope": tok.get("scope", ""),
        "connected_at": datetime.now(timezone.utc).isoformat(),
    }
    _save_tokens(data)
    try:
        ch = _get(f"{API}/channels", {"part": "snippet", "mine": "true"})
        item = (ch.get("items") or [{}])[0]
        data["channel"] = {"id": item.get("id", ""), "title": (item.get("snippet") or {}).get("title", "")}
        _save_tokens(data)
    except Exception:
        pass
    return status()


def disconnect() -> dict[str, Any]:
    tok = _load_tokens()
    if tok.get("refresh_token") or tok.get("access_token"):
        try:
            requests.post("https://oauth2.googleapis.com/revoke", params={"token": tok.get("refresh_token") or tok.get("access_token")}, timeout=10)
        except Exception:
            pass
    if TOKEN_PATH.is_file():
        TOKEN_PATH.unlink()
    return status()


def status() -> dict[str, Any]:
    s = voice_sync.load_studio_settings()
    tok = _load_tokens()
    return {
        "client_configured": bool(s.get("youtube_oauth_client_id") and s.get("youtube_oauth_client_secret")),
        "connected": bool(tok.get("refresh_token") or (tok.get("access_token") and tok.get("expires_at", 0) > time.time())),
        "channel": tok.get("channel") or {},
        "connected_at": tok.get("connected_at", ""),
    }


def _access_token() -> str:
    tok = _load_tokens()
    if not tok:
        raise ValueError("YouTube account not connected. Open API Settings -> Connect YouTube.")
    if tok.get("access_token") and tok.get("expires_at", 0) > time.time():
        return tok["access_token"]
    if not tok.get("refresh_token"):
        raise ValueError("YouTube session expired. Reconnect in API Settings.")
    cid, secret = _client()
    resp = requests.post(TOKEN_URL, data={
        "client_id": cid, "client_secret": secret, "refresh_token": tok["refresh_token"], "grant_type": "refresh_token",
    }, timeout=20)
    if resp.status_code != 200:
        hint = ""
        if "invalid_grant" in resp.text:
            hint = (" Google revoked the login. If your OAuth app is still in 'Testing' mode, Google expires logins after"
                    " 7 days: publish the app (Google Auth Platform -> Audience -> Publish app) to stop this.")
        raise ValueError(f"Could not refresh YouTube session ({resp.status_code}). Reconnect in API Settings.{hint}")
    new = resp.json()
    tok["access_token"] = new["access_token"]
    tok["expires_at"] = time.time() + int(new.get("expires_in", 3600)) - 60
    _save_tokens(tok)
    return tok["access_token"]


def _headers(extra: dict[str, str] | None = None) -> dict[str, str]:
    return {"Authorization": f"Bearer {_access_token()}", **(extra or {})}


def _check(resp: requests.Response, what: str) -> dict[str, Any]:
    if resp.status_code >= 300:
        try:
            msg = resp.json().get("error", {}).get("message") or resp.text
        except Exception:
            msg = resp.text
        raise ValueError(f"{what} failed ({resp.status_code}): {str(msg)[:300]}")
    return resp.json() if resp.content else {}


def _get(url: str, params: dict[str, Any]) -> dict[str, Any]:
    return _check(requests.get(url, params=params, headers=_headers(), timeout=30), "YouTube API request")


# ---------------------------------------------------------------------------
# Upload
# ---------------------------------------------------------------------------

def _thumbnail_jpeg(path: Path) -> bytes:
    """YouTube thumbnails must be <= 2 MB; re-encode PNG renders as JPEG and step quality down until they fit."""
    with Image.open(path) as im:
        img = im.convert("RGB")
    if img.width > 1280 and img.width >= img.height:
        img = img.resize((1280, int(img.height * 1280 / img.width)), Image.Resampling.LANCZOS)
    for q in (90, 84, 76, 68, 60):
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=q, optimize=True)
        if buf.tell() <= 2 * 1024 * 1024:
            return buf.getvalue()
    img.thumbnail((1080, 1080))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=70)
    return buf.getvalue()


def _find_or_create_playlist(title: str) -> str:
    page = ""
    while True:
        params = {"part": "snippet", "mine": "true", "maxResults": 50}
        if page:
            params["pageToken"] = page
        data = _get(f"{API}/playlists", params)
        for it in data.get("items") or []:
            if (it.get("snippet") or {}).get("title", "").strip().lower() == title.strip().lower():
                return it["id"]
        page = data.get("nextPageToken") or ""
        if not page:
            break
    created = _check(requests.post(
        f"{API}/playlists", params={"part": "snippet,status"}, headers=_headers({"Content-Type": "application/json"}),
        json={"snippet": {"title": title[:150]}, "status": {"privacyStatus": "public"}}, timeout=30,
    ), "Create playlist")
    return created["id"]


def upload_video(
    video_path: Path,
    *,
    title: str,
    description: str,
    tags: list[str],
    category: str = "Education",
    language: str = "",
    privacy: str = "private",
    made_for_kids: bool = False,
    synthetic_media: bool = False,
    publish_at: str = "",
    thumbnail_path: Path | None = None,
    playlist_title: str = "",
    on_progress: Callable[[str, float], None] | None = None,
) -> dict[str, Any]:
    if not video_path.is_file():
        raise ValueError(f"Video file not found: {video_path}")
    if privacy not in ("private", "unlisted", "public"):
        raise ValueError("Privacy must be private, unlisted, or public.")
    say = on_progress or (lambda msg, pct: None)
    lang = LANGUAGE_CODES.get((language or "").strip().lower(), "")
    status_body: dict[str, Any] = {
        "privacyStatus": "private" if publish_at else privacy,
        "selfDeclaredMadeForKids": bool(made_for_kids),
        "containsSyntheticMedia": bool(synthetic_media),
    }
    if publish_at:
        status_body["publishAt"] = datetime.fromisoformat(publish_at.replace("Z", "+00:00")).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    snippet: dict[str, Any] = {
        "title": re.sub(r"[<>]", "", title)[:100],
        "description": re.sub(r"[<>]", "", description)[:5000],
        "tags": tags,
        "categoryId": CATEGORY_IDS.get((category or "").strip().lower(), "27"),
    }
    if lang:
        snippet["defaultLanguage"] = lang
        snippet["defaultAudioLanguage"] = lang

    size = video_path.stat().st_size
    say("Starting resumable upload session...", 0.0)
    init = requests.post(
        f"{UPLOAD_API}/videos", params={"uploadType": "resumable", "part": "snippet,status"},
        headers=_headers({
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(size),
            "X-Upload-Content-Type": "video/*",
        }),
        json={"snippet": snippet, "status": status_body}, timeout=30,
    )
    _check(init, "Start upload")
    session = init.headers.get("Location")
    if not session:
        raise ValueError("YouTube did not return an upload session URL.")

    video: dict[str, Any] = {}
    sent = 0
    with video_path.open("rb") as fh:
        while sent < size:
            chunk = fh.read(CHUNK)
            end = sent + len(chunk) - 1
            for attempt in range(4):
                try:
                    r = requests.put(session, data=chunk, headers={
                        "Authorization": f"Bearer {_access_token()}",
                        "Content-Length": str(len(chunk)),
                        "Content-Range": f"bytes {sent}-{end}/{size}",
                    }, timeout=300)
                except requests.RequestException:
                    if attempt == 3:
                        raise
                    time.sleep(2 ** attempt)
                    continue
                if r.status_code in (500, 502, 503, 504) and attempt < 3:
                    time.sleep(2 ** attempt)
                    continue
                break
            if r.status_code == 308:
                rng = r.headers.get("Range", "")
                sent = int(rng.split("-")[-1]) + 1 if rng else sent
                fh.seek(sent)
            elif r.status_code in (200, 201):
                video = r.json()
                sent = size
            else:
                _check(r, "Upload chunk")
            say(f"Uploaded {sent / 1048576:.1f} / {size / 1048576:.1f} MB", min(0.95, sent / max(1, size) * 0.95))

    vid_id = video.get("id", "")
    if not vid_id:
        raise ValueError("Upload finished but YouTube returned no video ID.")
    warnings: list[str] = []
    if thumbnail_path and thumbnail_path.is_file():
        say("Setting custom thumbnail...", 0.96)
        try:
            _check(requests.post(
                f"{UPLOAD_API}/thumbnails/set", params={"videoId": vid_id},
                headers=_headers({"Content-Type": "image/jpeg"}), data=_thumbnail_jpeg(thumbnail_path), timeout=60,
            ), "Set thumbnail")
        except ValueError as exc:
            warnings.append(f"Thumbnail not set: {exc} (custom thumbnails need a verified channel; Shorts may ignore them).")
    if playlist_title.strip():
        say(f"Adding to playlist '{playlist_title}'...", 0.98)
        try:
            pl = _find_or_create_playlist(playlist_title)
            _check(requests.post(
                f"{API}/playlistItems", params={"part": "snippet"}, headers=_headers({"Content-Type": "application/json"}),
                json={"snippet": {"playlistId": pl, "resourceId": {"kind": "youtube#video", "videoId": vid_id}}}, timeout=30,
            ), "Add to playlist")
        except ValueError as exc:
            warnings.append(f"Playlist not updated: {exc}")
    say("Upload complete.", 1.0)
    return {
        "video_id": vid_id,
        "url": f"https://www.youtube.com/watch?v={vid_id}",
        "privacy": status_body["privacyStatus"],
        "publish_at": status_body.get("publishAt", ""),
        "warnings": warnings,
    }


# ---------------------------------------------------------------------------
# Analytics
# ---------------------------------------------------------------------------

def _report(video_id: str, start: str, metrics: str, dimensions: str = "") -> dict[str, Any]:
    params = {
        "ids": "channel==MINE",
        "startDate": start,
        "endDate": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "metrics": metrics,
        "filters": f"video=={video_id}",
    }
    if dimensions:
        params["dimensions"] = dimensions
    return _get(ANALYTICS_API, params)


def _iso_duration_sec(val: str) -> float:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?", val or "")
    if not m:
        return 0.0
    d, h, mi, s = (float(x) if x else 0.0 for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def fetch_video_analytics(video_id: str, published_at: str) -> dict[str, Any]:
    """Owner-only metrics from the YouTube Analytics API. Data lags YouTube Studio by roughly 1-2 days."""
    start = (published_at or "")[:10] or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    base = _report(video_id, start, "views,likes,comments,shares,subscribersGained,averageViewDuration,averageViewPercentage,estimatedMinutesWatched")
    cols = [c["name"] for c in base.get("columnHeaders") or []]
    row = (base.get("rows") or [[None] * len(cols)])[0]
    out: dict[str, Any] = dict(zip(cols, row))
    notes = ["YouTube Analytics data lags YouTube Studio by about 1-2 days."]
    # engagedViews is newer; not every channel/API version returns it
    try:
        ev = _report(video_id, start, "engagedViews")
        ev_rows = ev.get("rows") or []
        if ev_rows and out.get("views"):
            out["engagedViews"] = ev_rows[0][0]
    except ValueError:
        notes.append("engagedViews not available for this channel via the API.")
    # Thumbnail reach metrics (impressions + CTR) are documented but not returned for every channel/video
    impressions, ctr = None, None
    try:
        reach = _report(video_id, start, "videoThumbnailImpressions,videoThumbnailImpressionsClickRate")
        r_cols = [c["name"] for c in reach.get("columnHeaders") or []]
        r_rows = reach.get("rows") or []
        if r_rows:
            r = dict(zip(r_cols, r_rows[0]))
            if r.get("videoThumbnailImpressions") is not None:
                impressions = int(r["videoThumbnailImpressions"])
            if r.get("videoThumbnailImpressionsClickRate") is not None:
                raw = float(r["videoThumbnailImpressionsClickRate"])
                ctr = round(raw * 100.0 if raw <= 1.0 else raw, 2)  # API returns a ratio; Studio shows percent
    except ValueError:
        notes.append("Impressions/CTR not returned by the API for this video (Shorts feed CTR is often unavailable); log it manually if Studio shows it.")
    stayed = None
    if out.get("engagedViews") is not None and out.get("views"):
        stayed = round(float(out["engagedViews"]) / float(out["views"]) * 100.0, 1)
        notes.append("Stayed % is estimated as engaged views / views (closest API equivalent of Studio's 'stayed to watch').")
    return {
        "views": int(out.get("views") or 0),
        "likes": int(out.get("likes") or 0),
        "comments": int(out.get("comments") or 0),
        "shares": int(out["shares"]) if out.get("shares") is not None else None,
        "subs_gained": int(out["subscribersGained"]) if out.get("subscribersGained") is not None else None,
        "avg_view_duration_sec": float(out["averageViewDuration"]) if out.get("averageViewDuration") is not None else None,
        "avg_view_pct": float(out["averageViewPercentage"]) if out.get("averageViewPercentage") is not None else None,
        "stayed_to_watch_pct": stayed,
        "impressions": impressions,
        "ctr_pct": ctr,
        "notes": notes,
    }


def fetch_retention_curve(video_id: str, published_at: str) -> list[tuple[float, float]]:
    """Audience retention as (seconds, % of viewers still watching) from elapsedVideoTimeRatio x audienceWatchRatio."""
    start = (published_at or "")[:10] or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    meta = _get(f"{API}/videos", {"part": "contentDetails", "id": video_id})
    items = meta.get("items") or []
    duration = _iso_duration_sec((items[0].get("contentDetails") or {}).get("duration", "")) if items else 0.0
    if duration <= 0:
        raise ValueError("Could not read the video duration from YouTube.")
    data = _report(video_id, start, "audienceWatchRatio", dimensions="elapsedVideoTimeRatio")
    rows = data.get("rows") or []
    if len(rows) < 3:
        raise ValueError("YouTube has no retention curve for this video yet (needs more views; data lags 1-2 days).")
    return [(float(r[0]) * duration, float(r[1]) * 100.0) for r in rows]
