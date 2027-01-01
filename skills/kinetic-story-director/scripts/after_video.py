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
from datetime import datetime, timezone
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
    "margin_files": {
        "id": "margin_files",
        "name": "The Margin Files",
        "bg_top": "#12141A",
        "bg_bottom": "#08090C",
        "accent": "#C5A059",
        "accent_soft": "#3D311A",
        "text": "#F2EDE4",
        "muted": "#A39C8E",
        "badge_bg": "#1B1E26",
        "grid_color": (197, 160, 89, 18),
        "font_kind": "serif",
        "default_tag": "THE MARGIN FILES",
    },
    "doc_contrast": {
        "id": "doc_contrast",
        "name": "High-Contrast Documentary",
        "bg_top": "#0E1726",
        "bg_bottom": "#070B12",
        "accent": "#F59E0B",
        "accent_soft": "#4A3007",
        "text": "#F8FAFC",
        "muted": "#94A3B8",
        "badge_bg": "#172338",
        "grid_color": (245, 158, 11, 20),
        "font_kind": "sans",
        "default_tag": "DOCUMENTARY",
    },
    "editorial_light": {
        "id": "editorial_light",
        "name": "Editorial Paper",
        "bg_top": "#F4F1EA",
        "bg_bottom": "#E4DDD0",
        "accent": "#B91C1C",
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
        "accent_soft": "#0D3A54",
        "text": "#E2E8F0",
        "muted": "#7C93AD",
        "badge_bg": "#102235",
        "grid_color": (56, 189, 248, 22),
        "font_kind": "mono",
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
        conn.execute("PRAGMA foreign_keys = ON")
        conn.commit()
        yield conn
    finally:
        conn.close()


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
    if kind == "serif":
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
    """Apply cinematic documentary color grading to a backdrop photo."""
    img = photo.convert("RGB")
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


def _crop_cover(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    pw, ph = img.size
    target_ratio = target_w / max(1, target_h)
    src_ratio = pw / max(1, ph)
    if src_ratio > target_ratio:
        new_w = int(ph * target_ratio)
        left = (pw - new_w) // 2
        img = img.crop((left, 0, left + new_w, ph))
    else:
        new_h = int(pw / target_ratio)
        top_y = max(0, int((ph - new_h) * 0.32))  # slightly favor upper-middle subjects/faces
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


def _paste_brand_logo(canvas: Image.Image, x: int, y: int, box_size: int) -> None:
    if not BRAND_LOGO_PATH.is_file():
        return
    try:
        logo = Image.open(BRAND_LOGO_PATH).convert("RGBA")
        logo.thumbnail((box_size, box_size), Image.Resampling.LANCZOS)
        canvas.alpha_composite(logo, (x, y))
    except Exception:
        pass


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


def render_thumbnail_variants(
    *,
    headline: str,
    subline: str = "",
    badge: str = "",
    accent_word: str = "",
    stat_callout: str = "",
    preset_id: str = "margin_files",
    aspect_ratio: str = "9:16",
    bg_path: Path | None = None,
    include_logo: bool = True,
    photo_grade: str = "noir",
    scrim_strength: float = 0.58,
) -> list[dict[str, str]]:
    ensure_dirs()
    preset = THUMBNAIL_PRESETS.get(preset_id) or THUMBNAIL_PRESETS["margin_files"]
    ratio = "16:9" if aspect_ratio == "16:9" else "9:16"
    size = (1280, 720) if ratio == "16:9" else (1080, 1920)
    w, h = size
    is_vert = ratio == "9:16"

    text_rgb = _hex_rgb(preset["text"])
    accent_rgb = _hex_rgb(preset["accent"])
    muted_rgb = _hex_rgb(preset["muted"])
    badge_bg_rgb = _hex_rgb(preset["badge_bg"])
    fk = preset["font_kind"]

    clean_headline = (headline or "THE UNTOLD STORY").strip().upper()
    clean_sub = (subline or "").strip()
    clean_badge = (badge or preset["default_tag"]).strip().upper()[:28]
    clean_stat = (stat_callout or "").strip().upper()[:24]

    if not accent_word:
        tokens = [t for t in re.findall(r"[A-Za-z0-9₹$%]+", clean_headline) if len(t) >= 3]
        accent_word = tokens[-1] if tokens else ""

    batch_id = uuid.uuid4().hex[:8]
    variants = [
        ("hero", "A · Editorial Cover"),
        ("dossier", "B · Dossier Frame"),
        ("impact", "C · Bold Highlight"),
    ]
    out: list[dict[str, str]] = []
    has_photo = bool(bg_path and bg_path.is_file())

    for v_idx, (v_key, v_label) in enumerate(variants):
        pad_x = int(w * 0.08)
        max_tw = w - pad_x * 2

        if v_key == "hero":
            # Full-bleed moody magazine cover
            canvas = _draw_bg_canvas(
                size=size, preset=preset, bg_path=bg_path,
                seed=11 + v_idx * 17, with_chart=True,
                photo_grade=photo_grade, scrim_strength=scrim_strength,
            )
            draw = ImageDraw.Draw(canvas)
            m = int(min(w, h) * 0.045)
            _draw_corner_brackets(draw, (m, m, w - m, h - m), int(min(w, h) * 0.055), max(3, int(min(w, h) * 0.0045)), (*accent_rgb, 215))

            start_head = int(w * (0.116 if is_vert else 0.084))
            font_head, lines, head_size = _fit_headline_font(draw, clean_headline, fk, start_head, int(max_tw * 0.96), 4 if is_vert else 3)
            font_badge = _load_font("sans", int(w * (0.028 if is_vert else 0.019)), bold=True)
            font_sub = _load_font("sans", int(w * (0.036 if is_vert else 0.024)), bold=False)

            lh = int(head_size * 1.16)
            start_y = int(h * (0.50 if has_photo else 0.44) - (len(lines) * lh) / 2)

            b_bb = draw.textbbox((0, 0), clean_badge, font=font_badge)
            bh = (b_bb[3] - b_bb[1]) + 24
            _draw_pill_text(
                draw, clean_badge, font_badge, 0, start_y - bh - int(h * 0.035),
                pad_x=24, pad_y=12,
                fill_bg=(*badge_bg_rgb, 240), fill_fg=(*accent_rgb, 255),
                outline=(*accent_rgb, 220), outline_w=2, radius=6, center_x_in=w,
            )

            end_y = _draw_accented_lines(
                draw, lines, pad_x, start_y, font_head, lh,
                text_rgb, accent_rgb, accent_word, center=True, canvas_w=w,
            )
            rw = int(w * 0.24)
            ry = end_y + int(h * 0.028)
            draw.rectangle(((w - rw) // 2, ry, (w + rw) // 2, ry + max(4, int(h * 0.004))), fill=(*accent_rgb, 255))

            if clean_sub:
                sub_lines = _wrap_text(draw, clean_sub, font_sub, int(max_tw * 0.88), max_lines=2)
                sy = ry + int(h * 0.028)
                for sl in sub_lines:
                    sbb = draw.textbbox((0, 0), sl, font=font_sub)
                    sx = (w - (sbb[2] - sbb[0])) // 2
                    draw.text((sx + 2, sy + 2), sl, font=font_sub, fill=(0, 0, 0, 140))
                    draw.text((sx, sy), sl, font=font_sub, fill=(*text_rgb, 220))
                    sy += int(font_sub.size * 1.32)

        elif v_key == "dossier":
            # Investigative magazine split: framed archival photo plate + dark editorial headline bay
            canvas = _draw_bg_canvas(
                size=size, preset=preset, bg_path=None,
                seed=29, with_chart=False,
            )
            draw = ImageDraw.Draw(canvas)
            font_mono = _load_font("mono", int(w * (0.025 if is_vert else 0.016)), bold=True)
            font_stat = _load_font("sans", int(w * (0.068 if is_vert else 0.048)), bold=True)
            font_sub = _load_font("sans", int(w * (0.033 if is_vert else 0.022)), bold=False)

            if is_vert:
                # Top archival photo window
                fw0, fy0 = pad_x, int(h * 0.105)
                fw1, fy1 = w - pad_x, int(h * 0.505)
                text_top = fy1 + int(h * 0.055)
                text_x, text_w = pad_x, max_tw
                start_head = int(w * 0.106)
            else:
                # Side-by-side documentary magazine split on 16:9
                fw0, fy0 = int(w * 0.52), int(h * 0.12)
                fw1, fy1 = w - int(w * 0.055), h - int(h * 0.14)
                text_top = int(h * 0.24)
                text_x, text_w = int(w * 0.065), int(w * 0.42)
                start_head = int(w * 0.064)

            # Top dossier header label
            draw.text((fw0, fy0 - int(font_mono.size * 1.8)), f"ARCHIVE // {clean_badge}", font=font_mono, fill=(*accent_rgb, 240))

            # Render framed photo or graphic plate inside window
            win_w, win_h = max(100, fw1 - fw0), max(100, fy1 - fy0)
            if has_photo and bg_path is not None:
                plate = _grade_photo(_crop_cover(Image.open(bg_path), win_w, win_h), preset, grade=photo_grade).convert("RGBA")
            else:
                plate = _draw_bg_canvas((win_w, win_h), preset, bg_path=None, seed=99, with_chart=True)
            canvas.alpha_composite(plate, (fw0, fy0))
            draw.rectangle((fw0, fy0, fw1, fy1), outline=(*accent_rgb, 225), width=3)
            _draw_corner_brackets(draw, (fw0 - 12, fy0 - 12, fw1 + 12, fy1 + 12), 28, 4, (*accent_rgb, 240))

            # Stamp overlapping top-right corner of the archival frame
            if clean_stat:
                sbb = draw.textbbox((0, 0), clean_stat, font=font_stat)
                sw = (sbb[2] - sbb[0]) + 46
                _draw_pill_text(
                    draw, clean_stat, font_stat, fw1 - sw - 14, fy0 - int((sbb[3] - sbb[1]) * 0.42),
                    pad_x=23, pad_y=12,
                    fill_bg=(*accent_rgb, 255), fill_fg=(11, 13, 18, 255),
                    radius=6,
                )

            font_head, lines, head_size = _fit_headline_font(draw, clean_headline, fk, start_head, text_w, 4 if is_vert else 3)
            lh = int(head_size * 1.15)
            bar_w = max(8, int(w * 0.010))
            draw.rectangle((text_x, text_top + 6, text_x + bar_w, text_top + len(lines) * lh - 6), fill=(*accent_rgb, 255))
            end_y = _draw_accented_lines(
                draw, lines, text_x + bar_w + 22, text_top, font_head, lh,
                text_rgb, accent_rgb, accent_word, center=False, canvas_w=w,
            )
            if clean_sub:
                sub_lines = _wrap_text(draw, clean_sub, font_sub, text_w - 20, max_lines=2)
                sy = end_y + int(h * 0.028)
                for sl in sub_lines:
                    draw.text((text_x + bar_w + 22, sy), sl, font=font_sub, fill=(*muted_rgb, 255))
                    sy += int(font_sub.size * 1.32)

        else:
            # High-CTR Bold Highlight Poster: accent highlight block directly behind key word
            canvas = _draw_bg_canvas(
                size=size, preset=preset, bg_path=bg_path,
                seed=73, with_chart=True,
                photo_grade="bw" if has_photo and photo_grade == "noir" else photo_grade,
                scrim_strength=max(0.45, scrim_strength),
            )
            draw = ImageDraw.Draw(canvas)
            band_h = max(12, int(h * 0.014))
            draw.rectangle((0, 0, w, band_h), fill=(*accent_rgb, 255))
            draw.rectangle((0, h - band_h, w, h), fill=(*accent_rgb, 255))

            font_badge = _load_font("sans", int(w * (0.028 if is_vert else 0.019)), bold=True)
            font_stat = _load_font("mono", int(w * (0.044 if is_vert else 0.028)), bold=True)
            font_sub = _load_font("sans", int(w * (0.036 if is_vert else 0.024)), bold=True)

            start_head = int(w * (0.114 if is_vert else 0.082))
            font_head, lines, head_size = _fit_headline_font(draw, clean_headline, "sans", start_head, int(max_tw * 0.94), 4 if is_vert else 3)
            lh = int(head_size * 1.24)
            start_y = int(h * (0.48 if is_vert else 0.45) - (len(lines) * lh) / 2)

            y_top = start_y - int(h * 0.085)
            _, _, bx1, _ = _draw_pill_text(
                draw, clean_badge, font_badge, pad_x, y_top,
                pad_x=22, pad_y=11,
                fill_bg=(*accent_rgb, 255), fill_fg=(11, 13, 18, 255),
                radius=4,
            )
            if clean_stat:
                _draw_pill_text(
                    draw, clean_stat, font_stat, bx1 + 16, y_top - 4,
                    pad_x=20, pad_y=8,
                    fill_bg=(14, 16, 22, 235), fill_fg=(*text_rgb, 255),
                    outline=(*accent_rgb, 220), outline_w=2, radius=4,
                )

            end_y = _draw_accented_lines(
                draw, lines, pad_x, start_y, font_head, lh,
                text_rgb, accent_rgb, accent_word, center=False, canvas_w=w,
                highlight_block=True,
            )
            if clean_sub:
                sub_lines = _wrap_text(draw, clean_sub, font_sub, max_tw, max_lines=2)
                sy = end_y + int(h * 0.032)
                for sl in sub_lines:
                    draw.text((pad_x + 2, sy + 2), sl, font=font_sub, fill=(0, 0, 0, 150))
                    draw.text((pad_x, sy), sl, font=font_sub, fill=(*text_rgb, 235))
                    sy += int(font_sub.size * 1.32)

        if include_logo:
            lsize = int(min(w, h) * 0.115)
            # Keep bottom-left logo placement on 16:9 dossier so it never grazes the framed photo edge
            logo_x = int(w * 0.065) if (v_key == "dossier" and not is_vert) else (w - lsize - int(w * 0.06))
            _paste_brand_logo(canvas, logo_x, h - lsize - int(h * 0.048), lsize)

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
) -> dict[str, Any]:
    now = _utc_now()
    with open_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO after_video_thumbnails (
                headline, subline, badge, accent_word, stat_callout,
                preset_id, aspect_ratio, image_prompt, files_json, script_excerpt, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                headline, subline, badge, accent_word, stat_callout,
                preset_id, aspect_ratio, image_prompt, json.dumps(files),
                (script or "")[:240], now,
            ),
        )
        conn.commit()
        rec_id = cur.lastrowid
    return {
        "id": rec_id,
        "headline": headline,
        "subline": subline,
        "badge": badge,
        "accent_word": accent_word,
        "stat_callout": stat_callout,
        "preset_id": preset_id,
        "aspect_ratio": aspect_ratio,
        "image_prompt": image_prompt,
        "files": files,
        "script_excerpt": (script or "")[:240],
        "created_at": now,
    }


def search_archival_images(query: str, limit: int = 6) -> list[dict[str, str]]:
    """Search free licensed archival/editorial photos via Wikipedia API (zero API key required)."""
    q = (query or "").strip()
    if not q:
        raise ValueError("Enter a search term (e.g. 'Samsung headquarters' or 'Lee Byung-chull').")
    headers = {"User-Agent": "OmniAnimateStudio/1.0 (local documentary thumbnail studio)"}
    resp = requests.get(
        "https://en.wikipedia.org/w/api.php",
        params={
            "action": "query",
            "generator": "search",
            "gsrsearch": q,
            "gsrlimit": max(6, min(14, limit * 2)),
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
        raise ValueError(f"Wikipedia image search error {resp.status_code}")
    pages = ((resp.json() or {}).get("query") or {}).get("pages") or {}
    results: list[dict[str, str]] = []
    seen: set[str] = set()
    for page in sorted(pages.values(), key=lambda x: x.get("index", 999)):
        thumb = (page.get("thumbnail") or {}).get("source") or ""
        orig = (page.get("original") or {}).get("source") or ""
        if not thumb or thumb.lower().endswith(".svg") or orig.lower().endswith(".svg"):
            continue
        if thumb in seen:
            continue
        seen.add(thumb)
        results.append({
            "title": str(page.get("title") or "Untitled"),
            "thumb_url": thumb,
            "image_url": thumb,
            "source_url": str(page.get("fullurl") or ""),
            "license": "Wikimedia / Wikipedia (verify attribution)",
        })
        if len(results) >= limit:
            break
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


def build_thumbnail_concept_prompt(script: str, channel_name: str, aspect_ratio: str, style_name: str) -> str:
    return (
        "You are a senior YouTube thumbnail creative director. "
        "Analyze the video script and design a high-CTR, non-clickbait thumbnail concept.\n"
        f"Channel: {channel_name or 'The Margin Files'}\n"
        f"Aspect ratio: {aspect_ratio}\n"
        f"Visual style preset: {style_name}\n\n"
        "Respond with ONLY a single fenced ```json block matching this exact schema (no extra commentary):\n"
        "```json\n"
        "{\n"
        '  "headline": "2 to 5 punchy words MAX (UPPERCASE)",\n'
        '  "subline": "Short 5 to 9 word curiosity line",\n'
        '  "badge": "1 to 3 word editorial kicker (e.g. CASE STUDY, UNTOLD STORY)",\n'
        '  "accent_word": "Single key word from headline to highlight",\n'
        '  "stat_callout": "Optional dramatic fact/year/number from the script (e.g. 1938 or $10B) or empty string",\n'
        '  "photo_query": "2 to 3 English words to search Wikipedia/Wikimedia for a real archival photo (e.g. Samsung headquarters, Amul dairy, Nokia 3310)",\n'
        '  "visual_direction": "1-2 sentences describing composition and visual focal point",\n'
        '  "image_prompt": "Detailed photorealistic editorial prompt (no text overlays) for generating a backdrop photo if desired"\n'
        "}\n"
        "```\n\n"
        f"Script:\n{script.strip()[:6000]}"
    )


BANNED_HASHTAGS = {
    "shorts", "short", "ytshorts", "youtubeshorts", "viral", "viralshorts",
    "trending", "fyp", "foryou", "foryoupage", "explore", "reels", "subscribe",
    "hinglish", "hindi", "english", "video", "youtube", "facts",
}


def build_seo_prompt(script: str, channel_name: str, language: str, format_type: str) -> str:
    fmt_label = "YouTube Short (9:16 vertical, <= 180s)" if format_type == "short" else "YouTube Long-form Video (16:9)"
    lang_clean = (language or "Hinglish").strip()
    script_rule = (
        "STRICT SCRIPT RULE: Output Roman-script Hinglish / English ONLY. "
        "NEVER mix Devanagari characters (like हुई, कि, है) into Roman sentences."
        if lang_clean.lower() == "hinglish"
        else f"STRICT SCRIPT RULE: Write consistently in {lang_clean} without randomly switching writing scripts."
    )
    return (
        "You are a senior YouTube packaging & growth strategist (following Paddy Galloway / modern YouTube Studio best practices).\n"
        "Generate an industry-ready, upload-ready YouTube metadata pack strictly grounded in the script. "
        "NEVER invent statistics, dates, or claims missing from the script. Avoid clickbait and spam.\n\n"
        f"Channel: {channel_name or 'The Margin Files'}\n"
        f"Primary language: {lang_clean}\n"
        f"Format: {fmt_label}\n\n"
        "CRITICAL MODERN YOUTUBE RULES:\n"
        "1. NO JUNK HASHTAGS: NEVER use #Shorts, #YTShorts, #viral, #trending, #fyp, #Hinglish, #Hindi, #English, or #explore. "
        "YouTube auto-classifies vertical videos as Shorts — generic hashtags dilute entity targeting and waste top clickable slots. "
        "Give EXACTLY 3 to 4 laser-targeted entity/niche hashtags (e.g. #Samsung #BusinessCaseStudy #TheMarginFiles).\n"
        "2. FRONT-LOAD TITLES: Place the primary brand/topic keyword in the FIRST 35 characters of every title so mobile viewers see it before truncation. "
        "Target 42–60 chars max per title. Prefer bilingual/English-anchored searchable framing when the audience searches in English (e.g. 'Samsung Used to Sell Noodles?! (1938)').\n"
        "3. ABOVE-THE-FOLD DESCRIPTION: Do NOT just paste the opening sentence of the script word-for-word. "
        "Lines 1–2 (first ~140 chars) must combine the primary keyword + key entities + a sharp curiosity summary.\n"
        "4. TAG BUDGET: Fill 380–480 characters (out of 500 max) with real searchable phrases, founder/brand names, transliteration variants, and niche queries (e.g. 'how samsung started', 'samsung business story', 'brand origin documentary').\n"
        "5. PINNED COMMENT: Give a sharp insight or binary/3-choice question naming real next companies/topics (beats generic 'did you know?').\n"
        "6. PLAYLIST: Name an editorial series playlist (e.g. 'Company Origin Stories'), not generic clickbait.\n"
        f"7. {script_rule}\n\n"
        "Respond with ONLY a single fenced ```json block matching this exact schema:\n"
        "```json\n"
        "{\n"
        '  "primary_keyword": "Main entity/search phrase (2-4 words)",\n'
        '  "secondary_entities": ["Entity 1", "Entity 2", "Year or product"],\n'
        '  "title_options": [\n'
        '    {"title": "Option 1 (42-60 chars, keyword front-loaded)", "angle": "Shock Contrast"},\n'
        '    {"title": "Option 2", "angle": "Search / How-To"},\n'
        '    {"title": "Option 3", "angle": "Curiosity Gap"},\n'
        '    {"title": "Option 4", "angle": "Number / Year Hook"},\n'
        '    {"title": "Option 5", "angle": "Bilingual Hook"}\n'
        "  ],\n"
        '  "titles": ["same 5 titles as strings"],\n'
        '  "recommended_title": "Best title from title_options (keyword in first 35 chars)",\n'
        '  "recommended_reason": "1 sharp sentence on CTR + search intent",\n'
        '  "description": "Search-optimized first 2 lines, concise bullet takeaways strictly from script, subtle follow CTA, and ONLY the 3-4 niche hashtags at the very end",\n'
        '  "hashtags": ["#EntityTag", "#NicheTag", "#ChannelTag"],\n'
        '  "tags": ["high-intent query 1", "query 2", "... aim for ~380-480 chars total"],\n'
        '  "pinned_comment": "Sharp insight + 2-3 choice question for viewers",\n'
        '  "category": "Exact YouTube category (e.g. Education, News & Politics, Science & Technology)",\n'
        '  "language": "Hindi (closest YouTube Studio option for Hinglish) or English",\n'
        '  "playlist_suggestion": "Editorial series name",\n'
        '  "made_for_kids": false,\n'
        '  "altered_content_note": "Honest Yes/No guidance for YouTube Studio altered/synthetic content checkbox",\n'
        '  "best_upload_time_ist": "Suggested IST upload window + audience reasoning",\n'
        '  "cover_text": "2 to 4 word thumbnail/cover hook complementing (not repeating) the title",\n'
        '  "hook_note": "1-sentence packaging check on whether the first spoken line pairs cleanly with the title"\n'
        "}\n"
        "```\n\n"
        f"Script:\n{script.strip()[:8000]}"
    )


def _compute_seo_audit(pack: dict[str, Any], language: str, removed_junk_tags: list[str]) -> dict[str, Any]:
    rec_title = str(pack.get("recommended_title") or "").strip()
    primary_kw = str(pack.get("primary_keyword") or "").strip().lower()
    desc = str(pack.get("description") or "").strip()
    hashtags = pack.get("hashtags") or []
    tags_len = int(pack.get("tags_char_count") or 0)

    # Check whether primary keyword token appears in the first 35 chars of the title
    kw_tokens = [t for t in re.findall(r"[a-z0-9]+", primary_kw) if len(t) >= 3]
    head_35 = rec_title[:35].lower()
    frontloaded = any(t in head_35 for t in kw_tokens) if kw_tokens else True

    # Check for leaked Devanagari inside Roman Hinglish
    leaked_deva = False
    if (language or "").lower() == "hinglish":
        leaked_deva = bool(re.search(r"[\u0900-\u097f]", f"{rec_title} {desc} {pack.get('pinned_comment', '')}"))

    checks = [
        {"label": "Title length (38–62 chars)", "ok": 35 <= len(rec_title) <= 65, "detail": f"{len(rec_title)} chars"},
        {"label": "Keyword in first 35 chars", "ok": frontloaded, "detail": primary_kw or "—"},
        {"label": "Zero spam hashtags (#Shorts/#viral)", "ok": len(removed_junk_tags) == 0 and 2 <= len(hashtags) <= 5, "detail": f"{len(hashtags)} focused tags" + (f" (removed {', '.join(removed_junk_tags)})" if removed_junk_tags else "")},
        {"label": "Consistent writing script", "ok": not leaked_deva, "detail": "Clean Roman Hinglish" if not leaked_deva else "Found stray Devanagari chars"},
        {"label": "Tag budget utilized", "ok": tags_len >= 280, "detail": f"{tags_len}/500 chars"},
    ]
    score = int(round(sum(1 for c in checks if c["ok"]) / len(checks) * 100))
    return {"score": score, "checks": checks}


def save_seo_pack(
    *,
    pack: dict[str, Any],
    channel_name: str,
    language: str,
    format_type: str,
    script: str,
    backend: str,
    model: str,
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
    # Remove trailing hashtag line if it drifted and normalize cleanly
    desc = re.sub(r"[ \t]+\n", "\n", desc).strip()
    if pack["hashtags"]:
        # Ensure clean hashtag footer matches filtered hashtags
        lines = [ln for ln in desc.splitlines() if not (ln.strip() and all(w.startswith("#") for w in ln.strip().split()))]
        desc = "\n".join(lines).rstrip() + "\n\n" + " ".join(pack["hashtags"])
    pack["description"] = desc

    # Normalize title_options <-> titles
    raw_opts = pack.get("title_options")
    if isinstance(raw_opts, list) and raw_opts and isinstance(raw_opts[0], dict):
        pack["titles"] = [str(o.get("title") or "").strip() for o in raw_opts if o.get("title")]
    else:
        titles_list = [str(t).strip() for t in (pack.get("titles") or []) if str(t).strip()]
        pack["titles"] = titles_list
        pack["title_options"] = [{"title": t, "angle": "Option"} for t in titles_list]

    # Enforce 500-char YouTube tag limit cleanly
    raw_tags = pack.get("tags") or []
    if isinstance(raw_tags, str):
        raw_tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
    clean_tags: list[str] = []
    used = 0
    for t in raw_tags:
        s = str(t).strip()
        if not s:
            continue
        add_len = len(s) + (2 if clean_tags else 0)
        if used + add_len <= 495:
            clean_tags.append(s)
            used += add_len
    pack["tags"] = clean_tags
    pack["tags_csv"] = ", ".join(clean_tags)
    pack["tags_char_count"] = len(pack["tags_csv"])
    pack["seo_audit"] = _compute_seo_audit(pack, language, removed_junk)

    rec_title = str(pack.get("recommended_title") or (pack.get("titles") or ["Untitled"])[0]).strip()
    now = _utc_now()
    with open_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO after_video_seo (
                recommended_title, channel_name, language, format_type,
                script_excerpt, pack_json, backend, model, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rec_title, channel_name, language, format_type,
                (script or "")[:240], json.dumps(pack), backend, model, now,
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
        "pack": pack,
        "backend": backend,
        "model": model,
        "created_at": now,
    }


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
    if not api_key:
        raise ValueError("Configure a free YouTube Data API v3 key in API Settings to auto-sync live stats.")
    if not video_id:
        raise ValueError("This video does not have a valid YouTube Video ID or URL.")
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
    }


def add_tracked_video(
    *,
    title: str,
    youtube_url_or_id: str = "",
    format_type: str = "short",
    published_at: str = "",
    notes: str = "",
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
    return get_tracked_video_detail(int(vid))


def delete_tracked_video(video_id: int) -> bool:
    with open_db() as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        cur = conn.execute("DELETE FROM after_video_videos WHERE id = ?", (video_id,))
        conn.commit()
        return cur.rowcount > 0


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
    with open_db() as conn:
        row = conn.execute("SELECT id FROM after_video_videos WHERE id = ?", (video_id,)).fetchone()
        if not row:
            raise ValueError("Tracked video not found.")
        cur = conn.execute(
            """
            INSERT INTO after_video_snapshots (
                video_id, recorded_at, views, likes, comments, shares,
                impressions, ctr_pct, avg_view_duration_sec, stayed_to_watch_pct,
                subs_gained, source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                video_id, rec, max(0, int(views)), max(0, int(likes)), max(0, int(comments)),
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

    prev_dt = pub_dt
    prev_views = 0
    vphs: list[float] = []

    for s in ordered:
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

    latest = ordered[-1]
    latest_views = int(latest["views"])
    peak_vph = max(vphs) if vphs else 0.0
    latest_vph = vphs[-1] if vphs else 0.0
    avg_vph = latest_views / hours_since_pub
    decay_pct = ((peak_vph - latest_vph) / peak_vph * 100.0) if peak_vph > 0 else 0.0
    eng_rate = ((int(latest["likes"]) + int(latest["comments"]) + int(latest["shares"] or 0)) / latest_views * 100.0) if latest_views > 0 else 0.0

    # Reach plateau detection grounded in real velocity decay
    if len(ordered) == 1 and hours_since_pub < 6:
        phase, label = "insufficient_data", "Need 1 more snapshot"
        verdict = "WAIT"
        window = "Log another snapshot in 4–6 hours to measure velocity"
    elif peak_vph > 0 and latest_vph <= max(5.0, peak_vph * 0.15) and hours_since_pub >= 6:
        phase, label = "plateaued", "Reach Stopped / Plateaued"
        verdict = "UPLOAD_NOW"
        window = "Ready now — reach dropped sharply from peak velocity"
    elif len(vphs) >= 2 and latest_vph >= peak_vph * 0.85 and latest_vph > 10:
        phase, label = "rising", "Rising / Active Push"
        verdict = "WAIT"
        window = "Wait 18–24 hours — video is still getting active push"
    elif decay_pct >= 50.0:
        phase, label = "slowing", "Slowing Down"
        verdict = "PREPARE_NEXT"
        window = "Prepare next video — upload in 4–8 hours if velocity stays low"
    else:
        phase, label = "steady", "Steady Growth"
        verdict = "WAIT"
        window = "Wait 10–16 hours — check again after next snapshot"

    return {
        "phase": phase,
        "phase_label": label,
        "hours_since_publish": round(hours_since_pub, 1),
        "snapshot_count": len(ordered),
        "latest_views": latest_views,
        "latest_likes": int(latest["likes"]),
        "latest_comments": int(latest["comments"]),
        "latest_ctr_pct": latest["ctr_pct"],
        "latest_stayed_to_watch_pct": latest["stayed_to_watch_pct"],
        "latest_avg_view_duration_sec": latest["avg_view_duration_sec"],
        "peak_vph": round(peak_vph, 1),
        "latest_vph": round(latest_vph, 1),
        "avg_vph": round(avg_vph, 1),
        "velocity_decay_pct": round(decay_pct, 1),
        "engagement_rate_pct": round(eng_rate, 2),
        "baseline_verdict": verdict,
        "baseline_next_upload": window,
        "series": series,
    }


def build_analytics_prompt(video: dict[str, Any], metrics: dict[str, Any], channel_videos: list[dict[str, Any]]) -> str:
    compact_series = metrics.get("series") or []
    recent_lines = [
        f"- +{s['hours_from_pub']}h: {s['views']} views (Δ{s['delta_views']}, {s['vph']} views/hr), "
        f"{s['likes']} likes, {s['comments']} comments"
        + (f", CTR {s['ctr_pct']}%" if s.get("ctr_pct") is not None else "")
        + (f", Stayed {s['stayed_to_watch_pct']}%" if s.get("stayed_to_watch_pct") is not None else "")
        + (f", AVD {s['avg_view_duration_sec']}s" if s.get("avg_view_duration_sec") is not None else "")
        for s in compact_series[-12:]
    ]
    cadence_lines = [
        f"- {v['title']} ({v['format_type']}, pub {v['published_at'][:16]}): {v['metrics']['latest_views']} views, phase={v['metrics']['phase']}"
        for v in channel_videos[:6]
    ]
    return (
        "You are an analytical YouTube growth strategist. "
        "Analyze ONLY the real performance snapshots provided below. "
        "NEVER fabricate missing metrics (if CTR or AVD is missing, note it plainly). "
        "Your main job is to judge whether this video's algorithmic reach is still active or has stopped, "
        "and tell the creator concretely in how much time to upload the next video.\n\n"
        f"Video: {video['title']} ({video['format_type']})\n"
        f"Published: {video['published_at']} ({metrics['hours_since_publish']}h ago)\n"
        f"Peak velocity: {metrics['peak_vph']} views/hr | Latest velocity: {metrics['latest_vph']} views/hr | Decay from peak: {metrics['velocity_decay_pct']}%\n"
        f"Engagement rate: {metrics['engagement_rate_pct']}% | Computed phase: {metrics['phase_label']}\n\n"
        "Snapshots:\n" + ("\n".join(recent_lines) if recent_lines else "None") + "\n\n"
        "Recent channel history:\n" + ("\n".join(cadence_lines) if cadence_lines else "Only this video tracked") + "\n\n"
        "Respond with ONLY a single fenced ```json block matching this exact schema:\n"
        "```json\n"
        "{\n"
        '  "verdict": "WAIT or PREPARE_NEXT or UPLOAD_NOW",\n'
        '  "next_upload_window": "Concrete timing, e.g. Upload in 6-8 hours, or Upload now (reach plateaued)",\n'
        '  "reach_status": "1-2 sentence diagnosis of whether reach is rising, steady, slowing, or stopped",\n'
        '  "summary": "2-3 sentence honest read of the numbers so far",\n'
        '  "strengths": ["Up to 3 specific positives grounded in the numbers"],\n'
        '  "improvements": ["Up to 3 concrete things to improve in the next video"],\n'
        '  "next_video_angle": "1 sentence on what topic/hook pacing to test next",\n'
        '  "confidence": "low or medium or high (based on how many snapshots exist)"\n'
        "}\n"
        "```"
    )


def save_analytics_report(
    video_id: int,
    report: dict[str, Any],
    backend: str,
    model: str,
) -> dict[str, Any]:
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
    video["metrics"] = compute_reach_metrics(video, snaps)
    video["latest_report"] = (
        {
            "id": rep_row["id"],
            "verdict": rep_row["verdict"],
            "next_upload_window": rep_row["next_upload_window"],
            "report": json.loads(rep_row["report_json"]),
            "backend": rep_row["backend"],
            "model": rep_row["model"],
            "created_at": rep_row["created_at"],
        }
        if rep_row else None
    )
    return video


def list_tracked_videos() -> list[dict[str, Any]]:
    with open_db() as conn:
        ids = [r["id"] for r in conn.execute("SELECT id FROM after_video_videos ORDER BY published_at DESC, id DESC").fetchall()]
    return [get_tracked_video_detail(int(i)) for i in ids]


def get_after_video_state() -> dict[str, Any]:
    with open_db() as conn:
        thumb_rows = conn.execute("SELECT * FROM after_video_thumbnails ORDER BY id DESC LIMIT 12").fetchall()
        seo_rows = conn.execute("SELECT * FROM after_video_seo ORDER BY id DESC LIMIT 12").fetchall()
    thumbnails = [
        {
            "id": r["id"],
            "headline": r["headline"],
            "subline": r["subline"],
            "badge": r["badge"],
            "accent_word": r["accent_word"],
            "stat_callout": r["stat_callout"],
            "preset_id": r["preset_id"],
            "aspect_ratio": r["aspect_ratio"],
            "image_prompt": r["image_prompt"],
            "files": json.loads(r["files_json"]),
            "script_excerpt": r["script_excerpt"],
            "created_at": r["created_at"],
        }
        for r in thumb_rows
    ]
    seo_packs = [
        {
            "id": r["id"],
            "recommended_title": r["recommended_title"],
            "channel_name": r["channel_name"],
            "language": r["language"],
            "format_type": r["format_type"],
            "script_excerpt": r["script_excerpt"],
            "pack": json.loads(r["pack_json"]),
            "backend": r["backend"],
            "model": r["model"],
            "created_at": r["created_at"],
        }
        for r in seo_rows
    ]
    return {
        "presets": list(THUMBNAIL_PRESETS.values()),
        "thumbnails": thumbnails,
        "seo_packs": seo_packs,
        "videos": list_tracked_videos(),
        "brand_logo_ready": BRAND_LOGO_PATH.is_file(),
    }
