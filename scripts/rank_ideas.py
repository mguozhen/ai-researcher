"""
rank_ideas.py — post-ideation cross-idea ranking via MiroThinker.

Reads ai_scientist/ideas/<workshop>.json (output of perform_ideation_temp_free),
calls MiroThinker once with ALL ideas + a unified ranking prompt, returns
a brutal Top-N ranking with cuts and reasoning.

Usage:
    python -m ai_scientist.rank_ideas \
        --ideas ai_scientist/ideas/dba_solvea.json \
        --top 5 \
        --out ai_scientist/ideas/dba_solvea_ranked.md
"""
import argparse
import json
import os
import sys
import urllib.request


RANKING_PROMPT = """You are a senior reviewer for top-tier IS / Management / Marketing journals (MISQ, Mgmt Sci, JM, Mark Sci, JCR, Org Sci). The candidate has generated {n} research ideas (each as a JSON object below). Your job: pick the TOP {top} and provide a BRUTAL ranking of all {n} ideas.

For each idea:
- novelty score (1-10)
- identification strength (1-10)
- feasibility in 6 months (1-10)
- top journal fit (one of: MISQ / Mgmt Sci / JM / Mark Sci / JCR / Org Sci / lower)
- 1-line verdict + 1-line strongest weakness

End with:
1. Final TOP {top} ranking (just numbers + names)
2. Specific cut recommendations (which ideas to ABANDON and why)
3. The single strongest overall idea and why it deserves dissertation main spine

Be honest, terse, harsh. Don't hedge.

=== IDEAS ===

{idea_block}

=== END ==="""


def fetch_ranking(ideas, top_n, api_key, model="mirothinker-1-7-deepresearch-mini"):
    blocks = []
    for i, idea in enumerate(ideas, 1):
        title = idea.get("Title", "(no title)")
        hyp = idea.get("Short Hypothesis", "")[:1500]
        related = idea.get("Related Work", "")[:800]
        blocks.append(f"--- IDEA {i}: {title} ---\nHypothesis: {hyp}\n\nRelated: {related}\n")
    idea_block = "\n".join(blocks)

    prompt = RANKING_PROMPT.format(
        n=len(ideas), top=top_n, idea_block=idea_block[:60000]
    )

    req = urllib.request.Request(
        "https://api.miromind.ai/v1/chat/completions",
        data=json.dumps({
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 6000,
            "stream": True,
        }).encode(),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )
    resp = urllib.request.urlopen(req, timeout=900).read().decode()
    parts = []
    for line in resp.split("\n"):
        if line.startswith("data: ") and line[6:].strip() not in ("[DONE]", ""):
            try:
                obj = json.loads(line[6:])
                delta = obj.get("choices", [{}])[0].get("delta", {})
                c = delta.get("content", "")
                if c:
                    parts.append(c)
            except Exception:
                pass
    return "".join(parts).strip()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ideas", required=True, help="path to ideas JSON file")
    p.add_argument("--top", type=int, default=5, help="how many top ideas to recommend")
    p.add_argument("--out", required=True, help="output markdown path")
    args = p.parse_args()

    api_key = os.environ.get("MIROMIND_API_KEY")
    if not api_key:
        sys.exit("MIROMIND_API_KEY not set")

    with open(args.ideas) as f:
        ideas = json.load(f)
    print(f"Ranking {len(ideas)} ideas via MiroThinker (1-3 min)...")

    out = fetch_ranking(ideas, args.top, api_key)
    with open(args.out, "w") as f:
        f.write(f"# Cross-Idea Ranking ({len(ideas)} ideas, top {args.top})\n\n")
        f.write(f"Source: `{args.ideas}`\n\n")
        f.write("---\n\n")
        f.write(out)
    print(f"Wrote: {args.out}")
    print(f"--- preview ({len(out)} chars) ---")
    print(out[:1500])


if __name__ == "__main__":
    main()
