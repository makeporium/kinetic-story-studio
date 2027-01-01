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


def _draw_bg_canvas(
    size: tuple[int, int],
    preset: dict[str, Any],
    bg_path: Path | None = None,
    seed: int = 7,
    with_chart: bool = True,
) -> Image.Image:
    w, h = size
    top = _hex_rgb(preset["bg_top"])
    bot = _hex_rgb(preset["bg_bottom"])
    accent = _hex_rgb(preset["accent"])
    is_light = sum(top) > 450

    # Vertical gradient
    base = Image.new("RGBA", (w, h), (*bot, 255))
    grad_draw = ImageDraw.Draw(base)
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(top[0] * (1 - t) + bot[0] * t)
        g = int(top[1] * (1 - t) + bot[1] * t)
        b = int(top[2] * (1 - t) + bot[2] * t)
        grad_draw.line([(0, y), (w, y)], fill=(r, g, b, 255))

    # Optional user photo backdrop
    if bg_path and bg_path.is_file():
        try:
            photo = Image.open(bg_path).convert("RGB")
            pw, ph = photo.size
            target_ratio = w / h
            src_ratio = pw / ph
            if src_ratio > target_ratio:
                new_w = int(ph * target_ratio)
                left = (pw - new_w) // 2
                photo = photo.crop((left, 0, left + new_w, ph))
            else:
                new_h = int(pw / target_ratio)
                top_y = (ph - new_h) // 2
                photo = photo.crop((0, top_y, pw, top_y + new_h))
            photo = photo.resize((w, h), Image.Resampling.LANCZOS)
            photo = ImageEnhance.Contrast(photo).enhance(1.12)
            photo = ImageEnhance.Color(photo).enhance(0.72 if preset["id"] == "margin_files" else 0.92)
            photo_rgba = photo.convert("RGBA")
            base = Image.alpha_composite(base, photo_rgba)

            # Dark/light readability scrim
            scrim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            sd = ImageDraw.Draw(scrim)
            scrim_rgb = (244, 241, 234) if is_light else (8, 9, 13)
            for y in range(h):
                t = y / max(1, h - 1)
                alpha = int(175 + 55 * math.sin(t * math.pi))
                sd.line([(0, y), (w, y)], fill=(*scrim_rgb, min(230, alpha)))
            base = Image.alpha_composite(base, scrim)
        except Exception:
            pass

    # Subtle spotlight glow
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy = int(w * 0.52), int(h * 0.42)
    rad = int(max(w, h) * 0.46)
    gd.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(*accent, 22 if not is_light else 18))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=max(40, int(w * 0.08))))
    base = Image.alpha_composite(base, glow)

    # Subtle architectural grid
    grid = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    grd = ImageDraw.Draw(grid)
    step = max(72, int(min(w, h) * 0.09))
    gc = preset["grid_color"]
    for x in range(0, w, step):
        grd.line([(x, 0), (x, h)], fill=gc, width=1)
    for y in range(0, h, step):
        grd.line([(0, y), (w, y)], fill=gc, width=1)

    if with_chart:
        rng = random.Random(seed)
        pts = []
        y_base = h * 0.78
        for i in range(9):
            px = int((i / 8) * w)
            py = int(y_base - (i * h * 0.032) + rng.randint(-int(h * 0.028), int(h * 0.028)))
            pts.append((px, py))
        poly = pts + [(w, h), (0, h)]
        grd.polygon(poly, fill=(*accent, 14))
        grd.line(pts, fill=(*accent, 88), width=max(2, int(min(w, h) * 0.004)))
        for px, py in pts[1:-1]:
            r = max(4, int(min(w, h) * 0.007))
            grd.ellipse((px - r, py - r, px + r, py + r), fill=(*accent, 120))

    base = Image.alpha_composite(base, grid)

    # Subtle vignette border
    vig = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    if not is_light:
        for i in range(12):
            pad = int(i * min(w, h) * 0.014)
            alpha = int(68 - i * 5)
            if alpha > 0:
                vd.rectangle((pad, pad, w - pad, h - pad), outline=(0, 0, 0, alpha), width=max(10, int(min(w, h) * 0.025)))
        vig = vig.filter(ImageFilter.GaussianBlur(radius=max(32, int(min(w, h) * 0.055))))
        base = Image.alpha_composite(base, vig)

    # Corner editorial brackets
    br = ImageDraw.Draw(base)
    m = int(min(w, h) * 0.045)
    blen = int(min(w, h) * 0.055)
    bw = max(3, int(min(w, h) * 0.0045))
    bc = (*accent, 210)
    br.line([(m, m), (m + blen, m)], fill=bc, width=bw)
    br.line([(m, m), (m, m + blen)], fill=bc, width=bw)
    br.line([(w - m - blen, m), (w - m, m)], fill=bc, width=bw)
    br.line([(w - m, m), (w - m, m + blen)], fill=bc, width=bw)
    br.line([(m, h - m), (m + blen, h - m)], fill=bc, width=bw)
    br.line([(m, h - m - blen), (m, h - m)], fill=bc, width=bw)
    br.line([(w - m - blen, h - m), (w - m, h - m)], fill=bc, width=bw)
    br.line([(w - m, h - m - blen), (w - m, h - m)], fill=bc, width=bw)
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
) -> int:
    acc_norm = re.sub(r"[^a-z0-9]", "", (accent_word or "").lower())
    cur_y = y
    for line in lines:
        full_bb = draw.textbbox((0, 0), line, font=font)
        line_w = full_bb[2] - full_bb[0]
        cur_x = (canvas_w - line_w) // 2 if center else x
        words = line.split(" ")
        for idx, word in enumerate(words):
            token = word + (" " if idx < len(words) - 1 else "")
            w_norm = re.sub(r"[^a-z0-9]", "", word.lower())
            color = accent_rgb if (acc_norm and w_norm == acc_norm) else text_rgb
            # Crisp shadow for legibility
            draw.text((cur_x + 3, cur_y + 4), token, font=font, fill=(0, 0, 0, 120))
            draw.text((cur_x, cur_y), token, font=font, fill=(*color, 255))
            cur_x += draw.textbbox((0, 0), token, font=font)[2]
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
        ("hero", "A · Editorial Hero"),
        ("split", "B · Stat Callout"),
        ("minimal", "C · Minimal Poster"),
    ]
    out: list[dict[str, str]] = []

    for v_idx, (v_key, v_label) in enumerate(variants):
        canvas = _draw_bg_canvas(
            size=size,
            preset=preset,
            bg_path=bg_path,
            seed=11 + v_idx * 17,
            with_chart=(v_key != "minimal"),
        )
        draw = ImageDraw.Draw(canvas)
        pad_x = int(w * 0.085)
        max_tw = w - pad_x * 2

        if v_key == "hero":
            # Centered dramatic magazine cover layout
            start_head = int(w * (0.112 if is_vert else 0.082))
            font_head, lines, head_size = _fit_headline_font(draw, clean_headline, fk, start_head, int(max_tw * 0.96), 4 if is_vert else 3)
            font_badge = _load_font("sans", int(w * (0.028 if is_vert else 0.019)), bold=True)
            font_sub = _load_font("sans", int(w * (0.036 if is_vert else 0.025)), bold=False)

            lh = int(head_size * 1.16)
            block_h = len(lines) * lh
            start_y = int(h * 0.44 - block_h / 2)

            # Badge pill (centered cleanly via bbox top offset)
            b_bb = draw.textbbox((0, 0), clean_badge, font=font_badge)
            bh = (b_bb[3] - b_bb[1]) + 24
            by = start_y - bh - int(h * 0.035)
            _draw_pill_text(
                draw, clean_badge, font_badge, 0, by,
                pad_x=24, pad_y=12,
                fill_bg=(*badge_bg_rgb, 235), fill_fg=(*accent_rgb, 255),
                outline=(*accent_rgb, 210), outline_w=2, radius=6, center_x_in=w,
            )

            end_y = _draw_accented_lines(
                draw, lines, pad_x, start_y, font_head, lh,
                text_rgb, accent_rgb, accent_word, center=True, canvas_w=w,
            )

            # Brass rule divider
            rw = int(w * 0.22)
            ry = end_y + int(h * 0.028)
            draw.rectangle(((w - rw) // 2, ry, (w + rw) // 2, ry + max(4, int(h * 0.004))), fill=(*accent_rgb, 255))

            if clean_sub:
                sub_lines = _wrap_text(draw, clean_sub, font_sub, int(max_tw * 0.88), max_lines=2)
                sy = ry + int(h * 0.028)
                for sl in sub_lines:
                    sbb = draw.textbbox((0, 0), sl, font=font_sub)
                    draw.text(((w - (sbb[2] - sbb[0])) // 2, sy), sl, font=font_sub, fill=(*muted_rgb, 255))
                    sy += int(font_sub.size * 1.32)

        elif v_key == "split":
            # Left-aligned headline + strong top stat/callout card
            bar_w = max(8, int(w * 0.011))
            text_area_w = max_tw - bar_w - 30
            start_head = int(w * (0.102 if is_vert else 0.072))
            font_head, lines, head_size = _fit_headline_font(draw, clean_headline, fk, start_head, text_area_w, 4 if is_vert else 3)
            font_badge = _load_font("mono", int(w * (0.028 if is_vert else 0.018)), bold=True)
            font_stat = _load_font("sans", int(w * (0.074 if is_vert else 0.054)), bold=True)
            font_sub = _load_font("sans", int(w * (0.034 if is_vert else 0.024)), bold=False)

            y_cursor = int(h * (0.21 if is_vert else 0.16))

            draw.text((pad_x, y_cursor), f"// {clean_badge}", font=font_badge, fill=(*accent_rgb, 255))
            y_cursor += int(font_badge.size * 2.1)

            if clean_stat:
                _, _, _, box_bottom = _draw_pill_text(
                    draw, clean_stat, font_stat, pad_x, y_cursor,
                    pad_x=30, pad_y=18,
                    fill_bg=(*accent_rgb, 245), fill_fg=(12, 14, 18, 255),
                    radius=10,
                )
                y_cursor = box_bottom + int(h * 0.045)

            lh = int(head_size * 1.16)
            draw.rectangle((pad_x, y_cursor + 6, pad_x + bar_w, y_cursor + len(lines) * lh - 6), fill=(*accent_rgb, 255))
            end_y = _draw_accented_lines(
                draw, lines, pad_x + bar_w + 26, y_cursor, font_head, lh,
                text_rgb, accent_rgb, accent_word, center=False, canvas_w=w,
            )

            if clean_sub:
                sub_lines = _wrap_text(draw, clean_sub, font_sub, text_area_w, max_lines=2)
                sy = end_y + int(h * 0.03)
                for sl in sub_lines:
                    draw.text((pad_x + bar_w + 26, sy), sl, font=font_sub, fill=(*muted_rgb, 255))
                    sy += int(font_sub.size * 1.32)

        else:
            # Minimal editorial poster with thick accent top & bottom bands
            band_h = max(10, int(h * 0.012))
            draw.rectangle((0, 0, w, band_h), fill=(*accent_rgb, 255))
            draw.rectangle((0, h - band_h, w, h), fill=(*accent_rgb, 255))

            start_head = int(w * (0.098 if is_vert else 0.074))
            font_head, lines, head_size = _fit_headline_font(draw, clean_headline, fk, start_head, int(max_tw * 0.92), 4 if is_vert else 3)
            font_badge = _load_font("sans", int(w * (0.026 if is_vert else 0.017)), bold=True)
            font_sub = _load_font("sans", int(w * (0.034 if is_vert else 0.024)), bold=False)

            lh = int(head_size * 1.18)
            start_y = int(h * 0.48 - (len(lines) * lh) / 2)

            # Frame lines above and below headline
            rule_y1 = start_y - int(h * 0.05)
            draw.line([(pad_x, rule_y1), (w - pad_x, rule_y1)], fill=(*accent_rgb, 150), width=2)
            draw.text((pad_x, rule_y1 - int(font_badge.size * 1.65)), clean_badge, font=font_badge, fill=(*accent_rgb, 255))

            end_y = _draw_accented_lines(
                draw, lines, pad_x, start_y, font_head, lh,
                text_rgb, accent_rgb, accent_word, center=True, canvas_w=w,
            )

            rule_y2 = end_y + int(h * 0.035)
            draw.line([(pad_x, rule_y2), (w - pad_x, rule_y2)], fill=(*accent_rgb, 150), width=2)
            if clean_sub:
                sub_lines = _wrap_text(draw, clean_sub, font_sub, int(max_tw * 0.88), max_lines=2)
                sy = rule_y2 + int(h * 0.03)
                for sl in sub_lines:
                    sbb = draw.textbbox((0, 0), sl, font=font_sub)
                    draw.text(((w - (sbb[2] - sbb[0])) // 2, sy), sl, font=font_sub, fill=(*muted_rgb, 255))
                    sy += int(font_sub.size * 1.32)

        if include_logo:
            lsize = int(min(w, h) * 0.11)
            _paste_brand_logo(canvas, w - lsize - int(w * 0.06), h - lsize - int(h * 0.045), lsize)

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
        '  "visual_direction": "1-2 sentences describing composition and visual focal point",\n'
        '  "image_prompt": "Detailed photorealistic editorial prompt (no text overlays) for generating a backdrop photo if desired"\n'
        "}\n"
        "```\n\n"
        f"Script:\n{script.strip()[:6000]}"
    )


def build_seo_prompt(script: str, channel_name: str, language: str, format_type: str) -> str:
    fmt_label = "YouTube Short (9:16 vertical, under 60-90s)" if format_type == "short" else "YouTube Long-form Video (16:9)"
    return (
        "You are a YouTube SEO & packaging strategist. "
        "Generate a complete, upload-ready YouTube Studio metadata pack strictly grounded in the script. "
        "Do NOT invent statistics, dates, or claims that aren't in the script. Avoid clickbait or keyword stuffing.\n"
        f"Channel: {channel_name or 'The Margin Files'}\n"
        f"Primary language: {language or 'Hinglish'}\n"
        f"Format: {fmt_label}\n\n"
        "Respond with ONLY a single fenced ```json block matching this exact schema:\n"
        "```json\n"
        "{\n"
        '  "titles": ["Option 1", "Option 2", "Option 3", "Option 4", "Option 5"],\n'
        '  "recommended_title": "Best title from the list (under 70 chars)",\n'
        '  "recommended_reason": "1 sentence explaining why it wins",\n'
        '  "description": "Complete YouTube description with strong 2-line hook, brief summary, follow CTA, and hashtags at the bottom",\n'
        '  "hashtags": ["#Shorts", "#tag2", "#tag3", "#tag4", "#tag5"],\n'
        '  "tags": ["comma-friendly keyword 1", "keyword 2", "keyword 3"],\n'
        '  "pinned_comment": "Natural question tied to the story to spark comments",\n'
        '  "category": "Exact YouTube category (e.g. Education, Business, Entertainment, Science & Technology)",\n'
        '  "language": "Recommended video language setting",\n'
        '  "playlist_suggestion": "Short playlist name",\n'
        '  "made_for_kids": false,\n'
        '  "altered_content_note": "Brief honest guidance on whether to check Yes or No for altered/synthetic content",\n'
        '  "best_upload_time_ist": "Suggested IST upload window with brief reason",\n'
        '  "cover_text": "2 to 4 word thumbnail/cover hook text"\n'
        "}\n"
        "```\n\n"
        f"Script:\n{script.strip()[:8000]}"
    )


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
