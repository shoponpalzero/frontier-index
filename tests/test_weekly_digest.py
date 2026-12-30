#!/usr/bin/env python3
"""
Hermetic Unit Tests for Frontier Index Weekly (v1.2).
Covers normal/quiet/partial digests, HTML-marker idempotency, force_republish
update-in-place, sanitization, adaptive icon rendering, and zero-mutation SHA-256
verification on all 6 canonical core JSON files.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import weekly_digest as wd  # noqa: E402

CORE_FILES = [
    "meta.json",
    "master_chart.json",
    "scout_inbox.json",
    "specialists.json",
    "replaced_log.json",
    "health.json",
]


def _sha256_map(data_dir: Path) -> dict[str, str]:
    return {
        f: hashlib.sha256((data_dir / f).read_bytes()).hexdigest()
        for f in CORE_FILES
    }


def _sample_gemini_json(*, material: bool = True, inject_bad: bool = False) -> str:
    payload = {
        "hasMaterialChanges": material,
        "atGlance": [
            {
                "model": "Qwen 4.5" if not inject_bad else "Qwen <script>alert(1)</script> @everyone",
                "provider": "Alibaba",
                "summary": "Verified +3.8 pt coding gain at lower cost." if material else "Steady leaderboards with zero verified replacements.",
                "sourceUrl": "https://artificialanalysis.ai/models" if not inject_bad else "https://evil-phishing.example.com/x",
                "sourceLabel": "Artificial Analysis",
            }
        ],
        "leadingSnapshots": [
            {
                "category": "Coding & Agents",
                "model": "Claude Opus 5.6",
                "provider": "Anthropic",
                "note": "Holds #1 on held-out coding benchmarks",
                "isProvisional": False,
            },
            {
                "category": "Budget Private Cloud",
                "model": "OpenRouter Free",
                "provider": "OpenRouter",
                "note": "Strong ZDR value route",
                "isProvisional": False,
            },
        ],
        "unchangedCategoriesNote": "Image, Video, and TTS/STT held steady.",
        "tipsToTry": [
            {
                "model": "NVIDIA Nemotron 3",
                "provider": "NVIDIA",
                "badge": "Provisional",
                "field": "structured Python code refactors",
                "intro": "Strong early results on clean JSON tool-calling.",
                "pros": "Fast inference and permissive open weights.",
                "cons": "Weaker on long-form creative prose.",
                "howToTry": "Try it on one local cleanup script this weekend.",
                "sourceUrl": "https://huggingface.co/nvidia",
                "sourceLabel": "Model card",
            }
        ],
    }
    return json.dumps(payload)


class TestFrontierIndexWeekly(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="fiw_test_"))
        shutil.copytree(REPO_ROOT / "data", self.tmp / "data")
        shutil.copytree(REPO_ROOT / "assets", self.tmp / "assets")
        (self.tmp / "reports").mkdir(exist_ok=True)
        # Isolate temp fixture from live published weekly state/output
        for isolated in ("latest_weekly.json", "weekly_digest_state.json"):
            p = self.tmp / "data" / isolated
            if p.exists():
                p.unlink()
        # Ensure fresh meta date relative to 2027-01-08 fixture (Fri, ISO 2027-W01)
        meta_p = self.tmp / "data" / "meta.json"
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        meta["lastScoutDate"] = "2027-01-06"
        meta_p.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        # Ensure healthy status
        (self.tmp / "data" / "health.json").write_text(
            json.dumps({"status": "healthy", "degradedSources": []}), encoding="utf-8"
        )
        self.as_of = dt.date(2027, 1, 8)  # Friday, ISO 2027-W01

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_dry_run_renders_adaptive_icons_and_preserves_all_core_hashes(self) -> None:
        before = _sha256_map(self.tmp / "data")
        preview = self.tmp / "preview.md"
        rc = wd.run_weekly_digest(
            self.tmp,
            dry_run=True,
            as_of=self.as_of,
            preview_out=preview,
            gemini_caller=lambda **_: _sample_gemini_json(material=True),
        )
        self.assertEqual(rc, 0)
        self.assertEqual(_sha256_map(self.tmp / "data"), before)
        self.assertFalse((self.tmp / "data" / "latest_weekly.json").exists())
        self.assertFalse((self.tmp / "data" / "weekly_digest_state.json").exists())

        md = preview.read_text(encoding="utf-8")
        self.assertIn("# Frontier Index Updates", md)
        self.assertIn("**Fri, Jan 8, 2027**", md)
        self.assertNotIn("Coverage:", md)
        # Qwen, OpenRouter, NVIDIA all have light/dark variants -> MUST use <picture>
        self.assertIn("<picture>", md)
        self.assertIn("assets/logos/dark/qwen.svg?v=", md)
        self.assertIn("assets/logos/light/nvidia.svg?v=", md)
        self.assertIn("## Tips & Models to Try", md)

    def test_sanitizer_blocks_html_mentions_and_phishing_urls(self) -> None:
        preview = self.tmp / "preview_xss.md"
        rc = wd.run_weekly_digest(
            self.tmp,
            dry_run=True,
            as_of=self.as_of,
            preview_out=preview,
            gemini_caller=lambda **_: _sample_gemini_json(material=True, inject_bad=True),
        )
        self.assertEqual(rc, 0)
        md = preview.read_text(encoding="utf-8")
        self.assertNotIn("<script>", md)
        self.assertNotIn("@everyone", md)
        self.assertNotIn("evil-phishing.example.com", md)

    def test_two_phase_publish_idempotency_and_force_republish_in_place(self) -> None:
        before = _sha256_map(self.tmp / "data")
        comments_store: list[dict] = []
        created_issues: list[dict] = []

        def gh_handler(request: httpx.Request) -> httpx.Response:
            path = request.url.path
            method = request.method
            if path.endswith("/labels/frontier-index-weekly"):
                return httpx.Response(200, json={"name": "frontier-index-weekly"})
            if path.endswith("/issues") and method == "GET":
                return httpx.Response(200, json=created_issues)
            if path.endswith("/issues") and method == "POST":
                issue = {"number": 7, "node_id": "I_kwDO_test7", "title": "Frontier Index Updates"}
                created_issues.append(issue)
                return httpx.Response(201, json=issue)
            if path.endswith("/graphql"):
                # Simulate 403 on GraphQL pinIssue -> must degrade non-fatally!
                return httpx.Response(200, json={"errors": [{"message": "Resource not accessible by integration"}]})
            if path.endswith("/issues/7/comments") and method == "GET":
                return httpx.Response(200, json=list(reversed(comments_store)))
            if path.endswith("/issues/7/comments") and method == "POST":
                body = json.loads(request.content.decode("utf-8"))["body"]
                cm = {"id": 100 + len(comments_store), "body": body, "html_url": f"https://github.com/shoponpalzero/frontier-index/issues/7#issuecomment-{100 + len(comments_store)}"}
                comments_store.append(cm)
                return httpx.Response(201, json=cm)
            if "/issues/comments/" in path and method == "PATCH":
                cid = int(path.rsplit("/", 1)[-1])
                body = json.loads(request.content.decode("utf-8"))["body"]
                for cm in comments_store:
                    if cm["id"] == cid:
                        cm["body"] = body
                        return httpx.Response(200, json=cm)
                return httpx.Response(404)
            return httpx.Response(404)

        with patch.dict(os.environ, {"GITHUB_TOKEN": "test-tok", "GITHUB_REPOSITORY": "shoponpalzero/frontier-index"}):
            with httpx.Client(transport=httpx.MockTransport(gh_handler)) as gh:
                # 1) First live publish
                rc1 = wd.run_weekly_digest(
                    self.tmp, as_of=self.as_of,
                    gemini_caller=lambda **_: _sample_gemini_json(material=True),
                    github_client=gh,
                )
                self.assertEqual(rc1, 0)
                self.assertEqual(len(comments_store), 1)
                self.assertIn("<!-- frontier-index-weekly:isoWeek=2027-W01 -->", comments_store[0]["body"])
                self.assertNotIn("@shoponpalzero", comments_store[0]["body"])

                latest = json.loads((self.tmp / "data" / "latest_weekly.json").read_text(encoding="utf-8"))
                self.assertEqual(latest["isoWeek"], "2027-W01")
                self.assertEqual(latest["revision"], 1)
                self.assertEqual(latest["status"], "complete")
                self.assertIn("#issuecomment-100", latest["githubIssueUrl"])
                # Antigravity markdownChat MUST have zero remote images and zero icon symbols (plain bold model names only)
                self.assertNotIn("![", latest["markdownChat"])
                self.assertNotIn("&amp;", latest["markdownChat"])
                for sym in ("◈", "✳", "◆", "❖", "✦"):
                    self.assertNotIn(sym, latest["markdownChat"])
                self.assertIn("- **Qwen 4.5** —", latest["markdownChat"])
                self.assertIn("| **Coding & Autonomous Agents** | **Claude Opus 5.6** —", latest["markdownChat"])
                self.assertTrue((self.tmp / "reports" / "2027-01-08_weekly.md").exists())

                # 2) Second run same week -> idempotent skip, still 1 comment
                rc2 = wd.run_weekly_digest(
                    self.tmp, as_of=self.as_of,
                    gemini_caller=lambda **_: (_ for _ in ()).throw(AssertionError("Must not call Gemini on idempotent skip")),
                    github_client=gh,
                )
                self.assertEqual(rc2, 0)
                self.assertEqual(len(comments_store), 1)

                # 3) force_republish=True -> updates comment #100 in place, revision=2, still 1 comment!
                rc3 = wd.run_weekly_digest(
                    self.tmp, as_of=self.as_of, force_republish=True,
                    gemini_caller=lambda **_: _sample_gemini_json(material=False),
                    github_client=gh,
                )
                self.assertEqual(rc3, 0)
                self.assertEqual(len(comments_store), 1)
                latest2 = json.loads((self.tmp / "data" / "latest_weekly.json").read_text(encoding="utf-8"))
                self.assertEqual(latest2["revision"], 2)
                self.assertEqual(latest2["status"], "quiet")

        # Core 6 JSON files MUST remain byte-for-byte identical
        self.assertEqual(_sha256_map(self.tmp / "data"), before)

    def test_partial_status_on_missing_api_key_or_stale_scout(self) -> None:
        # Simulate stale Scout (>7d) and missing GEMINI_API_KEY
        meta_p = self.tmp / "data" / "meta.json"
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        meta["lastScoutDate"] = "2026-12-20"
        meta_p.write_text(json.dumps(meta, indent=2), encoding="utf-8")

        preview = self.tmp / "preview_partial.md"
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False):
            rc = wd.run_weekly_digest(self.tmp, dry_run=True, as_of=self.as_of, preview_out=preview)
        self.assertEqual(rc, 0)
        md = preview.read_text(encoding="utf-8")
        self.assertIn("> *Note:", md)
        self.assertIn("older than 7 days", md)


if __name__ == "__main__":
    unittest.main()
