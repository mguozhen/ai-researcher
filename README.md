# ai-researcher

**One-person AI research lab** — integration pack that turns [SakanaAI/AI-Scientist-v2](https://github.com/SakanaAI/AI-Scientist-v2) into a deep-reviewer-augmented ideation pipeline by plugging in [MiroMindAI/MiroThinker](https://github.com/MiroMindAI/MiroThinker) as a sub-tool.

```
       Claude (orchestrator, strict JSON)
                  │
   ┌──────────────┼──────────────┐
   ▼              ▼              ▼
SearchLiterature  DeepCritique  FinalizeIdea
(MiroThinker)     (MiroThinker)  (Claude → JSON)
```

Built and tested on a HKU DBA dissertation selection task — 17 candidate directions across 6 TB / 733 tables of real production data, generated and ranked in 3 days, one person.

## What this adds to AI-Scientist-v2

| File | What it does |
|---|---|
| `tools/miro_critique.py` | **DeepCritique** sub-tool. Claude can call this between draft and FinalizeIdea to get a brutal peer-reviewer critique from MiroThinker (novelty score, top-3 identification weaknesses, missing theoretical anchors, reviewer-2 rejection reason, verdict). |
| `tools/miro_literature.py` | **SearchLiterature** sub-tool. MiroThinker-backed canonical paper search. Use as Semantic Scholar fallback when S2 rate-limits or for journals S2 covers poorly (top-tier IS/Mgmt/Marketing). |
| `scripts/rank_ideas.py` | Cross-idea ranking. Reads finalized ideas JSON, calls MiroThinker once to produce a brutal Top-N ranking with cut recommendations. |
| `scripts/tournament_ideas.py` | Pairwise knockout bracket. More robust than all-at-once ranking for N>10. Each comparison is forced binary. Outputs a markdown tree showing every match. |

## Why this exists

AI-Scientist-v2 alone produces structured ideas but lacks "taste" — it won't tell you which ideas are weak. MiroThinker alone produces deep prose critique but won't follow strict schemas.

**Composed**: Claude/GPT/Gemini handle structure and tool orchestration; MiroThinker handles brutal review and ranking. Strict JSON + critic-grade taste in the same pipeline.

## Install

### 1. Get the upstream

```bash
git clone https://github.com/SakanaAI/AI-Scientist-v2.git
cd AI-Scientist-v2
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

### 2. Drop in this pack

```bash
git clone https://github.com/mguozhen/ai-researcher.git
cp ai-researcher/tools/*.py            AI-Scientist-v2/ai_scientist/tools/
cp ai-researcher/scripts/*.py          AI-Scientist-v2/ai_scientist/
```

### 3. Patch two upstream files

Apply the snippets in `patches/llm.py.snippet.md` and `patches/perform_ideation.py.snippet.md` to:
- `AI-Scientist-v2/ai_scientist/llm.py` (add MiroThinker provider + flatkey/proxy support)
- `AI-Scientist-v2/ai_scientist/perform_ideation_temp_free.py` (register new tools + verdict routing)

### 4. Set API keys

```bash
export MIROMIND_API_KEY="..."          # required — get one from miromind.ai
export ANTHROPIC_API_KEY="..."         # required — direct Anthropic or proxy (flatkey.ai etc.)
export ANTHROPIC_BASE_URL="..."        # optional — if using proxy
```

## Use

### Generate ideas with deep critique

```bash
cd AI-Scientist-v2
cp ../ai-researcher/examples/workshop_example.md ai_scientist/ideas/my_topic.md

python ai_scientist/perform_ideation_temp_free.py \
  --workshop-file ai_scientist/ideas/my_topic.md \
  --model claude-sonnet-4-5-20250929 \
  --max-num-generations 5 \
  --num-reflections 4
```

Each idea will: draft → optionally search literature → optionally get DeepCritique → finalize with refinements.

### Rank generated ideas

```bash
python ai_scientist/rank_ideas.py \
  --ideas ai_scientist/ideas/my_topic.json \
  --top 5 \
  --out ranking.md
```

### Run pairwise tournament

```bash
python ai_scientist/tournament_ideas.py \
  --ideas ai_scientist/ideas/my_topic.json \
  --out tournament.md
```

## When to use which tool inside ideation

| Tool | When |
|---|---|
| SearchSemanticScholar | Need real-time literature with abstracts. Rate-limited if no S2 key. |
| SearchLiterature (this pack) | S2 limited or you want canonical IS/Mgmt/Marketing papers MiroThinker knows by heart. |
| DeepCritique (this pack) | Top-tier journal target, uncertain novelty, want a stress test before FinalizeIdea. |

## Cost & rate notes

- DeepCritique: 2-5 minute calls, ~4000 tokens out. Use sparingly (≤1× per idea).
- SearchLiterature: ~1 minute, ~2000 tokens. No rate limit (MiroThinker's training knowledge).
- Tournament with N=20: ~10-20 minute total (≈19 pairwise calls).
- Ranking N=20: ~3-5 minutes (single MiroThinker call).

## Limitations

- MiroThinker SSE-streams output regardless of `stream=False`. The provider patch aggregates chunks. If MiroMind changes API contract this needs updating.
- MiroThinker doesn't reliably emit ACTION/ARGUMENTS schema as a primary orchestrator. Always use Claude/GPT/Gemini as primary; MiroThinker as sub-tool.
- Pairwise tournament uses single-elimination — high-quality ideas can lose to bracket order. Run twice with different seeds if stakes are high.

## License

MIT. See LICENSE.

## Attribution

- Upstream pipeline: SakanaAI/AI-Scientist-v2 (Apache 2.0)
- Deep research model: MiroMindAI/MiroThinker
- Integration: built as a single-person dissertation-selection lab.
