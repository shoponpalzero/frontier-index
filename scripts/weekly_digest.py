#!/usr/bin/env python3
"""
Frontier Index Weekly — Cloud Intelligence Digest Generator & Publisher (v1.2)

Strict Read-Only Boundary:
  Reads canonical Frontier Index JSON files (`meta.json`, `master_chart.json`,
  `scout_inbox.json`, `specialists.json`, `replaced_log.json`, `health.json`,
  `logo_registry.json`) without ever mutating them.

Outputs (isolated):
  - Single dedicated GitHub Issue thread: "Frontier Index Updates" (label: frontier-index-weekly)
    with invisible HTML idempotency marker <!-- frontier-index-weekly:isoWeek=YYYY-WNN -->
  - reports/YYYY-MM-DD_weekly.md
  - data/latest_weekly.json (camelCase, served via GitHub Pages)
  - data/weekly_digest_state.json (minimal flat camelCase state)

Exit Codes:
  0 = Success (published, dry-run succeeded, or idempotent skip)
  1 = Fatal runtime error (unreadable core data or GitHub publish failure)
  2 = Invalid CLI arguments / configuration
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Literal, Optional, Tuple

import httpx
from pydantic import BaseModel, Field

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from audit_json import is_url_allowed  # noqa: E402
from logo_sync import resolve_rule  # noqa: E402
from pulse_cli import (  # noqa: E402
    DEFAULT_SCOUT_FALLBACK,
    DEFAULT_SCOUT_MODEL,
    call_gemini_json,
    sanitize_untrusted_text,
    utc_now_iso,
    write_json_atomic,
)

SITE_BASE_URL = "https://shoponpalzero.github.io/frontier-index"
ISSUE_TITLE = "Frontier Index Updates"
ISSUE_LABEL = "frontier-index-weekly"
ISSUE_PING_HANDLE = "@shoponpalzero"
MAX_COMMENT_CHARS = 12_000
STALE_SCOUT_DAYS = 7
DHAKA_TZ = dt.timezone(dt.timedelta(hours=6))


# ---------------------------------------------------------------------------
# Strict Pydantic Schema for Gemini Structured Output (Never Raw Markdown)
# ---------------------------------------------------------------------------

class AtGlanceItem(BaseModel):
    model: str = Field(min_length=1, max_length=80)
    provider: str = Field(default="", max_length=60)
    summary: str = Field(min_length=5, max_length=280)
    sourceUrl: Optional[str] = None
    sourceLabel: Optional[str] = Field(default=None, max_length=40)


class LeadingRow(BaseModel):
    category: str = Field(min_length=2, max_length=60)
    model: str = Field(min_length=1, max_length=80)
    provider: str = Field(default="", max_length=60)
    note: str = Field(min_length=3, max_length=180)
    isProvisional: bool = False


class ModelTip(BaseModel):
    model: str = Field(min_length=1, max_length=80)
    provider: str = Field(default="", max_length=60)
    badge: str = Field(default="Worth Trying", max_length=40)
    field: str = Field(min_length=2, max_length=90)
    intro: str = Field(min_length=5, max_length=260)
    pros: str = Field(min_length=5, max_length=260)
    cons: str = Field(min_length=5, max_length=260)
    howToTry: str = Field(min_length=5, max_length=260)
    sourceUrl: Optional[str] = None
    sourceLabel: Optional[str] = Field(default=None, max_length=40)


class WeeklySynthesisOutput(BaseModel):
    hasMaterialChanges: bool = False
    atGlance: List[AtGlanceItem] = Field(default_factory=list, max_length=4)
    leadingSnapshots: List[LeadingRow] = Field(default_factory=list, max_length=5)
    unchangedCategoriesNote: str = Field(default="", max_length=180)
    tipsToTry: List[ModelTip] = Field(default_factory=list, max_length=3)


# ---------------------------------------------------------------------------
# Pure Helpers: Dates, Sanitization, Icon Rendering & Materiality
# ---------------------------------------------------------------------------

def dhaka_today() -> dt.date:
    return dt.datetime.now(DHAKA_TZ).date()


def format_iso_week(d: dt.date) -> str:
    iso = d.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def format_display_date(d: dt.date) -> str:
    return f"{d.strftime('%a, %b')} {d.day}, {d.year}"


def format_window_label(start: dt.date, end: dt.date) -> str:
    return f"{start.strftime('%b')} {start.day} – {end.strftime('%b')} {end.day} (Asia/Dhaka)"


def sanitize_display_text(text: Any, max_len: int = 280) -> str:
    """Escape raw HTML angle brackets and strip stray @mentions so untrusted strings stay safe."""
    s = sanitize_untrusted_text(text, max_len=max_len)
    # Strip any @mentions (GitHub notification spam vector)
    s = re.sub(r"(?<!\w)@([A-Za-z0-9_-]{1,39})", r"\1", s)
    # Escape < and > so raw HTML tags cannot inject into Markdown while keeping '&' clean
    s = s.replace("<", "&lt;").replace(">", "&gt;")
    return s


def safe_inline_link(url: Optional[str], label: Optional[str]) -> str:
    if not url or not is_url_allowed(str(url).strip()):
        return ""
    clean_url = str(url).strip()
    clean_label = sanitize_display_text(label or "Source", max_len=40).replace("[", "(").replace("]", ")")
    return f"[{clean_label}]({clean_url})"


CHAT_GLYPH_MAP: Dict[str, str] = {
    "claude": "✳",
    "anthropic": "✳",
    "gemini": "✦",
    "gemma": "✦",
    "google": "✦",
    "openai": "◉",
    "meta": "◈",
    "qwen": "❖",
    "alibaba": "❖",
    "deepseek": "◆",
    "mistral": "▦",
    "nvidia": "▲",
    "kling": "▶",
    "pixverse": "▶",
    "lightricks": "▶",
    "flux": "✧",
    "bfl": "✧",
    "elevenlabs": "♪",
    "fishaudio": "♪",
    "openrouter": "⇄",
    "huggingface": "☺",
    "kimi": "☾",
    "groq": "⚡",
    "fal": "◇",
    "zai": "⬡",
    "liquid": "◐",
    "salesforce": "☁",
}


def render_inline_icon(
    model_text: str,
    provider_text: str,
    surface: Literal["github", "chat"],
    logo_registry: Dict[str, Any],
    pending_slugs: List[str],
) -> str:
    """
    Resolve an AI lab logo from `logo_registry.json` and render surface-optimal inline markup:
      - github: 16x16 <picture> with lightFile/darkFile when variants differ, else <img>, with ?v=hash8
      - chat:   crisp inline Unicode brand glyph (no remote image URLs that trigger 'Tap to load',
                oversized block images, or Mobile 'Preview unavailable' in Antigravity chat)
    Unresolved brands degrade cleanly to empty string (bold text only) and record a slug hint.
    """
    aliases = logo_registry.get("aliases") or []
    icons = logo_registry.get("icons") or {}
    rule = resolve_rule(model_text, provider_text, aliases)
    if not rule or rule.get("slug") not in icons:
        raw_guess = re.sub(r"[^a-z0-9-]+", "", (provider_text or model_text or "").strip().lower().split()[0] if (provider_text or model_text or "").strip() else "")
        if raw_guess and len(raw_guess) >= 2 and raw_guess not in pending_slugs:
            pending_slugs.append(raw_guess)
        return ""

    slug = rule["slug"]
    info = icons[slug]
    label = sanitize_display_text(info.get("label") or rule.get("label") or slug, max_len=40).replace('"', "")
    h8 = str(info.get("svgHash8") or "").strip()
    suffix = f"?v={h8}" if h8 else ""

    light_rel = str(info.get("lightFile") or info.get("file") or "")
    dark_rel = str(info.get("darkFile") or info.get("file") or "")
    if not light_rel:
        return ""

    if surface == "chat":
        glyph = CHAT_GLYPH_MAP.get(slug, "▪")
        return f"{glyph} "

    light_url = f"{SITE_BASE_URL}/{light_rel}{suffix}"
    dark_url = f"{SITE_BASE_URL}/{dark_rel}{suffix}"

    if light_rel != dark_rel:
        return (
            f'<picture>'
            f'<source media="(prefers-color-scheme: dark)" srcset="{dark_url}">'
            f'<source media="(prefers-color-scheme: light)" srcset="{light_url}">'
            f'<img alt="{label}" src="{light_url}" width="16" height="16">'
            f"</picture> "
        )
    return f'<img src="{light_url}" width="16" height="16" alt="{label}"> '


def _parse_iso_date(val: Any) -> Optional[dt.date]:
    try:
        return dt.date.fromisoformat(str(val or "").strip()[:10])
    except ValueError:
        return None


def load_canonical_inputs(repo_root: Path) -> Dict[str, Any]:
    """Read all 6 canonical core JSONs + logo_registry.json strictly read-only."""
    data_dir = repo_root / "data"
    required = ["meta.json", "master_chart.json", "scout_inbox.json", "specialists.json", "replaced_log.json", "health.json"]
    bundle: Dict[str, Any] = {}
    for fname in required:
        p = data_dir / fname
        if not p.exists():
            raise FileNotFoundError(f"Missing required canonical input: {p}")
        bundle[fname[:-5]] = json.loads(p.read_text(encoding="utf-8"))

    reg_path = data_dir / "logo_registry.json"
    bundle["logo_registry"] = json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.exists() else {"aliases": [], "icons": {}}
    return bundle


def load_weekly_state(state_path: Path) -> Dict[str, Any]:
    default_state: Dict[str, Any] = {
        "schemaVersion": "1.0",
        "issueNumber": None,
        "issueNodeId": None,
        "artifactsPublishedIsoWeek": None,
        "issuePostedIsoWeek": None,
        "lastPublishedAtUtc": None,
        "lastStatus": None,
        "pendingLogoSlugs": [],
    }
    if not state_path.exists():
        return default_state
    try:
        parsed = json.loads(state_path.read_text(encoding="utf-8"))
        if isinstance(parsed, dict):
            return {**default_state, **parsed}
    except Exception:
        pass
    return default_state


def extract_7day_material_context(
    canonical: Dict[str, Any],
    as_of: dt.date,
) -> Dict[str, Any]:
    """Filter canonical scout_inbox & replaced_log to the 7-day window and assess freshness."""
    window_start = as_of - dt.timedelta(days=7)
    meta = canonical["meta"]
    health = canonical["health"]
    inbox = canonical["scout_inbox"]
    replaced = canonical["replaced_log"]
    chart = canonical["master_chart"]

    last_scout_date = _parse_iso_date(meta.get("lastScoutDate"))
    scout_stale = last_scout_date is None or (as_of - last_scout_date).days > STALE_SCOUT_DAYS
    health_degraded = str(health.get("status", "")).lower() == "degraded"

    recent_replacements: List[Dict[str, Any]] = []
    for entry in replaced.get("entries") or []:
        ed = _parse_iso_date(entry.get("date"))
        if ed and window_start <= ed <= as_of:
            recent_replacements.append(entry)

    recent_signals: List[Dict[str, Any]] = []
    for sig in (inbox.get("signals") or []) + (inbox.get("archivedSignals") or []):
        sd = _parse_iso_date(sig.get("scoutDate"))
        if sd and window_start <= sd <= as_of:
            recent_signals.append(sig)

    # Compact leaderboard snapshot for prompt grounding
    leaders: List[Dict[str, Any]] = []
    for cat in chart.get("categories") or []:
        podium = cat.get("podium") or []
        top = podium[0] if podium else {}
        leaders.append({
            "id": cat.get("id"),
            "name": cat.get("name"),
            "leader": top.get("name"),
            "provider": top.get("provider"),
            "score": top.get("compositeScore"),
            "specialty": top.get("specialty"),
            "freeCloud": (cat.get("freeCloudApi") or {}).get("model"),
            "budgetZdr": (cat.get("ultraCheapPrivateApi") or {}).get("model"),
            "localGpu": (cat.get("localGpuOpenWeight") or {}).get("model"),
        })

    return {
        "asOf": as_of.isoformat(),
        "windowStart": window_start.isoformat(),
        "lastScoutDate": meta.get("lastScoutDate"),
        "lastChartMergeDate": meta.get("lastChartMergeDate"),
        "scoutStale": scout_stale,
        "healthDegraded": health_degraded,
        "degradedSources": health.get("degradedSources") or [],
        "recentReplacements": recent_replacements,
        "recentSignals": recent_signals,
        "leaders": leaders,
    }


def _build_deterministic_fallback(context: Dict[str, Any]) -> WeeklySynthesisOutput:
    """Zero-LLM deterministic digest built purely from canonical JSONs when Gemini is unavailable."""
    at_glance: List[AtGlanceItem] = []
    for rep in context["recentReplacements"][:2]:
        at_glance.append(
            AtGlanceItem(
                model=str(rep.get("replacedBy") or "New Leader"),
                provider="",
                summary=f"Replaced {rep.get('replacedModel', 'previous leader')} in {rep.get('category', 'core chart')}: {rep.get('reason', 'verified benchmark win')}.",
                sourceUrl=rep.get("sourceUrl"),
                sourceLabel="Frontier Index",
            )
        )
    for sig in context["recentSignals"][: max(0, 3 - len(at_glance))]:
        at_glance.append(
            AtGlanceItem(
                model=str(sig.get("signal") or "Emerging Model"),
                provider="",
                summary=f"Provisional 3-day Scout signal in {sig.get('category', 'AI models')}: {sig.get('summary', 'flagged for upcoming biweekly merge')}",
                sourceUrl=sig.get("sourceUrl"),
                sourceLabel="Scout Signal",
            )
        )

    has_changes = len(at_glance) > 0
    if not at_glance:
        top_code = next((l for l in context["leaders"] if l.get("id") == "coding-agents"), context["leaders"][0] if context["leaders"] else {})
        at_glance.append(
            AtGlanceItem(
                model=str(top_code.get("leader") or "Frontier Index"),
                provider=str(top_code.get("provider") or ""),
                summary="Quiet week across the core leaderboards — no verified replacements or major price disruptions cleared the threshold.",
                sourceUrl=f"{SITE_BASE_URL}/",
                sourceLabel="Dashboard",
            )
        )

    leading_rows: List[LeadingRow] = []
    priority_ids = ("coding-agents", "web-ui-3d", "video-generation")
    for cid in priority_ids:
        match = next((l for l in context["leaders"] if l.get("id") == cid), None)
        if match and match.get("leader"):
            leading_rows.append(
                LeadingRow(
                    category=str(match.get("name") or cid),
                    model=str(match["leader"]),
                    provider=str(match.get("provider") or ""),
                    note=f"Holds #1 ({match.get('score')} pts) — {str(match.get('specialty') or 'top canonical pick')[:90]}",
                    isProvisional=False,
                )
            )

    # Pick 1 warm tip from recent signals or top open-weight/budget track
    tips: List[ModelTip] = []
    if context["recentSignals"]:
        s0 = context["recentSignals"][0]
        tips.append(
            ModelTip(
                model=str(s0.get("signal") or "Scout Candidate"),
                provider="",
                badge="Provisional",
                field=str(s0.get("category") or "AI workflows"),
                intro=f"Flagged by our 3-day Scout as an emerging contender in {s0.get('category', 'this track')}.",
                pros=str(s0.get("summary") or "Strong early momentum in independent community benchmarks."),
                cons="Still provisional until independent held-out evaluation clears our biweekly merge gate.",
                howToTry="Try it on one non-critical test prompt this weekend and compare output quality against your current default.",
                sourceUrl=s0.get("sourceUrl"),
                sourceLabel="Source",
            )
        )
    else:
        coding = next((l for l in context["leaders"] if l.get("id") == "coding-agents"), None)
        local_m = (coding or {}).get("localGpu") or "Qwen open-weight"
        tips.append(
            ModelTip(
                model=str(local_m),
                provider="",
                badge="Stack Tip",
                field="local coding & JSON automation",
                intro="With no major flagship shake-up this week, it is a great time to tune a fast Two-Tier Model Stack.",
                pros="Zero marginal token cost for local scaffolding, regex refactors, and repetitive script cleanup.",
                cons="Reserve complex multi-file architecture and final UI polish for your flagship cloud model.",
                howToTry="Route one routine local script refactor through your Local GPU track first, then run a quick flagship review pass.",
                sourceUrl=f"{SITE_BASE_URL}/",
                sourceLabel="Dashboard",
            )
        )

    return WeeklySynthesisOutput(
        hasMaterialChanges=has_changes,
        atGlance=at_glance,
        leadingSnapshots=leading_rows,
        unchangedCategoriesNote="Unchanged across remaining text, image, voice TTS, STT, and bulk automation tracks.",
        tipsToTry=tips,
    )


def synthesize_weekly_content(
    context: Dict[str, Any],
    *,
    gemini_caller: Optional[Callable[..., str]] = None,
) -> Tuple[WeeklySynthesisOutput, bool, Optional[str]]:
    """
    Synthesize warm, verified weekly editorial content via pulse_cli.call_gemini_json
    (with Google Search Grounding for 7-day launches & pros/cons).
    Returns (output, llm_degraded, degrade_note).
    """
    if gemini_caller is None and not os.getenv("GEMINI_API_KEY", "").strip():
        return _build_deterministic_fallback(context), True, "Live web synthesis unavailable (GEMINI_API_KEY unset); generated from canonical Frontier Index data."

    prompt = (
        "You are the editor of 'Frontier Index Updates', a warm, practical weekly AI model briefing "
        "for a solo creative technologist & developer working on coding/agents, web/UI design, "
        "YouTube scripts/video/audio, and automated cloud workflows.\n\n"
        f"Reporting window: {context['windowStart']} to {context['asOf']} (Asia/Dhaka).\n"
        "Use ONLY verified evidence from the canonical Frontier Index data below plus live Google Search "
        "grounding for genuine launches/updates in this 7-day window (Artificial Analysis, LMArena, "
        "DesignArena, OpenRouter, Hugging Face, or official provider release notes). Never invent scores, "
        "prices, or URLs. Tag any unmerged newcomer as Provisional.\n\n"
        "Editorial rules:\n"
        "- atGlance: 1 to 3 crisp bullets on what genuinely changed and why it matters. If nothing material "
        "  changed, set hasMaterialChanges=false and give 1 calm bullet confirming steady leaderboards.\n"
        "- leadingSnapshots: 2 to 4 highest-priority or changed categories from the canonical leaders below; "
        "  summarize unchanged categories in unchangedCategoriesNote.\n"
        "- tipsToTry: 1 to 2 warm, friendly, personalized model spotlights on promising/newly launched models "
        "  (or a practical Two-Tier stack tip on a quiet week), explaining what field each excels in, "
        "  honest pros & cons, and a concrete way to try it.\n"
        "- Keep URLs strictly to official/benchmark HTTPS links (no phishing or made-up links).\n\n"
        "<canonical_context>\n"
        + json.dumps(
            {
                "lastScoutDate": context["lastScoutDate"],
                "lastChartMergeDate": context["lastChartMergeDate"],
                "recentReplacements": context["recentReplacements"],
                "recentSignals": context["recentSignals"][:8],
                "leaders": context["leaders"],
            },
            ensure_ascii=False,
        )
        + "\n</canonical_context>"
    )

    model = os.getenv("GEMINI_WEEKLY_MODEL", DEFAULT_SCOUT_MODEL)
    fallback = os.getenv("GEMINI_WEEKLY_FALLBACK", DEFAULT_SCOUT_FALLBACK)
    try:
        raw = call_gemini_json(
            prompt=prompt,
            json_schema=WeeklySynthesisOutput.model_json_schema(),
            model=model,
            fallback_model=fallback,
            enable_google_search=True,
            gemini_caller=gemini_caller,
        )
        parsed = WeeklySynthesisOutput.model_validate(raw)
        if not parsed.atGlance or not parsed.tipsToTry:
            raise ValueError("Gemini output missing required atGlance or tipsToTry sections")
        return parsed, False, None
    except Exception as exc:
        err_short = sanitize_untrusted_text(str(exc), max_len=140)
        return (
            _build_deterministic_fallback(context),
            True,
            f"Live synthesis degraded ({err_short}); generated from canonical Frontier Index data.",
        )


def render_digest_markdown(
    content: WeeklySynthesisOutput,
    *,
    as_of: dt.date,
    status: Literal["complete", "quiet", "partial"],
    partial_note: Optional[str],
    surface: Literal["github", "chat"],
    logo_registry: Dict[str, Any],
    pending_slugs: List[str],
) -> str:
    """Deterministically render streamlined Frontier Index Updates Markdown from validated schema."""
    window_start = as_of - dt.timedelta(days=7)
    lines: List[str] = [
        f"# {ISSUE_TITLE}",
        f"**{format_display_date(as_of)}** · {format_window_label(window_start, as_of)}",
    ]

    # Only show a brief warning line when status is partial/degraded (never clutter healthy/quiet runs)
    if status == "partial" and partial_note:
        lines.append(f"\n> *Note: {sanitize_display_text(partial_note, 220)}*")

    lines.append("\n## At a glance")
    for item in content.atGlance[:4]:
        ico = render_inline_icon(item.model, item.provider, surface, logo_registry, pending_slugs)
        model_s = sanitize_display_text(item.model, 80)
        summary_s = sanitize_display_text(item.summary, 280)
        link_s = safe_inline_link(item.sourceUrl, item.sourceLabel)
        tail = f" ({link_s})" if link_s else ""
        lines.append(f"- {ico}**{model_s}** — {summary_s}{tail}")

    lines.append("\n## Leading models")
    if content.leadingSnapshots:
        lines.append("| Category | Current leader |")
        lines.append("| :--- | :--- |")
        for row in content.leadingSnapshots[:5]:
            ico = render_inline_icon(row.model, row.provider, surface, logo_registry, pending_slugs)
            cat_s = sanitize_display_text(row.category, 60).replace("|", "/")
            model_s = sanitize_display_text(row.model, 80).replace("|", "/")
            note_s = sanitize_display_text(row.note, 180).replace("|", "/")
            prov_tag = " *(Provisional)*" if row.isProvisional else ""
            lines.append(f"| **{cat_s}** | {ico}**{model_s}**{prov_tag} — {note_s} |")
        if content.unchangedCategoriesNote.strip():
            unch_s = sanitize_display_text(content.unchangedCategoriesNote, 180).replace("|", "/")
            lines.append(f"| **Other tracks** | {unch_s} |")

    lines.append(f"\nExplore full Pareto charts & A/B radars on the [Frontier Index Dashboard]({SITE_BASE_URL}/).")

    lines.append("\n## Tips & Models to Try")
    for tip in content.tipsToTry[:3]:
        ico = render_inline_icon(tip.model, tip.provider, surface, logo_registry, pending_slugs)
        model_s = sanitize_display_text(tip.model, 80)
        badge_s = sanitize_display_text(tip.badge, 40)
        field_s = sanitize_display_text(tip.field, 90)
        intro_s = sanitize_display_text(tip.intro, 260)
        pros_s = sanitize_display_text(tip.pros, 260)
        cons_s = sanitize_display_text(tip.cons, 260)
        try_s = sanitize_display_text(tip.howToTry, 260)
        link_s = safe_inline_link(tip.sourceUrl, tip.sourceLabel)
        link_tail = f" ({link_s})" if link_s else ""

        lines.append(f"- {ico}**{model_s}** *({badge_s})* — Excels at **{field_s}**. {intro_s}{link_tail}")
        lines.append(f"  - **Pros:** {pros_s}")
        lines.append(f"  - **Cons:** {cons_s}")
        lines.append(f"  - **How to try it:** {try_s}")

    rendered = "\n".join(lines).strip() + "\n"
    if len(rendered) > MAX_COMMENT_CHARS:
        rendered = rendered[: MAX_COMMENT_CHARS - 80].rstrip() + f"\n\n*(Truncated — see [Frontier Index Dashboard]({SITE_BASE_URL}/).)*\n"
    return rendered


# ---------------------------------------------------------------------------
# GitHub Issue Publisher (Two-Phase HTML-Marker Idempotency + Best-Effort Pin)
# ---------------------------------------------------------------------------

def build_github_comment_body(iso_week: str, markdown_github: str) -> str:
    marker = f"<!-- frontier-index-weekly:isoWeek={iso_week} -->"
    return f"{marker}\n{markdown_github.rstrip()}\n\n<sub>{ISSUE_PING_HANDLE} · {iso_week}</sub>\n"


def _gh_headers(token: str) -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _ensure_label(client: httpx.Client, repo: str, headers: Dict[str, str]) -> None:
    r = client.get(f"https://api.github.com/repos/{repo}/labels/{ISSUE_LABEL}", headers=headers, timeout=15.0)
    if r.status_code == 200:
        return
    client.post(
        f"https://api.github.com/repos/{repo}/labels",
        headers=headers,
        json={"name": ISSUE_LABEL, "color": "65ADFF", "description": "Weekly Frontier Index Updates thread"},
        timeout=15.0,
    )


def _best_effort_pin_issue(client: httpx.Client, issue_node_id: Optional[str], headers: Dict[str, str]) -> None:
    if not issue_node_id:
        return
    try:
        resp = client.post(
            "https://api.github.com/graphql",
            headers=headers,
            json={
                "query": "mutation($id:ID!){pinIssue(input:{issueId:$id}){issue{id}}}",
                "variables": {"id": issue_node_id},
            },
            timeout=15.0,
        )
        data = resp.json() if resp.status_code == 200 else {"errors": [resp.status_code]}
        if data.get("errors"):
            print(
                "[WEEKLY INFO] Best-effort GraphQL pinIssue skipped (GITHUB_TOKEN lacks pin permission); "
                "you can pin 'Frontier Index Updates' once in the GitHub UI.",
                flush=True,
            )
    except Exception:
        print("[WEEKLY INFO] Best-effort GraphQL pinIssue skipped.", flush=True)


def publish_to_github_issue(
    *,
    repo: str,
    token: str,
    iso_week: str,
    markdown_github: str,
    state: Dict[str, Any],
    force_republish: bool = False,
    http_client: Optional[httpx.Client] = None,
) -> Tuple[int, Optional[str], str]:
    """
    Discover or create the single dedicated 'Frontier Index Updates' Issue by label,
    then post or update the weekly comment idempotently via HTML marker.
    Returns (issue_number, issue_node_id, comment_html_url).
    """
    headers = _gh_headers(token)
    own_client = http_client is None
    client = http_client or httpx.Client(follow_redirects=True)
    try:
        _ensure_label(client, repo, headers)

        issue_num: Optional[int] = None
        issue_node_id: Optional[str] = None

        # 1) Discover open issue by label first (never hardcode issue #2)
        r_list = client.get(
            f"https://api.github.com/repos/{repo}/issues",
            headers=headers,
            params={"state": "open", "labels": ISSUE_LABEL, "per_page": 10},
            timeout=20.0,
        )
        r_list.raise_for_status()
        for item in r_list.json():
            if "pull_request" not in item:
                issue_num = int(item["number"])
                issue_node_id = item.get("node_id")
                break

        # 2) Create dedicated thread if none exists yet
        if issue_num is None:
            intro_body = (
                f"Dedicated chronological thread for **Frontier Index Weekly** updates (Fridays, Asia/Dhaka).\n\n"
                f"Live Dashboard: {SITE_BASE_URL}/"
            )
            r_create = client.post(
                f"https://api.github.com/repos/{repo}/issues",
                headers=headers,
                json={"title": ISSUE_TITLE, "body": intro_body, "labels": [ISSUE_LABEL]},
                timeout=20.0,
            )
            r_create.raise_for_status()
            created = r_create.json()
            issue_num = int(created["number"])
            issue_node_id = created.get("node_id")
            _best_effort_pin_issue(client, issue_node_id, headers)

        # 3) Check recent comments for HTML idempotency marker before posting
        marker = f"<!-- frontier-index-weekly:isoWeek={iso_week} -->"
        r_comments = client.get(
            f"https://api.github.com/repos/{repo}/issues/{issue_num}/comments",
            headers=headers,
            params={"per_page": 30, "direction": "desc", "sort": "created"},
            timeout=20.0,
        )
        r_comments.raise_for_status()
        existing_comment: Optional[Dict[str, Any]] = None
        for cm in r_comments.json():
            if marker in str(cm.get("body") or ""):
                existing_comment = cm
                break

        comment_body = build_github_comment_body(iso_week, markdown_github)

        if existing_comment is not None and not force_republish:
            return issue_num, issue_node_id, str(existing_comment["html_url"])

        if existing_comment is not None and force_republish:
            cid = existing_comment["id"]
            r_upd = client.patch(
                f"https://api.github.com/repos/{repo}/issues/comments/{cid}",
                headers=headers,
                json={"body": comment_body},
                timeout=20.0,
            )
            r_upd.raise_for_status()
            return issue_num, issue_node_id, str(r_upd.json()["html_url"])

        r_post = client.post(
            f"https://api.github.com/repos/{repo}/issues/{issue_num}/comments",
            headers=headers,
            json={"body": comment_body},
            timeout=20.0,
        )
        r_post.raise_for_status()
        return issue_num, issue_node_id, str(r_post.json()["html_url"])
    finally:
        if own_client:
            client.close()


# ---------------------------------------------------------------------------
# End-to-End Orchestrator
# ---------------------------------------------------------------------------

def run_weekly_digest(
    repo_root: Path,
    *,
    dry_run: bool = False,
    force_republish: bool = False,
    as_of: Optional[dt.date] = None,
    preview_out: Optional[Path] = None,
    gemini_caller: Optional[Callable[..., str]] = None,
    github_client: Optional[httpx.Client] = None,
) -> int:
    today = as_of or dhaka_today()
    iso_week = format_iso_week(today)
    data_dir = repo_root / "data"
    state_path = data_dir / "weekly_digest_state.json"
    latest_path = data_dir / "latest_weekly.json"

    canonical = load_canonical_inputs(repo_root)
    state = load_weekly_state(state_path)

    # Idempotency check: skip ONLY when BOTH phases completed for this ISO week
    already_complete = (
        state.get("artifactsPublishedIsoWeek") == iso_week
        and state.get("issuePostedIsoWeek") == iso_week
    )
    if already_complete and not force_republish and not dry_run:
        print(f"[WEEKLY SKIP] {iso_week} already published (both artifacts & issue). Exiting 0.", flush=True)
        return 0

    context = extract_7day_material_context(canonical, today)
    content, llm_degraded, llm_note = synthesize_weekly_content(context, gemini_caller=gemini_caller)

    # Classify status strictly: complete | quiet | partial
    partial_reasons: List[str] = []
    if context["scoutStale"]:
        partial_reasons.append(f"canonical Scout data is older than {STALE_SCOUT_DAYS} days (last: {context['lastScoutDate']})")
    if context["healthDegraded"]:
        partial_reasons.append("one or more upstream Scout feeds reported degraded health")
    if llm_degraded and llm_note:
        partial_reasons.append(llm_note)

    if partial_reasons:
        status: Literal["complete", "quiet", "partial"] = "partial"
        partial_note: Optional[str] = "; ".join(partial_reasons)
    elif not content.hasMaterialChanges:
        status = "quiet"
        partial_note = None
    else:
        status = "complete"
        partial_note = None

    pending_slugs: List[str] = list(state.get("pendingLogoSlugs") or [])
    logo_reg = canonical["logo_registry"]

    md_github = render_digest_markdown(
        content,
        as_of=today,
        status=status,
        partial_note=partial_note,
        surface="github",
        logo_registry=logo_reg,
        pending_slugs=pending_slugs,
    )
    md_chat = render_digest_markdown(
        content,
        as_of=today,
        status=status,
        partial_note=partial_note,
        surface="chat",
        logo_registry=logo_reg,
        pending_slugs=pending_slugs,
    )

    if dry_run:
        if preview_out is not None:
            preview_out.parent.mkdir(parents=True, exist_ok=True)
            preview_out.write_text(md_github, encoding="utf-8")
        print(
            f"[WEEKLY DRY-RUN] isoWeek={iso_week} date={today.isoformat()} status={status} "
            f"chars_gh={len(md_github)} chars_chat={len(md_chat)} pending_logos={len(pending_slugs)}",
            flush=True,
        )
        return 0

    # Phase 1 (K): Post/Update GitHub Issue Comment FIRST so real githubIssueUrl is captured
    gh_token = os.getenv("GITHUB_TOKEN", "").strip()
    gh_repo = os.getenv("GITHUB_REPOSITORY", "shoponpalzero/frontier-index").strip()
    if not gh_token:
        raise RuntimeError("GITHUB_TOKEN is required for non-dry-run publishing to GitHub Issues.")

    issue_num, issue_node_id, comment_url = publish_to_github_issue(
        repo=gh_repo,
        token=gh_token,
        iso_week=iso_week,
        markdown_github=md_github,
        state=state,
        force_republish=force_republish,
        http_client=github_client,
    )

    # Determine revision counter for latest_weekly.json
    prev_revision = 0
    if latest_path.exists():
        try:
            prev_latest = json.loads(latest_path.read_text(encoding="utf-8"))
            if prev_latest.get("isoWeek") == iso_week:
                prev_revision = int(prev_latest.get("revision") or 1)
        except Exception:
            prev_revision = 0
    revision = (prev_revision + 1) if (force_republish and prev_revision > 0) else max(1, prev_revision)

    # Phase 2 (I): Atomic write of isolated artifacts (NEVER touches core 6 JSONs!)
    report_path = repo_root / "reports" / f"{today.isoformat()}_weekly.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_tmp = report_path.with_suffix(".md.tmp")
    report_tmp.write_text(md_github, encoding="utf-8")
    report_tmp.replace(report_path)

    now_utc = utc_now_iso()
    window_start = today - dt.timedelta(days=7)

    latest_doc = {
        "schemaVersion": "1.0",
        "isoWeek": iso_week,
        "revision": revision,
        "issueDate": today.isoformat(),
        "windowStart": window_start.isoformat(),
        "windowEnd": today.isoformat(),
        "generatedAtUtc": now_utc,
        "status": status,
        "githubIssueUrl": comment_url,
        "markdownGithub": md_github,
        "markdownChat": md_chat,
    }
    write_json_atomic(latest_path, latest_doc)

    new_state = {
        "schemaVersion": "1.0",
        "issueNumber": issue_num,
        "issueNodeId": issue_node_id,
        "artifactsPublishedIsoWeek": iso_week,
        "issuePostedIsoWeek": iso_week,
        "lastPublishedAtUtc": now_utc,
        "lastStatus": status,
        "pendingLogoSlugs": pending_slugs[:20],
    }
    write_json_atomic(state_path, new_state)

    print(
        f"[WEEKLY OK] isoWeek={iso_week} rev={revision} status={status} issue=#{issue_num} url={comment_url}",
        flush=True,
    )
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Frontier Index Weekly Intelligence Digest Generator")
    parser.add_argument("--dry-run", action="store_true", help="Synthesize and render without mutating repo or GitHub Issues")
    parser.add_argument("--force-republish", action="store_true", help="Re-synthesize current ISO week and update Issue comment in place")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--as-of", type=str, default=None, help="Override reporting date (YYYY-MM-DD, Asia/Dhaka)")
    parser.add_argument("--preview-out", type=Path, default=None, help="Optional file path to save dry-run Markdown preview")
    args = parser.parse_args(argv)

    as_of_date: Optional[dt.date] = None
    if args.as_of:
        try:
            as_of_date = dt.date.fromisoformat(args.as_of)
        except ValueError:
            print(f"[WEEKLY ERROR] Invalid --as-of date (expected YYYY-MM-DD): {args.as_of}", file=sys.stderr)
            return 2

    try:
        return run_weekly_digest(
            args.repo_root.resolve(),
            dry_run=args.dry_run,
            force_republish=args.force_republish,
            as_of=as_of_date,
            preview_out=args.preview_out,
        )
    except Exception as exc:
        print(f"[WEEKLY FATAL] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
