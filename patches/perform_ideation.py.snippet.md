# Patch: `ai_scientist/perform_ideation_temp_free.py`

Register the two MiroThinker-backed tools (DeepCritique, SearchLiterature) and add verdict-driven routing to the reflection prompt.

## 1. Imports + tool registration (top of file)

```python
from ai_scientist.tools.semantic_scholar import SemanticScholarSearchTool
from ai_scientist.tools.miro_critique import MiroThinkerCritiqueTool
from ai_scientist.tools.miro_literature import LiteratureSearchTool
from ai_scientist.tools.base_tool import BaseTool

semantic_scholar_tool = SemanticScholarSearchTool()
miro_critique_tool = MiroThinkerCritiqueTool()
miro_literature_tool = LiteratureSearchTool()

tools = [
    semantic_scholar_tool,
    miro_literature_tool,
    miro_critique_tool,
    {
        "name": "FinalizeIdea",
        # ... existing FinalizeIdea spec ...
    },
]
```

## 2. Append to `system_prompt`

```
*** CRITICAL FORMAT ENFORCEMENT ***
Respond in exactly:
ACTION:
<tool_name>

ARGUMENTS:
<JSON>

No prose outside JSON. Markdown headers, prose explanations, bullet lists outside JSON will break parsing.
```

## 3. Append to the post-search reflection block

```
OPTIONAL ENHANCEMENT — DeepCritique:
For high-stakes ideas, call DeepCritique once to get a brutal reviewer-style stress test before FinalizeIdea. Then incorporate the feedback (strengthen Related Work, refine Experiments identification, address Risk Factors).

VERDICT-DRIVEN ROUTING (after DeepCritique returns):
- Verdict REJECT → do NOT FinalizeIdea; either pivot the idea substantially or propose a fresh one.
- Verdict MAJOR_REVISION → FinalizeIdea with substantive changes to Related Work, Experiments, and Risk Factors.
- Verdict ACCEPT → FinalizeIdea (minor polish OK).

Never call DeepCritique twice for the same idea. Never call SearchSemanticScholar / SearchLiterature more than once each per idea.
```
