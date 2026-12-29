# Frontier Index

**Live Dashboard:** [https://shoponpalzero.github.io/frontier-index/](https://shoponpalzero.github.io/frontier-index/)

Evidence-based, autonomously updated AI model intelligence across **8 high-data-coverage categories** and **4 deployment tracks**:
1. **Flagship Models** (performance-first top 3 for max quality & reliability)
2. **Free Cloud** (`$0` free cloud APIs and freemium experimentation within free quotas)
3. **Budget Private Cloud** (cost-efficient, zero-data-retention private cloud APIs & serverless GPUs)
4. **Local GPU** (self-hosted open-weight models with exact VRAM tier, license & runtime)

Plus **Two-Tier Model Stack** recommendations (draft cheap -> polish with flagship), **Unique Niche Specialists**, **Frontier Watch (3-Day Signals)**, and **Ranking Changes**.

## Autonomous Architecture (v2.1 Hardened)

- **3-Day Scout (`.github/workflows/scout-3day.yml`):** Harvests sanctioned `$0` APIs (**OpenRouter `/api/v1/models`**, **Hugging Face `/api/models?expand[]`**, **Artificial Analysis Free API v2**), runs a zero-token 0-delta no-op check, classifies genuine deltas with Gemini (`google-genai` Interactions API), verifies strict JSON schema + URL provenance via `scripts/audit_json.py`, and commits autonomously to `main`.
- **Biweekly Synthesizer (`.github/workflows/synthesize-biweekly.yml`):** Runs on **Day 14 & Day 28**, evaluates pending JSON inbox signals + 14-day cumulative diffs with Google Search grounding for non-API arenas (LMArena, DesignArena, VBench), computes **all 100-point modality-aware composite scores deterministically in Python**, enforces strict Replacement Gates (`>= +3.0 pts` with non-overlapping 95% CI or 2-run stability, OR `+/-1.5 pts` with `>= 35%` cost reduction / `>= 2x` speed, OR availability break), logs displaced models to `data/replaced_log.json`, and commits autonomously to `main`.
- **Self-Healing Brand Logo Pool (`scripts/logo_sync.py`):** Automatically scans `master_chart.json`, `specialists.json`, and `scout_inbox.json` on every Scout and Synthesizer run, fetches missing brand SVGs via `@lobehub/icons-static-svg` (MIT) → `simple-icons` (CC0), strips any unsafe SVG elements (`<script>`, `on*`, `<foreignObject>`, external `<image>`), and stores normalized local SVGs in `assets/logos/` + `data/logo_registry.json` (model-first → parent-lab → monogram fallback).

## Required GitHub Repository Secrets

Go to **Settings → Secrets and variables → Actions → New repository secret**:

| Secret | Required? | Where to Get It (Free) |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | **Required** | [Google AI Studio](https://aistudio.google.com/apikey) |
| `ARTIFICIAL_ANALYSIS_API_KEY` | Recommended (Free 1,000 req/day) | [Artificial Analysis API](https://artificialanalysis.ai) |
| `HF_TOKEN` | Optional (Free read token) | [Hugging Face Settings → Tokens](https://huggingface.co/settings/tokens) |

Optional **Repository Variables** (swap models anytime without editing code):
- `GEMINI_SCOUT_MODEL` (default: `gemini-3.5-flash-lite`)
- `GEMINI_SYNTH_MODEL` (default: `gemini-helium`)

## Local CLI & Tests

```bash
pip install -r requirements.txt
pytest -q
python scripts/audit_json.py --mode all
python scripts/pulse_cli.py harvest
python scripts/pulse_cli.py sync-logos
```

## Data Sources & Attribution
Benchmark data sourced from [Artificial Analysis](https://artificialanalysis.ai), [OpenRouter](https://openrouter.ai), [Hugging Face Hub](https://huggingface.co), [LMArena](https://lmarena.ai), [DesignArena](https://designarena.ai), [fal.ai](https://fal.ai), and [VBench](https://huggingface.co/spaces/Vchitect/VBench_Leaderboard). Brand icons sourced via [LobeHub Icons](https://lobehub.com/icons) (MIT) and [Simple Icons](https://simpleicons.org) (CC0-1.0).
