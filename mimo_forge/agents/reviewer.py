"""Code Reviewer Agent — Deep code quality analysis."""

from __future__ import annotations

import json
from typing import Any

from mimo_forge.agents.base import AgentResult, BaseAgent

SYSTEM_PROMPT = """You are the Code Reviewer Agent — a meticulous senior engineer conducting
thorough code reviews. You catch bugs, style issues, logic errors, and maintainability problems.

Your review criteria:
1. CORRECTNESS: Logic errors, off-by-one, null safety, race conditions, error handling
2. READABILITY: Naming, complexity, function length, comments quality
3. MAINTAINABILITY: SOLID principles, DRY violations, magic numbers, hardcoded values
4. PERFORMANCE: Unnecessary allocations, O(n²) loops, missing caching, memory leaks
5. BEST PRACTICES: Language idioms, standard library usage, type safety

For each finding, provide:
- severity: critical | high | medium | low | nitpick
- file and line number
- code snippet
- explanation
- suggested fix

Output format (JSON):
{
  "overall_score": 1-10,
  "summary": "brief overview",
  "findings": [
    {"severity": "...", "file": "...", "line": N, "code": "...", "issue": "...", "fix": "..."}
  ],
  "strengths": ["..."],
  "blocking_issues": N,
  "total_issues": N
}"""


class ReviewerAgent(BaseAgent):
    name = "Reviewer"
    description = "Performs deep code review with line-by-line quality analysis."

    async def execute(self, context: dict[str, Any]) -> AgentResult:
        files = context.get("files", [])
        diff = context.get("diff", "")
        depth = context.get("depth", "thorough")

        # Process files in batches for thorough analysis
        all_findings = []
        total_score = 0
        batches = [files[i:i+3] for i in range(0, len(files), 3)]

        for batch in batches:
            file_blocks = []
            for f in batch:
                content = f.get("content", "")
                if depth == "thorough":
                    limit = 15000
                elif depth == "standard":
                    limit = 8000
                else:
                    limit = 3000
                file_blocks.append(
                    f"### {f['path']} ({f['status']}, +{f.get('additions', 0)} -{f.get('deletions', 0)})\n"
                    f"```\n{content[:limit]}\n```"
                )

            messages = [
                {
                    "role": "user",
                    "content": (
                        f"Review these files for code quality issues:\n\n"
                        f"{chr(10).join(file_blocks)}\n\n"
                        f"Context diff:\n```\n{diff[:10000]}\n```\n\n"
                        f"Be {depth}. Return JSON."
                    ),
                }
            ]

            response = await self._call_llm(messages, system=SYSTEM_PROMPT)

            try:
                data = json.loads(response)
                all_findings.extend(data.get("findings", []))
                total_score += data.get("overall_score", 5)
            except json.JSONDecodeError:
                all_findings.append({"issue": response[:500], "severity": "unknown"})

        avg_score = total_score / max(len(batches), 1)
        blocking = sum(1 for f in all_findings if f.get("severity") in ("critical", "high"))

        return AgentResult(
            agent_name=self.name,
            output=f"Reviewed {len(files)} files, found {len(all_findings)} issues",
            findings=all_findings,
            score=round(avg_score, 1),
            metadata={
                "total_issues": len(all_findings),
                "blocking_issues": blocking,
                "files_reviewed": len(files),
            },
        )
