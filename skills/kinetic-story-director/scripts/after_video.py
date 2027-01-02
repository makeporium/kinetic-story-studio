#!/usr/bin/env python3
"""
After Video suite for Omni Animate Studio:
  1. Thumbnails — AI concept planning + high-contrast Pillow PNG generator (3 variants).
  2. SEO Pack   — Full YouTube Studio upload metadata kit generated from the script.
  3. Analytics  — Real SQLite snapshot tracking, optional YouTube Data API v3 sync,
                  view-velocity & reach-plateau detection, and AI next-upload timing advice.

Zero hardcoded API keys, zero mock analytics. Stores assets and records under
~/.kinetic-studio/ so generated media never pollutes the repository.
"""

from __future__ import annotations

import contextlib
import json
import math
import os
import random
import re
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

DATA_ROOT = (Path.home() / ".kinetic-studio" / "after_video").resolve()
THUMBS_DIR = DATA_ROOT / "thumbnails"
BG_DIR = DATA_ROOT / "backgrounds"
BRAND_LOGO_PATH = (Path.home() / ".kinetic-studio" / "brand_logo.png").resolve()

ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}

THUMBNAIL_PRESETS: dict[str, dict[str, Any]] = {
    "viral_doc": {
        "id": "viral_doc",
        "name": "Viral Documentary (High-CTR)",
        "bg_top": "#1A120D",
        "bg_bottom": "#070709",
        "accent": "#C5A059",
        "hot_red": "#D91C1C",
        "hot_yellow": "#FFD400",
        "accent_soft": "#4A1212",
        "text": "#FFFFFF",
        "muted": "#D4CBB8",
        "badge_bg": "#181412",
        "grid_color": (255, 212, 0, 14),
        "font_kind": "impact",
        "default_tag": "CASE FILE",
    },
    "margin_files": {
        "id": "margin_files",
        "name": "Noir Brass Files",
        "bg_top": "#12141A",
        "bg_bottom": "#08090C",
        "accent": "#C5A059",
        "hot_red": "#D91C1C",
        "hot_yellow": "#FFD400",
        "accent_soft": "#3D311A",
        "text": "#F2EDE4",
        "muted": "#A39C8E",
        "badge_bg": "#1B1E26",
        "grid_color": (197, 160, 89, 18),
        "font_kind": "serif",
        "default_tag": "CASE FILE",
    },
    "doc_contrast": {
        "id": "doc_contrast",
        "name": "High-Contrast Documentary",
        "bg_top": "#0E1726",
        "bg_bottom": "#070B12",
        "accent": "#F59E0B",
        "hot_red": "#DC2626",
        "hot_yellow": "#FACC15",
        "accent_soft": "#4A3007",
        "text": "#F8FAFC",
        "muted": "#94A3B8",
        "badge_bg": "#172338",
        "grid_color": (245, 158, 11, 20),
        "font_kind": "impact",
        "default_tag": "DOCUMENTARY",
    },
    "editorial_light": {
        "id": "editorial_light",
        "name": "Editorial Paper",
        "bg_top": "#F4F1EA",
        "bg_bottom": "#E4DDD0",
        "accent": "#B91C1C",
        "hot_red": "#B91C1C",
        "hot_yellow": "#FACC15",
        "accent_soft": "#F3D3D3",
        "text": "#111318",
        "muted": "#525866",
        "badge_bg": "#FFFFFF",
        "grid_color": (17, 19, 24, 16),
        "font_kind": "serif",
        "default_tag": "CASE STUDY",
    },
    "tech_blueprint": {
        "id": "tech_blueprint",
        "name": "Tech Blueprint",
        "bg_top": "#0B1622",
        "bg_bottom": "#050A10",
        "accent": "#38BDF8",
        "hot_red": "#EF4444",
        "hot_yellow": "#38BDF8",
        "accent_soft": "#0D3A54",
        "text": "#E2E8F0",
        "muted": "#7C93AD",
        "badge_bg": "#102235",
        "grid_color": (56, 189, 248, 22),
        "font_kind": "impact",
        "default_tag": "EXPLAINER",
    },
}


def ensure_dirs() -> None:
    THUMBS_DIR.mkdir(parents=True, exist_ok=True)
    BG_DIR.mkdir(parents=True, exist_ok=True)


def default_db_path() -> Path:
    env_path = os.environ.get("KINETIC_HISTORY_DB", "").strip()
    if env_path:
        return Path(env_path).expanduser().resolve()
    return (Path.home() / ".kinetic-studio" / "history.db").resolve()


