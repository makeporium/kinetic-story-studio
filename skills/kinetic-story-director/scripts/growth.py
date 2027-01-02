#!/usr/bin/env python3
"""
Growth loop for Omni Animate Studio:
  - Projects      : list Projects/<id> folders with script, timings, and rendered video so After Video tools link to them.
  - Chapters      : YouTube chapter list built from real beat timings (long-form).
  - Learnings     : which title angles, thumbnail layouts, templates, and publish hours earn views on THIS channel.
  - Hook grader   : scores the first 3 seconds of narration before any render time is spent.
  - Retention     : parses a YouTube Studio retention curve and maps each drop to the beat on screen.
  - Planner       : idea queue with duplicate-topic checks and a next-slot suggestion.
  - Platforms     : Reels / TikTok export specs, safe caption position, and caption text from the SEO pack.

Everything is computed from real local data (history DB + project folders); nothing is mocked.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import after_video

IST = timezone(timedelta(hours=5, minutes=30))


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------

def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _script_from_brief(project_dir: Path) -> str:
    brief = project_dir / "PRODUCTION_BRIEF.md"
    if not brief.is_file():
        return ""
    text = brief.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r"## 3\. Exact Narration Script\s*\n(.*?)(?:\n## |\Z)", text, re.S)
    return m.group(1).strip() if m else ""


def project_script(project_dir: Path) -> str:
    """The exact narration: the brief's script section, else the joined beat narration."""
    script = _script_from_brief(project_dir)
    if script:
        return script
    beats = _read_json(project_dir / "beats.json") or {}
    return " ".join(str(b.get("narration") or "").strip() for b in beats.get("beats") or []).strip()


def _find_video(project_dir: Path, stem: str) -> Path | None:
    out = project_dir / "out"
    for ext in ("mp4", "mov", "webm", "mkv"):
        cand = out / f"{stem}.{ext}"
        if cand.is_file():
            return cand
    vids = [p for p in out.glob("*.mp4") if not p.stem.endswith(("_silent", "_tiktok", "_reels"))] if out.is_dir() else []
    return max(vids, key=lambda p: p.stat().st_mtime) if vids else None


def list_projects(projects_dir: Path) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    if not projects_dir.is_dir():
        return items
    for d in sorted((p for p in projects_dir.iterdir() if p.is_dir()), key=lambda p: p.name, reverse=True):
        beats = _read_json(d / "beats.json")
        if not isinstance(beats, dict):
            continue
        timeline = _read_json(d / "timeline.json") or {}
        stem = str(beats.get("output_name") or beats.get("slug") or d.name)
        video = _find_video(d, stem)
        items.append({
            "id": d.name,
            "name": stem,
            "title": str(beats.get("title") or stem),
            "aspect_ratio": str(beats.get("aspect_ratio") or "9:16"),
            "format_type": "long" if str(beats.get("aspect_ratio")) == "16:9" else "short",
            "template_id": str(beats.get("template_id") or ""),
            "duration_sec": float(timeline.get("duration_sec") or 0.0),
            "has_timeline": bool(timeline),
            "video_rel": f"{d.name}/out/{video.name}" if video else "",
        })
    return items


def resolve_project_dir(projects_dir: Path, project_id: str) -> Path:
    if not project_id or "/" in project_id or "\\" in project_id or ".." in project_id:
        raise ValueError("Invalid project ID.")
    d = (projects_dir / project_id).resolve()
    if not d.is_relative_to(projects_dir.resolve()) or not (d / "beats.json").is_file():
        raise ValueError(f"Project '{project_id}' not found.")
    return d


def load_project(projects_dir: Path, project_id: str) -> dict[str, Any]:
    d = resolve_project_dir(projects_dir, project_id)
    meta = next((p for p in list_projects(projects_dir) if p["id"] == project_id), None) or {}
    timeline = _read_json(d / "timeline.json") or {}
    words = _read_json(d / "words.json")
    script = project_script(d)
    chapters = build_chapters(timeline) if meta.get("format_type") == "long" else []
    return {
        **meta,
        "script": script,
        "words": words if isinstance(words, list) else [],
        "chapters": chapters,
        "chapters_text": chapters_text(chapters),
        "opening": after_video.opening_text(script, words if isinstance(words, list) else None),
        "hook": grade_hook(script, words if isinstance(words, list) else None),
        "latest_seo": after_video.latest_seo_for_project(project_id),
        "latest_thumbnail": after_video.latest_thumbnail_for_project(project_id),
    }


