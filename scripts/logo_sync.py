#!/usr/bin/env python3
"""
Frontier Pulse — Self-Healing Brand Logo Pool Engine (`assets/logos/` + `data/logo_registry.json`)

3-Tier Sanctioned Cascade:
  Tier 1: @lobehub/icons-static-svg (MIT, 1,000+ normalized square AI brand SVGs; prefers *-color.svg)
  Tier 2: simple-icons (CC0-1.0, general tech/enterprise brands such as Salesforce)
  Tier 3: Model -> Parent Lab alias resolution + safe CSS monogram fallback (never broken images)

Security Guardrails:
  - Strict SVG sanitizer strips/rejects <script>, <foreignObject>, on* handlers,
    javascript:/data: URLs, external <image href="http...">, and files > 25 KB.
  - Per-source failure isolated: CDN outages degrade gracefully without failing pipelines.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import httpx

LOBE_NPM_LATEST = "https://registry.npmjs.org/@lobehub/icons-static-svg/latest"
LOBE_UNPKG_BASE = "https://unpkg.com/@lobehub/icons-static-svg@{version}/icons"
SIMPLE_ICONS_BASE = "https://cdn.jsdelivr.net/npm/simple-icons@latest/icons"

MAX_SVG_BYTES = 25 * 1024

# Ordered model-first -> parent-lab fallback rules.
# Earlier entries take precedence so iconic models show their own mark
# (e.g., Claude burst for Claude, Gemini sparkle for Gemini, Qwen mark for Qwen)
# while newer or unmapped models seamlessly inherit their parent lab logo.
DEFAULT_ALIAS_RULES: List[Dict[str, Any]] = [
    # Iconic Model-Level Marks (Priority 1)
    {"match": ["claude"], "slug": "claude", "label": "Claude (Anthropic)", "preferColor": True},
    {"match": ["gemini", "nano banana", "veo"], "slug": "gemini", "label": "Google Gemini", "preferColor": True},
    {"match": ["gemma"], "slug": "gemma", "label": "Google Gemma", "preferColor": True},
    {"match": ["qwen", "wan 3", "wan-3", "wan 2", "wan2"], "slug": "qwen", "label": "Qwen (Alibaba)", "preferColor": True},
    {"match": ["flux"], "slug": "flux", "label": "FLUX (Black Forest Labs)", "preferColor": False},
    {"match": ["deepseek"], "slug": "deepseek", "label": "DeepSeek", "preferColor": True},
    {"match": ["kling"], "slug": "kling", "label": "Kling AI", "preferColor": True},
    {"match": ["pixverse"], "slug": "pixverse", "label": "PixVerse", "preferColor": True},
    {"match": ["mistral", "voxtral", "nemochonk"], "slug": "mistral", "label": "Mistral AI", "preferColor": True},
    {"match": ["elevenlabs", "eleven v", "scribe v"], "slug": "elevenlabs", "label": "ElevenLabs", "preferColor": False},
    {"match": ["fish audio", "fishaudio"], "slug": "fishaudio", "label": "Fish Audio", "preferColor": False},
    {"match": ["lightricks", "ltx-"], "slug": "lightricks", "label": "Lightricks", "preferColor": False},
    {"match": ["liquid", "lfm-"], "slug": "liquid", "label": "Liquid AI", "preferColor": False},
    {"match": ["nemotron", "nvidia"], "slug": "nvidia", "label": "NVIDIA", "preferColor": True},
    {"match": ["z-ai", "glm-", "zhipu"], "slug": "zai", "label": "Z.AI (Zhipu)", "preferColor": False},
    # Parent Lab / Platform Marks (Priority 2 Fallback)
    {"match": ["anthropic", "fable"], "slug": "anthropic", "label": "Anthropic", "preferColor": False},
    {"match": ["openai", "gpt-", "gpt ", "whisper", "chatgpt"], "slug": "openai", "label": "OpenAI", "preferColor": False},
    {"match": ["google"], "slug": "google", "label": "Google", "preferColor": True},
    {"match": ["meta", "muse ", "muse-", "llama"], "slug": "meta", "label": "Meta", "preferColor": True},
    {"match": ["alibaba", "funaudio", "fun-realtime"], "slug": "alibaba", "label": "Alibaba Cloud", "preferColor": True},
    {"match": ["black forest"], "slug": "bfl", "label": "Black Forest Labs", "preferColor": False},
    {"match": ["salesforce", "sov-transcribe"], "slug": "salesforce", "label": "Salesforce", "preferColor": False, "simpleIcon": "salesforce"},
    {"match": ["microsoft", "mai-"], "slug": "microsoft", "label": "Microsoft", "preferColor": True},
    {"match": ["groq"], "slug": "groq", "label": "Groq", "preferColor": False},
    {"match": ["fal.ai", "fal "], "slug": "fal", "label": "fal.ai", "preferColor": True},
    {"match": ["openrouter"], "slug": "openrouter", "label": "OpenRouter", "preferColor": True},
    {"match": ["hugging face", "huggingface"], "slug": "huggingface", "label": "Hugging Face", "preferColor": True},
    # Additional popular AI labs pre-mapped for zero-friction future drops
    {"match": ["xai", "grok"], "slug": "grok", "label": "xAI Grok", "preferColor": False},
    {"match": ["cohere", "command-"], "slug": "cohere", "label": "Cohere", "preferColor": True},
    {"match": ["perplexity", "sonar"], "slug": "perplexity", "label": "Perplexity", "preferColor": True},
    {"match": ["runway", "gen-3", "gen-4"], "slug": "runway", "label": "Runway", "preferColor": False},
    {"match": ["minimax", "hailuo"], "slug": "minimax", "label": "MiniMax", "preferColor": True},
    {"match": ["bytedance", "doubao", "seedance", "seedream"], "slug": "bytedance", "label": "ByteDance", "preferColor": True},
    {"match": ["moonshot", "kimi"], "slug": "kimi", "label": "Moonshot Kimi", "preferColor": True},
    {"match": ["suno"], "slug": "suno", "label": "Suno", "preferColor": False},
    {"match": ["udio"], "slug": "udio", "label": "Udio", "preferColor": True},
    {"match": ["luma", "ray 2", "ray 3"], "slug": "luma", "label": "Luma AI", "preferColor": True},
    {"match": ["pika"], "slug": "pika", "label": "Pika", "preferColor": False},
    {"match": ["ideogram"], "slug": "ideogram", "label": "Ideogram", "preferColor": False},
    {"match": ["midjourney"], "slug": "midjourney", "label": "Midjourney", "preferColor": False},
    {"match": ["stability", "stable diffusion"], "slug": "stability", "label": "Stability AI", "preferColor": True},
    {"match": ["together"], "slug": "together", "label": "Together AI", "preferColor": True},
    {"match": ["fireworks"], "slug": "fireworks", "label": "Fireworks AI", "preferColor": True},
    {"match": ["cerebras"], "slug": "cerebras", "label": "Cerebras", "preferColor": True},
    {"match": ["resemble", "chatterbox"], "slug": "resemble", "label": "Resemble AI", "preferColor": False},
    {"match": ["cartesia"], "slug": "cartesia", "label": "Cartesia", "preferColor": False},
]

UNSAFE_TAGS = {"script", "foreignobject", "iframe", "object", "embed", "audio", "video", "animate", "set"}
UNSAFE_URI_RE = re.compile(r"^\s*(?:javascript:|vbscript:|data:(?!image/)|https?://|//)", re.IGNORECASE)


def utc_today() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


def sanitize_svg(svg_bytes: bytes) -> Tuple[Optional[str], Optional[str]]:
    """
    Validate and sanitize an SVG payload strictly.
    Returns (clean_svg_text, error_reason). If error_reason is not None, reject the SVG.
    """
    if not svg_bytes or len(svg_bytes) > MAX_SVG_BYTES:
        return None, f"SVG size invalid ({len(svg_bytes)} bytes; max {MAX_SVG_BYTES})"
    try:
        text = svg_bytes.decode("utf-8").strip()
    except UnicodeDecodeError:
        return None, "SVG is not valid UTF-8"

    # Strip XML declaration / DOCTYPE / comments cleanly before XML parsing
    text_clean = re.sub(r"<\?xml[^>]*\?>", "", text, flags=re.IGNORECASE).strip()
    if re.search(r"<!DOCTYPE|<!ENTITY", text_clean, flags=re.IGNORECASE):
        return None, "DOCTYPE/ENTITY declarations disallowed in SVG"

    try:
        root = ET.fromstring(text_clean)
    except ET.ParseError as exc:
        return None, f"Invalid XML: {exc}"

    root_tag = root.tag.split("}")[-1].lower()
    if root_tag != "svg":
        return None, f"Root element must be <svg>, got <{root_tag}>"

    for elem in root.iter():
        tag = elem.tag.split("}")[-1].lower()
        if tag in UNSAFE_TAGS:
            return None, f"Disallowed unsafe SVG element <{tag}>"
        for attr_name, attr_val in list(elem.attrib.items()):
            local_attr = attr_name.split("}")[-1].lower()
            val_str = str(attr_val or "").strip()
            if local_attr.startswith("on"):
                return None, f"Disallowed event handler attribute '{local_attr}'"
            if local_attr in ("href", "xlink:href") and UNSAFE_URI_RE.match(val_str):
                return None, f"Disallowed external/unsafe href '{val_str[:60]}'"
            if local_attr == "style" and re.search(r"url\s*\(\s*['\"]?\s*https?:|expression\s*\(|javascript:", val_str, re.I):
                return None, "Disallowed external/scripted CSS in style attribute"
            if tag == "image" and local_attr in ("href", "xlink:href"):
                return None, "Embedded <image> elements disallowed in logo SVGs"

    # Normalize namespace serialization cleanly
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    # Ensure viewBox exists and remove fixed width/height="1em" quirks so <img> scales crisply
    if "viewBox" not in root.attrib and "viewbox" not in {k.lower() for k in root.attrib}:
        root.set("viewBox", "0 0 24 24")
    root.attrib.pop("width", None)
    root.attrib.pop("height", None)
    root.attrib.pop("style", None)
    root.set("width", "24")
    root.set("height", "24")

    out = ET.tostring(root, encoding="unicode")
    return out + "\n", None


def extract_brand_strings(data_dir: Path) -> List[Tuple[str, str]]:
    """
    Scan master_chart.json, specialists.json, and scout_inbox.json
    and return (model_text, provider_text) pairs to ensure full logo coverage.
    """
    pairs: List[Tuple[str, str]] = []

    chart_path = data_dir / "master_chart.json"
    if chart_path.exists():
        chart = json.loads(chart_path.read_text(encoding="utf-8"))
        for cat in chart.get("categories", []):
            for p in cat.get("podium", []):
                pairs.append((p.get("name", ""), p.get("provider", "")))
            for key in ("freeCloudApi", "ultraCheapPrivateApi", "localGpuOpenWeight"):
                trk = cat.get(key) or {}
                pairs.append((trk.get("model", ""), trk.get("provider", "")))

    spec_path = data_dir / "specialists.json"
    if spec_path.exists():
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        for item in spec.get("items", []):
            pairs.append((item.get("model", ""), item.get("source", "")))

    scout_path = data_dir / "scout_inbox.json"
    if scout_path.exists():
        scout = json.loads(scout_path.read_text(encoding="utf-8"))
        for sig in scout.get("signals", []):
            pairs.append((sig.get("signal", ""), ""))

    rep_path = data_dir / "replaced_log.json"
    if rep_path.exists():
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        for entry in rep.get("entries", []):
            pairs.append((entry.get("replacedModel", ""), ""))
            pairs.append((entry.get("replacedBy", ""), ""))

    return pairs


def resolve_rule(model_text: str, provider_text: str, rules: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """
    Model-first -> Parent-lab fallback matching.
    Checks the primary model name first (before any '/' or '&' combo separator),
    then full model string, then provider string.
    """
    primary_model = re.split(r"\s*/\s*|\s*&\s*|\s*\+\s*", str(model_text or ""))[0].lower()
    full_model = str(model_text or "").lower()
    provider = str(provider_text or "").lower()

    for haystack in (primary_model, full_model, provider):
        if not haystack.strip():
            continue
        for rule in rules:
            for kw in rule.get("match", []):
                if kw.lower() in haystack:
                    return rule
    return None


def _slug_guess_from_text(model_text: str, provider_text: str) -> List[str]:
    """Generate clean candidate slugs for an unknown new brand/provider."""
    candidates: List[str] = []
    for raw in (model_text, provider_text):
        s = str(raw or "").strip().lower()
        if not s:
            continue
        # Handle OpenRouter 'org/model' prefix
        if "/" in s:
            org = re.sub(r"[^a-z0-9-]", "", s.split("/")[0])
            if org and len(org) >= 2:
                candidates.append(org)
        first = re.split(r"[\s/(:&+]+", s)[0]
        clean = re.sub(r"[^a-z0-9]", "", first)
        if clean and len(clean) >= 3 and clean not in candidates:
            candidates.append(clean)
    return candidates


def _fetch_lobe_index(client: httpx.Client) -> Tuple[str, Set[str]]:
    """Fetch latest @lobehub/icons-static-svg version and full SVG filename index."""
    r_ver = client.get(LOBE_NPM_LATEST, timeout=15.0)
    r_ver.raise_for_status()
    version = str(r_ver.json()["version"])

    r_meta = client.get(f"{LOBE_UNPKG_BASE.format(version=version)}/?meta", timeout=20.0)
    r_meta.raise_for_status()
    files = {
        f["path"].split("/")[-1]
        for f in r_meta.json().get("files", [])
        if str(f.get("path", "")).endswith(".svg")
    }
    return version, files


def _download_brand_svg(
    client: httpx.Client,
    slug: str,
    prefer_color: bool,
    lobe_version: Optional[str],
    lobe_files: Set[str],
    simple_icon_slug: Optional[str] = None,
) -> Optional[Tuple[str, str, str]]:
    """
    Attempt 3-tier fetch for `slug`.
    Returns (sanitized_svg_text, mode ['color'|'mono'], source_label) or None.
    """
    # Tier 1: @lobehub/icons-static-svg (MIT)
    if lobe_version and lobe_files:
        order = (
            [(f"{slug}-color.svg", "color"), (f"{slug}.svg", "mono")]
            if prefer_color
            else [(f"{slug}.svg", "mono"), (f"{slug}-color.svg", "color")]
        )
        for fname, mode in order:
            if fname in lobe_files:
                url = f"{LOBE_UNPKG_BASE.format(version=lobe_version)}/{fname}"
                resp = client.get(url, timeout=15.0)
                if resp.status_code == 200:
                    clean_svg, err = sanitize_svg(resp.content)
                    if clean_svg and not err:
                        return clean_svg, mode, f"lobehub/lobe-icons@{lobe_version}/{fname}"

    # Tier 2: simple-icons (CC0-1.0)
    si_slug = simple_icon_slug or slug
    si_url = f"{SIMPLE_ICONS_BASE}/{si_slug}.svg"
    try:
        resp = client.get(si_url, timeout=12.0)
        if resp.status_code == 200:
            clean_svg, err = sanitize_svg(resp.content)
            if clean_svg and not err:
                return clean_svg, "mono", f"simple-icons/{si_slug}.svg"
    except Exception:
        pass

    return None


def sync_logo_pool(
    repo_root: Path,
    http_client: Optional[httpx.Client] = None,
    force_refresh: bool = False,
) -> Dict[str, Any]:
    """
    Scan all canonical Frontier Pulse JSON files, ensure every referenced brand/model
    has a verified, sanitized local SVG in `assets/logos/`, and update `data/logo_registry.json`.
    Gracefully degrades if CDNs are unreachable.
    """
    data_dir = repo_root / "data"
    logos_dir = repo_root / "assets" / "logos"
    registry_path = data_dir / "logo_registry.json"
    logos_dir.mkdir(parents=True, exist_ok=True)

    existing_reg: Dict[str, Any] = {}
    if registry_path.exists():
        try:
            existing_reg = json.loads(registry_path.read_text(encoding="utf-8"))
        except Exception:
            existing_reg = {}

    icons: Dict[str, Dict[str, Any]] = dict(existing_reg.get("icons") or {})
    aliases: List[Dict[str, Any]] = list(DEFAULT_ALIAS_RULES)
    # Preserve any dynamically discovered alias rules from previous runs
    known_slugs = {r["slug"] for r in aliases}
    for old_rule in existing_reg.get("aliases") or []:
        if old_rule.get("slug") and old_rule["slug"] not in known_slugs:
            aliases.append(old_rule)
            known_slugs.add(old_rule["slug"])

    pairs = extract_brand_strings(data_dir)
    needed_rules: Dict[str, Dict[str, Any]] = {}
    unmatched_pairs: List[Tuple[str, str]] = []

    # Always keep core parent lab marks pre-warmed for zero-latency future fallback
    core_parent_slugs = {"anthropic", "google", "gemma", "bfl", "fal", "groq"}
    for rule in aliases:
        if rule["slug"] in core_parent_slugs:
            needed_rules[rule["slug"]] = rule

    for model_txt, prov_txt in pairs:
        rule = resolve_rule(model_txt, prov_txt, aliases)
        if rule:
            needed_rules[rule["slug"]] = rule
        elif model_txt.strip() or prov_txt.strip():
            unmatched_pairs.append((model_txt, prov_txt))

    # Determine if any network fetch is actually required
    missing_slugs = [
        slug
        for slug in needed_rules
        if force_refresh
        or slug not in icons
        or not (repo_root / icons[slug]["file"]).exists()
    ]

    fetched: List[str] = []
    missing_unmatched: List[str] = []
    cdn_error: Optional[str] = None

    if missing_slugs or unmatched_pairs:
        own_client = http_client is None
        client = http_client or httpx.Client(follow_redirects=True)
        try:
            lobe_version: Optional[str] = None
            lobe_files: Set[str] = set()
            try:
                lobe_version, lobe_files = _fetch_lobe_index(client)
            except Exception as exc:
                cdn_error = f"LobeHub index unreachable: {str(exc)[:160]}"

            # 1) Fetch all known missing slugs
            for slug in sorted(missing_slugs):
                rule = needed_rules[slug]
                res = _download_brand_svg(
                    client,
                    slug=slug,
                    prefer_color=bool(rule.get("preferColor", True)),
                    lobe_version=lobe_version,
                    lobe_files=lobe_files,
                    simple_icon_slug=rule.get("simpleIcon"),
                )
                if res:
                    svg_text, mode, source_label = res
                    rel_file = f"assets/logos/{slug}.svg"
                    (repo_root / rel_file).write_text(svg_text, encoding="utf-8")
                    icons[slug] = {
                        "file": rel_file,
                        "label": rule["label"],
                        "mode": mode,
                        "source": source_label,
                        "fetchedAt": utc_today(),
                    }
                    fetched.append(slug)

            # 2) Auto-discover brand SVGs for completely new unmatched models/providers!
            for model_txt, prov_txt in unmatched_pairs:
                found = False
                for guess in _slug_guess_from_text(model_txt, prov_txt):
                    if guess in icons and (repo_root / icons[guess]["file"]).exists():
                        found = True
                        break
                    res = _download_brand_svg(
                        client,
                        slug=guess,
                        prefer_color=True,
                        lobe_version=lobe_version,
                        lobe_files=lobe_files,
                    )
                    if res:
                        svg_text, mode, source_label = res
                        rel_file = f"assets/logos/{guess}.svg"
                        (repo_root / rel_file).write_text(svg_text, encoding="utf-8")
                        icons[guess] = {
                            "file": rel_file,
                            "label": guess.title(),
                            "mode": mode,
                            "source": source_label,
                            "fetchedAt": utc_today(),
                        }
                        aliases.append({"match": [guess], "slug": guess, "label": guess.title(), "preferColor": mode == "color"})
                        fetched.append(guess)
                        found = True
                        break
                if not found:
                    label = (model_txt or prov_txt).strip()
                    if label and label not in missing_unmatched:
                        missing_unmatched.append(label)
        finally:
            if own_client:
                client.close()

    # Keep only icons whose SVG file actually exists on disk
    valid_icons = {
        slug: meta
        for slug, meta in sorted(icons.items())
        if (repo_root / meta["file"]).exists()
    }

    registry_doc = {
        "schemaVersion": "1.0",
        "lastSynced": utc_today(),
        "attribution": {
            "primary": {"name": "LobeHub Icons", "license": "MIT", "url": "https://lobehub.com/icons"},
            "secondary": {"name": "Simple Icons", "license": "CC0-1.0", "url": "https://simpleicons.org"},
        },
        "aliases": [
            {"match": r["match"], "slug": r["slug"], "label": r["label"]}
            for r in aliases
            if r["slug"] in valid_icons
        ],
        "icons": valid_icons,
        "unresolvedModels": missing_unmatched,
    }

    tmp = registry_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(registry_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(registry_path)

    return {
        "totalIcons": len(valid_icons),
        "fetchedNow": fetched,
        "unresolved": missing_unmatched,
        "cdnError": cdn_error,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Frontier Pulse Brand Logo Pool Sync")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--force", action="store_true", help="Re-fetch and re-sanitize all active logos")
    args = parser.parse_args(argv)

    summary = sync_logo_pool(args.repo_root.resolve(), force_refresh=args.force)
    print(
        f"[LOGO SYNC] total={summary['totalIcons']} fetched={len(summary['fetchedNow'])} "
        f"unresolved={len(summary['unresolved'])} cdn_err={summary['cdnError'] or 'none'}",
        flush=True,
    )
    if summary["unresolved"]:
        print(f"  Unresolved (using crisp monogram fallback): {summary['unresolved']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
