#!/usr/bin/env python3
"""
Frontier Index — Strict Schema Auditor, URL Provenance Guard,
Deterministic 100-Point Scorer, and Replacement Gate Engine.

Exit codes:
  0 = All checks passed
  1 = Validation or provenance failure (fail-closed)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Set, Tuple
from urllib.parse import urlparse

from pydantic import BaseModel, Field, ValidationError, field_validator

# Canonical allowlisted domains from the 7 core sources (+ official benchmark hubs)
ALLOWED_DOMAINS: Set[str] = {
    "openrouter.ai",
    "huggingface.co",
    "artificialanalysis.ai",
    "lmarena.ai",
    "arena.ai",
    "designarena.ai",
    "fal.ai",
    "tbench.ai",
    "www.tbench.ai",
    "swebench.com",
    "www.swebench.com",
}

VALID_SIGNAL_STATUSES = {"Future-Watch", "Inbox Pending Merge", "Merged", "Dismissed"}
VALID_PROFILES = {"technical", "creative", "stt", "bulk"}


def is_url_allowed(url: str, harvested_urls: Optional[Set[str]] = None) -> bool:
    """Validate HTTPS URL against canonical allowlist (and optional harvested set)."""
    if not url or not isinstance(url, str):
        return False
    parsed = urlparse(url.strip())
    if parsed.scheme != "https" or not parsed.netloc:
        return False
    host = parsed.netloc.lower().split(":")[0]
    if harvested_urls and url.strip() in harvested_urls:
        return True
    if host in ALLOWED_DOMAINS:
        return True
    for domain in ALLOWED_DOMAINS:
        if host.endswith("." + domain):
            return True
    return False


def compute_composite_score(
    breakdown: Dict[str, float],
    scoring_profile: str,
    meta: Dict[str, Any],
) -> float:
    """
    Deterministically compute the 100-point composite score in Python
    using weights defined in data/meta.json (never trust LLM arithmetic).
    """
    profiles = meta.get("scoringProfiles", {})
    if scoring_profile not in profiles:
        raise ValueError(f"Unknown scoring profile: {scoring_profile}")
    weights = profiles[scoring_profile]["weights"]
    total_weight = sum(weights.values())
    if total_weight != 100:
        raise ValueError(
            f"Scoring profile '{scoring_profile}' weights sum to {total_weight}, expected 100"
        )
    score = 0.0
    for dim, weight in weights.items():
        if weight == 0:
            continue
        raw = float(breakdown.get(dim, 0.0))
        clamped = max(0.0, min(100.0, raw))
        score += clamped * (weight / 100.0)
    return round(score, 1)


def evaluate_replacement(
    *,
    incumbent_score: float,
    challenger_score: float,
    incumbent_ci_high: Optional[float] = None,
    challenger_ci_low: Optional[float] = None,
    consecutive_runs_ahead: int = 1,
    cost_reduction_pct: float = 0.0,
    speed_multiplier: float = 1.0,
    incumbent_unavailable: bool = False,
) -> Tuple[bool, str]:
    """
    Deterministic replacement gate (v2.1):
      1. Availability Break: incumbent deprecated or lost hosted/:free endpoint.
      2. Statistical Win: >= +3.0 composite pts AND (non-overlapping 95% Elo CI
         OR 2-run stability fallback when CIs are not published).
      3. Efficiency Knockout: within +/-1.5 pts (or higher) AND
         (>= 35% True Cost-per-Task reduction OR >= 2.0x speed improvement).
    """
    if incumbent_unavailable:
        return True, "Availability Break: incumbent deprecated or endpoint unavailable."

    delta = round(challenger_score - incumbent_score, 2)

    if delta >= 3.0:
        if incumbent_ci_high is not None and challenger_ci_low is not None:
            if challenger_ci_low > incumbent_ci_high:
                return (
                    True,
                    f"Statistical Win: +{delta:.1f} pts with non-overlapping 95% CI "
                    f"({challenger_ci_low:.0f} > {incumbent_ci_high:.0f}).",
                )
            return (
                False,
                f"Blocked: +{delta:.1f} pts delta but 95% CIs overlap "
                f"(challenger low {challenger_ci_low:.0f} <= incumbent high {incumbent_ci_high:.0f}).",
            )
        if consecutive_runs_ahead >= 2:
            return (
                True,
                f"Statistical Win (2-Run Stability): +{delta:.1f} pts sustained across "
                f"{consecutive_runs_ahead} consecutive runs.",
            )
        return (
            False,
            f"Deferred: +{delta:.1f} pts without CI bounds; requires 2 consecutive runs "
            f"(currently {consecutive_runs_ahead}).",
        )

    if delta >= -1.5 and (cost_reduction_pct >= 35.0 or speed_multiplier >= 2.0):
        reasons = []
        if cost_reduction_pct >= 35.0:
            reasons.append(f"{cost_reduction_pct:.0f}% lower True Cost-per-Task")
        if speed_multiplier >= 2.0:
            reasons.append(f"{speed_multiplier:.1f}x faster")
        return (
            True,
            f"Efficiency Knockout ({delta:+.1f} pts within +/-1.5 band): " + " & ".join(reasons) + ".",
        )

    return (
        False,
        f"Blocked: delta {delta:+.1f} pts does not meet >= +3.0 pt statistical win or "
        f"efficiency knockout (>=35% cheaper / >=2x faster).",
    )


# ---------------------------------------------------------------------------
# Strict Pydantic Schemas matching app.js + v2.1 hardening
# ---------------------------------------------------------------------------

class ScoutSignal(BaseModel):
    id: str = Field(min_length=3, max_length=120)
    signal: str = Field(min_length=2, max_length=160)
    scoutDate: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    status: Literal["Future-Watch", "Inbox Pending Merge", "Merged", "Dismissed"]
    category: str = Field(min_length=2, max_length=100)
    triggers: List[str] = Field(min_length=1, max_length=5)
    summary: str = Field(min_length=10, max_length=600)
    sourceUrl: str

    @field_validator("sourceUrl")
    @classmethod
    def check_url(cls, v: str) -> str:
        if not is_url_allowed(v):
            raise ValueError(f"Disallowed or non-HTTPS sourceUrl: {v}")
        return v


class ScoutInboxDoc(BaseModel):
    schemaVersion: str
    lastScoutDate: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    nextMergeDate: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    signals: List[ScoutSignal]
    archivedSignals: Optional[List[ScoutSignal]] = None


class PodiumItem(BaseModel):
    rank: int = Field(ge=1, le=3)
    name: str = Field(min_length=2, max_length=120)
    provider: str = Field(min_length=2, max_length=80)
    specialty: str = Field(min_length=4, max_length=240)
    compositeScore: float = Field(ge=0.0, le=100.0)
    breakdown: Dict[str, float]
    keyMetric: str = Field(min_length=2, max_length=140)
    unitCost: str = Field(min_length=2, max_length=120)
    speed: str = Field(min_length=2, max_length=80)
    sourceUrl: str
    metrics: Optional[Dict[str, Any]] = None

    @field_validator("sourceUrl")
    @classmethod
    def check_url(cls, v: str) -> str:
        if not is_url_allowed(v):
            raise ValueError(f"Disallowed or non-HTTPS sourceUrl: {v}")
        return v


class CategoryEntry(BaseModel):
    id: str = Field(min_length=2, max_length=64)
    category: str = Field(min_length=2, max_length=100)
    shortLabel: str = Field(min_length=2, max_length=40)
    priority: str
    scoringProfile: Literal["technical", "creative", "stt", "bulk"]
    confidence: str
    lastVerified: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    podium: List[PodiumItem] = Field(min_length=3, max_length=3)
    freeCloudApi: Dict[str, Any]
    ultraCheapPrivateApi: Dict[str, Any]
    localGpuOpenWeight: Dict[str, Any]
    twoTierRecipe: Dict[str, Any]
    pros: List[str] = Field(min_length=1)
    cons: List[str] = Field(min_length=1)
    sources: List[str] = Field(min_length=1)


class MasterChartDoc(BaseModel):
    schemaVersion: str
    lastUpdated: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    categories: List[CategoryEntry] = Field(min_length=1)


class ReplacedEntry(BaseModel):
    replacedModel: str = Field(min_length=2, max_length=140)
    replacedBy: str = Field(min_length=2, max_length=140)
    replacedDate: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    reason: str = Field(min_length=5, max_length=500)
    category: str = Field(min_length=2, max_length=100)
    slot: str = Field(min_length=2, max_length=60)


class ReplacedLogDoc(BaseModel):
    schemaVersion: str
    lastMergeDate: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    note: str
    entries: List[ReplacedEntry]


def audit_data_dir(
    data_dir: Path,
    mode: str = "scout",
    harvested_urls: Optional[Set[str]] = None,
) -> List[str]:
    """Validate data JSON files and return a list of errors (empty = valid)."""
    errors: List[str] = []

    meta_path = data_dir / "meta.json"
    if not meta_path.exists():
        return [f"Missing required file: {meta_path}"]
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        for prof in VALID_PROFILES:
            w = meta.get("scoringProfiles", {}).get(prof, {}).get("weights", {})
            if sum(w.values()) != 100:
                errors.append(f"meta.json profile '{prof}' weights sum to {sum(w.values())}, expected 100")
    except Exception as exc:
        errors.append(f"meta.json parse error: {exc}")
        return errors

    # Always audit scout_inbox.json
    inbox_path = data_dir / "scout_inbox.json"
    if not inbox_path.exists():
        errors.append(f"Missing required file: {inbox_path}")
    else:
        try:
            inbox_raw = json.loads(inbox_path.read_text(encoding="utf-8"))
            inbox = ScoutInboxDoc.model_validate(inbox_raw)
            seen_ids: Set[str] = set()
            for sig in inbox.signals:
                if sig.id in seen_ids:
                    errors.append(f"Duplicate signal id in scout_inbox.json: {sig.id}")
                seen_ids.add(sig.id)
                if not is_url_allowed(sig.sourceUrl, harvested_urls):
                    errors.append(f"Provenance check failed for signal '{sig.id}': {sig.sourceUrl}")
        except (json.JSONDecodeError, ValidationError) as exc:
            errors.append(f"scout_inbox.json validation error: {exc}")

    # Audit master_chart.json + replaced_log.json on merge (or full)
    if mode in ("merge", "all"):
        chart_path = data_dir / "master_chart.json"
        rep_path = data_dir / "replaced_log.json"
        if not chart_path.exists():
            errors.append(f"Missing required file: {chart_path}")
        else:
            try:
                chart_raw = json.loads(chart_path.read_text(encoding="utf-8"))
                chart = MasterChartDoc.model_validate(chart_raw)
                for cat in chart.categories:
                    ranks = [p.rank for p in cat.podium]
                    if ranks != [1, 2, 3]:
                        errors.append(f"Category '{cat.id}' podium ranks must be [1, 2, 3], got {ranks}")
                    for item in cat.podium:
                        expected = compute_composite_score(item.breakdown, cat.scoringProfile, meta)
                        if abs(item.compositeScore - expected) > 1.5:
                            errors.append(
                                f"Category '{cat.id}' rank {item.rank} '{item.name}' compositeScore "
                                f"{item.compositeScore} drifts from deterministic score {expected} "
                                f"(profile={cat.scoringProfile})"
                            )
                        if not is_url_allowed(item.sourceUrl, harvested_urls):
                            errors.append(
                                f"Provenance check failed for '{cat.id}' rank {item.rank}: {item.sourceUrl}"
                            )
            except (json.JSONDecodeError, ValidationError) as exc:
                errors.append(f"master_chart.json validation error: {exc}")

        if not rep_path.exists():
            errors.append(f"Missing required file: {rep_path}")
        else:
            try:
                rep_raw = json.loads(rep_path.read_text(encoding="utf-8"))
                ReplacedLogDoc.model_validate(rep_raw)
            except (json.JSONDecodeError, ValidationError) as exc:
                errors.append(f"replaced_log.json validation error: {exc}")

    # Audit Logo Pool registry & SVG XSS safety whenever logo_registry.json is present
    logo_reg_path = data_dir / "logo_registry.json"
    if logo_reg_path.exists():
        try:
            from logo_sync import sanitize_svg

            reg = json.loads(logo_reg_path.read_text(encoding="utf-8"))
            repo_root = data_dir.parent
            icons = reg.get("icons") or {}
            if not isinstance(icons, dict):
                errors.append("logo_registry.json 'icons' must be a JSON object")
            else:
                for slug, info in icons.items():
                    variant_specs = [
                        ("file", False, True),
                        ("lightFile", False, False),
                        ("darkFile", False, False),
                        ("adaptiveFile", True, False),
                    ]
                    for key, allow_style, required in variant_specs:
                        rel_file = str(info.get(key) or "")
                        if not rel_file:
                            if required:
                                errors.append(f"logo_registry.json '{slug}' missing required '{key}'")
                            continue
                        if not rel_file.startswith("assets/logos/") or ".." in rel_file:
                            errors.append(f"logo_registry.json '{slug}' has unsafe {key} path: {rel_file}")
                            continue
                        svg_path = repo_root / rel_file
                        if not svg_path.exists():
                            errors.append(f"logo_registry.json '{slug}' missing SVG file ({key}): {rel_file}")
                            continue
                        _, svg_err = sanitize_svg(svg_path.read_bytes(), allow_adaptive_style=allow_style)
                        if svg_err:
                            errors.append(f"Unsafe SVG in {rel_file}: {svg_err}")
                    if info.get("mode") not in ("color", "mono"):
                        errors.append(f"logo_registry.json '{slug}' invalid mode: {info.get('mode')}")
        except Exception as exc:
            errors.append(f"logo_registry.json audit error: {exc}")

    return errors


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Frontier Index JSON & Provenance Auditor")
    parser.add_argument("--mode", choices=["scout", "merge", "all"], default="all")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    args = parser.parse_args(argv)

    errors = audit_data_dir(args.data_dir, mode=args.mode)
    if errors:
        print(f"[AUDIT FAILED] {len(errors)} error(s) found:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print(f"[AUDIT OK] mode={args.mode} data_dir={args.data_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