# ---------------------------------------------------------------------------
# Chapters
# ---------------------------------------------------------------------------

def _fmt_ts(sec: float) -> str:
    sec = max(0, int(sec))
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _chapter_label(beat: dict[str, Any]) -> str:
    raw = str(beat.get("headline_text") or "").strip()
    if not raw or len(raw) < 4:
        raw = " ".join(str(beat.get("narration") or "").split()[:6])
    raw = re.sub(r"\s+", " ", re.sub(r"[^\w$%.,&'?! -]", " ", raw)).strip(" .,-")
    return raw.title() if raw.isupper() else raw[:1].upper() + raw[1:]


def build_chapters(timeline: dict[str, Any], min_len: float = 10.0) -> list[dict[str, Any]]:
    """Merge beats into YouTube-valid chapters: first at 0:00, each >= 10s, at least 3 (else none)."""
    beats = [b for b in timeline.get("beats") or [] if b.get("start_sec") is not None or b.get("est_start_sec") is not None]
    duration = float(timeline.get("duration_sec") or 0.0)
    if not beats or duration < min_len * 3:
        return []
    chapters: list[dict[str, Any]] = []
    for b in beats:
        start = float(b.get("start_sec") if b.get("start_sec") is not None else b.get("est_start_sec") or 0.0)
        if not chapters:
            chapters.append({"start_sec": 0.0, "label": _chapter_label(b)})
        elif start - chapters[-1]["start_sec"] >= min_len and duration - start >= min_len:
            chapters.append({"start_sec": start, "label": _chapter_label(b)})
    return chapters if len(chapters) >= 3 else []


def chapters_text(chapters: list[dict[str, Any]]) -> str:
    return "\n".join(f"{_fmt_ts(c['start_sec'])} {c['label']}" for c in chapters)


# ---------------------------------------------------------------------------
# Channel learnings
# ---------------------------------------------------------------------------

def _views_at(series: list[dict[str, Any]], hours: float) -> float | None:
    """Interpolated views at a fixed age; None unless a snapshot exists at or beyond that age."""
    pts = sorted(((float(s["hours_from_pub"]), float(s["views"])) for s in series), key=lambda x: x[0])
    if not pts or pts[-1][0] < hours:
        return None
    prev_h, prev_v = 0.0, 0.0
    for h, v in pts:
        if h >= hours:
            span = max(1e-6, h - prev_h)
            return prev_v + (v - prev_v) * (hours - prev_h) / span
        prev_h, prev_v = h, v
    return pts[-1][1]


def _thumb_presets() -> dict[int, str]:
    with after_video.open_db() as conn:
        return {int(r["id"]): str(r["preset_id"]) for r in conn.execute("SELECT id, preset_id FROM after_video_thumbnails").fetchall()}


