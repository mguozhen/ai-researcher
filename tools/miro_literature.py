"""
LiteratureSearchTool (MiroThinker-backed) — replaces Semantic Scholar when S2 is
rate-limited. Uses MiroThinker's training knowledge to return canonical papers
for a given topic. Less timely than S2 (knowledge cutoff) but no rate limit
and includes IS/management/marketing journals well.

Output format mimics SemanticScholarSearchTool so v2's downstream parsing
treats it the same.
"""
import os
import json
import urllib.request
from typing import Optional
from ai_scientist.tools.base_tool import BaseTool


LIT_PROMPT_TEMPLATE = """You are an expert research librarian for IS / Management Science / Marketing Science / Org Sci / JCR / JM literature. Find the 10 most-cited canonical papers most relevant to this research query:

QUERY: {query}

Return EXACTLY 10 papers in this format (no other text):

1. {{title}} — {{author year}} — {{journal}} — citations: ~{{est_count}}
   relevance: {{1-line why this matters}}
2. ...

Cover both: (a) seminal canonical work the candidate MUST cite, and (b) recent (2022-2026) papers showing the latest empirical frontier. Prioritize papers in top-tier journals (MISQ, Mgmt Sci, JM, Mark Sci, JCR, Org Sci, Production & Ops Mgmt, JSR, AMR, ASQ). Do NOT make up papers — only cite what you are confident is real.
"""


class LiteratureSearchTool(BaseTool):
    def __init__(self, api_key: Optional[str] = None, model: str = "mirothinker-1-7-deepresearch-mini"):
        parameters = [
            {
                "name": "query",
                "type": "str",
                "description": "Search query (specific topic / theory / phenomenon). Examples: 'algorithm aversion in service recovery', 'multi-tenant SaaS learning spillover'.",
            }
        ]
        super().__init__(
            name="SearchLiterature",
            description=(
                "Find canonical papers for a research topic via MiroThinker's training knowledge. "
                "Use this INSTEAD of SearchSemanticScholar when S2 is rate-limited. "
                "Returns 10 papers with title/author/journal/citations and relevance notes. "
                "Coverage best for top-tier IS/Mgmt/Marketing journals through ~2025."
            ),
            parameters=parameters,
        )
        self.api_key = api_key or os.environ.get("MIROMIND_API_KEY")
        self.model = model

    def use_tool(self, query: str) -> Optional[str]:
        if not self.api_key:
            return "[MIROMIND_API_KEY not set — SearchLiterature unavailable]"

        prompt = LIT_PROMPT_TEMPLATE.format(query=query[:1000])

        req = urllib.request.Request(
            "https://api.miromind.ai/v1/chat/completions",
            data=json.dumps({
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 2000,
                "stream": True,
            }).encode(),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )
        try:
            resp = urllib.request.urlopen(req, timeout=600).read().decode()
        except Exception as e:
            return f"[MiroThinker literature search failed: {e}]"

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
        out = "".join(parts).strip()
        if not out:
            return "[MiroThinker returned empty literature search]"
        return f"LITERATURE (MiroThinker, knowledge cutoff ~2025):\n\n{out}"
