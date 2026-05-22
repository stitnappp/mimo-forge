"""Documenter Agent — Auto-generate and review documentation."""

from __future__ import annotations

import json
from typing import Any

from mimo_forge.agents.base import AgentResult, BaseAgent

SYSTEM_PROMPT = """You are the Documenter Agent — a technical writing expert who creates
clear, comprehensive documentation for codebases.

Your tasks:
1. API DOCS: Generate/verify docstrings, type hints, parameter descriptions, return types
2. ARCHITECTURE DOCS: System overview, component relationships, data flow diagrams (mermaid)
3. README: Project description, setup instructions, usage examples, contributing guide
4. CHANGELOG: Summarize changes from diff in conventional-commit format
5. INLINE COMMENTS: Complex logic explanations, TODO markers, known limitations

Output format (JSON):
{
  "documentation_score": 1-10,
  "coverage": {
    "documented_functions": N,
    "undocumented_functions": N,
    "coverage_pct": N
  },
  "generated_docs": {
    "api_docs": "...",
    "architecture_overview": "...",
    "changelog_entry": "...",
    "readme_additions": "..."
  },
  "missing_docs": [
    {"file": "...", "function": "...", "suggestion": "..."}
  ],
  "quality_issues": [
    {"file": "...", "issue": "...", "fix": "..."}
  ]
}"""


class DocumenterAgent(BaseAgent):
    name = "Documenter"
    description = "Generates and reviews documentation for code changes."

    async def execute(self, context: dict[str, Any]) -> AgentResult:
        files = context.get("files", [])
        diff = context.get("diff", "")
        existing_readme = context.get("readme", "")

        file_blocks = []
        for f in files:
            file_blocks.append(
                f"### {f['path']}\n```\n{f.get('content', '')[:10000]}\n```"
            )

        messages = [
            {
                "role": "user",
                "content": (
                    f"Analyze and generate documentation for these code changes.\n\n"
                    f"## Existing README\n{existing_readme[:3000]}\n\n"
                    f"## Changed Files\n{chr(10).join(file_blocks)}\n\n"
                    f"## Diff\n```\n{diff[:10000]}\n```\n\n"
                    f"Generate comprehensive documentation. Return JSON."
                ),
            }
        ]

        response = await self._call_llm(messages, system=SYSTEM_PROMPT)

        try:
            data = json.loads(response)
            score = data.get("documentation_score", 5)
        except json.JSONDecodeError:
            data = {"raw_output": response}
            score = None

        return AgentResult(
            agent_name=self.name,
            output=response,
            findings=data.get("missing_docs", []),
            score=score,
            metadata={
                "coverage": data.get("coverage", {}),
                "generated_docs": data.get("generated_docs", {}),
            },
        )
