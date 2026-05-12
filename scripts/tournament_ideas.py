"""
tournament_ideas.py — pairwise bracket tournament for ideas.

Instead of asking MiroThinker to rank all ideas at once, run a knockout
tournament: pair ideas, ask MiroThinker to pick winner with reasoning, repeat
until 1 champion. More robust to large N (>10 ideas) because each comparison
is forced binary.

Usage:
    python -m ai_scientist.tournament_ideas \
        --ideas ai_scientist/ideas/dba_solvea.json \
        --out ai_scientist/ideas/dba_solvea_tournament.md
"""
import argparse
import json
import os
import random
import sys
import urllib.request


PAIRWISE_PROMPT = """You are a senior reviewer choosing between two DBA dissertation candidate ideas. The candidate has 6 months until defense. Pick the single STRONGER idea on this rubric:
- Novelty (vs existing literature)
- Identification strength (causal credibility within 6 months)
- Top-tier journal fit (MISQ / Mgmt Sci / JM / Mark Sci / JCR / Org Sci)
- Feasibility (6-month observational/quasi-experimental design)

=== IDEA A ===
{a}

=== IDEA B ===
{b}

Respond ONLY in this exact format (no other text):
WINNER: A or B
REASON: (single sentence, max 30 words)
DELTA: (single sentence on the deciding factor)
"""


def pairwise(a, b, api_key, model="mirothinker-1-7-deepresearch-mini"):
    def fmt(idea):
        t = idea.get("Title", "?")
        h = idea.get("Short Hypothesis", "")[:800]
        return f"Title: {t}\nHypothesis: {h}"

    prompt = PAIRWISE_PROMPT.format(a=fmt(a), b=fmt(b))

    req = urllib.request.Request(
        "https://api.miromind.ai/v1/chat/completions",
        data=json.dumps({
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 800,
            "stream": True,
        }).encode(),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    resp = urllib.request.urlopen(req, timeout=300).read().decode()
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
    text = "".join(parts).strip()
    winner = "A" if "WINNER: A" in text or "WINNER:A" in text else ("B" if "WINNER: B" in text or "WINNER:B" in text else None)
    return winner, text


def run_tournament(ideas, api_key):
    rng = random.Random(42)
    bracket = list(enumerate(ideas))
    rng.shuffle(bracket)
    rounds = []
    round_num = 0
    while len(bracket) > 1:
        round_num += 1
        print(f"\n=== Round {round_num} ({len(bracket)} contenders) ===")
        next_bracket = []
        round_log = []
        i = 0
        while i < len(bracket):
            if i + 1 >= len(bracket):
                # odd one gets a bye
                print(f"  BYE: idea#{bracket[i][0]} ({bracket[i][1].get('Title','?')[:60]})")
                next_bracket.append(bracket[i])
                i += 1
                continue
            idx_a, idea_a = bracket[i]
            idx_b, idea_b = bracket[i + 1]
            try:
                w, reasoning = pairwise(idea_a, idea_b, api_key)
            except Exception as e:
                print(f"  ERROR in pair #{idx_a} vs #{idx_b}: {e} — coin flip")
                w = rng.choice(["A", "B"])
                reasoning = f"[Pairwise call failed: {e} — random tiebreaker]"
            winner_pair = (idx_a, idea_a) if w == "A" else (idx_b, idea_b)
            loser_idx = idx_b if w == "A" else idx_a
            print(f"  WIN #{winner_pair[0]} ({winner_pair[1].get('Title','?')[:50]}) > #{loser_idx}")
            next_bracket.append(winner_pair)
            round_log.append({
                "round": round_num,
                "a_idx": idx_a, "a_title": idea_a.get("Title"),
                "b_idx": idx_b, "b_title": idea_b.get("Title"),
                "winner": w,
                "reasoning": reasoning,
            })
            i += 2
        rounds.append(round_log)
        bracket = next_bracket
    champion = bracket[0]
    return champion, rounds


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ideas", required=True)
    p.add_argument("--out", required=True)
    args = p.parse_args()

    api_key = os.environ.get("MIROMIND_API_KEY")
    if not api_key:
        sys.exit("MIROMIND_API_KEY not set")

    with open(args.ideas) as f:
        ideas = json.load(f)
    print(f"Running pairwise tournament across {len(ideas)} ideas...")

    champion, rounds = run_tournament(ideas, api_key)

    lines = [f"# Idea Tournament ({len(ideas)} contenders)\n"]
    lines.append(f"**Source**: `{args.ideas}`\n")
    lines.append(f"## 🏆 Champion\n\n**Idea #{champion[0]}: {champion[1].get('Title')}**\n")
    lines.append(f"**Hypothesis**: {champion[1].get('Short Hypothesis','')[:600]}...\n\n---\n")
    for ri, rd in enumerate(rounds, 1):
        lines.append(f"## Round {ri} ({len(rd)} matches)\n")
        for m in rd:
            w_idx = m["a_idx"] if m["winner"] == "A" else m["b_idx"]
            w_title = m["a_title"] if m["winner"] == "A" else m["b_title"]
            l_title = m["b_title"] if m["winner"] == "A" else m["a_title"]
            lines.append(f"### #{w_idx} **{w_title}** > {l_title}\n```\n{m['reasoning']}\n```\n")
    with open(args.out, "w") as f:
        f.write("\n".join(lines))
    print(f"\nWrote: {args.out}")
    print(f"Champion: #{champion[0]} {champion[1].get('Title')}")


if __name__ == "__main__":
    main()
