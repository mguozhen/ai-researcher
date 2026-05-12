"""
MiroThinkerCritiqueTool — peer-reviewer-style deep critique for research ideas.

Plugs MiroThinker (api.miromind.ai) into AI-Scientist-v2 as a sub-tool. The model
orchestrating ideation (Claude/GPT) can call this when it wants a brutal deep
review of an idea before FinalizeIdea. MiroThinker returns prose; we treat it
as natural-language tool output (like SemanticScholar results).

Setup: requires MIROMIND_API_KEY env var.
"""
import os
import json
import urllib.request
from typing import Optional
from ai_scientist.tools.base_tool import BaseTool


CRITIQUE_PROMPT_TEMPLATE = """You are a senior peer reviewer for a top-tier IS / Management Science / Marketing Science / Org Science / Mgmt Sci journal. The candidate proposes this research idea:

=== IDEA ===
{idea_summary}

=== CONTEXT ===
{context}

=== INSTRUCTIONS ===
Provide a BRUTAL deep critique. Be terse, direct, harsh, and specific.

Sections (use these EXACT headers):

## 1. Novelty Score (1-10)
Score with one-line justification. If < 7, list at least 2 existing papers this duplicates.

## 2. Top 3 Identification Weaknesses
List the 3 worst identification problems. For each, name the threat (e.g., selection on unobservables, simultaneity, measurement error) and the specific variable it affects.

## 3. Top 3 Missing Theoretical Anchors
What canonical literature is this candidate missing? Cite specific papers (Author Year, Journal) that should be cited.

## 4. Reviewer 2's Most Likely Rejection Reason
The single sharpest critique that would kill this paper at top-tier review. One paragraph.

## 5. One Concrete Improvement
The single change that would strengthen this paper by 50%+. Be specific (new variable, new identification strategy, new boundary condition test).

## 6. Verdict
One of: ACCEPT / MAJOR_REVISION / REJECT, with one-sentence reason."""


class MiroThinkerCritiqueTool(BaseTool):
    def __init__(self, api_key: Optional[str] = None, model: str = "mirothinker-1-7-deepresearch-mini"):
        parameters = [
            {
                "name": "idea_summary",
                "type": "str",
                "description": "Brief but complete summary of the research idea to critique (title + hypothesis + identification strategy + theoretical anchor). 500-2000 words.",
            },
            {
                "name": "context",
                "type": "str",
                "description": "Optional context — existing alternatives the candidate has considered, constraints, target journal.",
            },
        ]
        super().__init__(
            name="DeepCritique",
            description=(
                "Get a brutal peer-reviewer-style critique of a research idea from MiroThinker (deep research model). "
                "Use this BEFORE FinalizeIdea to stress-test your hypothesis. "
                "Returns prose analysis: novelty score, top 3 identification weaknesses, missing theoretical anchors, "
                "reviewer 2's rejection reason, and one concrete improvement. "
                "Each call is slow (~2-5 min). Use sparingly — at most once per FinalizeIdea."
            ),
            parameters=parameters,
        )
        self.api_key = api_key or os.environ.get("MIROMIND_API_KEY")
        self.model = model

    def use_tool(self, idea_summary: str, context: str = "") -> Optional[str]:
        if not self.api_key:
            return "[MIROMIND_API_KEY not set — DeepCritique unavailable; proceed without it]"

        prompt = CRITIQUE_PROMPT_TEMPLATE.format(
            idea_summary=idea_summary[:8000],  # cap to keep prompt size sane
            context=context[:2000] if context else "(none provided)",
        )

        req = urllib.request.Request(
            "https://api.miromind.ai/v1/chat/completions",
            data=json.dumps({
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 4000,
                "stream": True,
            }).encode(),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )
        try:
            resp = urllib.request.urlopen(req, timeout=900).read().decode()
        except Exception as e:
            return f"[MiroThinker call failed: {e} — proceed without deep critique]"

        content_parts = []
        for line in resp.split("\n"):
            if line.startswith("data: ") and line[6:].strip() not in ("[DONE]", ""):
                try:
                    obj = json.loads(line[6:])
                    delta = obj.get("choices", [{}])[0].get("delta", {})
                    c = delta.get("content", "")
                    if c:
                        content_parts.append(c)
                except Exception:
                    pass
        out = "".join(content_parts).strip()
        if not out:
            return "[MiroThinker returned empty response — proceed]"
        return f"DEEP CRITIQUE FROM MIROTHINKER:\n\n{out}"