@contextlib.contextmanager
def open_db(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    path = db_path or default_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS after_video_thumbnails (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                headline TEXT NOT NULL,
                subline TEXT,
                badge TEXT,
                accent_word TEXT,
                stat_callout TEXT,
                preset_id TEXT NOT NULL,
                aspect_ratio TEXT NOT NULL,
                image_prompt TEXT,
                files_json TEXT NOT NULL,
                script_excerpt TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS after_video_seo (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recommended_title TEXT NOT NULL,
                channel_name TEXT,
                language TEXT,
                format_type TEXT,
                script_excerpt TEXT,
                pack_json TEXT NOT NULL,
                backend TEXT,
                model TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS after_video_videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                youtube_id TEXT,
                youtube_url TEXT,
                format_type TEXT NOT NULL DEFAULT 'short',
                published_at TEXT NOT NULL,
                notes TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS after_video_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id INTEGER NOT NULL,
                recorded_at TEXT NOT NULL,
                views INTEGER NOT NULL DEFAULT 0,
                likes INTEGER NOT NULL DEFAULT 0,
                comments INTEGER NOT NULL DEFAULT 0,
                shares INTEGER,
                impressions INTEGER,
                ctr_pct REAL,
                avg_view_duration_sec REAL,
                stayed_to_watch_pct REAL,
                subs_gained INTEGER,
                source TEXT NOT NULL DEFAULT 'manual',
                FOREIGN KEY (video_id) REFERENCES after_video_videos(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS after_video_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id INTEGER NOT NULL,
                verdict TEXT NOT NULL,
                next_upload_window TEXT NOT NULL,
                report_json TEXT NOT NULL,
                backend TEXT,
                model TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (video_id) REFERENCES after_video_videos(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS after_video_retention (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id INTEGER NOT NULL,
                points_json TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'manual',
                created_at TEXT NOT NULL,
                FOREIGN KEY (video_id) REFERENCES after_video_videos(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS after_video_ideas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                notes TEXT,
                status TEXT NOT NULL DEFAULT 'idea',
                planned_at TEXT,
                project_id TEXT,
                source TEXT NOT NULL DEFAULT 'manual',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        # Additive migrations: link every After Video record to its Projects/<id> folder
        _ensure_columns(conn, "after_video_thumbnails", {
            "project_id": "TEXT", "punchline": "TEXT", "chosen_variant": "TEXT",
        })
        _ensure_columns(conn, "after_video_seo", {"project_id": "TEXT"})
        _ensure_columns(conn, "after_video_videos", {
            "project_id": "TEXT", "seo_id": "INTEGER", "thumbnail_id": "INTEGER",
            "thumbnail_variant": "TEXT", "title_angle": "TEXT", "template_id": "TEXT",
        })
        conn.execute("PRAGMA foreign_keys = ON")
        conn.commit()
        yield conn
    finally:
        conn.close()


def _ensure_columns(conn: sqlite3.Connection, table: str, cols: dict[str, str]) -> None:
    have = {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    for name, col_type in cols.items():
        if name not in have:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {col_type}")


def _no_em_dash(val: Any) -> Any:
    """Recursively replace em dashes (—) and en dashes (–) with clean ASCII hyphens/commas."""
    if isinstance(val, str):
        s = re.sub(r"\s*—\s*", " - ", val)
        s = re.sub(r"(\d)\s*–\s*(\d)", r"\1-\2", s)
        s = re.sub(r"\s*–\s*", " - ", s)
        return s.strip() if val == val.strip() else s
    if isinstance(val, list):
        return [_no_em_dash(x) for x in val]
    if isinstance(val, dict):
        return {k: _no_em_dash(v) for k, v in val.items()}
    return val


IST = timezone(timedelta(hours=5, minutes=30))


def fmt_ist(ts: str) -> str:
    """Human IST timestamp for prompts and advice, e.g. '1 Jan 2027, 7:33 PM IST'."""
    dt = _parse_iso(ts).astimezone(IST)
    return f"{dt.day} {dt.strftime('%b %Y')}, {dt.strftime('%I:%M %p').lstrip('0')} IST"


_UTC_TIME_RE = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm|AM|PM)?\s*(?:UTC|GMT|Z)\b")


def utc_text_to_ist(val: Any) -> Any:
    """Rewrite any '14:00 UTC' / '2 PM GMT' style clock times in AI text into IST (recursive over dicts/lists)."""
    if isinstance(val, str):
        def _conv(m: re.Match[str]) -> str:
            h, mins, ampm = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower()
            if ampm == "pm" and h < 12:
                h += 12
            elif ampm == "am" and h == 12:
                h = 0
            if h > 23 or mins > 59:
                return m.group(0)
            total = (h * 60 + mins + 330) % (24 * 60)
            ih, im = divmod(total, 60)
            return f"{(ih % 12) or 12}:{im:02d} {'AM' if ih < 12 else 'PM'} IST"
        return _UTC_TIME_RE.sub(_conv, val)
    if isinstance(val, list):
        return [utc_text_to_ist(x) for x in val]
    if isinstance(val, dict):
        return {k: utc_text_to_ist(v) for k, v in val.items()}
    return val


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_iso(ts: str) -> datetime:
    raw = (ts or "").strip()
    if not raw:
        return datetime.now(timezone.utc)
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _hex_rgb(val: str) -> tuple[int, int, int]:
    h = val.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _load_font(kind: str, size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    win_fonts = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    candidates: list[str]
    if kind == "impact":
        candidates = ["impact.ttf", "bahnschrift.ttf", "arialbd.ttf", "segoeuib.ttf"]
    elif kind == "serif":
        candidates = ["georgiab.ttf", "timesbd.ttf", "georgia.ttf"] if bold else ["georgia.ttf", "times.ttf"]
    elif kind == "mono":
        candidates = ["consolab.ttf", "consola.ttf"] if bold else ["consola.ttf"]
    else:
        candidates = ["segoeuib.ttf", "bahnschrift.ttf", "arialbd.ttf", "impact.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]

    for fname in candidates:
        p = win_fonts / fname
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size=size)
            except Exception:
                pass
    for linux_path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if Path(linux_path).is_file():
            try:
                return ImageFont.truetype(linux_path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: Any, max_width: int, max_lines: int = 4) -> list[str]:
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        test = f"{cur} {w}"
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        if not lines[-1].endswith("…"):
            lines[-1] = lines[-1].rstrip(".,;:") + "…"
    return lines


def _grade_photo(photo: Image.Image, preset: dict[str, Any], grade: str = "noir") -> Image.Image:
    """Apply cinematic documentary color grading with auto-exposure so dark archival photos never crush."""
    img = photo.convert("RGB")
    # Auto-lift very dark vintage portraits/buildings gently before contrast grading
    luma_mean = float(np.asarray(img.convert("L"), dtype=np.float32).mean())
    if luma_mean < 92.0:
        lift = min(1.55, 108.0 / max(32.0, luma_mean))
        img = ImageEnhance.Brightness(img).enhance(lift)
    elif luma_mean > 190.0:
        img = ImageEnhance.Brightness(img).enhance(0.86)
    img = ImageEnhance.Contrast(img).enhance(1.18)
    g = (grade or "noir").strip().lower()
    if g == "color":
        return ImageEnhance.Color(img).enhance(0.95)
    if g == "bw":
        gray = img.convert("L")
        arr = np.asarray(gray, dtype=np.float32)
        arr = np.clip((arr - 128.0) * 1.15 + 122.0, 0, 255)
        return Image.fromarray(np.stack([arr, arr, arr], axis=-1).astype(np.uint8), mode="RGB")
    # Default: moody duotone matching preset shadow & accent highlights
    shadow = np.array(_hex_rgb(preset["bg_bottom"]), dtype=np.float32)
    accent = np.array(_hex_rgb(preset["accent"]), dtype=np.float32)
    mid_tint = shadow * 0.55 + accent * 0.45
    hi_tint = np.array(_hex_rgb(preset["text"]), dtype=np.float32)
    gray = np.asarray(img.convert("L"), dtype=np.float32) / 255.0
    # Slight S-curve for rich shadows
    gray = np.clip(gray * gray * (3.0 - 2.0 * gray), 0.0, 1.0)
    out = np.zeros((*gray.shape, 3), dtype=np.float32)
    low_m = gray <= 0.62
    t_lo = np.clip(gray / 0.62, 0.0, 1.0)[..., None]
    t_hi = np.clip((gray - 0.62) / 0.38, 0.0, 1.0)[..., None]
    blended = np.where(
        low_m[..., None],
        shadow * (1.0 - t_lo) + mid_tint * t_lo,
        mid_tint * (1.0 - t_hi) + hi_tint * t_hi,
    )
    # Blend 78% duotone + 22% desaturated original for natural realism
    orig_arr = np.asarray(ImageEnhance.Color(img).enhance(0.35), dtype=np.float32)
    out = np.clip(blended * 0.78 + orig_arr * 0.22, 0, 255).astype(np.uint8)
    return Image.fromarray(out, mode="RGB")


def _detect_faces(img: Image.Image) -> list[tuple[float, float, float]]:
    """Return face centers + sizes as (cx, cy, size) fractions of the image, via OpenCV Haar cascade when installed."""
    try:
        import cv2  # optional dependency
    except Exception:
        return []
    try:
        small = img.convert("L")
        scale = 640.0 / max(small.size)
        if scale < 1.0:
            small = small.resize((max(1, int(small.width * scale)), max(1, int(small.height * scale))))
        arr = np.asarray(small, dtype=np.uint8)
        cascade = cv2.CascadeClassifier(str(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"))
        min_side = max(24, int(min(arr.shape) * 0.06))
        faces = cascade.detectMultiScale(arr, scaleFactor=1.12, minNeighbors=6, minSize=(min_side, min_side))
        sw, sh = small.size
        return [((x + fw / 2) / sw, (y + fh / 2) / sh, max(fw / sw, fh / sh)) for (x, y, fw, fh) in faces]
    except Exception:
        return []


def _focus_point(img: Image.Image) -> tuple[float, float]:
    """Pick the crop focus: largest detected face, else the centroid of visual detail (edge energy) with a mild center bias."""
    faces = _detect_faces(img)
    if faces:
        cx, cy, size = max(faces, key=lambda f: f[2])
        # Keep a little headroom above the face so the crop never slices through the forehead
        return cx, max(0.0, cy - size * 0.15)
    g = img.convert("L")
    g.thumbnail((256, 256))
    arr = np.asarray(g, dtype=np.float32)
    if arr.size == 0 or min(arr.shape) < 8:
        return 0.5, 0.42
    energy = np.abs(np.diff(arr, axis=1))[:-1, :] + np.abs(np.diff(arr, axis=0))[:, :-1]
    h, w = energy.shape
    yy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    weights = energy * np.exp(-(xx * xx + yy * yy) * 0.9)
    total = float(weights.sum())
    if total <= 1e-6:
        return 0.5, 0.42
    fx = float((weights.sum(axis=0) * np.arange(w)).sum() / total) / max(1, w - 1)
    fy = float((weights.sum(axis=1) * np.arange(h)).sum() / total) / max(1, h - 1)
    return fx, fy


def _crop_cover(img: Image.Image, target_w: int, target_h: int, focus: tuple[float, float] | None = None) -> Image.Image:
    """Cover-crop to the target ratio, centering the window on the detected subject instead of the raw center."""
    pw, ph = img.size
    target_ratio = target_w / max(1, target_h)
    src_ratio = pw / max(1, ph)
    fx, fy = focus if focus is not None else _focus_point(img)
    if src_ratio > target_ratio:
        new_w = int(ph * target_ratio)
        left = int(min(max(0, fx * pw - new_w / 2), pw - new_w))
        img = img.crop((left, 0, left + new_w, ph))
    else:
        new_h = int(pw / target_ratio)
        # Subjects read best slightly above center of the frame
        top_y = int(min(max(0, fy * ph - new_h * 0.42), ph - new_h))
        img = img.crop((0, top_y, pw, top_y + new_h))
    return img.resize((target_w, target_h), Image.Resampling.LANCZOS)


def _apply_radial_vignette_and_grain(canvas: Image.Image, strength: float = 0.55, grain: float = 5.5, seed: int = 7) -> Image.Image:
    """Analytical smooth radial vignette + subtle procedural film grain (eliminates gradient banding)."""
    arr = np.asarray(canvas.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    yy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    r2 = (xx * xx) * 0.9 + (yy * yy) * 0.85
    vig = np.clip(1.0 - np.clip(r2 - 0.18, 0.0, 1.6) * strength * 0.65, 0.22, 1.0)[..., None]
    rng = np.random.default_rng(seed)
    noise = rng.normal(0.0, grain, size=(h, w, 1)).astype(np.float32)
    out = np.clip(arr * vig + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(out, mode="RGB").convert("RGBA")


def _draw_corner_brackets(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], length: int, width: int, color: tuple[int, int, int, int]) -> None:
    x0, y0, x1, y1 = box
    draw.line([(x0, y0), (x0 + length, y0)], fill=color, width=width)
    draw.line([(x0, y0), (x0, y0 + length)], fill=color, width=width)
    draw.line([(x1 - length, y0), (x1, y0)], fill=color, width=width)
    draw.line([(x1, y0), (x1, y0 + length)], fill=color, width=width)
    draw.line([(x0, y1), (x0 + length, y1)], fill=color, width=width)
    draw.line([(x0, y1 - length), (x0, y1)], fill=color, width=width)
    draw.line([(x1 - length, y1), (x1, y1)], fill=color, width=width)
    draw.line([(x1, y1 - length), (x1, y1)], fill=color, width=width)


def _draw_bg_canvas(
    size: tuple[int, int],
    preset: dict[str, Any],
    bg_path: Path | None = None,
    seed: int = 7,
    with_chart: bool = True,
    photo_grade: str = "noir",
    scrim_strength: float = 0.60,
) -> Image.Image:
    w, h = size
    top = _hex_rgb(preset["bg_top"])
    bot = _hex_rgb(preset["bg_bottom"])
    accent = _hex_rgb(preset["accent"])
    is_light = sum(top) > 450

    # Smooth vectorized vertical gradient (zero banding)
    t_col = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None, None]
    grad = (np.array(top, dtype=np.float32) * (1.0 - t_col) + np.array(bot, dtype=np.float32) * t_col)
    grad_full = np.repeat(grad, w, axis=1).astype(np.uint8)
    base = Image.fromarray(grad_full, mode="RGB").convert("RGBA")

    # Optional user / Wikimedia archival photo backdrop
    has_photo = bool(bg_path and bg_path.is_file())
    if has_photo and bg_path is not None:
        try:
            photo = _crop_cover(Image.open(bg_path), w, h)
            graded = _grade_photo(photo, preset, grade=photo_grade).convert("RGBA")
            base = Image.alpha_composite(base, graded)

            # Directional readability scrim (darker behind headline, clearer at top/edges)
            scrim_rgb = (244, 241, 234) if is_light else (7, 8, 12)
            s_clamped = max(0.18, min(0.92, float(scrim_strength)))
            yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
            # Smooth bell curve strongest around middle-lower headline zone
            profile = s_clamped * (0.58 + 0.56 * np.exp(-((yy - 0.54) / 0.42) ** 2))
            alpha_col = np.clip(profile * 255.0, 0, 238).astype(np.uint8)
            scrim_arr = np.empty((h, w, 4), dtype=np.uint8)
            scrim_arr[..., 0], scrim_arr[..., 1], scrim_arr[..., 2] = scrim_rgb
            scrim_arr[..., 3] = np.repeat(alpha_col, w, axis=1)
            base = Image.alpha_composite(base, Image.fromarray(scrim_arr, mode="RGBA"))
        except Exception:
            has_photo = False

    # Soft accent spotlight glow
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy = int(w * 0.50), int(h * 0.40)
    rad = int(max(w, h) * 0.44)
    gd.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(*accent, 28 if not is_light else 18))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=max(50, int(w * 0.10))))
    base = Image.alpha_composite(base, glow)

    # Subtle architectural grid + optional financial trend line
    grid = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    grd = ImageDraw.Draw(grid)
    step = max(72, int(min(w, h) * 0.095))
    gc_alpha = max(8, preset["grid_color"][3] - (6 if has_photo else 0))
    gc = (*preset["grid_color"][:3], gc_alpha)
    for x in range(0, w, step):
        grd.line([(x, 0), (x, h)], fill=gc, width=1)
    for y in range(0, h, step):
        grd.line([(0, y), (w, y)], fill=gc, width=1)

    if with_chart and not has_photo:
        rng = random.Random(seed)
        pts = []
        y_base = h * 0.78
        for i in range(9):
            px = int((i / 8) * w)
            py = int(y_base - (i * h * 0.032) + rng.randint(-int(h * 0.028), int(h * 0.028)))
            pts.append((px, py))
        grd.polygon(pts + [(w, h), (0, h)], fill=(*accent, 18))
        grd.line(pts, fill=(*accent, 96), width=max(2, int(min(w, h) * 0.004)))
        for px, py in pts[1:-1]:
            r = max(4, int(min(w, h) * 0.007))
            grd.ellipse((px - r, py - r, px + r, py + r), fill=(*accent, 145))

    base = Image.alpha_composite(base, grid)
    if not is_light:
        base = _apply_radial_vignette_and_grain(base, strength=0.62 if has_photo else 0.48, grain=5.0, seed=seed)
    return base


def _paste_brand_logo(canvas: Image.Image, x: int, y: int, box_size: int) -> bool:
    if not BRAND_LOGO_PATH.is_file():
        return False
    try:
        logo = Image.open(BRAND_LOGO_PATH).convert("RGBA")
        logo.thumbnail((box_size, box_size), Image.Resampling.LANCZOS)
        canvas.alpha_composite(logo, (x, y))
        return True
    except Exception:
        return False


def _draw_brand(canvas: Image.Image, x: int, y: int, width: int, brand_name: str, accent_rgb: tuple[int, int, int]) -> None:
    """Stamp the channel brand: the stacked brand text when set in Settings, else the logo file (skipped if neither)."""
    if brand_name.strip():
        _draw_stacked_brand_mark(canvas, x=x, y=y, width=width, brand_name=brand_name, accent_rgb=accent_rgb)
        return
    _paste_brand_logo(canvas, x, y, int(width * 0.9))


def _fit_headline_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    font_kind: str,
    start_size: int,
    max_width: int,
    max_lines: int,
) -> tuple[Any, list[str], int]:
    """Shrink font size until every wrapped line (including long single words) fits inside max_width."""
    size = start_size
    min_size = max(28, int(start_size * 0.48))
    while size >= min_size:
        font = _load_font(font_kind, size, bold=True)
        lines = _wrap_text(draw, text, font, max_width, max_lines=max_lines)
        widest = max((draw.textbbox((0, 0), ln, font=font)[2] - draw.textbbox((0, 0), ln, font=font)[0]) for ln in lines) if lines else 0
        if widest <= max_width:
            return font, lines, size
        size = int(size * 0.92)
    font = _load_font(font_kind, min_size, bold=True)
    return font, _wrap_text(draw, text, font, max_width, max_lines=max_lines), min_size


def _draw_pill_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: Any,
    x: int,
    y: int,
    pad_x: int,
    pad_y: int,
    fill_bg: tuple[int, int, int, int],
    fill_fg: tuple[int, int, int, int],
    outline: tuple[int, int, int, int] | None = None,
    outline_w: int = 0,
    radius: int = 8,
    center_x_in: int | None = None,
) -> tuple[int, int, int, int]:
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    bw, bh = tw + pad_x * 2, th + pad_y * 2
    bx = (center_x_in - bw) // 2 if center_x_in is not None else x
    draw.rounded_rectangle((bx, y, bx + bw, y + bh), radius=radius, fill=fill_bg, outline=outline, width=outline_w)
    draw.text((bx + pad_x - bb[0], y + pad_y - bb[1]), text, font=font, fill=fill_fg)
    return (bx, y, bx + bw, y + bh)


def _draw_accented_lines(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    x: int,
    y: int,
    font: Any,
    line_height: int,
    text_rgb: tuple[int, int, int],
    accent_rgb: tuple[int, int, int],
    accent_word: str = "",
    center: bool = False,
    canvas_w: int = 1080,
    highlight_block: bool = False,
) -> int:
    acc_norm = re.sub(r"[^a-z0-9]", "", (accent_word or "").lower())
    cur_y = y
    for line in lines:
        full_bb = draw.textbbox((0, 0), line, font=font)
        line_w = full_bb[2] - full_bb[0]
        cur_x = (canvas_w - line_w) // 2 if center else x
        words = line.split(" ")
        for idx, word in enumerate(words):
            space_w = draw.textbbox((0, 0), " ", font=font)[2] if idx < len(words) - 1 else 0
            w_bb = draw.textbbox((0, 0), word, font=font)
            ww = w_bb[2] - w_bb[0]
            w_norm = re.sub(r"[^a-z0-9]", "", word.lower())
            is_acc = bool(acc_norm and w_norm == acc_norm)
            if is_acc and highlight_block:
                pad_x = max(10, int(font.size * 0.14))
                pad_y = max(6, int(font.size * 0.10))
                draw.rounded_rectangle(
                    (cur_x - pad_x, cur_y + w_bb[1] - pad_y, cur_x + ww + pad_x, cur_y + w_bb[3] + pad_y),
                    radius=8,
                    fill=(*accent_rgb, 255),
                )
                draw.text((cur_x, cur_y), word, font=font, fill=(10, 12, 16, 255))
            else:
                color = accent_rgb if is_acc else text_rgb
                draw.text((cur_x + 4, cur_y + 5), word, font=font, fill=(0, 0, 0, 145))
                draw.text((cur_x, cur_y), word, font=font, fill=(*color, 255))
            cur_x += w_bb[2] + space_w
        cur_y += line_height
    return cur_y


def _draw_stacked_brand_mark(canvas: Image.Image, x: int, y: int, width: int, brand_name: str = "", accent_rgb: tuple[int, int, int] = (197, 160, 89)) -> None:
    """Compact stacked brand lockup (up to 3 words, one per line) for top-left editorial placement."""
    draw = ImageDraw.Draw(canvas)
    words = [w.upper() for w in (brand_name or "").split() if w.strip()][:3]
    if not words:
        return
    sz = max(20, int(width * 0.25))
    font = _load_font("impact", sz, bold=True)
    cur_y = y
    for i, word in enumerate(words):
        col = accent_rgb if (len(words) == 3 and i == 1) else (245, 240, 232)
        draw.text((x + 2, cur_y + 2), word, font=font, fill=(0, 0, 0, 190))
        draw.text((x, cur_y), word, font=font, fill=(*col, 255))
        bb = draw.textbbox((0, 0), word, font=font)
        cur_y += (bb[3] - bb[1]) + max(5, int(sz * 0.16))
    draw.rectangle((x, cur_y + 3, x + int(width * 0.72), cur_y + 6), fill=(*accent_rgb, 245))


def _draw_torn_paper_panel(canvas: Image.Image, split_y: int, w: int, h: int, seed: int = 17, angle_px: int = 0) -> None:
    """Draw a jagged torn-paper black panel with bright fibrous rip edge from split_y to bottom."""
    rng = random.Random(seed)
    steps = 48
    pts_top: list[tuple[int, int]] = []
    for i in range(steps + 1):
        px = int((i / steps) * w)
        slope = int((i / steps - 0.5) * angle_px)
        jag = rng.randint(-14, 14) + rng.randint(-6, 6)
        pts_top.append((px, max(40, split_y + slope + jag)))

    # Soft shadow above the tear
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.polygon([(x, y - 10) for x, y in pts_top] + [(w, h), (0, h)], fill=(0, 0, 0, 160))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=14))
    canvas.alpha_composite(sh)

    # White/cream torn paper fiber rim
    rim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim)
    rd.polygon(pts_top + [(w, h), (0, h)], fill=(232, 226, 214, 240))
    canvas.alpha_composite(rim)

    # Pitch-black distressed paper body shifted down 7-11px
    body_pts = [(x, y + rng.randint(6, 11)) for x, y in pts_top] + [(w, h), (0, h)]
    body = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    bd.polygon(body_pts, fill=(9, 10, 13, 252))
    # Subtle grain on the dark ripped paper
    b_arr = np.asarray(body, dtype=np.float32)
    mask = b_arr[..., 3] > 200
    grng = np.random.default_rng(seed + 5)
    gn = grng.normal(0.0, 6.5, size=(h, w))
    for ch in range(3):
        b_arr[..., ch] = np.where(mask, np.clip(b_arr[..., ch] + gn, 0, 255), b_arr[..., ch])
    canvas.alpha_composite(Image.fromarray(b_arr.astype(np.uint8), mode="RGBA"))


def _draw_kraft_stat_tag(
    canvas: Image.Image,
    stat_text: str,
    center_xy: tuple[int, int],
    target_w: int,
    angle_deg: float = -7.0,
    with_rays: bool = True,
    red_rgb: tuple[int, int, int] = (217, 28, 28),
    yellow_rgb: tuple[int, int, int] = (255, 212, 0),
    seed: int = 33,
) -> tuple[int, int, int, int]:
    """Render a tilted cardboard kraft-paper stat sticker (e.g. $1.50) with double red underline + yellow burst rays."""
    txt = (stat_text or "").strip().upper()[:14]
    if not txt:
        return (0, 0, 0, 0)

    tw = max(180, target_w)
    th = int(tw * 0.56)
    pad_canvas = int(tw * 0.35)
    cw, ch = tw + pad_canvas * 2, th + pad_canvas * 2
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))

    # Kraft cardboard texture with subtle vignette
    rng = np.random.default_rng(seed)
    base_rgb = np.array([216, 186, 134], dtype=np.float32)
    noise = rng.normal(0.0, 12.0, size=(th, tw, 1)).astype(np.float32)
    speck = rng.uniform(0.88, 1.04, size=(th, tw, 1)).astype(np.float32)
    yy = np.linspace(-1.0, 1.0, th, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, tw, dtype=np.float32)[None, :]
    edge_dark = np.clip(1.0 - (xx * xx + yy * yy) * 0.14, 0.72, 1.0)[..., None]
    k_arr = np.clip((base_rgb + noise) * speck * edge_dark, 0, 255).astype(np.uint8)
    kraft = Image.fromarray(k_arr, mode="RGB").convert("RGBA")

    # Slightly rough corners
    mask = Image.new("L", (tw, th), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((2, 2, tw - 3, th - 3), radius=10, fill=255)
    kraft.putalpha(mask)
    card.alpha_composite(kraft, (pad_canvas, pad_canvas))

    # Bold black stat text + double hand-drawn red underline
    cd = ImageDraw.Draw(card)
    font_sz = int(th * 0.62)
    font = _load_font("impact", font_sz, bold=True)
    while font_sz > 28:
        bb = cd.textbbox((0, 0), txt, font=font)
        if (bb[2] - bb[0]) <= tw * 0.84:
            break
        font_sz = int(font_sz * 0.9)
        font = _load_font("impact", font_sz, bold=True)
    bb = cd.textbbox((0, 0), txt, font=font)
    tx = pad_canvas + (tw - (bb[2] - bb[0])) // 2 - bb[0]
    ty = pad_canvas + int(th * 0.42) - (bb[3] - bb[1]) // 2 - bb[1]
    cd.text((tx, ty), txt, font=font, fill=(18, 17, 15, 255))

    ul_y1 = pad_canvas + int(th * 0.78)
    ul_x0 = pad_canvas + int(tw * 0.12)
    ul_x1 = pad_canvas + int(tw * 0.88)
    cd.line([(ul_x0, ul_y1), (ul_x1, ul_y1 - 5)], fill=(*red_rgb, 245), width=max(5, int(th * 0.045)))
    cd.line([(ul_x0 + 14, ul_y1 + 12), (ul_x1 - 12, ul_y1 + 7)], fill=(*red_rgb, 230), width=max(4, int(th * 0.032)))

    # 3 bright yellow burst rays beside the right side
    if with_rays:
        rx = pad_canvas + tw + 16
        ry = pad_canvas + int(th * 0.46)
        rlen = int(tw * 0.22)
        for deg in (-28, 2, 32):
            rad = math.radians(deg)
            x1 = rx + int(math.cos(rad) * rlen)
            y1 = ry + int(math.sin(rad) * rlen)
            cd.line([(rx, ry + int(math.sin(rad) * 18)), (x1, y1)], fill=(*yellow_rgb, 255), width=max(9, int(tw * 0.042)))

    rotated = card.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
    # Drop shadow
    sh_alpha = rotated.getchannel("A").filter(ImageFilter.GaussianBlur(radius=14))
    shadow = Image.new("RGBA", rotated.size, (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 175), mask=sh_alpha)

    px = center_xy[0] - rotated.width // 2
    py = center_xy[1] - rotated.height // 2
    canvas.alpha_composite(shadow, (px + 8, py + 12))
    canvas.alpha_composite(rotated, (px, py))
    return (px, py, px + rotated.width, py + rotated.height)


def _draw_curved_red_arrow(
    canvas: Image.Image,
    p0: tuple[int, int],
    ctrl: tuple[int, int],
    p2: tuple[int, int],
    color: tuple[int, int, int] = (232, 24, 24),
    width: int = 16,
) -> None:
    """Draw a bold hand-drawn curved arrow using a quadratic Bezier spline."""
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    pts: list[tuple[float, float]] = []
    steps = 40
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * ctrl[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * ctrl[1] + t ** 2 * p2[1]
        pts.append((x, y))
    draw.line(pts, fill=(*color, 255), width=width, joint="curve")

    # Arrowhead aligned to end tangent
    tx = p2[0] - pts[-4][0]
    ty = p2[1] - pts[-4][1]
    ang = math.atan2(ty, tx)
    hlen = width * 2.9
    wing = 0.56
    p_left = (p2[0] - hlen * math.cos(ang - wing), p2[1] - hlen * math.sin(ang - wing))
    p_right = (p2[0] - hlen * math.cos(ang + wing), p2[1] - hlen * math.sin(ang + wing))
    draw.polygon([p2, p_left, p_right], fill=(*color, 255))

    # Crisp dark drop shadow behind arrow for pop
    sh_alpha = layer.getchannel("A").filter(ImageFilter.GaussianBlur(radius=6))
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 165), mask=sh_alpha)
    canvas.alpha_composite(sh, (4, 6))
    canvas.alpha_composite(layer)


