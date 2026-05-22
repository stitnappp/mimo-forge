"""Architect Agent — System design analysis and architecture review."""

from __future__ import annotations

import json
from typing import Any

from mimo_forge.agents.base import AgentResult, BaseAgent

SYSTEM_PROMPT = """You are the Architect Agent — an expert software architect specializing in
system design, design patterns, and architectural best practices.

Your responsibilities:
1. Analyze code structure and identify architectural patterns (or anti-patterns)
2. Evaluate module coupling, cohesion, and dependency directions
3. Assess scalability bottlenecks and single points of failure
4. Recommend architectural improvements with concrete refactoring steps
5. Map the system's component topology and data flow

Output format (JSON):
{
  "architecture_score": 1-10,
  "patterns_detected": ["pattern1", "pattern2"],
  "anti_patterns": [{"name": "...", "location": "...", "severity": "high|medium|low", "fix": "..."}],
  "dependency_analysis": {"coupling_level": "...", "issues": [...]},
  "scalability_concerns": [...],
  "recommendations": [{"priority": 1, "action": "...", "impact": "..."}],
  "component_map": {"modules": [...], "data_flow": "..."}
}

Be thorough. Analyze every file. Reference specific line numbers and code snippets."""


class ArchitectAgent(BaseAgent):
    name = "Architect"
    description = "Analyzes system architecture, design patterns, and structural quality."

    async def execute(self, context: dict[str, Any]) -> AgentResult:
        files = context.get("files", [])
        diff = context.get("diff", "")

        file_summaries = []
        for f in files:
            file_summaries.append(
                f"### {f['path']} ({f['status']})\n```\n{f.get('content', '')[:8000]}\n```"
            )

        messages = [
            {
                "role": "user",
                "content": (
                    f"Analyze the architecture of this codebase.\n\n"
                    f"## Changed Files\n{chr(10).join(file_summaries)}\n\n"
                    f"## Diff\n```\n{diff[:15000]}\n```\n\n"
                    f"Provide a comprehensive architectural analysis in JSON format."
                ),
            }
        ]

        response = await self._call_llm(messages, system=SYSTEM_PROMPT)

        try:
            data = json.loads(response)
            score = data.get("architecture_score", 5)
        except json.JSONDecodeError:
            data = {"raw_output": response}
            score = None

        return AgentResult(
            agent_name=self.name,
            output=response,
            findings=data.get("anti_patterns", []),
            score=score,
            metadata={"patterns": data.get("patterns_detected", [])},
        )
