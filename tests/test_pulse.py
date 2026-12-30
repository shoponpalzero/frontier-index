#!/usr/bin/env python3
"""
Hermetic Unit Tests for Frontier Index v2.1 Backend CLI & Auditor.
Works with both `python -m unittest discover -s tests` and `pytest`.
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

import httpx

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import audit_json  # noqa: E402
import logo_sync  # noqa: E402
import pulse_cli  # noqa: E402


class TestScoringAndGates(unittest.TestCase):
    def setUp(self) -> None:
        self.meta = json.loads((REPO_ROOT / "data" / "meta.json").read_text(encoding="utf-8"))

    def test_deterministic_composite_scores_all_4_profiles(self) -> None:
        # Technical: 45% obj, 35% elo, 10% eff, 10% adopt
        self.assertEqual(
            audit_json.compute_composite_score(
                {"objective": 90, "elo": 80, "efficiency": 70, "adoption": 60},
                "technical",
                self.meta,
            ),
            81.5,
        )
        # Creative: 50% elo, 25% obj, 15% eff, 10% adopt
        self.assertEqual(
            audit_json.compute_composite_score(
                {"objective": 80, "elo": 90, "efficiency": 70, "adoption": 60},
                "creative",
                self.meta,
            ),
            81.5,
        )
        # STT: 55% obj, 0% elo, 25% eff, 20% adopt (elo ignored)
        self.assertEqual(
            audit_json.compute_composite_score(
                {"objective": 96, "elo": 10, "efficiency": 88, "adoption": 85},
                "stt",
                self.meta,
            ),
            91.8,
        )
        # Bulk: 40% eff, 35% obj, 25% adopt, 0% elo
        self.assertEqual(
            audit_json.compute_composite_score(
                {"efficiency": 95, "objective": 88, "adoption": 92, "elo": 0},
                "bulk",
                self.meta,
            ),
            91.8,
        )

    def test_replacement_gate_blocks_noise_approves_stat_and_efficiency(self) -> None:
        # +1.2 pt noise must be blocked
        ok, _ = audit_json.evaluate_replacement(incumbent_score=91.0, challenger_score=92.2)
        self.assertFalse(ok)

        # +3.5 pt with overlapping CI must be blocked
        ok, _ = audit_json.evaluate_replacement(
            incumbent_score=90.0,
            challenger_score=93.5,
            incumbent_ci_high=1355,
            challenger_ci_low=1350,
        )
        self.assertFalse(ok)

        # +3.5 pt with non-overlapping CI must pass
        ok, msg = audit_json.evaluate_replacement(
            incumbent_score=90.0,
            challenger_score=93.5,
            incumbent_ci_high=1345,
            challenger_ci_low=1352,
        )
        self.assertTrue(ok)
        self.assertIn("Statistical Win", msg)

        # +3.5 pt without CI requires 2 consecutive runs
        ok1, _ = audit_json.evaluate_replacement(
            incumbent_score=90.0, challenger_score=93.5, consecutive_runs_ahead=1
        )
        ok2, _ = audit_json.evaluate_replacement(
            incumbent_score=90.0, challenger_score=93.5, consecutive_runs_ahead=2
        )
        self.assertFalse(ok1)
        self.assertTrue(ok2)

        # Efficiency knockout: -1.0 pt (within +/-1.5) + 40% cheaper passes
        ok_eff, msg_eff = audit_json.evaluate_replacement(
            incumbent_score=92.0, challenger_score=91.0, cost_reduction_pct=40.0
        )
        self.assertTrue(ok_eff)
        self.assertIn("Efficiency Knockout", msg_eff)

        # Availability break always passes
        ok_avail, _ = audit_json.evaluate_replacement(
            incumbent_score=94.0, challenger_score=88.0, incumbent_unavailable=True
        )
        self.assertTrue(ok_avail)


class TestHarvestSafetyAndProvenance(unittest.TestCase):
    def test_openrouter_minus_one_sentinel_guard(self) -> None:
        self.assertIsNone(pulse_cli.safe_price_per_1m("-1"))
        self.assertIsNone(pulse_cli.safe_price_per_1m(-1))
        self.assertIsNone(pulse_cli.safe_price_per_1m(None))
        self.assertIsNone(pulse_cli.safe_price_per_1m("invalid"))
        self.assertEqual(pulse_cli.safe_price_per_1m("0"), 0.0)
        self.assertEqual(pulse_cli.safe_price_per_1m("0.00000025"), 0.25)

    def test_url_provenance_rejects_phishing_and_injection(self) -> None:
        self.assertTrue(audit_json.is_url_allowed("https://openrouter.ai/models"))
        self.assertTrue(audit_json.is_url_allowed("https://huggingface.co/Qwen/Qwen4-35B-A3B"))
        self.assertTrue(audit_json.is_url_allowed("https://artificialanalysis.ai/models"))
        self.assertFalse(audit_json.is_url_allowed("https://evil-phishing.example.com/openrouter.ai"))
        self.assertFalse(audit_json.is_url_allowed("javascript:alert(1)"))
        self.assertFalse(audit_json.is_url_allowed("http://openrouter.ai/models"))

    def test_canonical_repo_data_passes_audit(self) -> None:
        errors = audit_json.audit_data_dir(REPO_ROOT / "data", mode="all")
        self.assertEqual(errors, [], f"Repo data failed audit: {errors}")

    def test_degraded_source_preserves_previous_slice_and_prevents_false_removals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / "data"
            data_dir.mkdir()
            prev_snap = {
                "schemaVersion": "2.1",
                "capturedAt": "2026-12-22T00:00:00Z",
                "sources": {
                    "openrouter": {
                        "totalCatalogCount": 1,
                        "freeCount": 1,
                        "freeModels": {"acme/free-model:free": {"id": "acme/free-model:free", "name": "Free", "url": "https://openrouter.ai/acme/free-model:free"}},
                        "recentModels": {},
                    },
                    "huggingface": {"trendingModels": {"org/m1": {"id": "org/m1"}}},
                },
            }
            snap_path = data_dir / "snapshot_prev.json"
            snap_path.write_text(json.dumps(prev_snap), encoding="utf-8")

            # Mock client: OpenRouter 503 fails, Hugging Face & AA succeed identically
            def handler(request: httpx.Request) -> httpx.Response:
                if "openrouter.ai" in str(request.url):
                    return httpx.Response(503, text="Service Unavailable")
                if "huggingface.co" in str(request.url):
                    return httpx.Response(200, json=[{"id": "org/m1", "likes": 100, "downloads": 500, "tags": []}])
                if "artificialanalysis.ai" in str(request.url):
                    return httpx.Response(200, json={"data": []})
                return httpx.Response(404)

            with httpx.Client(transport=httpx.MockTransport(handler)) as client:
                snap, diff, health = pulse_cli.run_harvest(data_dir, snap_path, http_client=client)

            self.assertEqual(health["status"], "degraded")
            self.assertEqual(health["degradedSources"][0]["source"], "openrouter")
            self.assertIn("acme/free-model:free", snap["sources"]["openrouter"]["freeModels"])
            self.assertEqual(diff["removedFreeModels"], [])


class TestEndToEndPipelines(unittest.TestCase):
    def _make_temp_repo(self) -> Path:
        tmp = Path(tempfile.mkdtemp(prefix="fp_test_"))
        shutil.copytree(REPO_ROOT / "data", tmp / "data")
        if (REPO_ROOT / "assets").exists():
            shutil.copytree(REPO_ROOT / "assets", tmp / "assets")
        (tmp / "reports").mkdir(exist_ok=True)
        return tmp

    def test_scout_zero_delta_skips_gemini_call(self) -> None:
        tmp = self._make_temp_repo()
        try:
            snap_payload = {
                "schemaVersion": "2.1",
                "capturedAt": "2026-12-25T00:00:00Z",
                "sources": {
                    "openrouter": {
                        "totalCatalogCount": 1,
                        "freeCount": 1,
                        "freeModels": {"acme/demo:free": {"id": "acme/demo:free", "name": "Demo", "created": 100, "ctx": 32000, "prompt1m": 0.0, "completion1m": 0.0, "isFree": True, "out": ["text"], "url": "https://openrouter.ai/acme/demo:free"}},
                        "recentModels": {"acme/demo:free": {"id": "acme/demo:free", "name": "Demo", "created": 100, "ctx": 32000, "prompt1m": 0.0, "completion1m": 0.0, "isFree": True, "out": ["text"], "url": "https://openrouter.ai/acme/demo:free"}},
                    },
                    "huggingface": {
                        "trendingModels": {"org/m1": {"id": "org/m1", "pipeline": "text-generation", "likes": 10, "downloads": 50, "paramsB": 7.0, "hasGguf": True, "license": "apache-2.0", "url": "https://huggingface.co/org/m1"}}
                    },
                },
            }
            (tmp / "data" / "snapshot_prev.json").write_text(json.dumps(snap_payload), encoding="utf-8")

            def handler(request: httpx.Request) -> httpx.Response:
                if "openrouter.ai" in str(request.url):
                    return httpx.Response(200, json={"data": [{"id": "acme/demo:free", "name": "Demo", "created": 100, "context_length": 32000, "pricing": {"prompt": "0", "completion": "0"}, "architecture": {"output_modalities": ["text"]}}]})
                if "huggingface.co" in str(request.url):
                    return httpx.Response(200, json=[{"id": "org/m1", "pipeline_tag": "text-generation", "likes": 10, "downloads": 50, "safetensors": {"total": 7_000_000_000}, "tags": ["gguf", "license:apache-2.0"]}])
                if "artificialanalysis.ai" in str(request.url):
                    return httpx.Response(200, json={"data": []})
                return httpx.Response(404)

            gemini_spy = MagicMock(side_effect=AssertionError("Gemini MUST NOT be called on 0-delta!"))
            with httpx.Client(transport=httpx.MockTransport(handler)) as client:
                rc = pulse_cli.run_scout(tmp, http_client=client, gemini_caller=gemini_spy)

            self.assertEqual(rc, 0)
            gemini_spy.assert_not_called()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_synthesize_drains_pending_inbox_preserves_future_watch_and_enforces_gates(self) -> None:
        tmp = self._make_temp_repo()
        try:
            # Seed deterministic inbox, replaced_log, and coding-agents scores so live repo updates never break this test
            (tmp / "data" / "scout_inbox.json").write_text(
                json.dumps(
                    {
                        "schemaVersion": "2.0",
                        "lastScoutDate": "2026-12-25",
                        "nextMergeDate": "2027-01-14",
                        "signals": [
                            {
                                "id": "sig-2026-12-25-glimmer",
                                "signal": "Meta Muse Glimmer 1.5",
                                "scoutDate": "2026-12-25",
                                "status": "Future-Watch",
                                "category": "Bulk Automation & Low-Cost Backend",
                                "triggers": ["Efficiency Disruption"],
                                "summary": "Future watch fixture 1.",
                                "sourceUrl": "https://artificialanalysis.ai/models",
                            },
                            {
                                "id": "sig-2026-12-25-acemusic",
                                "signal": "ACE-Music-V1-Flash",
                                "scoutDate": "2026-12-25",
                                "status": "Future-Watch",
                                "category": "Future Paradigm",
                                "triggers": ["Velocity Spike"],
                                "summary": "Future watch fixture 2.",
                                "sourceUrl": "https://huggingface.co/models?sort=trending",
                            },
                            {
                                "id": "sig-2026-12-25-nemochonk",
                                "signal": "Mistral NemoChonk Flash-422B-A24B Preview",
                                "scoutDate": "2026-12-25",
                                "status": "Inbox Pending Merge",
                                "category": "Coding & Autonomous Agents",
                                "triggers": ["Velocity Spike"],
                                "summary": "Pending merge fixture 1.",
                                "sourceUrl": "https://huggingface.co/models?sort=trending",
                            },
                            {
                                "id": "sig-2026-12-25-voxtral31",
                                "signal": "Mistral Voxtral 3.1 TTS",
                                "scoutDate": "2026-12-25",
                                "status": "Inbox Pending Merge",
                                "category": "Voice Generation (TTS)",
                                "triggers": ["Breakthrough Capability"],
                                "summary": "Pending merge fixture 2.",
                                "sourceUrl": "https://artificialanalysis.ai/text-to-speech",
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (tmp / "data" / "replaced_log.json").write_text(
                json.dumps(
                    {
                        "schemaVersion": "2.0",
                        "lastMergeDate": "2026-12-25",
                        "note": "Test baseline fixture.",
                        "entries": [],
                    }
                ),
                encoding="utf-8",
            )
            seed_chart = json.loads((tmp / "data" / "master_chart.json").read_text(encoding="utf-8"))
            seed_coding = next(c for c in seed_chart["categories"] if c["id"] == "coding-agents")
            orig_rank1_name = seed_coding["podium"][0]["name"]
            orig_rank3_name = seed_coding["podium"][2]["name"]
            seed_coding["podium"][0]["compositeScore"] = 95.0
            seed_coding["podium"][2]["compositeScore"] = 90.6
            (tmp / "data" / "master_chart.json").write_text(json.dumps(seed_chart), encoding="utf-8")

            # Seed anchor so 0 API deltas don't block pending inbox processing
            (tmp / "data" / "snapshot_anchor.json").write_text(
                json.dumps({"schemaVersion": "2.1", "capturedAt": "2026-12-11T00:00:00Z", "sources": {"openrouter": {"freeModels": {}, "recentModels": {}}, "huggingface": {"trendingModels": {}}}}),
                encoding="utf-8",
            )

            def handler(request: httpx.Request) -> httpx.Response:
                if "openrouter.ai" in str(request.url):
                    return httpx.Response(200, json={"data": []})
                if "huggingface.co" in str(request.url):
                    return httpx.Response(200, json=[])
                if "artificialanalysis.ai" in str(request.url):
                    return httpx.Response(200, json={"data": []})
                return httpx.Response(404)

            # Gemini proposes 2 replacements:
            # 1) Rank 3 coding-agents: +4.5 pts w/ non-overlapping CI -> SHOULD PROMOTE
            # 2) Rank 1 coding-agents: +1.0 pt noise -> SHOULD BE BLOCKED
            mock_synth = {
                "proposals": [
                    {
                        "categoryId": "coding-agents",
                        "targetRank": 3,
                        "modelName": "Mistral NemoChonk Flash",
                        "provider": "Mistral",
                        "specialty": "Fast sparse MoE repo refactoring & CLI synthesis",
                        "breakdown": {"objective": 96, "elo": 95, "efficiency": 94, "adoption": 92},
                        "keyMetric": "~62 AA v5.1 / 24B Active MoE",
                        "unitCost": "Low-Mid",
                        "speed": "Very Fast",
                        "sourceUrl": "https://artificialanalysis.ai/models",
                        "incumbentCiHigh": 1340,
                        "challengerCiLow": 1365,
                        "consecutiveRunsAhead": 2,
                        "costReductionPct": 40.0,
                        "speedMultiplier": 1.8,
                        "incumbentUnavailable": False,
                        "evidenceNote": "Outscored Claude Sonnet 5.6 across AA v5.1 and LMArena Coding.",
                    },
                    {
                        "categoryId": "coding-agents",
                        "targetRank": 1,
                        "modelName": "Tiny Noise Challenger",
                        "provider": "TestLab",
                        "specialty": "Small noisy bump",
                        "breakdown": {"objective": 97, "elo": 95, "efficiency": 83, "adoption": 95},
                        "keyMetric": "Marginal +0.5 pt",
                        "unitCost": "High",
                        "speed": "Moderate",
                        "sourceUrl": "https://artificialanalysis.ai/models",
                        "incumbentCiHigh": None,
                        "challengerCiLow": None,
                        "consecutiveRunsAhead": 1,
                        "costReductionPct": 5.0,
                        "speedMultiplier": 1.0,
                        "incumbentUnavailable": False,
                        "evidenceNote": "Minor fluctuation.",
                    },
                ],
                "dismissedSignalIds": ["sig-2026-12-25-voxtral31"],
            }

            with httpx.Client(transport=httpx.MockTransport(handler)) as client:
                rc = pulse_cli.run_synthesize(
                    tmp,
                    http_client=client,
                    gemini_caller=lambda **_: json.dumps(mock_synth),
                )

            self.assertEqual(rc, 0)
            chart = json.loads((tmp / "data" / "master_chart.json").read_text(encoding="utf-8"))
            coding = next(c for c in chart["categories"] if c["id"] == "coding-agents")
            # Rank 1 MUST remain incumbent (noise blocked)
            self.assertEqual(coding["podium"][0]["name"], orig_rank1_name)
            # Rank 3 MUST be promoted to Mistral NemoChonk Flash with Python-calculated score 95.1
            self.assertEqual(coding["podium"][2]["name"], "Mistral NemoChonk Flash")
            self.assertEqual(coding["podium"][2]["compositeScore"], 95.1)

            # Replaced log MUST record displaced rank 3
            rep = json.loads((tmp / "data" / "replaced_log.json").read_text(encoding="utf-8"))
            self.assertEqual(len(rep["entries"]), 1)
            self.assertEqual(rep["entries"][0]["replacedModel"], orig_rank3_name)
            self.assertEqual(rep["entries"][0]["replacedBy"], "Mistral NemoChonk Flash")

            # Inbox MUST retain Future-Watch and archive processed Inbox Pending Merge items
            inbox = json.loads((tmp / "data" / "scout_inbox.json").read_text(encoding="utf-8"))
            statuses = {s["status"] for s in inbox["signals"]}
            self.assertEqual(statuses, {"Future-Watch"})
            self.assertEqual(len(inbox["signals"]), 2)
            self.assertGreaterEqual(len(inbox.get("archivedSignals", [])), 2)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestLogoPoolSafety(unittest.TestCase):
    def test_svg_sanitizer_blocks_xss_and_external_images(self) -> None:
        valid_svg = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M0 0h24v24H0z"/></svg>'
        clean, err = logo_sync.sanitize_svg(valid_svg)
        self.assertIsNone(err)
        self.assertIn('width="24"', clean)

        xss_payloads = [
            b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
            b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"><path d="M0 0"/></svg>',
            b'<svg xmlns="http://www.w3.org/2000/svg"><foreignObject><div>hi</div></foreignObject></svg>',
            b'<svg xmlns="http://www.w3.org/2000/svg"><image href="https://evil.test/x.png"/></svg>',
            b'<svg xmlns="http://www.w3.org/2000/svg"><style>@import url(https://evil.test/x.css);</style><path d="M0 0"/></svg>',
            b'<svg xmlns="http://www.w3.org/2000/svg"><style>.a{fill:#fff;}</style><path d="M0 0"/></svg>',
            b'<!DOCTYPE svg [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><svg/>',
            b'<svg xmlns="http://www.w3.org/2000/svg">' + (b"a" * 30000) + b"</svg>",
        ]
        for payload in xss_payloads:
            clean_bad, bad_err = logo_sync.sanitize_svg(payload)
            self.assertIsNone(clean_bad, f"Expected rejection for {payload[:40]!r}")
            self.assertIsNotNone(bad_err)

        # Allowlisted adaptive <style> passes ONLY when allow_adaptive_style=True and no @import/url()
        adapt_ok = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><style>@media (prefers-color-scheme: dark) { .fi-ink { fill: #F8FAFC !important; } }</style><path class="fi-ink" d="M0 0"/></svg>'
        clean_adapt, err_adapt = logo_sync.sanitize_svg(adapt_ok, allow_adaptive_style=True)
        self.assertIsNone(err_adapt)
        self.assertIsNotNone(clean_adapt)
        bad_adapt = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><style>@import url(https://evil.test/x.css);</style><path d="M0 0"/></svg>'
        self.assertIsNotNone(logo_sync.sanitize_svg(bad_adapt, allow_adaptive_style=True)[1])

    def test_wcag_contrast_engine_variants_and_layered_protection(self) -> None:
        reg = json.loads((REPO_ROOT / "data" / "logo_registry.json").read_text(encoding="utf-8"))
        self.assertEqual(reg.get("schemaVersion"), "1.1")
        icons = reg["icons"]
        # Light-fail -> light variant; original kept in dark
        self.assertEqual(icons["nvidia"]["lightFile"], "assets/logos/light/nvidia.svg")
        self.assertEqual(icons["nvidia"]["darkFile"], "assets/logos/nvidia.svg")
        # Dark-fail -> dark variant
        self.assertEqual(icons["qwen"]["darkFile"], "assets/logos/dark/qwen.svg")
        self.assertEqual(icons["kimi"]["darkFile"], "assets/logos/dark/kimi.svg")
        self.assertEqual(icons["openai"]["darkFile"], "assets/logos/dark/openai.svg")
        self.assertEqual(icons["openrouter"]["mode"], "mono")
        self.assertEqual(icons["openrouter"]["darkFile"], "assets/logos/dark/openrouter.svg")
        # Layered multicolor illustrations MUST NOT be flattened
        for protected in ("huggingface", "mistral", "kling", "gemini", "google"):
            self.assertEqual(icons[protected]["lightFile"], icons[protected]["file"])
            self.assertEqual(icons[protected]["darkFile"], icons[protected]["file"])

    def test_logo_resolution_prefers_model_then_parent_lab(self) -> None:
        rules = logo_sync.DEFAULT_ALIAS_RULES
        self.assertEqual(logo_sync.resolve_rule("Claude Opus 5.6 (max)", "Anthropic", rules)["slug"], "claude")
        self.assertEqual(logo_sync.resolve_rule("Fable 5.2", "Anthropic", rules)["slug"], "anthropic")
        self.assertEqual(logo_sync.resolve_rule("Gemini 4 (Neon)", "Google", rules)["slug"], "gemini")
        self.assertEqual(logo_sync.resolve_rule("Qwen-Audio-3.1-TTS-Plus", "Alibaba", rules)["slug"], "qwen")
        self.assertEqual(logo_sync.resolve_rule("Fun-Realtime-ASR", "Alibaba / FunAudio", rules)["slug"], "alibaba")
        self.assertEqual(logo_sync.resolve_rule("Kling 4.5 Preview", "KlingAI", rules)["slug"], "kling")
        self.assertEqual(logo_sync.resolve_rule("GPT-6.3 Astra", "OpenAI", rules)["slug"], "openai")
        self.assertEqual(logo_sync.resolve_rule("DeepSeek-V4.1-Flash", "DeepSeek", rules)["slug"], "deepseek")

    def test_logo_sync_degrades_cleanly_offline_preserving_existing_assets(self) -> None:
        tmp = Path(tempfile.mkdtemp(prefix="fp_logo_"))
        try:
            shutil.copytree(REPO_ROOT / "data", tmp / "data")
            shutil.copytree(REPO_ROOT / "assets", tmp / "assets")

            def failing_handler(request: httpx.Request) -> httpx.Response:
                return httpx.Response(503, text="CDN Down")

            with httpx.Client(transport=httpx.MockTransport(failing_handler)) as client:
                res = logo_sync.sync_logo_pool(tmp, http_client=client)

            self.assertGreaterEqual(res["totalIcons"], 20)
            self.assertEqual(audit_json.audit_data_dir(tmp / "data", mode="all"), [])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