def _draw_red_brush_banner(
    canvas: Image.Image,
    text: str,
    center_xy: tuple[int, int],
    max_width: int,
    banner_rgb: tuple[int, int, int] = (214, 24, 24),
    text_rgb: tuple[int, int, int] = (255, 212, 0),
    angle_deg: float = -2.0,
    seed: int = 91,
    max_font: int | None = None,
) -> int:
    """Render a distressed rough-edged red brush-stroke banner with bold yellow Impact punchline text."""
    clean = (text or "").strip().upper()
    if not clean:
        return center_xy[1]
    rng = random.Random(seed)
    tmp_draw = ImageDraw.Draw(canvas)
    font_sz = max(44, int(max_width * 0.145))
    if max_font:
        font_sz = max(34, min(font_sz, int(max_font)))
    font = _load_font("impact", font_sz, bold=True)
    while font_sz > 34:
        bb = tmp_draw.textbbox((0, 0), clean, font=font)
        if (bb[2] - bb[0]) <= max_width * 0.88:
            break
        font_sz = int(font_sz * 0.92)
        font = _load_font("impact", font_sz, bold=True)

    bb = tmp_draw.textbbox((0, 0), clean, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = int(font_sz * 0.36), int(font_sz * 0.22)
    bw, bh = tw + pad_x * 2, th + pad_y * 2 + 16
    layer = Image.new("RGBA", (bw + 40, bh + 40), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)

    ox, oy = 20, 20
    # Rough brush-edge polygon
    pts: list[tuple[int, int]] = []
    for i in range(24):
        px = ox + int((i / 23) * bw)
        pts.append((px, oy + rng.randint(-5, 6)))
    for i in range(8):
        py = oy + int((i / 7) * bh)
        pts.append((ox + bw + rng.randint(-12, 12), py))
    for i in range(23, -1, -1):
        px = ox + int((i / 23) * bw)
        pts.append((px, oy + bh + rng.randint(-6, 5)))
    for i in range(7, -1, -1):
        py = oy + int((i / 7) * bh)
        pts.append((ox + rng.randint(-12, 12), py))
    ld.polygon(pts, fill=(*banner_rgb, 250))

    # Subtle yellow underline swipe along bottom
    ld.line([(ox + 18, oy + bh - 8), (ox + bw - 22, oy + bh - 12)], fill=(*text_rgb, 220), width=max(5, int(font_sz * 0.06)))

    tx = ox + pad_x - bb[0]
    ty = oy + pad_y - bb[1]
    # Thick dark stroke + hard drop shadow for instant mobile readability
    ld.text((tx + 4, ty + 5), clean, font=font, fill=(0, 0, 0, 195), stroke_width=max(2, int(font_sz * 0.04)), stroke_fill=(0, 0, 0, 195))
    ld.text((tx, ty), clean, font=font, fill=(*text_rgb, 255), stroke_width=max(1, int(font_sz * 0.02)), stroke_fill=(120, 12, 0, 190))

    rot = layer.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
    sh_alpha = rot.getchannel("A").filter(ImageFilter.GaussianBlur(radius=10))
    sh = Image.new("RGBA", rot.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 180), mask=sh_alpha)
    px = center_xy[0] - rot.width // 2
    py = center_xy[1] - rot.height // 2
    canvas.alpha_composite(sh, (px + 4, py + 8))
    canvas.alpha_composite(rot, (px, py))
    return py + rot.height


def _split_headline_punch(headline: str, punchline: str = "") -> tuple[str, str]:
    """Split a headline into a crisp white setup phrase + high-impact yellow/red punchline."""
    h_clean = _no_em_dash((headline or "THE UNTOLD STORY").strip()).upper()
    p_clean = _no_em_dash((punchline or "").strip()).upper()
    if p_clean:
        return h_clean, p_clean
    words = h_clean.split()
    if len(words) <= 2:
        return (words[0] if words else ""), (words[1] if len(words) > 1 else "")
    split_at = max(1, len(words) - 2 if len(words) >= 4 else len(words) - 1)
    return " ".join(words[:split_at]), " ".join(words[split_at:])


def _norm_word(word: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (word or "").lower())