def compute_channel_insights(videos: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    vids = videos if videos is not None else after_video.list_tracked_videos()
    presets = _thumb_presets()
    rows: list[dict[str, Any]] = []
    for v in vids:
        m = v.get("metrics") or {}
        series = m.get("series") or []
        pub = after_video._parse_iso(v["published_at"]).astimezone(IST)
        rows.append({
            "title": v["title"],
            "views_24h": _views_at(series, 24.0),
            "views_latest": m.get("latest_views") or 0,
            "ctr": m.get("latest_ctr_pct"),
            "stayed": m.get("latest_stayed_to_watch_pct"),
            "dims": {
                "title_angle": v.get("title_angle"),
                "thumbnail_layout": v.get("thumbnail_variant"),
                "thumbnail_style": presets.get(int(v["thumbnail_id"])) if v.get("thumbnail_id") else None,
                "template": v.get("template_id"),
                "format": v.get("format_type"),
                "publish_hour_ist": f"{(pub.hour // 3) * 3:02d}-{(pub.hour // 3) * 3 + 3:02d}h",
            },
        })

    def _avg(xs: list[float]) -> float | None:
        xs = [x for x in xs if x is not None]
        return round(sum(xs) / len(xs), 1) if xs else None

    groups: dict[str, list[dict[str, Any]]] = {}
    for dim in ("title_angle", "thumbnail_layout", "thumbnail_style", "template", "format", "publish_hour_ist"):
        buckets: dict[str, list[dict[str, Any]]] = {}
        for r in rows:
            val = r["dims"].get(dim)
            if val:
                buckets.setdefault(str(val), []).append(r)
        stats = [
            {
                "value": val,
                "n": len(rs),
                "avg_views_24h": _avg([r["views_24h"] for r in rs]),
                "n_with_24h": sum(1 for r in rs if r["views_24h"] is not None),
                "avg_ctr": _avg([r["ctr"] for r in rs]),
                "avg_stayed": _avg([r["stayed"] for r in rs]),
            }
            for val, rs in buckets.items()
        ]
        stats.sort(key=lambda g: (g["avg_views_24h"] if g["avg_views_24h"] is not None else -1), reverse=True)
        if stats:
            groups[dim] = stats

    labels = {
        "title_angle": "Title angle", "thumbnail_layout": "Thumbnail layout", "thumbnail_style": "Thumbnail style",
        "template": "Video template", "format": "Format", "publish_hour_ist": "Publish time (IST)",
    }
    lines: list[str] = []
    measured = sum(1 for r in rows if r["views_24h"] is not None)
    for dim, stats in groups.items():
        scored = [g for g in stats if g["avg_views_24h"] is not None]
        if len(scored) < 2:
            continue
        parts = [
            f"{g['value']} ({g['n_with_24h']} video{'s' if g['n_with_24h'] != 1 else ''}, {g['avg_views_24h']:.0f} views at 24h"
            + (f", CTR {g['avg_ctr']}%" if g["avg_ctr"] is not None else "")
            + (f", stayed {g['avg_stayed']}%" if g["avg_stayed"] is not None else "")
            + ")"
            for g in scored[:4]
        ]
        lines.append(f"- {labels[dim]}: " + "; ".join(parts))
    if lines and measured < 6:
        lines.append(f"- Small sample ({measured} videos with 24h data): treat these as hints, not rules.")

    return {
        "video_count": len(rows),
        "measured_24h": measured,
        "groups": groups,
        "prompt_lines": lines,
        "prompt_text": "\n".join(lines),
        "covered_topics": [r["title"] for r in rows],
        "needs": (
            "Link each tracked video to its SEO pack and chosen thumbnail, and log a snapshot after 24h, to unlock learnings."
            if measured < 2 else ""
        ),
    }


def covered_topics(projects_dir: Path | None = None) -> list[str]:
    topics = [v["title"] for v in after_video.list_tracked_videos()]
    if projects_dir is not None:
        topics += [p["title"] for p in list_projects(projects_dir)]
    with after_video.open_db() as conn:
        topics += [r["title"] for r in conn.execute("SELECT title FROM after_video_ideas WHERE status != 'dropped'").fetchall()]
    seen: set[str] = set()
    out = []
    for t in topics:
        k = t.strip().lower()
        if k and k not in seen:
            seen.add(k)
            out.append(t.strip())
    return out


# ---------------------------------------------------------------------------
# Hook grader
# ---------------------------------------------------------------------------

_SLOW_OPENERS = (
    "hello", "hi guys", "hey guys", "namaste", "namaskar", "welcome", "aaj hum", "aaj ke is video", "in this video",
    "is video mein", "doston", "friends", "so today", "today we", "before we start", "subscribe",
)
_INTERRUPT_WORDS = {
    "but", "never", "nobody", "secret", "shocking", "actually", "wrong", "lie", "threat", "banned", "fired",
    "lekin", "magar", "kabhi", "koi", "dhamki", "sach", "galat", "jhooth", "asli",
}
_PROMISE_WORDS = {"why", "how", "reason", "secret", "truth", "kyun", "kaise", "wajah", "raaz", "kaun", "kya"}
_YOU_WORDS = {"you", "your", "aap", "aapka", "aapke", "tum", "tumhara", "tera", "tujhe"}


def grade_hook(script: str, words: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Score the first ~3 seconds on pattern interrupt, tension, payoff promise, specificity, and speed."""
    opening = after_video.opening_text(script, words, seconds=3.0)
    first_sentence = re.split(r"(?<=[.!?])\s+", (script or "").strip(), maxsplit=1)[0] if script else ""
    fs_words = len(first_sentence.split())
    # What the viewer hears before deciding to stay: the 3s window, extended to the end of a short first sentence
    hook_span = first_sentence if 0 < fs_words <= 18 else opening
    tokens = re.findall(r"[a-z0-9$]+", hook_span.lower())
    span_words = [w.strip(",.!?'\"") for w in hook_span.split()]
    low_open = opening.lower()
    checks = [
        {"key": "no_slow_opener", "label": "Starts on the story, not a greeting", "weight": 25,
         "ok": not any(low_open.startswith(s) or f" {s}" in low_open[:40] for s in _SLOW_OPENERS)},
        {"key": "interrupt", "label": "Pattern interrupt (conflict, surprise, contradiction)", "weight": 20,
         "ok": bool(set(tokens) & _INTERRUPT_WORDS) or "!" in hook_span or "?" in hook_span},
        {"key": "specific", "label": "Concrete specific early (number, name, object)", "weight": 20,
         "ok": bool(re.search(r"\d", hook_span)) or any(re.fullmatch(r"[A-Z][a-z]{2,}|[A-Z]{2,}", w) for w in span_words[1:])},
        {"key": "promise", "label": "Promises a payoff (why/how/what happened)", "weight": 15,
         "ok": bool(set(re.findall(r"[a-z]+", first_sentence.lower())) & _PROMISE_WORDS) or "?" in first_sentence},
        {"key": "tight", "label": "First sentence is 14 words or fewer", "weight": 10, "ok": 0 < fs_words <= 14},
        {"key": "viewer", "label": "Speaks to the viewer or their stakes", "weight": 10,
         "ok": bool(set(re.findall(r"[a-z]+", first_sentence.lower())) & _YOU_WORDS)},
    ]
    score = sum(c["weight"] for c in checks if c["ok"])
    tips = {
        "no_slow_opener": "Cut the greeting; open on the most surprising fact.",
        "interrupt": "Add a contradiction or threat in the first line (e.g. 'but', 'never', a conflict).",
        "specific": "Name the company, person, price, or year in the first 3 seconds.",
        "promise": "Make the viewer need the answer: hint at the why/how without giving it away.",
        "tight": f"Split the first sentence ({fs_words} words) so the hook lands before the swipe.",
        "viewer": "Tie it to the viewer ('you', 'aap') or their money/time.",
    }
    return {
        "score": score,
        "grade": "strong" if score >= 75 else ("ok" if score >= 50 else "weak"),
        "opening": opening,
        "first_sentence": first_sentence,
        "checks": checks,
        "tips": [tips[c["key"]] for c in checks if not c["ok"]],
    }


def build_hook_prompt(script: str, grade: dict[str, Any], language: str = "Hinglish") -> str:
    return (
        "You are a short-form retention editor. Rewrite ONLY the opening line of this narration so the first 3 seconds stop the swipe.\n"
        f"Language: {language} (match the script's writing style exactly; Roman script for Hinglish, never Devanagari).\n"
        f"Current opening: \"{grade['first_sentence']}\"\n"
        f"Hook score: {grade['score']}/100. Weak points: {'; '.join(grade['tips']) or 'none'}\n"
        "Rules: 14 words max per option; keep every fact true to the script (no invented numbers); no greetings; "
        "NEVER use em dashes or en dashes.\n"
        "Respond with ONLY a fenced ```json block: "
        '{"options": [{"line": "rewritten opening", "why": "what it fixes"}, {"line": "...", "why": "..."}, {"line": "...", "why": "..."}]}\n\n'
        f"Full script:\n{script.strip()[:4000]}"
    )


# ---------------------------------------------------------------------------
# Retention drops
# ---------------------------------------------------------------------------

def _parse_time_token(tok: str, duration: float) -> float | None:
    tok = tok.strip()
    if ":" in tok:
        parts = [float(x) for x in tok.split(":")]
        sec = 0.0
        for p in parts:
            sec = sec * 60 + p
        return sec
    if tok.endswith("%"):
        return float(tok[:-1]) / 100.0 * duration if duration else None
    if tok.endswith("s"):
        return float(tok[:-1])
    return float(tok)


def parse_retention_text(text: str, duration_sec: float) -> list[tuple[float, float]]:
    """Accept 'time value' pairs pasted from YouTube Studio (or its CSV export).

    Time can be m:ss, seconds ('14s' or '14'), or a video-position percent ('25%').
    Value is audience retention %. Header lines and blank lines are skipped.
    """
    pts: list[tuple[float, float]] = []
    for line in (text or "").splitlines():
        cells = [c for c in re.split(r"[,\t;]|\s{1,}", line.strip()) if c]
        nums = [c for c in cells if re.fullmatch(r"\d+(?::\d{1,2}){0,2}(?:\.\d+)?[s%]?", c)]
        if len(nums) < 2:
            continue
        t = _parse_time_token(nums[0], duration_sec)
        v = float(nums[1].rstrip("%s"))
        if t is None:
            continue
        if v <= 1.5 and "%" not in nums[1]:
            v *= 100.0  # ratio form (0.82) -> percent
        pts.append((t, v))
    pts.sort(key=lambda x: x[0])
    if len(pts) < 3:
        raise ValueError("Paste at least 3 'time retention%' rows (e.g. '0:05 82').")
    return pts


def detect_drops(points: list[tuple[float, float]], top_n: int = 3, window_sec: float = 3.0, min_drop: float = 3.0) -> list[dict[str, Any]]:
    """Steepest falls in retention over a short window (ignores the normal first-second dip)."""
    cands: list[dict[str, Any]] = []
    for i, (t0, v0) in enumerate(points):
        if t0 < 1.0:
            continue
        j = i
        while j + 1 < len(points) and points[j + 1][0] - t0 <= window_sec:
            j += 1
        if j == i:
            continue
        t1, v1 = points[j]
        drop = v0 - v1
        if drop >= min_drop:
            cands.append({"start_sec": t0, "end_sec": t1, "drop_pts": round(drop, 1), "from_pct": round(v0, 1), "to_pct": round(v1, 1)})
    cands.sort(key=lambda d: d["drop_pts"], reverse=True)
    picked: list[dict[str, Any]] = []
    for c in cands:
        if all(abs(c["start_sec"] - p["start_sec"]) > window_sec for p in picked):
            picked.append(c)
        if len(picked) >= top_n:
            break
    return sorted(picked, key=lambda d: d["start_sec"])


def map_drops_to_beats(drops: list[dict[str, Any]], timeline: dict[str, Any]) -> list[dict[str, Any]]:
    beats = timeline.get("beats") or []
    out = []
    for d in drops:
        mid = (d["start_sec"] + d["end_sec"]) / 2
        beat = next(
            (b for b in beats if float(b.get("start_sec") or b.get("est_start_sec") or 0) <= mid < float(b.get("end_sec") or b.get("est_end_sec") or 0)),
            None,
        )
        out.append({
            **d,
            "at_label": f"{_fmt_ts(d['start_sec'])}-{_fmt_ts(d['end_sec'])}",
            "beat_id": beat.get("id") if beat else None,
            "style": beat.get("style") if beat else None,
            "layout": beat.get("visual_layout") if beat else None,
            "headline": beat.get("headline_text") if beat else None,
            "narration": beat.get("narration") if beat else None,
        })
    return out


def retention_report(video: dict[str, Any], projects_dir: Path) -> dict[str, Any] | None:
    ret = video.get("retention")
    if not ret:
        return None
    points = [(float(t), float(v)) for t, v in ret["points"]]
    timeline: dict[str, Any] = {}
    if video.get("project_id"):
        try:
            timeline = _read_json(resolve_project_dir(projects_dir, video["project_id"]) / "timeline.json") or {}
        except ValueError:
            timeline = {}
    drops = map_drops_to_beats(detect_drops(points), timeline)
    return {"points": points, "drops": drops, "source": ret["source"], "created_at": ret["created_at"], "mapped": bool(timeline)}


# ---------------------------------------------------------------------------
# Planner
# ---------------------------------------------------------------------------

IDEA_STATUSES = ("idea", "scripted", "produced", "published", "dropped")


def _idea_row(r: Any) -> dict[str, Any]:
    return {k: r[k] for k in r.keys()}


def list_ideas() -> list[dict[str, Any]]:
    with after_video.open_db() as conn:
        rows = conn.execute(
            "SELECT * FROM after_video_ideas ORDER BY CASE status WHEN 'dropped' THEN 1 ELSE 0 END, COALESCE(planned_at, '9999'), id DESC"
        ).fetchall()
    return [_idea_row(r) for r in rows]


def similar_topics(title: str, topics: list[str], threshold: float = 0.5) -> list[str]:
    return [t for t in topics if t.strip().lower() != title.strip().lower() and after_video._title_similarity(title, t) >= threshold]


def add_idea(title: str, notes: str = "", planned_at: str = "", source: str = "manual", projects_dir: Path | None = None) -> dict[str, Any]:
    clean = after_video._no_em_dash((title or "").strip())
    if not clean:
        raise ValueError("Enter an idea title.")
    dupes = similar_topics(clean, covered_topics(projects_dir))
    now = after_video._utc_now()
    with after_video.open_db() as conn:
        cur = conn.execute(
            "INSERT INTO after_video_ideas (title, notes, status, planned_at, source, created_at, updated_at) VALUES (?, ?, 'idea', ?, ?, ?, ?)",
            (clean, (notes or "").strip(), planned_at.strip() or None, source, now, now),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM after_video_ideas WHERE id = ?", (cur.lastrowid,)).fetchone()
    rec = _idea_row(row)
    rec["similar_to"] = dupes
    return rec


def update_idea(idea_id: int, **fields: Any) -> dict[str, Any]:
    updates: dict[str, Any] = {}
    if "title" in fields and str(fields["title"] or "").strip():
        updates["title"] = after_video._no_em_dash(str(fields["title"]).strip())
    if "notes" in fields:
        updates["notes"] = str(fields["notes"] or "").strip()
    if "status" in fields:
        st = str(fields["status"] or "").strip()
        if st not in IDEA_STATUSES:
            raise ValueError(f"Status must be one of {', '.join(IDEA_STATUSES)}.")
        updates["status"] = st
    if "planned_at" in fields:
        updates["planned_at"] = str(fields["planned_at"] or "").strip() or None
    if "project_id" in fields:
        updates["project_id"] = str(fields["project_id"] or "").strip() or None
    if not updates:
        raise ValueError("Nothing to update.")
    updates["updated_at"] = after_video._utc_now()
    cols = ", ".join(f"{k} = ?" for k in updates)
    with after_video.open_db() as conn:
        cur = conn.execute(f"UPDATE after_video_ideas SET {cols} WHERE id = ?", (*updates.values(), idea_id))
        conn.commit()
        if cur.rowcount == 0:
            raise ValueError("Idea not found.")
        row = conn.execute("SELECT * FROM after_video_ideas WHERE id = ?", (idea_id,)).fetchone()
    return _idea_row(row)


def delete_idea(idea_id: int) -> bool:
    with after_video.open_db() as conn:
        cur = conn.execute("DELETE FROM after_video_ideas WHERE id = ?", (idea_id,))
        conn.commit()
        return cur.rowcount > 0


_VERDICT_DELAY_H = {"UPLOAD_NOW": 0.0, "PREPARE_NEXT": 6.0, "WAIT": 18.0}


def suggest_next_slot(videos: list[dict[str, Any]], insights: dict[str, Any]) -> dict[str, Any]:
    """Turn the latest video's reach verdict into a concrete next publish time, snapped to the best-performing hour."""
    now = datetime.now(timezone.utc)
    if not videos:
        return {"at": None, "reason": "Track your first published video to get a schedule suggestion."}
    latest = max(videos, key=lambda v: v["published_at"])
    rep = latest.get("latest_report") or {}
    verdict = rep.get("verdict") or (latest.get("metrics") or {}).get("baseline_verdict") or "WAIT"
    earliest = now + timedelta(hours=_VERDICT_DELAY_H.get(verdict, 12.0))
    best_bucket = None
    hours = [g for g in (insights.get("groups") or {}).get("publish_hour_ist", []) if g["avg_views_24h"] is not None]
    if len(hours) >= 2:
        best_bucket = hours[0]["value"]
    target = earliest.astimezone(IST)
    if best_bucket:
        start_h = int(best_bucket[:2])
        cand = target.replace(hour=start_h, minute=30, second=0, microsecond=0)
        if cand < target:
            cand += timedelta(days=1)
        target = cand
    why = f"Latest video '{latest['title']}' verdict is {verdict.replace('_', ' ')}"
    why += f"; best publish window so far is {best_bucket} IST." if best_bucket else "; not enough history yet to pick a best hour."
    return {"at": target.isoformat(), "verdict": verdict, "reason": why}


def build_ideas_prompt(channel_name: str, insights: dict[str, Any], topics: list[str], count: int = 5) -> str:
    return (
        f"You are the content strategist for the YouTube channel '{channel_name or 'this channel'}'.\n"
        f"Suggest {count} NEW video topics in the same niche as the channel's existing videos.\n"
        "Already covered or queued (never repeat or closely rephrase these):\n"
        + ("\n".join(f"- {t}" for t in topics[:40]) or "- (none yet)")
        + "\n\n"
        + ("What has performed on this channel (real data):\n" + insights.get("prompt_text", "") + "\n\n" if insights.get("prompt_text") else "")
        + "Each idea needs a real, verifiable subject (company, founder, product, event) and a first-line hook. "
        "NEVER use em dashes or en dashes.\n"
        'Respond with ONLY a fenced ```json block: {"ideas": [{"title": "working title", "hook": "opening line", "why": "why it fits this channel"}]}'
    )


# ---------------------------------------------------------------------------
# Multi-platform export
# ---------------------------------------------------------------------------

# caption_y_frac: where the word captions sit (fraction of frame height). YouTube Shorts keeps the
# render default (~0.87). Reels and TikTok cover the bottom ~20-25% with their own caption/UI,
# so captions move up into the safe area for those exports.
PLATFORM_SPECS: dict[str, dict[str, Any]] = {
    "reels": {"name": "Instagram Reels", "caption_y_frac": 0.72, "max_sec": 180, "hashtags": 5, "caption_chars": 2200, "suffix": "reels"},
    "tiktok": {"name": "TikTok", "caption_y_frac": 0.70, "max_sec": 600, "hashtags": 4, "caption_chars": 2200, "suffix": "tiktok"},
}


def platform_caption(platform: str, seo_pack: dict[str, Any] | None, fallback_title: str) -> str:
    spec = PLATFORM_SPECS[platform]
    pack = seo_pack or {}
    title = str(pack.get("recommended_title") or fallback_title or "").strip()
    desc = str(pack.get("description") or "")
    first_lines = [ln.strip() for ln in desc.splitlines() if ln.strip() and not ln.strip().startswith("#") and not re.match(r"^\d{1,2}:\d{2}", ln.strip())]
    tags = [h for h in (pack.get("hashtags") or [])][: spec["hashtags"]]
    ents = [str(e) for e in (pack.get("secondary_entities") or [])]
    for e in ents:
        if len(tags) >= spec["hashtags"]:
            break
        tok = "#" + re.sub(r"[^A-Za-z0-9]", "", e)
        if len(tok) > 2 and tok.lower() not in {t.lower() for t in tags}:
            tags.append(tok)
    if platform == "tiktok":
        hook = first_lines[0] if first_lines else title
        body = hook if len(hook) <= 150 else title
        text = f"{body}\n\n{' '.join(tags)}"
    else:
        body = "\n".join(first_lines[:2]) if first_lines else title
        pinned = str(pack.get("pinned_comment") or "").strip()
        text = f"{title}\n\n{body}" + (f"\n\n{pinned}" if pinned else "") + f"\n\n{' '.join(tags)}"
    return after_video._no_em_dash(text.strip())[: spec["caption_chars"]]


def platform_checks(platform: str, duration_sec: float, aspect_ratio: str) -> list[str]:
    spec = PLATFORM_SPECS[platform]
    warns = []
    if duration_sec and duration_sec > spec["max_sec"]:
        warns.append(f"{spec['name']} limit is {spec['max_sec']}s; this video is {duration_sec:.0f}s.")
    if aspect_ratio != "9:16":
        warns.append(f"{spec['name']} expects 9:16 vertical; this project is {aspect_ratio}.")
    return warns
