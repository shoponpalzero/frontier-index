#!/usr/bin/env python3
"""
Frontier Index — Self-Healing Brand Logo Pool & Adaptive WCAG 2.1 Contrast Engine
(`assets/logos/` + `assets/logos/{light,dark,adaptive}/` + `data/logo_registry.json` v1.1)

3-Tier Sanctioned Cascade:
  Tier 1: @lobehub/icons-static-svg (MIT, 1,000+ normalized square AI brand SVGs; prefers *-color.svg)
  Tier 2: simple-icons (CC0-1.0, general tech/enterprise brands such as Salesforce)
  Tier 3: Model -> Parent Lab alias resolution + safe CSS monogram fallback (never broken images)

Adaptive WCAG 2.1 SC 1.4.11 Contrast Engine (threshold >= 3.0:1):
  - Evaluates each logo against Light (#FFFFFF) and Dark (#242B3A composited dark chip).
  - Preserves multi-layered brand illustrations (>= 3 distinct non-neutral colors) untouched so they
    are never flattened into solid monochrome blobs.
  - Auto-generates crisp #0F172A Light variants, #F8FAFC Dark variants, and self-adapting
    @media (prefers-color-scheme: dark) SVGs only when a flat/mono/2-color icon fails a surface.

Security Guardrails:
  - Strict SVG sanitizer strips/rejects <script>, <style> (on external SVGs), <foreignObject>,
    on* handlers, javascript:/data: URLs, external <image href="http...">, @import, and files > 25 KB.
  - Per-source failure isolated: CDN outages degrade gracefully without failing pipelines.
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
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
CONTRAST_THRESHOLD = 3.0
LIGHT_SURFACE_RGB = (255, 255, 255)    # #FFFFFF (--bg-panel light)
DARK_SURFACE_RGB = (36, 43, 58)        # #242B3A (composited .lab-logo dark chip; stricter than #090D14 & #131B2B)
LIGHT_MONO_INK = "#0F172A"             # 17.9:1 on #FFFFFF
DARK_MONO_INK = "#F8FAFC"              # 13.8:1 on #242B3A, 18.5:1 on #090D14

# Ordered model-first -> parent-lab fallback rules.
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
    {"match": ["openrouter"], "slug": "openrouter", "label": "OpenRouter", "preferColor": False},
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
UNSAFE_CSS_RE = re.compile(
    r"@import|url\s*\(|expression\s*\(|javascript:|vbscript:|behavior\s*:",
    re.IGNORECASE,
)

SVG_SHAPE_TAGS = {"path", "circle", "rect", "polygon", "polyline", "ellipse", "line"}

CSS_NAMED_COLORS: Dict[str, str] = {
    "black": "#000000",
    "white": "#FFFFFF",
    "red": "#FF0000",
    "green": "#008000",
    "blue": "#0000FF",
    "yellow": "#FFFF00",
    "gold": "#FFD700",
    "orange": "#FFA500",
    "purple": "#800080",
    "cyan": "#00FFFF",
    "magenta": "#FF00FF",
    "gray": "#808080",
    "grey": "#808080",
    "silver": "#C0C0C0",
    "navy": "#000080",
    "teal": "#008080",
    "lime": "#00FF00",
    "maroon": "#800000",
    "olive": "#808000",
    "indigo": "#4B0082",
    "violet": "#EE82EE",
    "pink": "#FFC0CB",
}


def utc_today() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


def sanitize_svg(svg_bytes: bytes, *, allow_adaptive_style: bool = False) -> Tuple[Optional[str], Optional[str]]:
    """
    Validate and sanitize an SVG payload strictly.
    Returns (clean_svg_text, error_reason). If error_reason is not None, reject the SVG.
    External SVGs MUST NOT contain <style> elements (allow_adaptive_style=False).
    """
    if not svg_bytes or len(svg_bytes) > MAX_SVG_BYTES:
        return None, f"SVG size invalid ({len(svg_bytes)} bytes; max {MAX_SVG_BYTES})"
    try:
        text = svg_bytes.decode("utf-8").strip()
    except UnicodeDecodeError:
        return None, "SVG is not valid UTF-8"

    # Strip XML declaration cleanly before XML parsing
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
        if tag == "style":
            if not allow_adaptive_style:
                return None, "Disallowed <style> element in external SVG"
            css_text = "".join(elem.itertext())
            if UNSAFE_CSS_RE.search(css_text):
                return None, "Disallowed CSS directive (@import/url/expression) in <style>"
        for attr_name, attr_val in list(elem.attrib.items()):
            local_attr = attr_name.split("}")[-1].lower()
            val_str = str(attr_val or "").strip()
            if local_attr.startswith("on"):
                return None, f"Disallowed event handler attribute '{local_attr}'"
            if local_attr in ("href", "xlink:href") and UNSAFE_URI_RE.match(val_str):
                return None, f"Disallowed external/unsafe href '{val_str[:60]}'"
            if local_attr == "style" and UNSAFE_CSS_RE.search(val_str):
                return None, "Disallowed external/scripted CSS in style attribute"
            if tag == "image" and local_attr in ("href", "xlink:href"):
                return None, "Embedded <image> elements disallowed in logo SVGs"

    # Normalize namespace serialization cleanly
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    if "viewBox" not in root.attrib and "viewbox" not in {k.lower() for k in root.attrib}:
        root.set("viewBox", "0 0 24 24")
    root.attrib.pop("width", None)
    root.attrib.pop("height", None)
    root.attrib.pop("style", None)
    root.set("width", "24")
    root.set("height", "24")

    out = ET.tostring(root, encoding="unicode")
    return out + "\n", None


# ---------------------------------------------------------------------------
# WCAG 2.1 Adaptive Contrast Engine (Deterministic, Layered-Icon Safe)
# ---------------------------------------------------------------------------

def _parse_color_to_rgb(raw: str) -> Optional[Tuple[int, int, int]]:
    s = str(raw or "").strip().lower()
    if not s or s in ("none", "transparent", "inherit") or s.startswith("url("):
        return None
    if s == "currentcolor":
        return (0, 0, 0)
    if s in CSS_NAMED_COLORS:
        s = CSS_NAMED_COLORS[s].lower()
    if s.startswith("#"):
        h = s[1:]
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        elif len(h) == 8:
            h = h[:6]
        if len(h) == 6 and re.fullmatch(r"[0-9a-f]{6}", h):
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
        return None
    m = re.match(r"^rgba?\(\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)", s)
    if m:
        return tuple(max(0, min(255, int(round(float(m.group(i)))))) for i in (1, 2, 3))  # type: ignore[return-value]
    return None


def _rgb_to_hex(rgb: Tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def _blend_alpha(fg: Tuple[int, int, int], alpha: float, bg: Tuple[int, int, int]) -> Tuple[int, int, int]:
    a = max(0.0, min(1.0, alpha))
    return (
        int(round(fg[0] * a + bg[0] * (1.0 - a))),
        int(round(fg[1] * a + bg[1] * (1.0 - a))),
        int(round(fg[2] * a + bg[2] * (1.0 - a))),
    )


def _relative_luminance(rgb: Tuple[int, int, int]) -> float:
    vals = []
    for c in rgb:
        s = c / 255.0
        vals.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]


def wcag_contrast_ratio(rgb_a: Tuple[int, int, int], rgb_b: Tuple[int, int, int]) -> float:
    l1, l2 = _relative_luminance(rgb_a), _relative_luminance(rgb_b)
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def _is_neutral(rgb: Tuple[int, int, int]) -> bool:
    return (max(rgb) - min(rgb)) <= 24


def _extract_paint_samples(root: ET.Element) -> List[Tuple[Tuple[int, int, int], float]]:
    """
    Extract all visible (rgb, opacity) paint samples across shapes and gradient stops,
    respecting SVG implicit black fill on shapes lacking explicit fill/stroke.
    """
    samples: List[Tuple[Tuple[int, int, int], float]] = []

    def _safe_float(val: Optional[str], default: float = 1.0) -> float:
        if val is None:
            return default
        try:
            s = str(val).strip()
            if s.endswith("%"):
                return max(0.0, min(1.0, float(s[:-1]) / 100.0))
            return max(0.0, min(1.0, float(s)))
        except ValueError:
            return default

    root_fill = root.attrib.get("fill")
    for elem in root.iter():
        tag = elem.tag.split("}")[-1].lower()
        el_op = _safe_float(elem.attrib.get("opacity"), 1.0)
        if el_op <= 0.01:
            continue

        if tag == "stop":
            c = _parse_color_to_rgb(elem.attrib.get("stop-color", ""))
            if c is not None:
                op = el_op * _safe_float(elem.attrib.get("stop-opacity"), 1.0)
                if op > 0.05:
                    samples.append((c, op))
            continue

        if tag not in SVG_SHAPE_TAGS:
            continue

        fill_attr = elem.attrib.get("fill")
        stroke_attr = elem.attrib.get("stroke")
        fill_op = el_op * _safe_float(elem.attrib.get("fill-opacity"), 1.0)
        stroke_op = el_op * _safe_float(elem.attrib.get("stroke-opacity"), 1.0)

        got_paint = False
        if fill_attr is not None:
            c = _parse_color_to_rgb(fill_attr)
            if c is not None and fill_op > 0.05:
                samples.append((c, fill_op))
                got_paint = True
            elif fill_attr.strip().lower().startswith("url("):
                got_paint = True
        if stroke_attr is not None:
            c = _parse_color_to_rgb(stroke_attr)
            if c is not None and stroke_op > 0.05:
                samples.append((c, stroke_op))
                got_paint = True
            elif stroke_attr.strip().lower().startswith("url("):
                got_paint = True

        # SVG default fill is black when neither fill nor stroke is declared
        if not got_paint and fill_attr is None and stroke_attr is None:
            inherited = _parse_color_to_rgb(root_fill) if root_fill else (0, 0, 0)
            if inherited is not None and fill_op > 0.05:
                samples.append((inherited, fill_op))

    if not samples:
        samples.append(((0, 0, 0), 1.0))
    return samples


def analyze_svg_contrast(svg_text: str, mode_hint: str = "color") -> Dict[str, Any]:
    """
    Analyze WCAG 2.1 contrast against Light (#FFFFFF) and Dark (#242B3A).
    Protects layered multi-color illustrations (>= 3 distinct non-neutral colors)
    from destructive monochrome blob flattening.
    """
    root = ET.fromstring(svg_text.strip())
    samples = _extract_paint_samples(root)
    uniq_rgbs = sorted({rgb for rgb, _ in samples})
    non_neutral_rgbs = [c for c in uniq_rgbs if not _is_neutral(c)]
    is_layered_multicolor = mode_hint == "color" and len(non_neutral_rgbs) >= 3

    light_ratios = [wcag_contrast_ratio(_blend_alpha(rgb, op, LIGHT_SURFACE_RGB), LIGHT_SURFACE_RGB) for rgb, op in samples]
    dark_ratios = [wcag_contrast_ratio(_blend_alpha(rgb, op, DARK_SURFACE_RGB), DARK_SURFACE_RGB) for rgb, op in samples]

    eff_light = max(light_ratios)
    eff_dark = max(dark_ratios)
    min_light = min(light_ratios)
    min_dark = min(dark_ratios)

    if is_layered_multicolor:
        needs_light = False
        needs_dark = False
    else:
        # Flat/mono/single-color or 2-color silhouette (e.g. kimi black+blue)
        needs_light = eff_light < CONTRAST_THRESHOLD or (len(uniq_rgbs) <= 2 and min_light < 1.8)
        needs_dark = eff_dark < CONTRAST_THRESHOLD or (len(uniq_rgbs) <= 2 and min_dark < 1.8)

    primary_hex = _rgb_to_hex(non_neutral_rgbs[0] if non_neutral_rgbs else uniq_rgbs[0])
    return {
        "light": eff_light,
        "dark": eff_dark,
        "minLight": min_light,
        "minDark": min_dark,
        "threshold": CONTRAST_THRESHOLD,
        "isLayeredMulticolor": is_layered_multicolor,
        "needsLightVariant": needs_light,
        "needsDarkVariant": needs_dark,
        "primaryHex": primary_hex,
    }


def _recolor_svg_monochrome(svg_text: str, target_hex: str) -> str:
    """
    Convert a flat/mono/2-color silhouette SVG cleanly to uniform monochrome ink
    while preserving fill='none', stroke-width, and viewBox.
    """
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    root = ET.fromstring(svg_text.strip())

    # Remove <defs> gradients if we replace url(...) references with solid ink
    for parent in list(root.iter()):
        for child in list(parent):
            if child.tag.split("}")[-1].lower() in ("lineargradient", "radialgradient"):
                parent.remove(child)

    if "fill" in root.attrib and root.attrib["fill"].strip().lower() not in ("none", "transparent"):
        root.set("fill", target_hex)

    for elem in root.iter():
        tag = elem.tag.split("}")[-1].lower()
        if tag not in SVG_SHAPE_TAGS:
            continue
        fill_attr = elem.attrib.get("fill")
        stroke_attr = elem.attrib.get("stroke")
        if fill_attr is not None:
            if fill_attr.strip().lower() not in ("none", "transparent"):
                elem.set("fill", target_hex)
        elif stroke_attr is None:
            elem.set("fill", target_hex)
        if stroke_attr is not None and stroke_attr.strip().lower() not in ("none", "transparent"):
            elem.set("stroke", target_hex)

    return ET.tostring(root, encoding="unicode") + "\n"


def _build_adaptive_svg(
    orig_svg_text: str,
    *,
    needs_light: bool,
    needs_dark: bool,
    primary_hex: str,
) -> str:
    """
    Build a self-contained SVG with allowlisted @media (prefers-color-scheme: dark)
    CSS rules (zero url(), zero @import) so plain Markdown images adapt cleanly in
    Antigravity / Chromium without white background boxes.
    """
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    base_text = _recolor_svg_monochrome(orig_svg_text, LIGHT_MONO_INK) if needs_light else orig_svg_text
    root = ET.fromstring(base_text.strip())

    for elem in root.iter():
        tag = elem.tag.split("}")[-1].lower()
        if tag not in SVG_SHAPE_TAGS:
            continue
        fill_attr = elem.attrib.get("fill")
        stroke_attr = elem.attrib.get("stroke")
        classes: List[str] = []
        if fill_attr is None and stroke_attr is None:
            elem.set("fill", LIGHT_MONO_INK if needs_light else "#000000")
            classes.append("fi-ink")
        elif fill_attr is not None and fill_attr.strip().lower() not in ("none", "transparent"):
            classes.append("fi-ink")
        if stroke_attr is not None and stroke_attr.strip().lower() not in ("none", "transparent"):
            classes.append("fi-stroke")
        if classes:
            prev_cls = elem.attrib.get("class", "").strip()
            elem.set("class", f"{prev_cls} {' '.join(classes)}".strip())

    dark_target = DARK_MONO_INK if needs_dark else primary_hex
    style_el = ET.Element("{http://www.w3.org/2000/svg}style")
    style_el.text = (
        f"@media (prefers-color-scheme: dark) {{"
        f" .fi-ink {{ fill: {dark_target} !important; }}"
        f" .fi-stroke {{ stroke: {dark_target} !important; }}"
        f" }}"
    )
    root.insert(0, style_el)
    return ET.tostring(root, encoding="unicode") + "\n"


def generate_contrast_variants(repo_root: Path, slug: str, meta: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compute WCAG 2.1 contrast for `slug` and write light/dark/adaptive SVG variants
    only when needed. Returns enriched registry metadata (preserving existing keys).
    """
    rel_orig = str(meta["file"])
    orig_path = repo_root / rel_orig
    orig_text = orig_path.read_text(encoding="utf-8")
    analysis = analyze_svg_contrast(orig_text, mode_hint=str(meta.get("mode", "color")))

    light_dir = repo_root / "assets" / "logos" / "light"
    dark_dir = repo_root / "assets" / "logos" / "dark"
    adapt_dir = repo_root / "assets" / "logos" / "adaptive"

    light_file = rel_orig
    dark_file = rel_orig
    adaptive_file = rel_orig

    light_path = light_dir / f"{slug}.svg"
    dark_path = dark_dir / f"{slug}.svg"
    adapt_path = adapt_dir / f"{slug}.svg"

    hash_parts = [orig_text.encode("utf-8")]

    if analysis["needsLightVariant"]:
        light_dir.mkdir(parents=True, exist_ok=True)
        light_svg = _recolor_svg_monochrome(orig_text, LIGHT_MONO_INK)
        light_path.write_text(light_svg, encoding="utf-8")
        light_file = f"assets/logos/light/{slug}.svg"
        hash_parts.append(light_svg.encode("utf-8"))
    elif light_path.exists():
        light_path.unlink()

    if analysis["needsDarkVariant"]:
        dark_dir.mkdir(parents=True, exist_ok=True)
        dark_svg = _recolor_svg_monochrome(orig_text, DARK_MONO_INK)
        dark_path.write_text(dark_svg, encoding="utf-8")
        dark_file = f"assets/logos/dark/{slug}.svg"
        hash_parts.append(dark_svg.encode("utf-8"))
    elif dark_path.exists():
        dark_path.unlink()

    if light_file != dark_file:
        adapt_dir.mkdir(parents=True, exist_ok=True)
        adapt_svg = _build_adaptive_svg(
            orig_text,
            needs_light=analysis["needsLightVariant"],
            needs_dark=analysis["needsDarkVariant"],
            primary_hex=analysis["primaryHex"],
        )
        adapt_path.write_text(adapt_svg, encoding="utf-8")
        adaptive_file = f"assets/logos/adaptive/{slug}.svg"
        hash_parts.append(adapt_svg.encode("utf-8"))
    elif adapt_path.exists():
        adapt_path.unlink()

    svg_hash8 = hashlib.sha256(b"".join(hash_parts)).hexdigest()[:8]

    enriched = copy.deepcopy(meta)
    enriched["lightFile"] = light_file
    enriched["darkFile"] = dark_file
    enriched["adaptiveFile"] = adaptive_file
    enriched["svgHash8"] = svg_hash8
    enriched["contrast"] = {
        "light": analysis["light"],
        "dark": analysis["dark"],
        "threshold": analysis["threshold"],
    }
    return enriched


# ---------------------------------------------------------------------------
# Brand Extraction, Resolution & Pool Sync
# ---------------------------------------------------------------------------

def extract_brand_strings(data_dir: Path) -> List[Tuple[str, str]]:
    """
    Scan master_chart.json, specialists.json, scout_inbox.json, and replaced_log.json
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
    Scan all canonical Frontier Index JSON files, ensure every referenced brand/model
    has a verified, sanitized local SVG in `assets/logos/`, generate WCAG 2.1 adaptive
    contrast variants across all valid icons, and update `data/logo_registry.json` (v1.1).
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
    known_slugs = {r["slug"] for r in aliases}
    for old_rule in existing_reg.get("aliases") or []:
        if old_rule.get("slug") and old_rule["slug"] not in known_slugs:
            aliases.append(old_rule)
            known_slugs.add(old_rule["slug"])

    pairs = extract_brand_strings(data_dir)
    needed_rules: Dict[str, Dict[str, Any]] = {}
    unmatched_pairs: List[Tuple[str, str]] = []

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

    # Re-fetch if missing, forced, or if preferColor=False switched a formerly color icon to mono (e.g. openrouter)
    missing_slugs = [
        slug
        for slug, rule in needed_rules.items()
        if force_refresh
        or slug not in icons
        or not (repo_root / icons[slug]["file"]).exists()
        or (not bool(rule.get("preferColor", True)) and icons[slug].get("mode") == "color")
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

    # Always run WCAG contrast variant generation across ALL existing valid icons (even without --force)
    valid_icons: Dict[str, Dict[str, Any]] = {}
    light_variants = 0
    dark_variants = 0
    for slug, meta in sorted(icons.items()):
        if not (repo_root / meta["file"]).exists():
            continue
        enriched = generate_contrast_variants(repo_root, slug, meta)
        if enriched["lightFile"] != enriched["file"]:
            light_variants += 1
        if enriched["darkFile"] != enriched["file"]:
            dark_variants += 1
        valid_icons[slug] = enriched

    registry_doc = {
        "schemaVersion": "1.1",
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
        "lightVariants": light_variants,
        "darkVariants": dark_variants,
        "unresolved": missing_unmatched,
        "cdnError": cdn_error,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Frontier Index Brand Logo Pool Sync")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--force", action="store_true", help="Re-fetch and re-sanitize all active logos")
    args = parser.parse_args(argv)

    summary = sync_logo_pool(args.repo_root.resolve(), force_refresh=args.force)
    print(
        f"[LOGO SYNC] total={summary['totalIcons']} fetched={len(summary['fetchedNow'])} "
        f"light_vars={summary['lightVariants']} dark_vars={summary['darkVariants']} "
        f"unresolved={len(summary['unresolved'])} cdn_err={summary['cdnError'] or 'none'}",
        flush=True,
    )
    if summary["unresolved"]:
        print(f"  Unresolved (using crisp monogram fallback): {summary['unresolved']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