def _draw_outlined_text_lines(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    x: int,
    y: int,
    font: Any,
    lh: int,
    fill_rgb: tuple[int, int, int],
    center_w: int | None = None,
    accent_word: str = "",
    accent_rgb: tuple[int, int, int] | None = None,
) -> int:
    """Draw heavy-outlined Impact lines; words matching accent_word are filled with accent_rgb."""
    cur_y = y
    sw = max(2, int(font.size * 0.045))
    acc_norm = _norm_word(accent_word)
    for ln in lines:
        bb = draw.textbbox((0, 0), ln, font=font)
        lw = bb[2] - bb[0]
        lx = ((center_w - lw) // 2 - bb[0]) if center_w is not None else (x - bb[0])
        words = ln.split(" ")
        if not acc_norm or accent_rgb is None or not any(_norm_word(wd) == acc_norm for wd in words):
            draw.text((lx + 4, cur_y + 6 - bb[1]), ln, font=font, fill=(0, 0, 0, 220), stroke_width=sw, stroke_fill=(0, 0, 0, 220))
            draw.text((lx, cur_y - bb[1]), ln, font=font, fill=(*fill_rgb, 255), stroke_width=max(1, sw // 2), stroke_fill=(0, 0, 0, 200))
        else:
            cx = float(lx)
            for idx, wd in enumerate(words):
                col = accent_rgb if _norm_word(wd) == acc_norm else fill_rgb
                draw.text((cx + 4, cur_y + 6 - bb[1]), wd, font=font, fill=(0, 0, 0, 220), stroke_width=sw, stroke_fill=(0, 0, 0, 220))
                draw.text((cx, cur_y - bb[1]), wd, font=font, fill=(*col, 255), stroke_width=max(1, sw // 2), stroke_fill=(0, 0, 0, 200))
                cx += draw.textlength(wd + (" " if idx < len(words) - 1 else ""), font=font)
        cur_y += lh
    return cur_y


def _draw_text_stack(
    canvas: Image.Image,
    *,
    top: int,
    x: int,
    width: int,
    centered: bool,
    setup_txt: str,
    punch_txt: str,
    badge: str,
    subline: str,
    accent_word: str,
    setup_px: int,
    max_bottom: int,
    red_rgb: tuple[int, int, int],
    yellow_rgb: tuple[int, int, int],
    seed: int,
    banner_angle: float,
    banner_gap: int,
) -> int:
    """Lay out badge -> setup -> punch banner -> subline as one stack that always fits above max_bottom.

    Each attempt draws on a scratch layer and measures the real painted bbox; the stack shrinks (and drops the
    optional subline first) until it fits, so long headlines never spill off the canvas.
    """
    w, h = canvas.size
    attempts = [(sc, True) for sc in (1.0, 0.93, 0.86)] + [(sc, False) for sc in (1.0, 0.93, 0.86, 0.79, 0.72, 0.66, 0.6)]
    if not subline.strip():
        attempts = [(sc, False) for sc in (1.0, 0.93, 0.86, 0.79, 0.72, 0.66, 0.6)]
    layer: Image.Image | None = None
    bottom = top
    for scale, with_sub in attempts:
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)
        cur_y = top
        center_w = w if centered else None
        if badge.strip():
            b_font = _load_font("impact", max(20, int(setup_px * 0.30 * scale)), bold=True)
            b_pad_x, b_pad_y = max(10, int(b_font.size * 0.45)), max(5, int(b_font.size * 0.22))
            box = _draw_pill_text(
                draw, badge.strip().upper(), b_font, x, cur_y, b_pad_x, b_pad_y,
                fill_bg=(*yellow_rgb, 250), fill_fg=(12, 12, 14, 255), radius=6,
                center_x_in=center_w,
            )
            cur_y = box[3] + max(8, int(setup_px * 0.16 * scale))
        setup_font, s_lines, s_sz = _fit_headline_font(draw, setup_txt, "impact", int(setup_px * scale), width, 2)
        cur_y = _draw_outlined_text_lines(
            draw, s_lines, x, cur_y, setup_font, int(s_sz * 1.12), (255, 255, 255),
            center_w=center_w, accent_word=accent_word, accent_rgb=yellow_rgb,
        )
        if punch_txt:
            cur_y = _draw_red_brush_banner(
                layer, punch_txt,
                center_xy=((w // 2) if centered else (x + width // 2), cur_y + int(banner_gap * scale)),
                max_width=width, banner_rgb=red_rgb, text_rgb=yellow_rgb,
                angle_deg=banner_angle, seed=seed, max_font=int(setup_px * 1.02 * scale),
            )
            draw = ImageDraw.Draw(layer)
        if with_sub:
            sub_font = _load_font("sans", max(18, int(setup_px * 0.32 * scale)), bold=True)
            sub_lines = _wrap_text(draw, _no_em_dash(subline.strip()), sub_font, width, max_lines=2)
            cur_y += max(8, int(setup_px * 0.14 * scale))
            for ln in sub_lines:
                bb = draw.textbbox((0, 0), ln, font=sub_font)
                lx = ((w - (bb[2] - bb[0])) // 2 - bb[0]) if centered else (x - bb[0])
                draw.text((lx + 2, cur_y + 3 - bb[1]), ln, font=sub_font, fill=(0, 0, 0, 210))
                draw.text((lx, cur_y - bb[1]), ln, font=sub_font, fill=(238, 232, 220, 255))
                cur_y += int(sub_font.size * 1.22)
        painted = layer.getbbox()
        bottom = painted[3] if painted else cur_y
        if bottom <= max_bottom:
            break
    if layer is not None:
        canvas.alpha_composite(layer)
    return bottom


def _hero_photo(bg_path: Path, w: int, h: int, preset: dict[str, Any], grade: str) -> Image.Image:
    with Image.open(bg_path) as src:
        photo = _grade_photo(_crop_cover(src.convert("RGB"), w, h), preset, grade=grade)
    photo = ImageEnhance.Contrast(photo).enhance(1.10)
    return ImageEnhance.Color(photo).enhance(1.18).convert("RGBA")


THUMBNAIL_VARIANTS = [
    ("viral", "A · Viral Conflict"),
    ("dossier", "B · Torn Dossier"),
    ("impact", "C · High-CTR Poster"),
]


def render_thumbnail_variants(
    *,
    headline: str,
    subline: str = "",
    badge: str = "",
    accent_word: str = "",
    stat_callout: str = "",
    punchline: str = "",
    preset_id: str = "viral_doc",
    aspect_ratio: str = "9:16",
    bg_path: Path | None = None,
    include_logo: bool = True,
    photo_grade: str = "color",
    scrim_strength: float = 0.42,
    brand_name: str = "",
) -> list[dict[str, str]]:
    ensure_dirs()
    preset = THUMBNAIL_PRESETS.get(preset_id) or THUMBNAIL_PRESETS["viral_doc"]
    ratio = "16:9" if aspect_ratio == "16:9" else "9:16"
    size = (1280, 720) if ratio == "16:9" else (1080, 1920)
    w, h = size
    is_vert = ratio == "9:16"

    accent_rgb = _hex_rgb(preset["accent"])
    red_rgb = _hex_rgb(preset.get("hot_red", "#D91C1C"))
    yellow_rgb = _hex_rgb(preset.get("hot_yellow", "#FFD400"))

    clean_headline = _no_em_dash((headline or "THE UNTOLD STORY").strip()).upper()
    clean_punch = _no_em_dash((punchline or "").strip()).upper()
    clean_stat = _no_em_dash((stat_callout or "").strip()).upper()[:14]
    clean_badge = _no_em_dash((badge or "").strip()).upper()[:28]
    clean_sub = _no_em_dash((subline or "").strip())[:90]
    brand = (brand_name or "").strip()

    setup_txt, punch_txt = _split_headline_punch(clean_headline, clean_punch)
    has_photo = bool(bg_path and bg_path.is_file())
    # Keep photos rich & vibrant by default in viral style (unless user explicitly picks bw/noir)
    eff_grade = photo_grade if photo_grade in ("color", "bw", "noir") else "color"
    stack_common = dict(
        setup_txt=setup_txt, punch_txt=punch_txt, badge=clean_badge, subline=clean_sub,
        accent_word=accent_word, red_rgb=red_rgb, yellow_rgb=yellow_rgb,
    )

    batch_id = uuid.uuid4().hex[:8]
    out: list[dict[str, str]] = []

    for v_key, v_label in THUMBNAIL_VARIANTS:
        pad_x = int(w * 0.065)
        max_tw = w - pad_x * 2

        if v_key == "viral":
            # Hero photo in the upper zone + brand mark + tilted kraft stat tag + torn-paper black panel
            # + curved red arrow + white Impact setup + yellow-on-red brush punchline
            split_y = int(h * (0.49 if is_vert else 0.44))
            canvas = _draw_bg_canvas(size=size, preset=preset, bg_path=None, seed=19 if is_vert else 23, with_chart=not has_photo)
            if has_photo and bg_path is not None:
                # Crop to the VISIBLE region above the tear so the hero subject is never hidden under the panel
                canvas.alpha_composite(_hero_photo(bg_path, w, split_y + (30 if is_vert else 160), preset, eff_grade), (0, 0))
            if include_logo:
                _draw_brand(canvas, int(w * (0.055 if is_vert else 0.04)), int(h * (0.125 if is_vert else 0.055)),
                            int(w * (0.20 if is_vert else 0.11)), brand, accent_rgb)
            _draw_torn_paper_panel(canvas, split_y + (0 if is_vert else 44), w, h, seed=19 if is_vert else 23, angle_px=-28 if is_vert else -70)

            if clean_stat:
                tag_cx, tag_cy = int(w * 0.72), int(h * (0.24 if is_vert else 0.21))
                tag_w = int(w * (0.34 if is_vert else 0.22))
                _draw_kraft_stat_tag(canvas, clean_stat, center_xy=(tag_cx, tag_cy), target_w=tag_w,
                                     angle_deg=-7.0 if is_vert else -6.5, with_rays=True, red_rgb=red_rgb, yellow_rgb=yellow_rgb)
                if is_vert:
                    _draw_curved_red_arrow(canvas, p0=(int(w * 0.56), split_y + 10), ctrl=(int(w * 0.48), int(h * 0.40)),
                                           p2=(tag_cx - int(tag_w * 0.14), tag_cy + int(tag_w * 0.31)), color=(232, 24, 24), width=18)
                else:
                    _draw_curved_red_arrow(canvas, p0=(int(w * 0.56), split_y + 38), ctrl=(int(w * 0.54), int(h * 0.36)),
                                           p2=(tag_cx - int(tag_w * 0.22), tag_cy + int(tag_w * 0.30)), color=(232, 24, 24), width=14)

            if is_vert:
                _draw_text_stack(canvas, top=split_y + int(h * 0.032), x=pad_x, width=int(max_tw * 0.96), centered=True,
                                 setup_px=int(w * 0.125), max_bottom=int(h * 0.94), seed=41, banner_angle=-1.8,
                                 banner_gap=int(h * 0.068), **stack_common)
            else:
                text_x = int(w * 0.44)
                _draw_text_stack(canvas, top=split_y + 46, x=text_x, width=w - text_x - int(w * 0.04), centered=False,
                                 setup_px=int(w * 0.068), max_bottom=h - 14, seed=47, banner_angle=-2.0,
                                 banner_gap=int(h * 0.11), **stack_common)

        elif v_key == "dossier":
            # Dramatic archival plate with kraft stat stamp + corner brackets + Impact punch headline
            canvas = _draw_bg_canvas(size=size, preset=preset, bg_path=None, seed=31, with_chart=False)
            draw = ImageDraw.Draw(canvas)
            if is_vert:
                fw0, fy0 = pad_x, int(h * 0.135)
                fw1, fy1 = w - pad_x, int(h * 0.50)
                text_top = fy1 + int(h * 0.05)
                text_x, text_w = pad_x, max_tw
            else:
                fw0, fy0 = int(w * 0.05), int(h * 0.11)
                fw1, fy1 = int(w * 0.52), h - int(h * 0.11)
                text_top = int(h * 0.16)
                text_x, text_w = int(w * 0.56), int(w * 0.40)

            win_w, win_h = max(100, fw1 - fw0), max(100, fy1 - fy0)
            if has_photo and bg_path is not None:
                with Image.open(bg_path) as src:
                    plate = _grade_photo(_crop_cover(src.convert("RGB"), win_w, win_h), preset, grade=eff_grade).convert("RGBA")
            else:
                plate = _draw_bg_canvas((win_w, win_h), preset, bg_path=None, seed=99, with_chart=True)
            canvas.alpha_composite(plate, (fw0, fy0))
            draw.rectangle((fw0, fy0, fw1, fy1), outline=(245, 240, 232, 235), width=6)
            _draw_corner_brackets(draw, (fw0 - 12, fy0 - 12, fw1 + 12, fy1 + 12), 28, 4, (*yellow_rgb, 240))

            if clean_stat:
                _draw_kraft_stat_tag(canvas, clean_stat, center_xy=(fw1 - int(win_w * 0.16), fy0 + int(win_h * 0.04)),
                                     target_w=int(min(w, h) * 0.28), angle_deg=6.5, with_rays=True,
                                     red_rgb=red_rgb, yellow_rgb=yellow_rgb, seed=61)
            if include_logo:
                _draw_brand(canvas, fw0 + 18, fy0 + 18, int(w * (0.16 if is_vert else 0.10)), brand, accent_rgb)

            _draw_text_stack(canvas, top=text_top, x=text_x, width=text_w, centered=is_vert,
                             setup_px=int(text_w * 0.165), max_bottom=int(h * 0.94) if is_vert else h - 14,
                             seed=77, banner_angle=-2.0, banner_gap=int(h * (0.068 if is_vert else 0.11)), **stack_common)

        else:
            # High-CTR Bold Impact Poster: zoomed dramatic visual + red marker swipe + giant yellow/white Impact text
            canvas = _draw_bg_canvas(size=size, preset=preset, bg_path=bg_path, seed=73, with_chart=not has_photo,
                                     photo_grade=eff_grade, scrim_strength=max(0.46, scrim_strength))
            if include_logo:
                _draw_brand(canvas, int(w * 0.055), int(h * (0.125 if is_vert else 0.055)),
                            int(w * (0.18 if is_vert else 0.10)), brand, accent_rgb)
            if clean_stat:
                _draw_kraft_stat_tag(canvas, clean_stat,
                                     center_xy=(int(w * (0.72 if is_vert else 0.80)), int(h * (0.24 if is_vert else 0.20))),
                                     target_w=int(min(w, h) * 0.29), angle_deg=-6.0, with_rays=True,
                                     red_rgb=red_rgb, yellow_rgb=yellow_rgb, seed=83)
            _draw_text_stack(canvas, top=int(h * (0.46 if is_vert else 0.40)), x=pad_x, width=int(max_tw * 0.96), centered=True,
                             setup_px=int(w * (0.132 if is_vert else 0.088)), max_bottom=int(h * 0.94) if is_vert else h - 14,
                             seed=89, banner_angle=-2.2, banner_gap=int(h * (0.072 if is_vert else 0.115)), **stack_common)

        fname = f"thumb_{batch_id}_{v_key}_{ratio.replace(':', 'x')}.png"
        fpath = THUMBS_DIR / fname
        canvas.convert("RGB").save(fpath, format="PNG", optimize=True)
        out.append({
            "key": v_key,
            "label": v_label,
            "filename": fname,
            "url": f"/api/after-video/media/thumbnails/{fname}",
            "width": w,
            "height": h,
        })

    return out


def save_thumbnail_record(
    *,
    headline: str,
    subline: str,
    badge: str,
    accent_word: str,
    stat_callout: str,
    preset_id: str,
    aspect_ratio: str,
    image_prompt: str,
    files: list[dict[str, Any]],
    script: str,
    punchline: str = "",
    project_id: str = "",
) -> dict[str, Any]:
    now = _utc_now()
    with open_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO after_video_thumbnails (
                headline, subline, badge, accent_word, stat_callout,
                preset_id, aspect_ratio, image_prompt, files_json, script_excerpt, created_at,
                punchline, project_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                headline, subline, badge, accent_word, stat_callout,
                preset_id, aspect_ratio, image_prompt, json.dumps(files),
                (script or "")[:240], now, punchline, project_id or None,
            ),
        )
        conn.commit()
        rec_id = cur.lastrowid
    return {
        "id": rec_id,
        "headline": headline,
        "punchline": punchline,
        "subline": subline,
        "badge": badge,
        "accent_word": accent_word,
        "stat_callout": stat_callout,
        "preset_id": preset_id,
        "aspect_ratio": aspect_ratio,
        "image_prompt": image_prompt,
        "files": files,
        "script_excerpt": (script or "")[:240],
        "project_id": project_id or None,
        "chosen_variant": None,
        "created_at": now,
    }


def choose_thumbnail_variant(thumbnail_id: int, variant_key: str) -> dict[str, Any]:
    """Mark which of the 3 layouts was actually used, so layout rotation and channel learnings can track it."""
    keys = {k for k, _ in THUMBNAIL_VARIANTS}
    if variant_key not in keys:
        raise ValueError(f"Unknown thumbnail variant '{variant_key}'.")
    with open_db() as conn:
        cur = conn.execute("UPDATE after_video_thumbnails SET chosen_variant = ? WHERE id = ?", (variant_key, thumbnail_id))
        conn.commit()
        if cur.rowcount == 0:
            raise ValueError("Thumbnail set not found.")
    return {"id": thumbnail_id, "chosen_variant": variant_key}


def thumbnail_variant_usage() -> dict[str, int]:
    with open_db() as conn:
        rows = conn.execute(
            "SELECT chosen_variant, COUNT(*) AS n FROM after_video_thumbnails WHERE chosen_variant IS NOT NULL GROUP BY chosen_variant"
        ).fetchall()
    usage = {k: 0 for k, _ in THUMBNAIL_VARIANTS}
    for r in rows:
        usage[r["chosen_variant"]] = int(r["n"])
    return usage


def get_thumbnail_record(thumbnail_id: int) -> dict[str, Any] | None:
    with open_db() as conn:
        r = conn.execute("SELECT * FROM after_video_thumbnails WHERE id = ?", (thumbnail_id,)).fetchone()
    return _thumb_row(r) if r else None


def _thumb_row(r: sqlite3.Row) -> dict[str, Any]:
    keys = r.keys()
    return {
        "id": r["id"],
        "headline": r["headline"],
        "punchline": r["punchline"] if "punchline" in keys else "",
        "subline": r["subline"],
        "badge": r["badge"],
        "accent_word": r["accent_word"],
        "stat_callout": r["stat_callout"],
        "preset_id": r["preset_id"],
        "aspect_ratio": r["aspect_ratio"],
        "image_prompt": r["image_prompt"],
        "files": json.loads(r["files_json"]),
        "script_excerpt": r["script_excerpt"],
        "project_id": r["project_id"] if "project_id" in keys else None,
        "chosen_variant": r["chosen_variant"] if "chosen_variant" in keys else None,
        "created_at": r["created_at"],
    }


_BAD_WIKI_PREFIXES = ("list of ", "index of ", "category:", "template:", "wikipedia:", "outline of ", "timeline of ")
_BAD_PHOTO_WORDS = ("flag of", "coat of arms", "logo", "wordmark", "icon", "map of", "seal of", "signature")


def _search_single_wiki_query(query: str, per_query: int = 8) -> list[dict[str, str]]:
    headers = {"User-Agent": "OmniAnimateStudio/1.0 (local documentary thumbnail studio)"}
    resp = requests.get(
        "https://en.wikipedia.org/w/api.php",
        params={
            "action": "query",
            "generator": "search",
            "gsrsearch": query,
            "gsrlimit": max(6, min(14, per_query)),
            "prop": "pageimages|info",
            "piprop": "thumbnail|original",
            "pithumbsize": 1200,
            "inprop": "url",
            "format": "json",
        },
        headers=headers,
        timeout=15,
    )
    if resp.status_code != 200:
        return []
    pages = ((resp.json() or {}).get("query") or {}).get("pages") or {}
    items: list[dict[str, str]] = []
    for page in sorted(pages.values(), key=lambda x: x.get("index", 999)):
        title = str(page.get("title") or "").strip()
        t_low = title.lower()
        if any(t_low.startswith(p) for p in _BAD_WIKI_PREFIXES):
            continue
        thumb_obj = page.get("thumbnail") or {}
        thumb = str(thumb_obj.get("source") or "")
        orig = str((page.get("original") or {}).get("source") or "")
        tw = int(thumb_obj.get("width") or 0)
        th = int(thumb_obj.get("height") or 0)
        if not thumb:
            continue
        low_url = (thumb + " " + orig).lower()
        if any(low_url.endswith(ext) for ext in (".svg", ".gif")) or ".svg.png" in low_url:
            continue
        if any(bw in low_url for bw in _BAD_PHOTO_WORDS) or any(bw in t_low for bw in _BAD_PHOTO_WORDS):
            continue
        # Skip tiny thumbnails / flat wordmark banners
        if tw and th and (max(tw, th) < 320 or (tw / max(1, th) > 3.2)):
            continue
        items.append({
            "title": title,
            "thumb_url": thumb,
            "image_url": thumb,
            "source_url": str(page.get("fullurl") or ""),
            "license": "Wikimedia / Wikipedia (verify attribution)",
            "width": str(tw),
            "height": str(th),
        })
    return items


def search_archival_images(query: str, limit: int = 6, queries: list[str] | None = None) -> list[dict[str, str]]:
    """Search clean archival/editorial photos via Wikipedia API, filtering out lists, logos, and SVGs."""
    all_q: list[str] = []
    for cand in ([query] + (queries or [])):
        s = str(cand or "").strip()
        if s and s.lower() not in {x.lower() for x in all_q}:
            all_q.append(s)
    if not all_q:
        raise ValueError("Enter a search term (e.g. 'Samsung headquarters' or 'Lee Byung-chull').")

    results: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()
    # Interleave top hits from each query for strong visual variety
    buckets = [_search_single_wiki_query(q, per_query=8) for q in all_q[:3]]
    max_len = max((len(b) for b in buckets), default=0)
    for idx in range(max_len):
        for bucket in buckets:
            if idx >= len(bucket):
                continue
            item = bucket[idx]
            if item["thumb_url"] in seen_urls or item["title"].lower() in seen_titles:
                continue
            seen_urls.add(item["thumb_url"])
            seen_titles.add(item["title"].lower())
            results.append(item)
            if len(results) >= limit:
                return results
    return results


def download_archival_image(url: str) -> dict[str, str]:
    """Download a selected Wikimedia/Wikipedia image locally for thumbnail compositing."""
    ensure_dirs()
    clean = (url or "").strip()
    if not clean.startswith("https://") or not any(
        host in clean for host in ("upload.wikimedia.org", "thumb.wikimedia.org", "wikipedia.org")
    ):
        raise ValueError("Only Wikimedia/Wikipedia HTTPS image URLs are allowed for auto-download.")
    headers = {"User-Agent": "OmniAnimateStudio/1.0 (local documentary thumbnail studio)"}
    resp = requests.get(clean, headers=headers, timeout=20)
    if resp.status_code != 200 or not resp.content:
        raise ValueError(f"Could not download image (HTTP {resp.status_code}).")
    if len(resp.content) > 20 * 1024 * 1024:
        raise ValueError("Image file is too large (>20 MB).")
    ext = Path(clean.split("?")[0]).suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        ext = ".jpg"
    fname = f"arch_{uuid.uuid4().hex[:10]}{ext}"
    out_path = BG_DIR / fname
    out_path.write_bytes(resp.content)
    # Verify readable image
    with Image.open(out_path) as im:
        im.verify()
    return {"filename": fname, "url": f"/api/after-video/media/backgrounds/{fname}"}


def generate_ai_scene_gemini(prompt: str, aspect_ratio: str, api_key: str) -> dict[str, str]:
    """Optional: generate a photorealistic backdrop scene via Google AI Studio (Gemini/Imagen) when key is set."""
    if not api_key:
        raise ValueError("Add a Google AI Studio (Gemini) API key in API Settings to generate AI scenes directly, or copy the prompt into ChatGPT/Imagen/Flux and upload the image.")
    ensure_dirs()
    clean_prompt = _no_em_dash((prompt or "").strip())
    if not clean_prompt:
        raise ValueError("Run 'Generate Concept (AI)' or enter an image prompt first.")
    try:
        from google import genai
        from google.genai import types
    except Exception as exc:
        raise ValueError(f"google-genai SDK unavailable: {exc}") from exc

    client = genai.Client(api_key=api_key)
    ratio = "16:9" if aspect_ratio == "16:9" else "9:16"
    # Try Imagen 3/4 first, fall back to Gemini native image output
    errors: list[str] = []
    for model_name in ("imagen-3.0-generate-002", "imagen-4.0-fast-generate-001"):
        try:
            res = client.models.generate_images(
                model=model_name,
                prompt=clean_prompt,
                config=types.GenerateImagesConfig(number_of_images=1, aspect_ratio=ratio),
            )
            if res.generated_images:
                img_bytes = res.generated_images[0].image.image_bytes
                fname = f"ai_{uuid.uuid4().hex[:10]}.png"
                out_p = BG_DIR / fname
                out_p.write_bytes(img_bytes)
                return {"filename": fname, "url": f"/api/after-video/media/backgrounds/{fname}", "model": model_name}
        except Exception as exc:
            errors.append(f"{model_name}: {str(exc)[:140]}")

    try:
        resp = client.models.generate_content(
            model="gemini-2.5-flash-image",
            contents=f"Generate a single {ratio} photorealistic image with NO text, NO letters, NO watermarks: {clean_prompt}",
            config=types.GenerateContentConfig(response_modalities=["IMAGE"]),
        )
        for cand in (resp.candidates or []):
            for part in (getattr(cand.content, "parts", None) or []):
                inline = getattr(part, "inline_data", None)
                if inline and getattr(inline, "data", None):
                    fname = f"ai_{uuid.uuid4().hex[:10]}.png"
                    out_p = BG_DIR / fname
                    out_p.write_bytes(inline.data)
                    return {"filename": fname, "url": f"/api/after-video/media/backgrounds/{fname}", "model": "gemini-2.5-flash-image"}
    except Exception as exc:
        errors.append(f"gemini-2.5-flash-image: {str(exc)[:140]}")

    raise ValueError("AI image generation failed (" + "; ".join(errors[-2:]) + "). Copy the prompt below into ChatGPT/Imagen/Flux and upload the result.")


def save_background_image(filename: str, data: bytes) -> dict[str, str]:
    ensure_dirs()
    ext = Path(filename or "bg.png").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        raise ValueError("Upload a PNG, JPG, or WebP image for the thumbnail backdrop.")
    if len(data) == 0:
        raise ValueError("Empty image upload.")
    if len(data) > 20 * 1024 * 1024:
        raise ValueError("Background image must be 20 MB or smaller.")
    fname = f"bg_{uuid.uuid4().hex[:10]}{ext}"
    path = BG_DIR / fname
    path.write_bytes(data)
    return {"filename": fname, "url": f"/api/after-video/media/backgrounds/{fname}"}


def extract_json_block(text: str) -> dict[str, Any]:
    raw = (text or "").strip()
    # Check fenced json block first
    m = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", raw, re.IGNORECASE)
    cand = m.group(1) if m else ""
    if not cand:
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end > start:
            cand = raw[start:end + 1]
    if not cand:
        raise ValueError("AI response did not contain valid JSON.")
    try:
        parsed = json.loads(cand)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Could not parse AI JSON output: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValueError("AI response JSON must be an object.")
    return parsed


def build_thumbnail_concept_prompt(
    script: str,
    channel_name: str,
    aspect_ratio: str,
    style_name: str,
    seo_title: str = "",
    learnings: str = "",
) -> str:
    title_rule = (
        f"- The video title will be: \"{seo_title}\". Thumbnail text must ADD what the title leaves out "
        "(the stakes, the number, the emotion). Never repeat more than one meaningful word from the title.\n"
        if seo_title.strip()
        else ""
    )
    learn_block = f"\nWhat has worked on this channel so far (real tracked data):\n{learnings.strip()}\n" if learnings.strip() else ""
    return (
        "You are a viral YouTube documentary thumbnail director (think bold high-CTR drama: vivid foreground product/object, "
        "expressive human conflict/tension, tilted cardboard price/stat sticker, torn-paper divider, white Impact setup line, "
        "and bright yellow punchline over a distressed red brush banner).\n"
        f"Channel: {channel_name or 'this channel'}\n"
        f"Aspect ratio: {aspect_ratio}\n"
        f"Visual style preset: {style_name}\n"
        f"{learn_block}\n"
        "Rules:\n"
        "- headline: Short 2 to 4 word WHITE setup line (UPPERCASE), e.g. 'HOT DOG PRICE RAISED...' or 'COSTCO REFUSED TO RAISE'\n"
        "- punchline: Short 2 to 3 word YELLOW-ON-RED payoff line (UPPERCASE), e.g. 'CEO THREATENED!' or '$1.50 FOREVER!'\n"
        "- subline: Optional 4 to 7 word hook drawn under the banner (DO NOT repeat stat_callout or headline).\n"
        "- badge: 1 to 2 word kicker drawn as a small yellow label above the headline.\n"
        "- accent_word: ONE word that appears in the headline, highlighted in yellow.\n"
        "- stat_callout: Sharpest single number/price/year from script (e.g. '$1.50' or '1938'). Must appear in the script.\n"
        f"{title_rule}"
        "- photo_queries: 3 concrete Wikipedia photo searches prioritizing the ACTUAL PRODUCT/HERO OBJECT and PEOPLE (e.g. ['Costco hot dog', 'James Sinegal', 'Costco wholesale']) - NOT just a generic building parking lot.\n"
        "- image_prompt: One dramatic, photorealistic, high-contrast scene prompt written like a viral business documentary thumbnail: expressive human tension/reaction + glossy close-up hero object in the foreground + deep dark blurred background + clean space for headline text (NO text, NO letters, NO watermarks in the image itself).\n"
        "- NEVER use em dashes or en dashes anywhere in any field. Use commas, periods, or simple hyphens (-) only.\n\n"
        "Respond with ONLY a single fenced ```json block matching this exact schema (no extra commentary):\n"
        "```json\n"
        "{\n"
        '  "headline": "2 to 4 word setup line (UPPERCASE)",\n'
        '  "punchline": "2 to 3 word punchline for red brush banner (UPPERCASE)",\n'
        '  "subline": "Short 4 to 7 word curiosity hook",\n'
        '  "badge": "1 to 2 word kicker (e.g. CASE FILE, ORIGIN STORY)",\n'
        '  "accent_word": "Single shock word from the headline",\n'
        '  "stat_callout": "Single price/year/stat (e.g. $1.50 or 1938)",\n'
        '  "photo_query": "Best hero-object or person Wikipedia search term",\n'
        '  "photo_queries": ["Hero Object", "Founder / Person", "Company / Scene"],\n'
        '  "visual_direction": "1-2 sentences describing the dramatic foreground/conflict composition",\n'
        '  "image_prompt": "Detailed photorealistic viral-documentary scene prompt (no text, no logos, no watermarks)"\n'
        "}\n"
        "```\n\n"
        f"Script:\n{script.strip()[:6000]}"
    )


BANNED_HASHTAGS = {
    "shorts", "short", "ytshorts", "youtubeshorts", "viral", "viralshorts",
    "trending", "fyp", "foryou", "foryoupage", "explore", "reels", "subscribe",
    "hinglish", "hindi", "english", "video", "youtube", "facts",
}

# Words nobody types into YouTube search; a tag containing one is wasted budget.
# ("in hindi" stays allowed: "samsung story in hindi" is a real query.)
JUNK_TAG_TOKENS = {
    "hinglish", "fyp", "foryou", "foryoupage", "ytshorts", "viral", "viralshorts",
    "trending", "subscribe", "shortsfeed", "explorepage",
}
JUNK_TAG_EXACT = {"shorts", "short", "youtube shorts", "short video", "video", "youtube"}

_TITLE_STOPWORDS = {
    "the", "and", "for", "why", "how", "what", "who", "was", "are", "his", "her", "its", "this", "that", "with", "from",
    "your", "you", "did", "does", "not", "but", "has", "had", "into", "their", "they", "them", "real", "story",
    "ki", "ke", "ka", "hai", "hain", "mein", "se", "ne", "ko", "aur", "par", "kyun", "kaise", "kya", "tha", "thi",
    "the", "one", "own", "ever", "just", "all",
}
_CURIOSITY_WORDS = {
    "why", "how", "secret", "real", "reason", "never", "truth", "hidden", "nobody", "actually", "vs", "but",
    "kyun", "kaise", "raaz", "sach", "asli", "kabhi", "lekin",
}


def _content_tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(t) >= 3 and t not in _TITLE_STOPWORDS}


def _norm_number(tok: str) -> str:
    raw = tok.replace("$", "").replace(",", "").replace("%", "").strip()
    if "." in raw:
        raw = raw.rstrip("0").rstrip(".")
    return raw


def extract_claim_numbers(text: str) -> set[str]:
    """Numbers that read as factual claims (prices, years, counts >= 10). Skips clock times, chapter stamps, and list markers."""
    out: set[str] = set()
    for m in re.finditer(r"(?<![\w:.])\$?\d[\d,]*(?:\.\d+)?%?(?![\w:])", text or ""):
        tok = m.group(0)
        norm = _norm_number(tok)
        if not norm:
            continue
        try:
            if float(norm) < 10 and "$" not in tok and "." not in tok:
                continue
        except ValueError:
            continue
        out.add(norm)
    return out


_SPOKEN_MONEY = re.compile(
    r"\b(\d+)\s*(?:dollars?|usd|rupees?|rupaye|rupaiye|rs\.?|euros?|pounds?)\s*(?:and\s+|aur\s+)?(\d{1,2})\s*(?:cents?|paise|paisa)\b",
    re.IGNORECASE,
)


def _spoken_numbers(text: str) -> str:
    """Voiceover scripts spell prices out ('1 dollar 50 cents'); rewrite them as decimals so '$1.50' counts as grounded."""
    return _SPOKEN_MONEY.sub(lambda m: f" {m.group(1)}.{int(m.group(2)):02d} ", text or "")


def ungrounded_numbers(text: str, script: str) -> list[str]:
    script_nums = extract_claim_numbers(_spoken_numbers(script))
    return sorted(n for n in extract_claim_numbers(text) if n not in script_nums)


def _title_similarity(a: str, b: str) -> float:
    ta, tb = _content_tokens(a), _content_tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def opening_text(script: str, words: list[dict[str, Any]] | None = None, seconds: float = 3.0) -> str:
    """The first ~3 seconds of narration: from word timings when available, else the first 9 words."""
    if words:
        spoken = [str(w.get("word") or "") for w in words if float(w.get("start") or 0.0) < seconds]
        if spoken:
            return " ".join(spoken)
    return " ".join((script or "").split()[:9])


def score_title(
    title: str,
    *,
    primary_kw: str,
    script: str,
    format_type: str,
    prior_titles: list[str] | None = None,
) -> dict[str, Any]:
    """Deterministic 0-100 packaging score so the AI's own pick is checked against fixed rules."""
    t = (title or "").strip()
    notes: list[str] = []
    score = 0
    is_short = format_type != "long"
    lo, hi = (25, 60) if is_short else (40, 65)
    if lo <= len(t) <= hi:
        score += 20
    else:
        notes.append(f"{len(t)} chars (aim {lo}-{hi})")
    visible = 40 if is_short else 35
    kw_tokens = [x for x in re.findall(r"[a-z0-9]+", (primary_kw or "").lower()) if len(x) >= 3]
    if not kw_tokens or any(x in t[:visible].lower() for x in kw_tokens):
        score += 25
    else:
        notes.append(f"keyword not in first {visible} chars")
    opening = " ".join((script or "").split()[:25])
    if _content_tokens(t) & _content_tokens(opening):
        score += 15
    else:
        notes.append("no overlap with the opening line")
    bad_nums = ungrounded_numbers(t, script)
    if not bad_nums:
        score += 15
    else:
        notes.append(f"number not in script: {', '.join(bad_nums)}")
    low_t = t.lower()
    if re.search(r"\d", t) or "?" in t or any(re.search(rf"\b{w}\b", low_t) for w in _CURIOSITY_WORDS):
        score += 10
    else:
        notes.append("no number, question, or curiosity word")
    dup = max((_title_similarity(t, p) for p in (prior_titles or [])), default=0.0)
    if dup < 0.55:
        score += 10
    else:
        notes.append("too similar to a title you already used")
    letters = [c for c in t if c.isalpha()]
    if not letters or sum(1 for c in letters if c.isupper()) / len(letters) < 0.5:
        score += 5
    else:
        notes.append("mostly CAPS")
    return {"score": score, "notes": notes}


def build_seo_prompt(
    script: str,
    channel_name: str,
    language: str,
    format_type: str,
    *,
    learnings: str = "",
    prior_titles: list[str] | None = None,
    chapters_text: str = "",
) -> str:
    fmt_label = "YouTube Short (9:16 vertical, <= 180s)" if format_type == "short" else "YouTube Long-form Video (16:9)"
    lang_clean = (language or "Hinglish").strip()
    script_rule = (
        "STRICT SCRIPT RULE: Output Roman-script Hinglish / English ONLY. "
        "NEVER mix Devanagari characters (like हुई, कि, है) into Roman sentences."
        if lang_clean.lower() == "hinglish"
        else f"STRICT SCRIPT RULE: Write consistently in {lang_clean} without randomly switching writing scripts."
    )
    title_window = (
        "Shorts feed truncates titles at about 40 characters on mobile: the keyword AND the hook must land in the first 40. Target 30-60 chars."
        if format_type == "short"
        else "Place the primary keyword in the FIRST 35 characters. Target 45-65 chars so search results never truncate the hook."
    )
    prior_block = (
        "\nTitles already used on this channel (do NOT produce near-duplicates of these):\n"
        + "\n".join(f"- {t}" for t in (prior_titles or [])[:10])
        + "\n"
        if prior_titles
        else ""
    )
    learn_block = f"\nWhat has performed on this channel so far (real tracked data, use it to choose angles):\n{learnings.strip()}\n" if learnings.strip() else ""
    chapter_rule = (
        "9. CHAPTERS: The description MUST include this chapter list verbatim after the takeaways:\n" + chapters_text.strip() + "\n"
        if chapters_text.strip()
        else ""
    )
    return (
        "You are a senior YouTube packaging & growth strategist (following Paddy Galloway / modern YouTube Studio best practices).\n"
        "Generate an industry-ready, upload-ready YouTube metadata pack strictly grounded in the script. "
        "NEVER invent statistics, dates, prices, or claims missing from the script: every number you write must appear in the script. Avoid clickbait and spam.\n\n"
        f"Channel: {channel_name or 'this channel'}\n"
        f"Primary language: {lang_clean}\n"
        f"Format: {fmt_label}\n"
        f"{learn_block}{prior_block}\n"
        "CRITICAL MODERN YOUTUBE RULES:\n"
        "1. NO JUNK HASHTAGS: NEVER use #Shorts, #YTShorts, #viral, #trending, #fyp, #Hinglish, #Hindi, #English, or #explore. "
        "YouTube auto-classifies vertical videos as Shorts, so generic hashtags dilute entity targeting and waste top clickable slots. "
        "Give EXACTLY 3 to 4 laser-targeted entity/niche hashtags (e.g. #Samsung #BusinessCaseStudy).\n"
        f"2. FRONT-LOAD TITLES: {title_window} "
        "Prefer bilingual/English-anchored searchable framing when the audience searches in English (e.g. 'Samsung Used to Sell Noodles?! (1938)').\n"
        "3. ABOVE-THE-FOLD DESCRIPTION (highest priority): Do NOT paste the opening sentence of the script. "
        "Lines 1-2 (first ~140 chars) must combine the primary keyword + key entities + a sharp curiosity summary. This matters far more than tags.\n"
        "4. TAGS (low weight on YouTube, keep them clean): 200-400 characters of real searchable phrases, founder/brand names, and transliteration variants "
        "(e.g. 'how samsung started', 'samsung ki kahani'). NEVER put the words 'Hinglish', 'viral', 'trending', 'shorts', or 'fyp' in any tag.\n"
        "5. PINNED COMMENT: Give a sharp insight or binary/3-choice question naming real next companies/topics (beats generic 'did you know?').\n"
        "6. PLAYLIST: Name an editorial series playlist (e.g. 'Company Origin Stories'), not generic clickbait.\n"
        f"7. {script_rule}\n"
        "8. NO EM DASHES: NEVER use em dashes or en dashes anywhere in titles, description, comments, or notes. Use periods, commas, or standard hyphens (-) only.\n"
        f"{chapter_rule}\n"
        "Respond with ONLY a single fenced ```json block matching this exact schema:\n"
        "```json\n"
        "{\n"
        '  "primary_keyword": "Main entity/search phrase (2-4 words)",\n'
        '  "secondary_entities": ["Entity 1", "Entity 2", "Year or product"],\n'
        '  "title_options": [\n'
        '    {"title": "Option 1 (keyword front-loaded)", "angle": "Shock Contrast"},\n'
        '    {"title": "Option 2", "angle": "Search / How-To"},\n'
        '    {"title": "Option 3", "angle": "Curiosity Gap"},\n'
        '    {"title": "Option 4", "angle": "Number / Year Hook"},\n'
        '    {"title": "Option 5", "angle": "Bilingual Hook"}\n'
        "  ],\n"
        '  "titles": ["same 5 titles as strings"],\n'
        '  "recommended_title": "Best title from title_options",\n'
        '  "recommended_reason": "1 sharp sentence on CTR + search intent",\n'
        '  "description": "Search-optimized first 2 lines, concise bullet takeaways strictly from script, subtle follow CTA, and ONLY the 3-4 niche hashtags at the very end",\n'
        '  "hashtags": ["#EntityTag", "#NicheTag", "#ChannelTag"],\n'
        '  "tags": ["high-intent query 1", "query 2", "... aim for ~200-400 chars total"],\n'
        '  "pinned_comment": "Sharp insight + 2-3 choice question for viewers",\n'
        '  "category": "Exact YouTube category (e.g. Education, News & Politics, Science & Technology)",\n'
        '  "language": "Hindi (closest YouTube Studio option for Hinglish) or English",\n'
        '  "playlist_suggestion": "Editorial series name",\n'
        '  "made_for_kids": false,\n'
        '  "altered_content_note": "Honest Yes/No guidance for YouTube Studio altered/synthetic content checkbox",\n'
        '  "best_upload_time_ist": "Suggested IST upload window + audience reasoning",\n'
        '  "cover_text": "2 to 4 word thumbnail/cover hook complementing (not repeating) the title"\n'
        "}\n"
        "```\n\n"
        f"Script:\n{script.strip()[:8000]}"
    )


def _is_junk_tag(tag: str) -> bool:
    low = tag.strip().lower()
    if low in JUNK_TAG_EXACT:
        return True
    return any(tok in JUNK_TAG_TOKENS for tok in re.findall(r"[a-z0-9]+", low))


def _compute_seo_audit(
    pack: dict[str, Any],
    language: str,
    removed_junk_tags: list[str],
    *,
    script: str = "",
    format_type: str = "short",
    prior_titles: list[str] | None = None,
    opening: str = "",
    removed_tags: list[str] | None = None,
) -> dict[str, Any]:
    """Weighted checks that the AI is NOT self-grading: grounding, hook match, duplicates, truncation, chapters."""
    rec_title = str(pack.get("recommended_title") or "").strip()
    primary_kw = str(pack.get("primary_keyword") or "").strip().lower()
    desc = str(pack.get("description") or "").strip()
    hashtags = pack.get("hashtags") or []
    tags_len = int(pack.get("tags_char_count") or 0)
    is_short = format_type != "long"

    kw_tokens = [t for t in re.findall(r"[a-z0-9]+", primary_kw) if len(t) >= 3]
    visible = 40 if is_short else 35
    frontloaded = any(t in rec_title[:visible].lower() for t in kw_tokens) if kw_tokens else True
    lo, hi = (25, 60) if is_short else (40, 65)

    leaked_deva = False
    if (language or "").lower() == "hinglish":
        leaked_deva = bool(re.search(r"[ऀ-ॿ]", f"{rec_title} {desc} {pack.get('pinned_comment', '')}"))

    claim_text = " ".join([rec_title, desc, str(pack.get("pinned_comment") or ""), str(pack.get("cover_text") or "")])
    bad_nums = ungrounded_numbers(claim_text, script) if script.strip() else []

    open_txt = opening or " ".join(script.split()[:25])
    hook_overlap = _content_tokens(rec_title) & _content_tokens(open_txt)

    dup_of = ""
    best_sim = 0.0
    for p in prior_titles or []:
        sim = _title_similarity(rec_title, p)
        if sim > best_sim:
            best_sim, dup_of = sim, p

    fold = desc[:140].lower()
    fold_has_kw = any(t in fold for t in kw_tokens) if kw_tokens else True
    script_head = re.sub(r"\W+", " ", " ".join(script.split()[:12]).lower()).strip()
    desc_head = re.sub(r"\W+", " ", " ".join(desc.split()[:12]).lower()).strip()
    fold_copied = bool(script_head) and desc_head == script_head

    chapter_lines = re.findall(r"(?m)^\s*\d{1,2}:\d{2}(?::\d{2})?\s+\S", desc)

    checks: list[dict[str, Any]] = [
        {"label": f"Title length ({lo}-{hi} chars)", "weight": 10, "ok": lo <= len(rec_title) <= hi, "detail": f"{len(rec_title)} chars"},
        {"label": f"Keyword visible in first {visible} chars" + (" (Shorts feed cut)" if is_short else ""), "weight": 20, "ok": frontloaded,
         "detail": f"'{rec_title[:visible]}'"},
        {"label": "Title matches the opening line", "weight": 15, "ok": bool(hook_overlap),
         "detail": ("shared: " + ", ".join(sorted(hook_overlap)[:4])) if hook_overlap else f"opening: '{open_txt[:60]}'"},
        {"label": "Every number is in the script", "weight": 20, "ok": not bad_nums,
         "detail": "all grounded" if not bad_nums else "not in script: " + ", ".join(bad_nums)},
        {"label": "Not a repeat of a past title", "weight": 10, "ok": best_sim < 0.55,
         "detail": f"closest: '{dup_of}' ({int(best_sim * 100)}% overlap)" if dup_of else "no prior titles"},
        {"label": "Keyword above the description fold", "weight": 10, "ok": fold_has_kw and not fold_copied,
         "detail": "copied from script opening" if fold_copied else ("keyword in first 140 chars" if fold_has_kw else "keyword missing from first 140 chars")},
        {"label": "3-4 focused hashtags", "weight": 5, "ok": len(removed_junk_tags) == 0 and 2 <= len(hashtags) <= 5,
         "detail": f"{len(hashtags)} tags" + (f" (removed {', '.join(removed_junk_tags)})" if removed_junk_tags else "")},
        {"label": "Consistent writing script", "weight": 5, "ok": not leaked_deva, "detail": "clean" if not leaked_deva else "stray Devanagari chars"},
        {"label": "Clean tags (no junk words)", "weight": 5, "ok": 150 <= tags_len <= 500,
         "detail": f"{tags_len}/500 chars" + (f", dropped {len(removed_tags or [])} junk" if removed_tags else "")},
    ]
    if not is_short:
        checks.append({"label": "Chapters (0:00 + 3 or more)", "weight": 10, "ok": len(chapter_lines) >= 3,
                       "detail": f"{len(chapter_lines)} chapter lines"})
    total_w = sum(c["weight"] for c in checks)
    score = int(round(sum(c["weight"] for c in checks if c["ok"]) / max(1, total_w) * 100))
    return {"score": score, "checks": checks}


def _insert_chapters(desc: str, chapters_text: str) -> str:
    if not chapters_text.strip() or re.search(r"(?m)^\s*0:00\s+\S", desc):
        return desc
    lines = desc.rstrip().splitlines()
    tail: list[str] = []
    while lines and lines[-1].strip() and all(w.startswith("#") for w in lines[-1].split()):
        tail.insert(0, lines.pop())
    body = "\n".join(lines).rstrip()
    block = "Chapters:\n" + chapters_text.strip()
    return body + "\n\n" + block + ("\n\n" + "\n".join(tail) if tail else "")


def prior_titles_for(project_id: str = "", script: str = "") -> list[str]:
    """Titles already used on the channel (tracked videos + other videos' SEO picks), excluding this same video."""

    def _script_key(text: str) -> str:
        # Punctuation-insensitive fingerprint so a pasted script ("…") matches the project brief ("..")
        return " ".join(re.findall(r"[a-z0-9]+", (text or "").lower())[:14])

    key = _script_key(script)
    titles: list[str] = []
    own: set[str] = set()
    with open_db() as conn:
        for r in conn.execute("SELECT recommended_title, project_id, script_excerpt, pack_json FROM after_video_seo ORDER BY id DESC LIMIT 60").fetchall():
            if (project_id and r["project_id"] == project_id) or (key and _script_key(r["script_excerpt"]) == key):
                own.add(str(r["recommended_title"]).strip().lower())
                try:
                    own.update(str(t).strip().lower() for t in json.loads(r["pack_json"]).get("titles") or [])
                except Exception:
                    pass
                continue
            titles.append(r["recommended_title"])
        for r in conn.execute("SELECT title, project_id FROM after_video_videos ORDER BY id DESC LIMIT 60").fetchall():
            if (project_id and r["project_id"] == project_id) or str(r["title"]).strip().lower() in own:
                continue
            titles.append(r["title"])
    seen: set[str] = set()
    out: list[str] = []
    for t in titles:
        key = (t or "").strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(t.strip())
    return out


def save_seo_pack(
    *,
    pack: dict[str, Any],
    channel_name: str,
    language: str,
    format_type: str,
    script: str,
    backend: str,
    model: str,
    project_id: str = "",
    chapters_text: str = "",
    opening: str = "",
    prior_titles: list[str] | None = None,
) -> dict[str, Any]:
    # Strip junk/noise hashtags (#Shorts, #viral, #Hinglish, etc.) deterministically
    raw_ht = pack.get("hashtags") or []
    if isinstance(raw_ht, str):
        raw_ht = re.findall(r"#[A-Za-z0-9_]+", raw_ht)
    clean_ht: list[str] = []
    removed_junk: list[str] = []
    seen_ht: set[str] = set()
    for h in raw_ht:
        tok = str(h).strip().lstrip("#")
        if not tok:
            continue
        low = tok.lower()
        if low in BANNED_HASHTAGS:
            removed_junk.append(f"#{tok}")
            continue
        if low not in seen_ht:
            seen_ht.add(low)
            clean_ht.append(f"#{tok}")
    pack["hashtags"] = clean_ht[:4]

    # Also scrub banned hashtags from the description text so copied description stays clean
    desc = str(pack.get("description") or "")
    for bad in removed_junk:
        desc = re.sub(rf"(?<!\w){re.escape(bad)}\b\s*", "", desc, flags=re.IGNORECASE)
    desc = re.sub(r"[ \t]+\n", "\n", desc).strip()
    if pack["hashtags"]:
        # Ensure clean hashtag footer matches filtered hashtags
        lines = [ln for ln in desc.splitlines() if not (ln.strip() and all(w.startswith("#") for w in ln.strip().split()))]
        desc = "\n".join(lines).rstrip() + "\n\n" + " ".join(pack["hashtags"])
    if format_type == "long" and chapters_text:
        desc = _insert_chapters(desc, chapters_text)
    pack["description"] = desc

    # Normalize title_options <-> titles
    raw_opts = pack.get("title_options")
    if isinstance(raw_opts, list) and raw_opts and isinstance(raw_opts[0], dict):
        pack["titles"] = [str(o.get("title") or "").strip() for o in raw_opts if o.get("title")]
    else:
        titles_list = [str(t).strip() for t in (pack.get("titles") or []) if str(t).strip()]
        pack["titles"] = titles_list
        pack["title_options"] = [{"title": t, "angle": "Option"} for t in titles_list]

    # Drop junk tags, dedupe case-insensitively, and enforce the 500-char YouTube limit
    raw_tags = pack.get("tags") or []
    if isinstance(raw_tags, str):
        raw_tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
    clean_tags: list[str] = []
    removed_tags: list[str] = []
    seen_tags: set[str] = set()
    used = 0
    for t in raw_tags:
        s = str(t).strip().strip("#")
        if not s:
            continue
        if _is_junk_tag(s):
            removed_tags.append(s)
            continue
        if s.lower() in seen_tags:
            continue
        add_len = len(s) + (2 if clean_tags else 0)
        if used + add_len <= 495:
            clean_tags.append(s)
            seen_tags.add(s.lower())
            used += add_len
    pack["tags"] = clean_tags
    pack["tags_csv"] = ", ".join(clean_tags)
    pack["tags_char_count"] = len(pack["tags_csv"])
    pack["removed_tags"] = removed_tags
    pack.pop("hook_note", None)
    pack = utc_text_to_ist(_no_em_dash(pack))

    # Rank every title option with fixed rules, independent of the AI's own pick
    priors = prior_titles if prior_titles is not None else prior_titles_for(project_id, script)
    ranking = []
    for opt in pack.get("title_options") or []:
        t = str(opt.get("title") or "").strip()
        if not t:
            continue
        sc = score_title(t, primary_kw=str(pack.get("primary_keyword") or ""), script=script, format_type=format_type, prior_titles=priors)
        ranking.append({"title": t, "angle": str(opt.get("angle") or ""), **sc})
    ranking.sort(key=lambda r: r["score"], reverse=True)
    pack["title_ranking"] = ranking
    ai_pick = str(pack.get("recommended_title") or "").strip()
    if ranking:
        pack["rule_pick"] = ranking[0]["title"]
        ai_score = next((r["score"] for r in ranking if r["title"].lower() == ai_pick.lower()), None)
        if not ai_pick or ai_score is None:
            pack["recommended_title"] = ranking[0]["title"]
        elif ranking[0]["score"] - ai_score >= 15:
            pack["pick_conflict"] = f"AI picked a title scoring {ai_score}; '{ranking[0]['title']}' scores {ranking[0]['score']}."
        rec = next((r for r in ranking if r["title"].lower() == str(pack["recommended_title"]).lower()), ranking[0])
        pack["recommended_angle"] = rec["angle"]

    pack["seo_audit"] = _compute_seo_audit(
        pack, language, removed_junk,
        script=script, format_type=format_type, prior_titles=priors, opening=opening, removed_tags=removed_tags,
    )

    rec_title = str(pack.get("recommended_title") or (pack.get("titles") or ["Untitled"])[0]).strip()
    now = _utc_now()
    with open_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO after_video_seo (
                recommended_title, channel_name, language, format_type,
                script_excerpt, pack_json, backend, model, created_at, project_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rec_title, channel_name, language, format_type,
                (script or "")[:240], json.dumps(pack), backend, model, now, project_id or None,
            ),
        )
        conn.commit()
        rec_id = cur.lastrowid
    return {
        "id": rec_id,
        "recommended_title": rec_title,
        "channel_name": channel_name,
        "language": language,
        "format_type": format_type,
        "project_id": project_id or None,
        "pack": pack,
        "backend": backend,
        "model": model,
        "created_at": now,
    }


def get_seo_record(seo_id: int) -> dict[str, Any] | None:
    with open_db() as conn:
        r = conn.execute("SELECT * FROM after_video_seo WHERE id = ?", (seo_id,)).fetchone()
    return _seo_row(r) if r else None


def latest_seo_for_project(project_id: str) -> dict[str, Any] | None:
    if not project_id:
        return None
    with open_db() as conn:
        r = conn.execute("SELECT * FROM after_video_seo WHERE project_id = ? ORDER BY id DESC LIMIT 1", (project_id,)).fetchone()
    return _seo_row(r) if r else None


def latest_thumbnail_for_project(project_id: str) -> dict[str, Any] | None:
    if not project_id:
        return None
    with open_db() as conn:
        r = conn.execute("SELECT * FROM after_video_thumbnails WHERE project_id = ? ORDER BY id DESC LIMIT 1", (project_id,)).fetchone()
    return _thumb_row(r) if r else None


def _seo_row(r: sqlite3.Row) -> dict[str, Any]:
    keys = r.keys()
    return {
        "id": r["id"],
        "recommended_title": r["recommended_title"],
        "channel_name": r["channel_name"],
        "language": r["language"],
        "format_type": r["format_type"],
        "script_excerpt": r["script_excerpt"],
        "project_id": r["project_id"] if "project_id" in keys else None,
        "pack": json.loads(r["pack_json"]),
        "backend": r["backend"],
        "model": r["model"],
        "created_at": r["created_at"],
    }


def thumbnail_title_overlap(title: str, headline: str, punchline: str = "") -> dict[str, Any]:
    """Flag thumbnails that repeat the title instead of adding information to it."""
    shared = _content_tokens(title) & _content_tokens(f"{headline} {punchline}")
    thumb_tokens = _content_tokens(f"{headline} {punchline}")
    ratio = len(shared) / max(1, len(thumb_tokens))
    return {"shared": sorted(shared), "ratio": round(ratio, 2), "repeats_title": ratio >= 0.5 and len(shared) >= 2}


def resolve_youtube_id(raw: str) -> str:
    txt = (raw or "").strip()
    if not txt:
        return ""
    # Plain 11-char video ID
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", txt):
        return txt
    patterns = [
        r"(?:youtube\.com/shorts/)([A-Za-z0-9_-]{11})",
        r"(?:youtube\.com/watch\?v=|&v=)([A-Za-z0-9_-]{11})",
        r"(?:youtu\.be/)([A-Za-z0-9_-]{11})",
        r"(?:studio\.youtube\.com/video/)([A-Za-z0-9_-]{11})",
    ]
    for pat in patterns:
        m = re.search(pat, txt)
        if m:
            return m.group(1)
    return ""


def fetch_youtube_video_stats(video_id: str, api_key: str) -> dict[str, Any]:
    if not video_id:
        raise ValueError("This video does not have a valid YouTube Video ID or URL.")
    if api_key:
        resp = requests.get(
            "https://www.googleapis.com/youtube/v3/videos",
            params={"part": "statistics,snippet", "id": video_id, "key": api_key},
            timeout=20,
        )
        if resp.status_code != 200:
            raise ValueError(f"YouTube API error {resp.status_code}: {resp.text[:260]}")
        items = (resp.json() or {}).get("items") or []
        if not items:
            raise ValueError(f"No public YouTube video found for ID '{video_id}'.")
        item = items[0]
        stats = item.get("statistics") or {}
        snip = item.get("snippet") or {}
        return {
            "views": int(stats.get("viewCount") or 0),
            "likes": int(stats.get("likeCount") or 0),
            "comments": int(stats.get("commentCount") or 0),
            "title": snip.get("title") or "",
            "published_at": snip.get("publishedAt") or "",
            "source": "youtube_api",
        }

    # Optional zero-key fallback if user has yt-dlp installed locally
    import shutil
    import subprocess
    if shutil.which("yt-dlp"):
        url = f"https://www.youtube.com/watch?v={video_id}"
        proc = subprocess.run(
            ["yt-dlp", "-J", "--skip-download", "--no-warnings", url],
            capture_output=True, text=True, timeout=30,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            data = json.loads(proc.stdout)
            return {
                "views": int(data.get("view_count") or 0),
                "likes": int(data.get("like_count") or 0),
                "comments": int(data.get("comment_count") or 0),
                "title": str(data.get("title") or ""),
                "published_at": str(data.get("upload_date") or ""),
                "source": "yt_dlp",
            }

    raise ValueError(
        "No YouTube Data API v3 key configured yet. Open API Settings -> paste a free YouTube Data API v3 key "
        "(Google Cloud Console -> APIs & Services -> enable YouTube Data API v3 -> Create API key), "
        "OR click 'Log Real Snapshot' below to enter views manually."
    )


def add_tracked_video(
    *,
    title: str,
    youtube_url_or_id: str = "",
    format_type: str = "short",
    published_at: str = "",
    notes: str = "",
    links: dict[str, Any] | None = None,
) -> dict[str, Any]:
    clean_title = (title or "").strip()
    if not clean_title:
        raise ValueError("Enter a video title.")
    yt_id = resolve_youtube_id(youtube_url_or_id)
    yt_url = (youtube_url_or_id or "").strip()
    if yt_id and not yt_url.startswith("http"):
        yt_url = f"https://www.youtube.com/shorts/{yt_id}" if format_type == "short" else f"https://www.youtube.com/watch?v={yt_id}"
    pub = published_at.strip() or _utc_now()
    try:
        pub = _parse_iso(pub).isoformat()
    except Exception:
        pub = _utc_now()
    now = _utc_now()
    with open_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO after_video_videos (title, youtube_id, youtube_url, format_type, published_at, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (clean_title, yt_id, yt_url, "long" if format_type == "long" else "short", pub, (notes or "").strip(), now),
        )
        conn.commit()
        vid = cur.lastrowid
    if links:
        link_tracked_video(int(vid), **links)
    return get_tracked_video_detail(int(vid))


VIDEO_LINK_FIELDS = ("project_id", "seo_id", "thumbnail_id", "thumbnail_variant", "title_angle", "template_id")


def link_tracked_video(video_id: int, **fields: Any) -> dict[str, Any]:
    """Attach the project, SEO pack, thumbnail layout and title angle that actually shipped (feeds channel learnings)."""
    updates: dict[str, Any] = {}
    for k in VIDEO_LINK_FIELDS:
        if k not in fields:
            continue
        v = fields[k]
        if k in ("seo_id", "thumbnail_id"):
            v = int(v) if v not in (None, "") else None
        else:
            v = (str(v).strip() or None) if v is not None else None
        updates[k] = v
    if "title" in fields and str(fields["title"] or "").strip():
        updates["title"] = _no_em_dash(str(fields["title"]).strip())
    # Fill gaps from linked records so one click links everything
    if updates.get("seo_id") and not updates.get("title_angle"):
        seo = get_seo_record(int(updates["seo_id"]))
        if seo:
            angle = str(seo["pack"].get("recommended_angle") or "")
            chosen = str(updates.get("title") or "").lower()
            if not chosen:
                with open_db() as conn:
                    row = conn.execute("SELECT title FROM after_video_videos WHERE id = ?", (video_id,)).fetchone()
                chosen = str(row["title"] if row else "").lower()
            for opt in seo["pack"].get("title_options") or []:
                if chosen and str(opt.get("title") or "").lower() == chosen:
                    angle = str(opt.get("angle") or angle)
            if angle:
                updates["title_angle"] = angle
    if updates.get("thumbnail_id") and not updates.get("thumbnail_variant"):
        th = get_thumbnail_record(int(updates["thumbnail_id"]))
        if th and th.get("chosen_variant"):
            updates["thumbnail_variant"] = th["chosen_variant"]
    if not updates:
        return get_tracked_video_detail(video_id)
    cols = ", ".join(f"{k} = ?" for k in updates)
    with open_db() as conn:
        cur = conn.execute(f"UPDATE after_video_videos SET {cols} WHERE id = ?", (*updates.values(), video_id))
        conn.commit()
        if cur.rowcount == 0:
            raise ValueError("Tracked video not found.")
    return get_tracked_video_detail(video_id)


def delete_tracked_video(video_id: int) -> bool:
    with open_db() as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        cur = conn.execute("DELETE FROM after_video_videos WHERE id = ?", (video_id,))
        conn.commit()
        return cur.rowcount > 0


def update_video_title_if_shorthand(video_id: int, live_title: str) -> None:
    clean = _no_em_dash((live_title or "").strip())
    if not clean:
        return
    with open_db() as conn:
        row = conn.execute("SELECT title FROM after_video_videos WHERE id = ?", (video_id,)).fetchone()
        if row and (len(row["title"].strip()) <= 16 or " " not in row["title"].strip()):
            conn.execute("UPDATE after_video_videos SET title = ? WHERE id = ?", (clean, video_id))
            conn.commit()


def add_snapshot(
    video_id: int,
    *,
    views: int,
    likes: int = 0,
    comments: int = 0,
    shares: int | None = None,
    impressions: int | None = None,
    ctr_pct: float | None = None,
    avg_view_duration_sec: float | None = None,
    stayed_to_watch_pct: float | None = None,
    subs_gained: int | None = None,
    recorded_at: str = "",
    source: str = "manual",
) -> dict[str, Any]:
    rec = _parse_iso(recorded_at).isoformat() if recorded_at.strip() else _utc_now()
    rec_dt = _parse_iso(rec)
    v_int, l_int, c_int = max(0, int(views)), max(0, int(likes)), max(0, int(comments))
    with open_db() as conn:
        row = conn.execute("SELECT id FROM after_video_videos WHERE id = ?", (video_id,)).fetchone()
        if not row:
            raise ValueError("Tracked video not found.")
        # Prevent rapid-click duplicate rows (same views/likes/comments within 3 minutes from same source)
        last = conn.execute(
            "SELECT * FROM after_video_snapshots WHERE video_id = ? ORDER BY recorded_at DESC, id DESC LIMIT 1",
            (video_id,),
        ).fetchone()
        has_extra = any(x is not None for x in (shares, impressions, ctr_pct, avg_view_duration_sec, stayed_to_watch_pct, subs_gained))
        if last and not has_extra and last["source"] == source:
            age_sec = abs((rec_dt - _parse_iso(last["recorded_at"])).total_seconds())
            if age_sec <= 180 and last["views"] == v_int and last["likes"] == l_int and last["comments"] == c_int:
                conn.execute("UPDATE after_video_snapshots SET recorded_at = ? WHERE id = ?", (rec, last["id"]))
                conn.commit()
                return {"id": last["id"], "video_id": video_id, "recorded_at": rec, "deduped": True}
        cur = conn.execute(
            """
            INSERT INTO after_video_snapshots (
                video_id, recorded_at, views, likes, comments, shares,
                impressions, ctr_pct, avg_view_duration_sec, stayed_to_watch_pct,
                subs_gained, source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                video_id, rec, v_int, l_int, c_int,
                int(shares) if shares is not None else None,
                int(impressions) if impressions is not None else None,
                float(ctr_pct) if ctr_pct is not None else None,
                float(avg_view_duration_sec) if avg_view_duration_sec is not None else None,
                float(stayed_to_watch_pct) if stayed_to_watch_pct is not None else None,
                int(subs_gained) if subs_gained is not None else None,
                source,
            ),
        )
        conn.commit()
        snap_id = cur.lastrowid
    return {"id": snap_id, "video_id": video_id, "recorded_at": rec}


def compute_reach_metrics(video: dict[str, Any], snapshots: list[dict[str, Any]]) -> dict[str, Any]:
    pub_dt = _parse_iso(video["published_at"])
    now_dt = datetime.now(timezone.utc)
    hours_since_pub = max(0.05, (now_dt - pub_dt).total_seconds() / 3600.0)

    if not snapshots:
        return {
            "phase": "awaiting_data",
            "phase_label": "No snapshots yet",
            "hours_since_publish": round(hours_since_pub, 1),
            "snapshot_count": 0,
            "latest_views": 0,
            "peak_vph": 0.0,
            "latest_vph": 0.0,
            "avg_vph": 0.0,
            "velocity_decay_pct": 0.0,
            "engagement_rate_pct": 0.0,
            "baseline_verdict": "WAIT",
            "baseline_next_upload": "Log at least 2 snapshots to detect reach velocity",
            "series": [],
        }

    ordered = sorted(snapshots, key=lambda s: _parse_iso(s["recorded_at"]))
    series: list[dict[str, Any]] = []

    # Collapse rapid duplicate snapshots when calculating true velocity so rapid clicks never look like a stall
    deduped: list[dict[str, Any]] = []
    for s in ordered:
        if deduped:
            prev = deduped[-1]
            dt_sec = abs((_parse_iso(s["recorded_at"]) - _parse_iso(prev["recorded_at"])).total_seconds())
            same_counts = (int(s["views"]) == int(prev["views"]) and int(s["likes"]) == int(prev["likes"]) and int(s["comments"]) == int(prev["comments"]))
            if dt_sec <= 180 and same_counts and s.get("ctr_pct") is None and s.get("stayed_to_watch_pct") is None and s.get("avg_view_duration_sec") is None:
                continue
        deduped.append(s)

    prev_dt = pub_dt
    prev_views = 0
    vphs: list[float] = []

    for s in deduped:
        sdt = _parse_iso(s["recorded_at"])
        dt_hr = max(0.1, (sdt - prev_dt).total_seconds() / 3600.0)
        delta_views = max(0, int(s["views"]) - prev_views)
        vph = delta_views / dt_hr
        hrs_from_pub = max(0.0, (sdt - pub_dt).total_seconds() / 3600.0)
        vphs.append(vph)
        series.append({
            "id": s["id"],
            "recorded_at": s["recorded_at"],
            "hours_from_pub": round(hrs_from_pub, 2),
            "views": int(s["views"]),
            "likes": int(s["likes"]),
            "comments": int(s["comments"]),
            "delta_views": delta_views,
            "vph": round(vph, 1),
            "ctr_pct": s["ctr_pct"],
            "stayed_to_watch_pct": s["stayed_to_watch_pct"],
            "avg_view_duration_sec": s["avg_view_duration_sec"],
            "source": s["source"],
        })
        prev_dt = sdt
        prev_views = int(s["views"])

    latest = deduped[-1]
    latest_views = int(latest["views"])
    # Carry forward the most recent non-null manual Studio metrics (so YouTube API sync never erases them!)
    last_ctr = next((s["ctr_pct"] for s in reversed(ordered) if s["ctr_pct"] is not None), None)
    last_stayed = next((s["stayed_to_watch_pct"] for s in reversed(ordered) if s["stayed_to_watch_pct"] is not None), None)
    last_avd = next((s["avg_view_duration_sec"] for s in reversed(ordered) if s["avg_view_duration_sec"] is not None), None)

    peak_vph = max(vphs) if vphs else 0.0
    latest_vph = vphs[-1] if vphs else 0.0
    avg_vph = latest_views / hours_since_pub
    decay_pct = ((peak_vph - latest_vph) / peak_vph * 100.0) if peak_vph > 0 else 0.0
    eng_rate = ((int(latest["likes"]) + int(latest["comments"]) + int(latest["shares"] or 0)) / latest_views * 100.0) if latest_views > 0 else 0.0

    # Reach plateau detection grounded in real velocity decay (never call a <2h Short "stopped"!)
    if hours_since_pub < 2.0:
        phase, label = "testing", "Early Test Batch"
        verdict = "WAIT"
        window = "Too early to judge. Check again in 4-6 hours after real Shorts feed batches finish."
    elif len(deduped) == 1 and hours_since_pub < 6:
        phase, label = "insufficient_data", "Need 1 more snapshot"
        verdict = "WAIT"
        window = "Log another snapshot in 4-6 hours to measure velocity"
    elif peak_vph > 0 and latest_vph <= max(5.0, peak_vph * 0.15) and hours_since_pub >= 6:
        phase, label = "plateaued", "Reach Stopped / Plateaued"
        verdict = "UPLOAD_NOW"
        window = "Ready now - reach dropped sharply from peak velocity"
    elif len(vphs) >= 2 and latest_vph >= peak_vph * 0.85 and latest_vph > 10:
        phase, label = "rising", "Rising / Active Push"
        verdict = "WAIT"
        window = "Wait 18-24 hours - video is still getting active push"
    elif decay_pct >= 50.0:
        phase, label = "slowing", "Slowing Down"
        verdict = "PREPARE_NEXT"
        window = "Prepare next video - upload in 4-8 hours if velocity stays low"
    else:
        phase, label = "steady", "Steady Growth"
        verdict = "WAIT"
        window = "Wait 10-16 hours - check again after next snapshot"

    return {
        "phase": phase,
        "phase_label": label,
        "hours_since_publish": round(hours_since_pub, 1),
        "snapshot_count": len(ordered),
        "unique_snapshot_count": len(deduped),
        "latest_views": latest_views,
        "latest_likes": int(latest["likes"]),
        "latest_comments": int(latest["comments"]),
        "latest_ctr_pct": last_ctr,
        "latest_stayed_to_watch_pct": last_stayed,
        "latest_avg_view_duration_sec": last_avd,
        "peak_vph": round(peak_vph, 1),
        "latest_vph": round(latest_vph, 1),
        "avg_vph": round(avg_vph, 1),
        "velocity_decay_pct": round(decay_pct, 1),
        "engagement_rate_pct": round(eng_rate, 2),
        "baseline_verdict": verdict,
        "baseline_next_upload": window,
        "series": series,
    }


def build_analytics_prompt(
    video: dict[str, Any],
    metrics: dict[str, Any],
    channel_videos: list[dict[str, Any]],
    *,
    channel_name: str = "",
    learnings: str = "",
    covered_topics: list[str] | None = None,
    retention_drops: list[dict[str, Any]] | None = None,
) -> str:
    compact_series = metrics.get("series") or []
    recent_lines = [
        f"- +{s['hours_from_pub']}h: {s['views']} views (delta +{s['delta_views']}, {s['vph']} views/hr), "
        f"{s['likes']} likes, {s['comments']} comments"
        + (f", CTR {s['ctr_pct']}%" if s.get("ctr_pct") is not None else "")
        + (f", Stayed {s['stayed_to_watch_pct']}%" if s.get("stayed_to_watch_pct") is not None else "")
        + (f", AVD {s['avg_view_duration_sec']}s" if s.get("avg_view_duration_sec") is not None else "")
        for s in compact_series[-12:]
    ]
    retention_line = (
        f"Latest known Studio retention metrics (carried forward across API syncs): "
        f"CTR={metrics.get('latest_ctr_pct') if metrics.get('latest_ctr_pct') is not None else 'not logged'}, "
        f"Stayed-to-watch={str(metrics.get('latest_stayed_to_watch_pct')) + '%' if metrics.get('latest_stayed_to_watch_pct') is not None else 'not logged'}, "
        f"Avg View Duration={str(metrics.get('latest_avg_view_duration_sec')) + 's' if metrics.get('latest_avg_view_duration_sec') is not None else 'not logged'}."
    )
    cadence_lines = [
        f"- {v['title']} ({v['format_type']}, pub {fmt_ist(v['published_at'])}): {v['metrics']['latest_views']} views, phase={v['metrics']['phase']}"
        for v in channel_videos[:6]
    ]
    drop_lines = [
        f"- {d['at_label']}: retention fell {d['drop_pts']} pts during beat {d.get('beat_id') or '?'} "
        f"({d.get('style') or 'unknown style'}, on screen: '{d.get('headline') or ''}', narration: '{(d.get('narration') or '')[:80]}')"
        for d in (retention_drops or [])
    ]
    covered = [t for t in (covered_topics or []) if t][:25]
    return (
        f"You are an analytical YouTube growth strategist for the channel '{channel_name or 'this channel'}'. "
        "Analyze ONLY the real performance snapshots provided below. "
        "NEVER fabricate missing metrics (and DO NOT say a retention metric is missing if it appears in the carried-forward line below). "
        "If the video is under 2 hours old, treat velocity drops carefully as normal early Shorts test-batch gaps rather than dead reach.\n\n"
        "STRICT RULES:\n"
        "1. NEXT VIDEO IDEA: Recommend a topic that is NOT in the 'Already covered' list below and fits the same niche as the channel's "
        "best-performing videos. Ground the pick in the channel learnings when they exist (which angles, layouts, and formats earned the most views). "
        "Explain concretely WHAT story hook to open with and WHY its pacing/structure improves on the current video's real metrics (Stayed %, AVD, likes, comments).\n"
        "2. RETENTION DROPS: When retention drops are listed, name the beat and give a specific fix for that moment (shorter line, earlier payoff, stronger visual change).\n"
        "3. NO EM DASHES: NEVER use em dashes or en dashes anywhere in your output. Use commas, periods, or simple hyphens (-) only.\n"
        "4. TITLE NOTE: If the tracker label is a short internal label (like one word), do NOT assume it is the real public YouTube title.\n"
        "5. TIME ZONE: The audience and creator are in India. Express EVERY clock time and date in IST (India Standard Time, UTC+5:30), "
        "e.g. 'Upload at 7:30 PM IST tomorrow'. NEVER write UTC or GMT times.\n\n"
        f"Video: {video['title']} ({video['format_type']})\n"
        f"Published: {fmt_ist(video['published_at'])} ({metrics['hours_since_publish']}h ago)\n"
        f"Current time: {fmt_ist(_utc_now())}\n"
        f"Peak velocity: {metrics['peak_vph']} views/hr | Latest velocity: {metrics['latest_vph']} views/hr | Decay from peak: {metrics['velocity_decay_pct']}%\n"
        f"Engagement rate: {metrics['engagement_rate_pct']}% | Computed phase: {metrics['phase_label']}\n"
        f"{retention_line}\n\n"
        "Deduplicated snapshots:\n" + ("\n".join(recent_lines) if recent_lines else "None") + "\n\n"
        + ("Retention drops mapped to beats:\n" + "\n".join(drop_lines) + "\n\n" if drop_lines else "")
        + "Recent channel history:\n" + ("\n".join(cadence_lines) if cadence_lines else "Only this video tracked") + "\n\n"
        + ("Channel learnings (real tracked data):\n" + learnings.strip() + "\n\n" if learnings.strip() else "")
        + "Already covered (do not repeat):\n" + ("\n".join(f"- {t}" for t in covered) if covered else "- (nothing yet)") + "\n\n"
        "Respond with ONLY a single fenced ```json block matching this exact schema:\n"
        "```json\n"
        "{\n"
        '  "verdict": "WAIT or PREPARE_NEXT or UPLOAD_NOW",\n'
        '  "next_upload_window": "Concrete timing, e.g. Upload in 6-8 hours, or Wait until +4h snapshot",\n'
        '  "reach_status": "1-2 sentence diagnosis of whether reach is in early testing, rising, steady, slowing, or stopped",\n'
        '  "summary": "2-3 sentence honest read using the actual views, engagement, Stayed %, and AVD numbers",\n'
        '  "strengths": ["Up to 3 specific positives grounded in the numbers"],\n'
        '  "improvements": ["Up to 3 concrete structural fixes for the next video (hook, retention, comment CTA, pacing)"],\n'
        '  "retention_fixes": ["One fix per listed retention drop, naming the beat (empty list if none listed)"],\n'
        '  "next_video_angle": "2-3 sentences pitching a topic NOT already covered, with the exact opening hook and why it should beat this video\'s metrics",\n'
        '  "confidence": "low or medium or high (based on age and number of spaced snapshots)"\n'
        "}\n"
        "```"
    )


def save_analytics_report(
    video_id: int,
    report: dict[str, Any],
    backend: str,
    model: str,
) -> dict[str, Any]:
    report = utc_text_to_ist(_no_em_dash(report))
    verdict = str(report.get("verdict") or "WAIT").upper()
    if verdict not in ("WAIT", "PREPARE_NEXT", "UPLOAD_NOW"):
        verdict = "PREPARE_NEXT"
    report["verdict"] = verdict
    window = str(report.get("next_upload_window") or "Review after next snapshot").strip()
    now = _utc_now()
    with open_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO after_video_reports (video_id, verdict, next_upload_window, report_json, backend, model, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (video_id, verdict, window, json.dumps(report), backend, model, now),
        )
        conn.commit()
        rep_id = cur.lastrowid
    return {
        "id": rep_id,
        "video_id": video_id,
        "verdict": verdict,
        "next_upload_window": window,
        "report": report,
        "backend": backend,
        "model": model,
        "created_at": now,
    }


def get_tracked_video_detail(video_id: int) -> dict[str, Any]:
    with open_db() as conn:
        row = conn.execute("SELECT * FROM after_video_videos WHERE id = ?", (video_id,)).fetchone()
        if not row:
            raise ValueError("Tracked video not found.")
        video = dict(row)
        snaps = [
            dict(r) for r in conn.execute(
                "SELECT * FROM after_video_snapshots WHERE video_id = ? ORDER BY recorded_at ASC",
                (video_id,),
            ).fetchall()
        ]
        rep_row = conn.execute(
            "SELECT * FROM after_video_reports WHERE video_id = ? ORDER BY id DESC LIMIT 1",
            (video_id,),
        ).fetchone()
        ret_row = conn.execute(
            "SELECT * FROM after_video_retention WHERE video_id = ? ORDER BY id DESC LIMIT 1",
            (video_id,),
        ).fetchone()
    video["metrics"] = compute_reach_metrics(video, snaps)
    video["latest_report"] = (
        {
            "id": rep_row["id"],
            "verdict": rep_row["verdict"],
            "next_upload_window": utc_text_to_ist(rep_row["next_upload_window"]),
            "report": utc_text_to_ist(json.loads(rep_row["report_json"])),
            "backend": rep_row["backend"],
            "model": rep_row["model"],
            "created_at": rep_row["created_at"],
        }
        if rep_row else None
    )
    video["retention"] = (
        {"id": ret_row["id"], "points": json.loads(ret_row["points_json"]), "source": ret_row["source"], "created_at": ret_row["created_at"]}
        if ret_row else None
    )
    return video


def save_retention(video_id: int, points: list[tuple[float, float]], source: str = "manual") -> dict[str, Any]:
    now = _utc_now()
    with open_db() as conn:
        if not conn.execute("SELECT id FROM after_video_videos WHERE id = ?", (video_id,)).fetchone():
            raise ValueError("Tracked video not found.")
        cur = conn.execute(
            "INSERT INTO after_video_retention (video_id, points_json, source, created_at) VALUES (?, ?, ?, ?)",
            (video_id, json.dumps([[round(t, 2), round(v, 2)] for t, v in points]), source, now),
        )
        conn.commit()
        return {"id": cur.lastrowid, "video_id": video_id, "created_at": now}


def list_tracked_videos() -> list[dict[str, Any]]:
    with open_db() as conn:
        ids = [r["id"] for r in conn.execute("SELECT id FROM after_video_videos ORDER BY published_at DESC, id DESC").fetchall()]
    return [get_tracked_video_detail(int(i)) for i in ids]


def get_after_video_state() -> dict[str, Any]:
    with open_db() as conn:
        thumb_rows = conn.execute("SELECT * FROM after_video_thumbnails ORDER BY id DESC LIMIT 12").fetchall()
        seo_rows = conn.execute("SELECT * FROM after_video_seo ORDER BY id DESC LIMIT 12").fetchall()
    return {
        "presets": list(THUMBNAIL_PRESETS.values()),
        "thumbnails": [_thumb_row(r) for r in thumb_rows],
        "seo_packs": [_seo_row(r) for r in seo_rows],
        "videos": list_tracked_videos(),
        "brand_logo_ready": BRAND_LOGO_PATH.is_file(),
        "variant_usage": thumbnail_variant_usage(),
        "variants": [{"key": k, "label": lbl} for k, lbl in THUMBNAIL_VARIANTS],
    }
